import hashlib
import io
import json
import os
import random
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError as FuturesTimeout, as_completed
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import ProxyHandler, Request, build_opener, urlopen
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError

from .store import WEIGHTS


MAX_BYTES = 96 * 1024 * 1024
MAX_PIXELS = 180_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS
FORMATS = {"JPEG": ".jpg", "MPO": ".jpg", "PNG": ".png", "WEBP": ".webp", "BMP": ".bmp", "TIFF": ".tif"}
ONLINE_ORIGINS = {"wallhaven", "wikimedia", "nasa"}
QUERIES = {
    "nature": [
        "mountain lake", "night mountains", "forest mist", "aurora", "glacier", "ocean cliff",
        "autumn valley", "desert dusk", "alpine peaks", "waterfall forest", "fjord",
        "volcano night", "canyon sunset", "snowy pine", "coastline aerial", "meadow fog",
    ],
    "pattern": [
        "minimalism dark", "abstract minimalism", "geometric dark", "topographic", "dark waves",
        "minimalist architecture", "3d abstract", "fluid art dark", "gradient minimalism",
        "monochrome architecture", "abstract landscape", "dark texture", "neon lines dark", "low poly landscape",
    ],
    "anime": [
        "anime landscape", "anime scenery", "clouds", "sunset sky", "anime city", "starry sky",
        "illustration", "makoto shinkai", "cyberpunk anime", "anime night", "japanese street anime",
        "floating island", "anime ocean", "anime forest", "anime train", "fantasy anime scenery",
    ],
    "space": [
        "nebula", "milky way", "galaxy", "deep space", "earth orbit", "lunar",
        "astronaut", "black hole", "planet horizon", "solar eclipse", "cosmos",
        "space station", "starfield", "mars landscape",
    ],
    "city": [
        "night city", "cyberpunk rain", "tokyo night", "architecture minimalism", "bridge fog",
        "skyline dusk", "hong kong night", "shibuya rain", "aerial city night",
        "modern architecture", "european street", "neon alley", "urban sunset", "train station night",
    ],
    "art": [
        "concept art landscape", "sci-fi landscape", "digital art scenery", "surreal mountains",
        "fantasy landscape", "matte painting", "futuristic city", "epic landscape art",
        "ruins concept art", "environment design", "synthwave landscape", "painterly landscape",
        "floating castle", "solarpunk",
    ],
}
LABELS = {
    "nature": "自然风光",
    "pattern": "极简抽象",
    "anime": "动漫插画",
    "space": "星海宇宙",
    "city": "城市建筑",
    "art": "数字艺术",
    "people": "人像摄影",
    "general": "精选壁纸",
}
WIKIMEDIA_CATS = {
    "nature": ["Category:Featured_pictures_of_landscapes", "Category:Featured_pictures_of_mountains", "Category:Featured_pictures_of_water"],
    "space": ["Category:Featured_pictures_of_astronomy"],
    "city": ["Category:Featured_pictures_of_architecture", "Category:Featured_pictures_of_night"],
}
NASA_QUERIES = ["webb nebula", "hubble galaxy", "earth from orbit", "aurora iss", "milky way"]
ZH_SEARCH_MAP = {
    "美女": "portrait woman", "小姐姐": "portrait girl", "人像": "portrait", "女生": "woman portrait",
    "自然": "nature landscape", "风景": "landscape scenery", "雪山": "snow mountain", "森林": "misty forest",
    "湖泊": "mountain lake", "极光": "aurora", "星空": "starry sky", "宇宙": "space nebula", "银河": "milky way",
    "赛博朋克": "cyberpunk", "城市": "city skyline", "夜景": "night city", "建筑": "architecture",
    "动漫": "anime", "二次元": "anime scenery", "插画": "illustration", "极简": "minimalism",
    "抽象": "abstract dark", "几何": "geometric", "汽车": "supercar", "超跑": "sports car",
    "海洋": "ocean", "海边": "coast ocean", "落日": "sunset", "日落": "sunset", "云": "clouds",
    "猫": "cat", "动物": "wildlife", "游戏": "video games", "樱花": "sakura", "机甲": "mecha",
}
SEED_TITLES = {"nature_lake_6k": "湖山之间", "nature_mist_valley_6k": "雾谷晨光",
               "nature_teal_peak_5k": "青色山脊", "nature_torii_forest_5k": "林间鸟居",
               "pattern_geo_8k": "暗面几何", "pattern_dark_silk_6k": "墨色丝绸",
               "anime_blue_tide_5k": "青潮海岸", "anime_cloud_5k": "云层彼端",
               "anime_sunset_6k": "暮色天际", "anime_suzume_door_8k": "旷野之门"}


class DownloadCancelled(Exception):
    """Raised when a speculative background download is superseded by a newer selection or apply."""


def fetch(url, limit, proxy="", timeout=8, retries=1, cancel_event=None, progress_cb=None, response_holder=None):
    req = Request(url, headers={"User-Agent": "PrismSpan/1.0 (desktop wallpaper gallery)"})
    opener = build_opener(ProxyHandler({"http": proxy, "https": proxy})) if proxy else None
    last_err = None
    for attempt in range(max(1, retries)):
        if cancel_event is not None and cancel_event.is_set():
            raise DownloadCancelled("cancelled")
        try:
            cm = opener.open(req, timeout=timeout) if opener else urlopen(req, timeout=timeout)
            if response_holder is not None:
                response_holder[0] = cm
            try:
                with cm as response:
                    cl = response.headers.get("Content-Length") if response.headers else None
                    expected_len = int(cl) if (cl and cl.isdigit()) else 0
                    if progress_cb is not None:
                        progress_cb(0, expected_len)
                    chunks = []
                    total = 0
                    last_report = time.monotonic()
                    while True:
                        if cancel_event is not None and cancel_event.is_set():
                            raise DownloadCancelled("cancelled")
                        chunk = response.read(min(65536, limit + 1 - total))
                        if cancel_event is not None and cancel_event.is_set():
                            raise DownloadCancelled("cancelled")
                        if not chunk:
                            break
                        chunks.append(chunk)
                        total += len(chunk)
                        if total > limit:
                            raise ValueError("文件过大")
                        if progress_cb is not None:
                            now = time.monotonic()
                            if now - last_report >= 0.08 or (expected_len and total >= expected_len):
                                progress_cb(total, expected_len)
                                last_report = now
                    if expected_len and total < expected_len:
                        raise OSError(f"Incomplete download ({total}/{expected_len} bytes)")
                    if progress_cb is not None:
                        progress_cb(total, expected_len or total)
                    return b"".join(chunks)
            finally:
                if response_holder is not None:
                    response_holder[0] = None
        except DownloadCancelled:
            raise
        except OSError as exc:
            if cancel_event is not None and cancel_event.is_set():
                raise DownloadCancelled("cancelled") from exc
            last_err = exc
            if isinstance(exc, HTTPError) or attempt >= max(1, retries) - 1:
                raise
            time.sleep(0.25)
    raise last_err


