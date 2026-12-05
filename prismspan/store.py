"""One versioned JSON document; transactions publish only after os.replace succeeds."""
import copy
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from uuid import uuid4

from .topology import clamp, crop_params


WEIGHTS = {"nature": .30, "pattern": .18, "anime": .16, "space": .14, "city": .12, "art": .10}
CORE_WEIGHTS = ("nature", "pattern", "anime")


def defaults():
    return {"version": 1, "items": {}, "favorites": {}, "applied": [], "dismissed": [], "daily": {},
            "history": [], "weights": WEIGHTS.copy(),
            "settings": {"rotate": False, "source": "daily", "startup": False, "last_rotation": ""}}


def valid_state(s):
    model = defaults()
    if (not isinstance(s, dict) or s.get("version") != 1
            or any(type(s.get(k)) is not type(v) for k, v in model.items() if k != "applied")):
        return False
    settings = s["settings"]
    if (any(type(settings.get(k)) is not type(v) for k, v in model["settings"].items())
            or settings["source"] not in ("daily", "favorites", "applied")
            or ("offsets" in settings and not isinstance(settings["offsets"], dict))
            or ("offsets_space" in settings and settings["offsets_space"] not in ("ppi", "raw"))
            or ("proxy" in settings and not isinstance(settings["proxy"], str))
            or ("orientation" in settings and settings["orientation"] not in ("auto", "landscape", "portrait", "all"))
            or any(type(s["weights"].get(c)) not in (int,float) or not 0 <= s["weights"][c] <= 1 for c in CORE_WEIGHTS)
            or any(c in s["weights"] and (type(s["weights"][c]) not in (int,float) or not 0 <= s["weights"][c] <= 1) for c in WEIGHTS)):
        return False
    for key, item in s["items"].items():
        if (not isinstance(item, dict) or item.get("id") != key or
                any(not isinstance(item.get(k), str) for k in ("title","category","origin","path")) or
                any(type(item.get(k)) is not int or item[k] <= 0 for k in ("width","height"))):
            return False
    try:
        for key, crop in s["favorites"].items():
            if key not in s["items"] or crop != crop_params(**crop):
                return False
        if "applied" in s:
            if not isinstance(s["applied"], list):
                return False
            for entry in s["applied"]:
                if (not isinstance(entry, dict) or not isinstance(entry.get("id"), str)
                        or type(entry.get("applied_at")) not in (int, float)):
                    return False
                if "crop" in entry and entry["crop"] is not None:
                    if not isinstance(entry["crop"], dict) or entry["crop"] != crop_params(**entry["crop"]):
                        return False
    except (TypeError, ValueError):
        return False
    return (all(isinstance(k,str) for k in s["dismissed"])
            and all(isinstance(h,dict) and type(h.get("position")) is int
                    and isinstance(h.get("paths"),dict) and all(isinstance(p,str) for p in h["paths"].values())
                    for h in s["history"])
            and (not s["daily"] or all(isinstance(s["daily"].get(k),list) for k in ("ids","seen","floor"))
                 and all(isinstance(k,str) for k in [*s["daily"]["ids"],*s["daily"]["seen"]])))


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "store.json"
        self.lock = RLock()
        self._data = defaults()
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if not valid_state(data):
                    raise ValueError("Unknown store format")
                for k, v in WEIGHTS.items():
                    data["weights"].setdefault(k, v)
                data.setdefault("applied", [])
                last_item = data["settings"].get("last_item")
                if not data["applied"] and last_item and last_item in data["items"]:
                    data["applied"] = [{
                        "id": last_item,
                        "applied_at": int(time.time()),
                        "crop": data["favorites"].get(last_item) or crop_params(),
                    }]
                self._data = data
                return
            except (UnicodeError, ValueError):
                self.path.rename(self.root / f"store.corrupt-{uuid4().hex}.json")
        self._write(self._data)

    def _write(self, data):
        temp = self.path.with_suffix(".tmp")
        try:
            with temp.open("w", encoding="utf-8") as out:
                json.dump(data, out, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
                out.flush()
                os.fsync(out.fileno())
            # Windows may briefly deny rename while an indexer has either file open.
            for attempt in range(6):
                try:
                    os.replace(temp, self.path)
                    break
                except PermissionError as exc:
                    if getattr(exc, "winerror", 0) not in (5, 32, 33) or attempt == 5:
                        raise
                    time.sleep(.015 * (2 ** attempt))
        finally:
            temp.unlink(missing_ok=True)

    def read(self):
        with self.lock:
            return copy.deepcopy(self._data)

    @contextmanager
    def edit(self):
        with self.lock:
            draft = copy.deepcopy(self._data)
            yield draft
            self._write(draft)
            self._data = draft

    def favorite(self, key, enabled, crop):
        with self.edit() as s:
            category = s["items"][key]["category"]
            if enabled:
                if key not in s["favorites"] and category in WEIGHTS:
                    s["weights"][category] = clamp(s["weights"][category] + .04, 0, 1)
                s["favorites"][key] = crop_params(**crop)
            else:
                s["favorites"].pop(key, None)

    def save_crop(self, key, crop):
        with self.edit() as s:
            if key not in s["favorites"]:
                raise KeyError(key)
            s["favorites"][key] = crop_params(**crop)

    def dismiss(self, key):
        with self.edit() as s:
            category = s["items"][key]["category"]
            if key not in s["dismissed"]:
                s["dismissed"].append(key)
                if category in WEIGHTS:
                    s["weights"][category] = clamp(s["weights"][category] - .03, 0, 1)

    def push_history(self, snap):
        with self.edit() as s:
            s["history"] = (s["history"] + [snap])[-10:]

    def record_applied(self, key, crop=None, applied_at=None):
        with self.edit() as s:
            if key not in s["items"]:
                return
            entry = {
                "id": key,
                "applied_at": int(time.time() if applied_at is None else applied_at),
                "crop": crop_params(**(crop or {})),
            }
            existing = [e for e in s.get("applied", []) if isinstance(e, dict) and e.get("id") != key]
            s["applied"] = [entry, *existing][:120]

    def remove_applied(self, key):
        with self.edit() as s:
            s["applied"] = [e for e in s.get("applied", []) if isinstance(e, dict) and e.get("id") != key]