def compute_dhash(img):
    small = img.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    pixels = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
    bits = 0
    for r in range(8):
        row = pixels[r * 9 : (r + 1) * 9]
        for c in range(8):
            bits = (bits << 1) | (1 if row[c] > row[c + 1] else 0)
    return f"{bits:016x}"


def visual_duplicate(h_hex, existing_hashes, threshold=7):
    if not h_hex:
        return False
    val = int(h_hex, 16)
    if val == 0 or val == 0xFFFFFFFFFFFFFFFF:
        return False
    return any((val ^ other).bit_count() <= threshold for other in existing_hashes if other not in (0, 0xFFFFFFFFFFFFFFFF))


def inspect_image(source, decode=False):
    with Image.open(source) as img:
        if img.format not in FORMATS or img.width * img.height > MAX_PIXELS:
            raise ValueError("不支持此图片格式或尺寸")
        ext = FORMATS[img.format]
        size = img.size[::-1] if img.getexif().get(274) in (5, 6, 7, 8) else img.size
        if decode:
            img.load()
    return size, ext


def item_available(item):
    p = item.get("path", "")
    return (bool(p) and Path(p).is_file()) or bool(item.get("remote_url"))


def source_url_for(item):
    url = str(item.get("remote_url") or "").strip()
    if url.startswith(("https://", "http://")):
        return url
    if item.get("origin") == "wallhaven" and item.get("remote"):
        return f"https://wallhaven.cc/w/{item['remote']}"
    return ""


def public(item, state):
    use_direct = not state.get("settings", {}).get("proxy", "").strip()
    has_local = bool(item.get("path") and Path(item["path"]).is_file())
    thumb = item.get("thumb_url", "") if (use_direct and not has_local) else ""
    # Wallhaven thumbs.* are only 300px wide; use /api/image/<id> (2160px crisp stage preview)
    # for Wallhaven, while keeping direct 1280px+ stage_url for Wikimedia/NASA.
    direct_hd = use_direct and not has_local and item.get("origin") in ("wikimedia", "nasa")
    stage = (item.get("stage_url") or item.get("thumb_url", "")) if direct_hd else ""
    applied_entry = next(
        (e for e in state.get("applied", []) if isinstance(e, dict) and e.get("id") == item["id"]),
        None,
    )
    crop = state["favorites"].get(item["id"]) or (applied_entry.get("crop") if applied_entry else None)
    return {**{k: item[k] for k in ("id", "title", "width", "height", "category", "origin")},
            "available": item_available(item), "cached": has_local,
            "file_size": int(item.get("file_size") or 0),
            "favorite": item["id"] in state["favorites"],
            "crop": crop,
            "applied_at": int(applied_entry.get("applied_at") or 0) if applied_entry else 0,
            "thumb_url": thumb, "stage_url": stage,
            "source_url": source_url_for(item)}


class Library:
    def __init__(self, store, seed_dir=None, request=None):
        self.store = store
        self._custom_request = request
        self.batch_lock = threading.Lock()
        self.img_lock = threading.Lock()
        self.selection = random.Random()
        self.retry_at = 0
        self._cooldowns = {}
        self._inflight = {}
        self._inflight_lock = threading.Lock()
        self._progress = {}
        self._progress_lock = threading.Lock()
        self._discover_seen = []
        self._recent_queries = {}
        # Only 1 speculative background prefetch at a time so slow proxies are never saturated.
        self._prefetch_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="prefetch")
        self.raw, self.previews = store.root / "raw", store.root / "previews"
        self.raw.mkdir(exist_ok=True)
        self.previews.mkdir(exist_ok=True)
        if seed_dir and Path(seed_dir).is_dir():
            self.seed(Path(seed_dir))

    def request(self, url, limit, timeout=6, retries=1, cancel_event=None, progress_cb=None, response_holder=None):
        if self._custom_request is not None:
            return self._custom_request(url, limit)
        proxy = self.store.read()["settings"].get("proxy", "").strip()
        return fetch(url, limit, proxy, timeout=timeout, retries=retries,
                     cancel_event=cancel_event, progress_cb=progress_cb, response_holder=response_holder)

    def set_progress(self, key, stage, downloaded=0, total=0, speed_bps=0.0):
        with self._progress_lock:
            if stage == "idle":
                self._progress.pop(key, None)
            else:
                self._progress[key] = {
                    "stage": stage, "downloaded": int(downloaded), "total": int(total),
                    "speed_bps": float(speed_bps), "updated_at": time.monotonic(),
                }

    def get_progress(self, key):
        with self._progress_lock:
            cur = self._progress.get(key)
        if not cur:
            return {"stage": "idle", "downloaded": 0, "total": 0, "percent": 0, "speed_bps": 0}
        dl, tot = cur["downloaded"], cur["total"]
        pct = min(99, int(dl * 100 / tot)) if tot > 0 else 0
        if cur["stage"] in ("slicing", "applying", "done"):
            pct = 100
        return {"stage": cur["stage"], "downloaded": dl, "total": tot,
                "percent": pct, "speed_bps": int(cur["speed_bps"])}

    def cancel_prefetches(self, keep_key=None):
        """Immediately abort all non-priority background downloads except keep_key."""
        to_close = []
        with self._inflight_lock:
            for k, entry in list(self._inflight.items()):
                if k == keep_key or entry["priority"]:
                    continue
                entry["cancel"].set()
                entry["future"].cancel()
                resp = entry["resp"][0]
                if resp is not None:
                    to_close.append(resp)
        for resp in to_close:
            try:
                resp.close()
            except Exception:
                pass

    def seed(self, folder):
        known = self.store.read()["items"]
        indexed = {i["path"] for i in known.values()}
        new = {}
        for path in sorted(folder.iterdir()):
            if path.suffix.lower() not in {".jpeg", *FORMATS.values()}:
                continue
            if str(path.resolve()) in indexed:
                continue
            try:
                (w, h), _ = inspect_image(path)
                with Image.open(path) as im:
                    dh = compute_dhash(ImageOps.exif_transpose(im))
                with path.open("rb") as f:
                    key = hashlib.file_digest(f, "sha256").hexdigest()
            except (OSError, ValueError, Image.DecompressionBombError):
                continue
            if key in known and Path(known[key]["path"]).is_file():
                continue
            category = path.stem.split("_")[0]
            new[key] = dict(id=key, title=SEED_TITLES.get(path.stem, path.stem),
                            category=category if category in WEIGHTS else "local", width=w,
                            height=h, path=str(path.resolve()), origin="seed", dhash=dh)
        if new:
            with self.store.edit() as s:
                s["items"].update(new)

    def ingest(self, data, name, category="local", origin="local", remote="", floor=(1, 1)):
        if not data or len(data) > MAX_BYTES:
            raise ValueError("图片为空或超过 96 MB")
        (w, h), ext = inspect_image(io.BytesIO(data), decode=True)
        if w < floor[0] or h < floor[1]:
            raise ValueError("原图小于画布分辨率")
        key = hashlib.sha256(data).hexdigest()
        path = self.raw / (key + ext)
        with self.img_lock:
            previous = self.store.read()["items"].get(key)
            if previous and Path(previous["path"]).is_file() and (origin != "local" or previous["origin"] not in ONLINE_ORIGINS):
                return previous
            if not path.is_file():
                tmp = self.raw / (uuid4().hex + ".part")
                try:
                    tmp.write_bytes(data)
                    os.replace(tmp, path)
                finally:
                    tmp.unlink(missing_ok=True)
            with self.store.edit() as s:
                item = dict(id=key, title=name[:180], category=category,
                            width=w, height=h, path=str(path.resolve()), origin=origin,
                            remote=remote or (previous or {}).get("remote", ""))
                s["items"][key] = item
        return item

    def listing(self, collection):
        s = self.store.read()
        if collection == "favorites":
            keys = reversed(s["favorites"])
        elif collection == "applied":
            keys = [e["id"] for e in s.get("applied", []) if isinstance(e, dict) and e.get("id") in s["items"]]
        else:
            keys = (k for k in reversed(s["items"]) if s["items"][k]["origin"] in ("local", "seed"))
        return [public(s["items"][k], s) for k in keys if k in s["items"]]

    def register_remote(self, rid, name, w, h, category, origin, remote_url, thumb_url="", dhash="", stage_url="", file_size=0):
        key = hashlib.sha256(f"{origin}:{rid}".encode("utf-8")).hexdigest()
        with self.img_lock:
            existing = self.store.read()["items"].get(key)
            if existing and item_available(existing):
                updates = {}
                if dhash and not existing.get("dhash"):
                    updates["dhash"] = dhash
                if file_size and not existing.get("file_size"):
                    updates["file_size"] = int(file_size)
                if updates:
                    with self.store.edit() as s:
                        if key in s["items"]:
                            s["items"][key].update(updates)
                return existing
            item = dict(id=key, title=name[:180], category=category, width=int(w), height=int(h),
                        path="", origin=origin, remote=rid, remote_url=remote_url,
                        thumb_url=thumb_url or remote_url, stage_url=stage_url or thumb_url or remote_url,
                        dhash=dhash, file_size=int(file_size or 0))
            with self.store.edit() as s:
                s["items"][key] = item
        return item

    def ensure_dhash(self, key):
        item = self.store.read()["items"].get(key)
        if not item:
            return ""
        if item.get("dhash"):
            return item["dhash"]
        thumb = self.previews / f"{key}-thumb.jpg"
        src = thumb if thumb.is_file() else (Path(item["path"]) if item.get("path") and Path(item["path"]).is_file() else None)
        if src is None and item.get("thumb_url"):
            try:
                src = self.preview(key, True)
            except Exception:
                return ""
        if src is None:
            return ""
        try:
            with Image.open(src) as im:
                dh = compute_dhash(im)
            with self.store.edit() as s:
                if key in s["items"]:
                    s["items"][key]["dhash"] = dh
            return dh
        except Exception:
            return ""

    def _download_raw(self, key, floor=(1, 1), cancel_event=None, resp_holder=None):
        if cancel_event is not None and cancel_event.is_set():
            raise DownloadCancelled("cancelled")
        item = self.store.read()["items"][key]
        if item.get("path") and Path(item["path"]).is_file():
            return Path(item["path"])
        url = item.get("remote_url", "")
        if not url:
            raise FileNotFoundError("原图已移动或删除")
        est_size = int(item.get("file_size") or 0)
        started = [0.0]

        def on_progress(dl, tot):
            now = time.monotonic()
            if dl > 0 and started[0] == 0.0:
                started[0] = now
            elapsed = max(0.15, now - started[0]) if started[0] else 0.0
            speed = (dl / elapsed) if (dl > 0 and elapsed > 0) else 0.0
            self.set_progress(key, "downloading", dl, tot or est_size, speed)

        self.set_progress(key, "downloading", 0, est_size, 0.0)
        last_err = None
        try:
            for attempt in range(2):
                if cancel_event is not None and cancel_event.is_set():
                    raise DownloadCancelled("cancelled")
                data = self.request(url, MAX_BYTES, timeout=15, retries=2,
                                    cancel_event=cancel_event, progress_cb=on_progress,
                                    response_holder=resp_holder)
                try:
                    (w, h), ext = inspect_image(io.BytesIO(data), decode=True)
                    break
                except OSError as exc:
                    last_err = exc
                    if attempt == 1 or (cancel_event is not None and cancel_event.is_set()):
                        raise
                    time.sleep(0.3)
            else:
                raise last_err
        except BaseException:
            self.set_progress(key, "idle")
            raise
        if w < floor[0] or h < floor[1]:
            self.set_progress(key, "idle")
            raise ValueError("原图小于画布分辨率")
        path = self.raw / (key + ext)
        with self.img_lock:
            if not path.is_file():
                tmp = self.raw / (uuid4().hex + ".part")
                try:
                    tmp.write_bytes(data)
                    os.replace(tmp, path)
                finally:
                    tmp.unlink(missing_ok=True)
            with self.store.edit() as s:
                if key in s["items"]:
                    s["items"][key]["path"] = str(path.resolve())
                    s["items"][key]["width"] = w
                    s["items"][key]["height"] = h
                    s["items"][key]["file_size"] = len(data)
        return path

    def prefetch(self, key):
        self.cancel_prefetches(keep_key=key)
        item = self.store.read()["items"].get(key)
        if not item or (item.get("path") and Path(item["path"]).is_file()) or not item.get("remote_url"):
            return False
        with self._inflight_lock:
            existing = self._inflight.get(key)
            if existing and not existing["future"].done() and not existing["cancel"].is_set():
                return True
            cancel_ev = threading.Event()
            resp_holder = [None]
            fut = self._prefetch_pool.submit(self._download_raw, key, (1, 1), cancel_ev, resp_holder)
            entry = {"future": fut, "cancel": cancel_ev, "priority": False, "resp": resp_holder}
            self._inflight[key] = entry
            fut.add_done_callback(lambda f, k=key: self._clear_inflight(k, f))
        return True

    def _clear_inflight(self, key, fut):
        with self._inflight_lock:
            entry = self._inflight.get(key)
            if entry and entry["future"] is fut:
                self._inflight.pop(key, None)

    def materialize(self, key, floor=(1, 1), priority=True):
        item = self.store.read()["items"][key]
        if item.get("path") and Path(item["path"]).is_file():
            return Path(item["path"])
        if self._custom_request is not None:
            return self._download_raw(key, floor)
        # Cancel any competing speculative downloads so the active request gets 100% bandwidth.
        self.cancel_prefetches(keep_key=key)
        direct_fut = None
        direct_cancel = None
        direct_resp = None
        with self._inflight_lock:
            entry = self._inflight.get(key)
            if entry and not entry["future"].done() and not entry["cancel"].is_set():
                if priority:
                    entry["priority"] = True
                fut = entry["future"]
            elif priority:
                # Run explicit apply directly on the caller thread so it NEVER queues behind prefetch_pool.
                direct_fut = Future()
                direct_cancel = threading.Event()
                direct_resp = [None]
                self._inflight[key] = {
                    "future": direct_fut, "cancel": direct_cancel, "priority": True, "resp": direct_resp
                }
                fut = direct_fut
            else:
                cancel_ev = threading.Event()
                resp_holder = [None]
                fut = self._prefetch_pool.submit(self._download_raw, key, (1, 1), cancel_ev, resp_holder)
                self._inflight[key] = {
                    "future": fut, "cancel": cancel_ev, "priority": False, "resp": resp_holder
                }
                fut.add_done_callback(lambda f, k=key: self._clear_inflight(k, f))
        if direct_fut is not None:
            try:
                path = self._download_raw(key, floor, direct_cancel, direct_resp)
            except BaseException as exc:
                direct_fut.set_exception(exc)
                self._clear_inflight(key, direct_fut)
                raise
            else:
                direct_fut.set_result(path)
                self._clear_inflight(key, direct_fut)
                return path
        path = fut.result()
        if floor != (1, 1):
            cur = self.store.read()["items"].get(key, {})
            if cur.get("width", 0) < floor[0] or cur.get("height", 0) < floor[1]:
                raise ValueError("原图小于画布分辨率")
        return path

    def preview(self, key, small):
        item = self.store.read()["items"][key]
        path = self.previews / f"{item['id']}-{'thumb' if small else 'stage'}.jpg"
        if path.exists():
            return path
        local_path = item.get("path", "")
        has_local = bool(local_path) and Path(local_path).is_file()
        # Use lightweight remote thumbnail for gallery grid (small=True), or for Wikimedia/NASA stage previews
        # which already provide 1280px+ HD thumbnails. For Wallhaven stage previews (small=False), materialize
        # the full original (sharing in-flight prefetch) so the Viewport Studio is razor-sharp 2160px.
        use_remote_thumb = not has_local and item.get("thumb_url") and (small or item.get("origin") in ("wikimedia", "nasa"))
        if use_remote_thumb:
            preview_url = item["thumb_url"] if small else (item.get("stage_url") or item["thumb_url"])
            try:
                data = self.request(preview_url, 6 * 1024 * 1024, timeout=10, retries=2)
                with self.img_lock:
                    if not path.exists():
                        with Image.open(io.BytesIO(data)) as raw:
                            img = ImageOps.exif_transpose(raw)
                            dh = compute_dhash(img)
                            img.thumbnail((520, 520) if small else (1920, 1920), Image.Resampling.LANCZOS)
                            tmp = path.with_suffix(".part")
                            try:
                                img.convert("RGB").save(tmp, "JPEG", quality=84 if small else 88)
                                os.replace(tmp, path)
                            finally:
                                tmp.unlink(missing_ok=True)
                        with self.store.edit() as s:
                            if key in s["items"] and not s["items"][key].get("dhash"):
                                s["items"][key]["dhash"] = dh
                return path
            except Exception:
                pass
        if not has_local:
            local_path = str(self.materialize(key, priority=False))
        with self.img_lock:
            if not path.exists():
                with Image.open(local_path) as raw:
                    limit = (520, 520) if small else (2160, 2160)
                    raw.draft("RGB", (max(limit), max(limit)))
                    img = ImageOps.exif_transpose(raw)
                    img.thumbnail(limit, Image.Resampling.LANCZOS)
                    tmp = path.with_suffix(".part")
                    try:
                        img.convert("RGB").save(tmp, "JPEG", quality=84 if small else 90)
                        os.replace(tmp, path)
                    finally:
                        tmp.unlink(missing_ok=True)
        return path

    def _effective_orientation(self, s, floor):
        mode = s["settings"].get("orientation", "auto")
        if mode == "auto":
            return "landscape" if floor[0] >= floor[1] else "portrait"
        return mode

    def _matches_orientation(self, w, h, orient):
        if orient == "landscape":
            return w >= h
        if orient == "portrait":
            return h > w
        return True

    def _eligible(self, s, floor):
        orient = self._effective_orientation(s, floor)
        return {k: i for k, i in s["items"].items() if k not in s["dismissed"]
                and i["width"] >= floor[0] and i["height"] >= floor[1]
                and self._matches_orientation(i["width"], i["height"], orient)
                and item_available(i)}

    def _fetch_wikimedia(self, category, floor, quota, seen_remote, blocked, deadline):
        cats = WIKIMEDIA_CATS.get(category)
        if not cats or quota <= 0 or time.monotonic() < self._cooldowns.get("wikimedia", 0):
            return 0
        cat_name = self.selection.choice(cats)
        year = self.selection.randint(2014, 2025)
        month = self.selection.randint(1, 12)
        params = urlencode({
            "action": "query", "generator": "categorymembers", "gcmtitle": cat_name,
            "gcmtype": "file", "gcmlimit": "20", "gcmsort": "timestamp",
            "gcmdir": self.selection.choice(["ascending", "descending"]),
            "gcmstart": f"{year:04d}-{month:02d}-01T00:00:00Z",
            "prop": "imageinfo", "iiprop": "url|size|mime", "iiurlwidth": "1280", "format": "json",
        })
        added = 0
        try:
            result = json.loads(self.request("https://commons.wikimedia.org/w/api.php?" + params, 2_000_000, timeout=4, retries=1))
            if not isinstance(result, dict):
                return 0
            pages = list((result.get("query") or {}).get("pages", {}).values())
            self.selection.shuffle(pages)
            for page in pages:
                if time.monotonic() >= deadline or added >= quota:
                    break
                ii = (page.get("imageinfo") or [{}])[0]
                w, h, mime, url = int(ii.get("width") or 0), int(ii.get("height") or 0), ii.get("mime", ""), ii.get("url", "")
                thumb = ii.get("thumburl") or url
                rid = "wm:" + str(page.get("pageid", ""))
                if (rid in seen_remote or mime not in ("image/jpeg", "image/png")
                        or not url.startswith("https://upload.wikimedia.org/")
                        or w < floor[0] or h < floor[1] or w * h > 64_000_000
                        or not (1.15 <= w / max(1, h) <= 2.4)):
                    continue
                raw_title = Path(str(page.get("title", "")).replace("File:", "")).stem.replace("_", " ")[:36]
                title = f"{LABELS[category]} · {raw_title}" if raw_title else f"{LABELS[category]} · Wikimedia"
                item = self.register_remote(rid, title, w, h, category, "wikimedia", url, thumb, stage_url=thumb)
                seen_remote.add(rid)
                if item["id"] not in blocked:
                    added += 1
        except (HTTPError, OSError, ValueError, KeyError, TypeError):
            if self._custom_request is None:
                self._cooldowns["wikimedia"] = time.monotonic() + 300
        return added

    def _fetch_nasa(self, floor, quota, seen_remote, blocked, deadline):
        if quota <= 0 or time.monotonic() < self._cooldowns.get("nasa", 0):
            return 0
        q = self.selection.choice(NASA_QUERIES)
        page = self.selection.randint(1, 5)
        params = urlencode({"q": q, "media_type": "image", "page": str(page), "page_size": "15"})
        added = 0
        try:
            result = json.loads(self.request("https://images-api.nasa.gov/search?" + params, 2_000_000, timeout=4, retries=1))
            if not isinstance(result, dict):
                return 0
            rows = (result.get("collection") or {}).get("items", [])
            self.selection.shuffle(rows)
            for row in rows[:3]:
                if time.monotonic() >= deadline or added >= quota:
                    break
                meta = (row.get("data") or [{}])[0]
                nid = str(meta.get("nasa_id", ""))
                rid = "nasa:" + nid
                href = row.get("href", "")
                links = row.get("links") or []
                thumb = next((l.get("href", "") for l in links if isinstance(l, dict) and l.get("render") == "image"), "")
                if not nid or rid in seen_remote or not href.startswith("https://images-assets.nasa.gov/"):
                    continue
                try:
                    assets = json.loads(self.request(href, 512_000, timeout=4, retries=1))
                    img_url = next((u for u in assets if isinstance(u, str) and u.startswith("https://")
                                    and u.lower().endswith((".jpg", ".png")) and ("~orig" in u or "~large" in u)), None)
                    if not img_url:
                        continue
                    title = f"深空观测 · {str(meta.get('title', nid))[:32]}"
                    item = self.register_remote(rid, title, max(floor[0], 4096), max(floor[1], 2560), "space", "nasa", img_url, thumb or img_url, stage_url=thumb or img_url)
                    seen_remote.add(rid)
                    if item["id"] not in blocked:
                        added += 1
                except (HTTPError, OSError, ValueError, KeyError, TypeError):
                    continue
        except (HTTPError, OSError, ValueError, KeyError, TypeError):
            if self._custom_request is None:
                self._cooldowns["nasa"] = time.monotonic() + 300
        return added

    def _pick_category_query(self, category):
        pool = list(QUERIES.get(category) or ["landscape"])
        recent = self._recent_queries.get(category, [])
        fresh = [q for q in pool if q not in recent]
        chosen = self.selection.choice(fresh or pool)
        limit = max(1, min(8, len(pool) - 1))
        self._recent_queries[category] = [*[q for q in recent if q != chosen], chosen][-limit:]
        return chosen

    def _recent_seen_set(self, state):
        return set(self._discover_seen) | set(state.get("daily", {}).get("seen", []))

    def _record_discover_seen(self, ids):
        if not ids:
            return
        self._discover_seen = list(dict.fromkeys([*self._discover_seen, *ids]))[-400:]
        with self.store.edit() as state:
            if state["daily"]:
                prev_seen = list(state["daily"].get("seen", []))
                state["daily"]["seen"] = list(dict.fromkeys([*prev_seen, *ids]))[-400:]

    def _fetch_wallhaven(self, category, floor, quota, seen_remote, blocked, deadline):
        if quota <= 0 or time.monotonic() < self.retry_at:
            return 0, ("请求受限，暂用本地图库" if time.monotonic() < self.retry_at else "")
        orient = self._effective_orientation(self.store.read(), floor)
        q = self._pick_category_query(category)
        seed = uuid4().hex[:6]
        params = {"q": q, "categories": "010" if category == "anime" else "100",
                  "purity": "100", "sorting": "random", "seed": seed,
                  "atleast": f"{floor[0]}x{floor[1]}"}
        if orient in ("landscape", "portrait"):
            params["ratios"] = orient
        query = urlencode(params)
        added = 0
        try:
            result = json.loads(self.request("https://wallhaven.cc/api/v1/search?" + query, 2_000_000, timeout=6, retries=1))
            rows = result["data"]
            if not isinstance(rows, list):
                raise ValueError("Invalid search response")
            def preferred(row):
                if not isinstance(row, dict):
                    return (False, False, 0)
                try:
                    sweet_res = 4800 <= max(int(row["dimension_x"]), int(row["dimension_y"])) <= 9000
                    fsize = int(row.get("file_size") or 0)
                    compact = fsize == 0 or fsize <= 6_500_000
                    return (sweet_res, compact, -fsize)
                except (KeyError, ValueError, TypeError):
                    return (False, False, 0)
            for row in sorted(rows[:24], key=preferred, reverse=True):
                if time.monotonic() >= deadline or added >= quota:
                    break
                if not isinstance(row, dict):
                    continue
                try:
                    rid, url = row["id"], row["path"]
                    dx, dy = int(row["dimension_x"]), int(row["dimension_y"])
                    fsize = int(row.get("file_size") or 0)
                    if (not isinstance(rid, str) or rid in seen_remote or not isinstance(url, str)
                            or urlsplit(url).scheme != "https" or urlsplit(url).hostname != "w.wallhaven.cc"
                            or dx < floor[0] or dy < floor[1]
                            or not self._matches_orientation(dx, dy, orient)):
                        continue
                    thumbs = row.get("thumbs") if isinstance(row.get("thumbs"), dict) else {}
                    stage_thumb = thumbs.get("original") or thumbs.get("large") or thumbs.get("small") or url
                    grid_thumb = (thumbs.get("large") or stage_thumb) if dx >= dy else stage_thumb
                    item = self.register_remote(rid, f"{LABELS[category]} · {rid}", dx, dy, category, "wallhaven",
                                                url, grid_thumb, stage_url=stage_thumb, file_size=fsize)
                    seen_remote.add(rid)
                    if item["id"] not in blocked:
                        added += 1
                except (ValueError, KeyError, TypeError):
                    continue
            return added, ""
        except HTTPError as exc:
            if exc.code == 429:
                delay = (exc.headers or {}).get("Retry-After", "60")
                self.retry_at = time.monotonic() + (max(1, int(delay)) if delay.isdigit() else 60)
            return added, f"Wallhaven {exc.code}，暂用本地图库"
        except (OSError, ValueError, KeyError, TypeError):
            return added, "在线精选暂不可用，已读取本地图库"

    def _online(self, floor, blocked, weights, diverse=False, total_quota=10):
        known = self.store.read()["items"]
        seen_remote = {i.get("remote") for i in known.values() if i.get("remote") and item_available(i)}
        categories = [c for c in WEIGHTS if weights.get(c, 0) > 0]
        if diverse and len(categories) > 3:
            # Weighted random sampling without replacement so Discover spans all enabled categories.
            pool = list(categories)
            chosen = []
            while pool and len(chosen) < 3:
                w = [max(0.05, weights.get(c, 0.1)) for c in pool]
                pick = self.selection.choices(pool, w)[0]
                chosen.append(pick)
                pool.remove(pick)
        else:
            self.selection.shuffle(categories)
            categories.sort(key=lambda c: -weights.get(c, 0))
            chosen = categories[:3]
        total_weight = sum(weights.get(c, 0) for c in chosen) or 1.0
        deadline = time.monotonic() + (8 if diverse else 6)
        pool = ThreadPoolExecutor(max_workers=4)
        tasks = []
        try:
            for category in chosen:
                quota = max(2, round(total_quota * weights.get(category, 0) / total_weight))
                tasks.append(pool.submit(self._fetch_wallhaven, category, floor, quota, seen_remote, blocked, deadline))
                if category in WIKIMEDIA_CATS and self.selection.random() < 0.65:
                    tasks.append(pool.submit(self._fetch_wikimedia, category, floor, 3 if diverse else 2, seen_remote, blocked, deadline))
                if category == "space" and self.selection.random() < 0.65:
                    tasks.append(pool.submit(self._fetch_nasa, floor, 3 if diverse else 2, seen_remote, blocked, deadline))
            any_added = 0
            wh_error = ""
            try:
                for fut in as_completed(tasks, timeout=7.5 if diverse else 5.5):
                    res = fut.result()
                    if isinstance(res, tuple):
                        got, err = res
                        any_added += got
                        if err and not wh_error:
                            wh_error = err
                    else:
                        any_added += res
            except FuturesTimeout:
                pass
            return "" if any_added else wh_error
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    def _pick_unique(self, candidates, eligible, weights, existing_hashes, limit=8):
        s = self.store.read()
        keys = []
        pool_keys = list(candidates)
        while pool_keys and len(keys) < limit:
            cats = list(dict.fromkeys(eligible[k]["category"] for k in pool_keys))
            w = [weights.get(c, .12) for c in cats]
            cat = self.selection.choices(cats, w if sum(w) else None)[0]
            key = self.selection.choice([k for k in pool_keys if eligible[k]["category"] == cat])
            pool_keys.remove(key)
            dh = s["items"].get(key, {}).get("dhash", "")
            if visual_duplicate(dh, existing_hashes):
                continue
            if dh:
                existing_hashes.append(int(dh, 16))
            keys.append(key)
        return keys

    def daily(self, floor, refresh=False):
        with self.batch_lock:
            today = date.today().isoformat()
            s = self.store.read()
            eligible = self._eligible(s, floor)
            prev = s["daily"]
            old = [k for k in prev.get("ids", []) if k in eligible][:8]
            same = prev.get("date") == today and prev.get("floor") == list(floor)
            if same and not refresh and old:
                return {"items": [public(eligible[k], s) for k in old], "notice": "", "date": today}
            prev_seen = list(prev.get("seen", []))[-160:]
            seen = set(prev_seen) | set(old)
            note = ""
            bootstrap = not prev and len(eligible) >= 6 and not refresh
            if not bootstrap:
                note = self._online(floor, seen | set(s["dismissed"]), s["weights"])
                s = self.store.read()
                eligible = self._eligible(s, floor)
            candidates = [k for k in eligible if k not in seen]
            if refresh and len(candidates) < 6:
                non_old = [k for k in eligible if k not in old]
                if len(non_old) > len(candidates):
                    candidates = non_old
                    seen = set(old)
            existing_hashes = [int(s["items"][k]["dhash"], 16) for k in seen if k in s["items"] and s["items"][k].get("dhash")]
            keys = []
            if bootstrap:
                lake = next((k for k in candidates if eligible[k]["title"] == "湖山之间"), None)
                if lake:
                    keys.append(lake)
                    candidates.remove(lake)
                    if s["items"][lake].get("dhash"):
                        existing_hashes.append(int(s["items"][lake]["dhash"], 16))
            keys.extend(self._pick_unique(candidates, eligible, s["weights"], existing_hashes, 8 - len(keys)))
            if same and refresh and len(keys) < 6 and len(old) >= len(keys):
                keys = old
                note = note or "新作品不足，已保留当前精选"
            updated_seen = list(dict.fromkeys([*prev_seen, *keys]))[-160:]
            with self.store.edit() as state:
                state["daily"] = {"date": today, "floor": list(floor), "ids": keys, "seen": updated_seen}
            s = self.store.read()
            return {"items": [public(eligible[k], s) for k in keys], "notice": note, "date": today}

    def refresh_daily(self, floor):
        return self.daily(floor, True)

    def more(self, floor):
        with self.batch_lock:
            today = date.today().isoformat()
            s = self.store.read()
            prev = s["daily"]
            old = list(prev.get("ids", []))
            before_keys = set(s["items"].keys())
            seen = self._recent_seen_set(s) | set(old)
            note = self._online(floor, seen | set(s["dismissed"]), s["weights"], diverse=True, total_quota=18)
            s = self.store.read()
            eligible = self._eligible(s, floor)
            fresh_online = [k for k in eligible if k not in before_keys and k not in seen]
            older_unseen = [k for k in eligible if k in before_keys and k not in seen]
            self.selection.shuffle(fresh_online)
            self.selection.shuffle(older_unseen)
            existing_hashes = [int(s["items"][k]["dhash"], 16) for k in seen if k in s["items"] and s["items"][k].get("dhash")]
            added = self._pick_unique(fresh_online, eligible, s["weights"], existing_hashes, 18)
            if len(added) < 18:
                remaining = [k for k in older_unseen if k not in added]
                added.extend(self._pick_unique(remaining, eligible, s["weights"], existing_hashes, 18 - len(added)))
            if len(added) < 6:
                fallback = [k for k in eligible if k not in added]
                self.selection.shuffle(fallback)
                added.extend(fallback[: 12 - len(added)])
            self.selection.shuffle(added)
            self._record_discover_seen(added)
            s = self.store.read()
            return {"items": [public(eligible[k], s) for k in added], "notice": note, "date": today}

    def _translate_query(self, keyword):
        kw = keyword.strip()
        if not kw:
            return ""
        if kw in ZH_SEARCH_MAP:
            return ZH_SEARCH_MAP[kw]
        parts = []
        rem = kw
        for zh, en in ZH_SEARCH_MAP.items():
            if zh in rem:
                parts.append(en)
                rem = rem.replace(zh, " ").strip()
        return " ".join([*parts, rem]).strip() if parts else kw

    def search(self, keyword, floor, category="", page=1):
        keyword = str(keyword or "").strip()[:80]
        page = max(1, min(50, int(page or 1)))
        if not keyword and category not in WEIGHTS:
            return self.daily(floor, False)
        # Category browsing (no keyword) truly randomizes every entry via non-repeating sub-queries + fresh seeds;
        # keyword search paginates deterministically by favorites.
        if not keyword:
            en_q = self._pick_category_query(category)
        else:
            en_q = self._translate_query(keyword)
        cats_flag = "010" if category == "anime" else ("111" if not category else "100")
        min_w = min(floor[0], 3840) if keyword else floor[0]
        min_h = min(floor[1], 2160) if keyword else floor[1]
        found = []
        notes = []
        orient = self._effective_orientation(self.store.read(), floor)
        last_page = 1
        wh_ok = False

        def search_wallhaven(atleast_w, atleast_h, query_str=None, page_num=None):
            nonlocal last_page, wh_ok
            q_val = en_q if query_str is None else query_str
            p_num = page if page_num is None else page_num
            params = {"categories": cats_flag, "purity": "100",
                      "atleast": f"{atleast_w}x{atleast_h}"}
            if q_val:
                params["q"] = q_val
            if keyword:
                params["sorting"] = "favorites"
                params["page"] = str(p_num)
            else:
                params["sorting"] = "random"
                params["seed"] = uuid4().hex[:6]
                params["page"] = "1"
            if orient in ("landscape", "portrait"):
                params["ratios"] = orient
            query = urlencode(params)
            ids = []
            try:
                result = json.loads(self.request("https://wallhaven.cc/api/v1/search?" + query, 2_000_000, timeout=8, retries=1))
                wh_ok = True
                if isinstance(result, dict) and isinstance(result.get("meta"), dict):
                    last_page = max(last_page, int(result["meta"].get("last_page") or 1))
                rows = result.get("data", []) if isinstance(result, dict) else []
                for row in rows[:24]:
                    if not isinstance(row, dict):
                        continue
                    try:
                        rid, url = row["id"], row["path"]
                        dx, dy = int(row["dimension_x"]), int(row["dimension_y"])
                        fsize = int(row.get("file_size") or 0)
                        if (not isinstance(rid, str) or not isinstance(url, str)
                                or urlsplit(url).scheme != "https" or urlsplit(url).hostname != "w.wallhaven.cc"
                                or dx < atleast_w or dy < atleast_h
                                or not self._matches_orientation(dx, dy, orient)):
                            continue
                        thumbs = row.get("thumbs") if isinstance(row.get("thumbs"), dict) else {}
                        stage_thumb = thumbs.get("original") or thumbs.get("large") or thumbs.get("small") or url
                        grid_thumb = (thumbs.get("large") or stage_thumb) if dx >= dy else stage_thumb
                        wh_cat = str(row.get("category") or "general")
                        cat = category if category in WEIGHTS else (wh_cat if wh_cat in LABELS else "general")
                        title = f"{LABELS.get(cat, 'Wallhaven')} · {rid}" if not keyword else f"Wallhaven · {rid}"
                        item = self.register_remote(rid, title, dx, dy, cat, "wallhaven",
                                                    url, grid_thumb, stage_url=stage_thumb, file_size=fsize)
                        ids.append(item["id"])
                    except (ValueError, KeyError, TypeError):
                        continue
            except HTTPError as exc:
                notes.append(f"Wallhaven {exc.code}")
            except (OSError, ValueError, KeyError, TypeError):
                notes.append("Wallhaven 暂不可用")
            return ids

        def search_wikimedia():
            if category == "anime" or time.monotonic() < self._cooldowns.get("wikimedia", 0):
                return []
            wm_offset = ((page - 1) * 15) if keyword else self.selection.randint(0, 60)
            params = urlencode({
                "action": "query", "generator": "search", "gsrnamespace": "6",
                "gsrsearch": en_q, "gsrlimit": "15", "gsroffset": str(wm_offset),
                "prop": "imageinfo", "iiprop": "url|size|mime", "iiurlwidth": "1280", "format": "json",
            })
            ids = []
            try:
                result = json.loads(self.request("https://commons.wikimedia.org/w/api.php?" + params, 2_000_000, timeout=4, retries=1))
                if not isinstance(result, dict):
                    return []
                pages = list((result.get("query") or {}).get("pages", {}).values())
                if not keyword:
                    self.selection.shuffle(pages)
                for page_obj in pages:
                    ii = (page_obj.get("imageinfo") or [{}])[0]
                    w, h, mime, url = int(ii.get("width") or 0), int(ii.get("height") or 0), ii.get("mime", ""), ii.get("url", "")
                    thumb = ii.get("thumburl") or url
                    rid = "wm:" + str(page_obj.get("pageid", ""))
                    if (mime not in ("image/jpeg", "image/png") or not url.startswith("https://upload.wikimedia.org/")
                            or w < min_w or h < min_h or w * h > 64_000_000 or not (1.15 <= w / max(1, h) <= 2.4)):
                        continue
                    raw_title = Path(str(page_obj.get("title", "")).replace("File:", "")).stem.replace("_", " ")[:32]
                    cat = category if category in WEIGHTS else "nature"
                    item = self.register_remote(rid, f"{keyword or LABELS[cat]} · {raw_title}", w, h, cat, "wikimedia", url, thumb, stage_url=thumb)
                    ids.append(item["id"])
            except (HTTPError, OSError, ValueError, KeyError, TypeError):
                if self._custom_request is None:
                    self._cooldowns["wikimedia"] = time.monotonic() + 300
            return ids

        pool = ThreadPoolExecutor(max_workers=2)
        try:
            f_wh = pool.submit(search_wallhaven, floor[0], floor[1])
            f_wm = pool.submit(search_wikimedia)
            try:
                for fut in as_completed([f_wh, f_wm], timeout=9.0):
                    found.extend(fut.result())
            except FuturesTimeout:
                notes.append("在线请求超时，可重试加载更多")
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

        s = self.store.read()
        recent_seen = self._recent_seen_set(s) if not keyword else set()
        unseen_found = [k for k in found if k not in recent_seen]
        if not keyword and wh_ok and len(unseen_found) < 12:
            # Fallback to broad category search (no sub-keyword) so category browsing always surfaces fresh picks.
            found.extend(search_wallhaven(floor[0], floor[1], query_str=""))
        elif keyword and len(found) < 12 and (min_w < floor[0] or min_h < floor[1]):
            found.extend(search_wallhaven(min_w, min_h))

        s = self.store.read()
        items_map = s["items"]
        if not found and page == 1:
            kw_low = keyword.lower()
            found = [k for k, it in items_map.items()
                     if k not in s["dismissed"] and item_available(it)
                     and it["width"] >= min_w and it["height"] >= min_h
                     and (not category or it["category"] == category)
                     and (not kw_low or kw_low in it["title"].lower() or kw_low in it["category"].lower())]
        if not keyword:
            self.selection.shuffle(found)
        seen_ids, seen_hashes, unique_fresh, unique_old = set(), [], [], []
        for k in found:
            if k in seen_ids or k not in items_map or k in s["dismissed"]:
                continue
            dh = items_map[k].get("dhash", "")
            if visual_duplicate(dh, seen_hashes):
                continue
            seen_ids.add(k)
            if dh and int(dh, 16) not in (0, 0xFFFFFFFFFFFFFFFF):
                seen_hashes.append(int(dh, 16))
            if not keyword and k in recent_seen:
                unique_old.append(k)
            else:
                unique_fresh.append(k)
        unique = (unique_fresh if len(unique_fresh) >= 8 or keyword else [*unique_fresh, *unique_old])[:30]
        if not keyword:
            self._record_discover_seen(unique)
        note = (" · ".join(notes) + ("，已展示可用结果" if unique else "，请稍后重试")) if notes else ""
        # Category browsing uses fresh random seeds and is effectively infinite; keyword search only
        # ends when Wallhaven cleanly reports the final page without transient errors.
        has_more = True if (not keyword or not wh_ok) else (page < last_page)
        return {"items": [public(items_map[k], s) for k in unique], "notice": note,
                "date": date.today().isoformat(), "page": page, "has_more": has_more}

    def clear_cache(self):
        with self.batch_lock, self.img_lock:
            for path in self.previews.glob("*.jpg"):
                path.unlink(missing_ok=True)
            with self.store.edit() as s:
                applied_ids = {e["id"] for e in s.get("applied", []) if isinstance(e, dict) and "id" in e}
                keep = set(s["favorites"]) | applied_ids | set(s["daily"].get("ids", [])) | {s["settings"].get("last_item")}
                for key, item in list(s["items"].items()):
                    path = Path(item["path"])
                    if (item["origin"] in ONLINE_ORIGINS and key not in keep and
                            path.resolve().parent == self.raw.resolve() and path.stem == key):
                        path.unlink(missing_ok=True)
                        del s["items"][key]
