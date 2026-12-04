"""Prepare every slice before touching Windows; keep the previous desktop recoverable."""
import shutil
from pathlib import Path
from threading import Lock
from uuid import uuid4

from PIL import Image, ImageFilter, ImageOps

from .topology import Desktop, apply_monitor_offsets, compute_viewport_crops


def ensure_lossless_wallpaper_quality():
    try:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop") as key:
            winreg.SetValueEx(key, "JPEGImportQuality", 0, winreg.REG_DWORD, 100)
    except Exception:
        pass


def snapshot(desktop, monitors):
    return {"position": desktop.position(), "paths": {m.id: desktop.wallpaper(m.id) for m in monitors}}


def restore(desktop, snap):
    errors = []
    for key, path in snap["paths"].items():
        try:
            desktop.set_wallpaper(key, path)
        except OSError as exc:
            errors.append(str(exc))
    try:
        desktop.set_position(snap["position"])
    except OSError as exc:
        errors.append(str(exc))
    if errors:
        raise OSError("; ".join(errors))


class Processor:
    def __init__(self, store, desktop=Desktop):
        self.store, self.desktop = store, desktop
        self.lock = Lock()
        self.slices = store.root / "slices"

    def apply_wallpaper(self, path, crop=None, expected=None, item_id=None):
        with self.lock, self.desktop() as desktop:
            raw_monitors = desktop.monitors()
            offsets = self.store.read()["settings"].get("offsets")
            monitors = apply_monitor_offsets(raw_monitors, offsets)
            if expected is not None and expected != [vars(m) for m in monitors] and expected != [vars(m) for m in raw_monitors]:
                raise ValueError("显示器布局已改变，请刷新工作台后再上屏")
            folder = self.slices / uuid4().hex
            folder.mkdir(parents=True)
            keep = False
            try:
                with Image.open(path) as raw:
                    img = ImageOps.exif_transpose(raw).convert("RGB")
                    plan = compute_viewport_crops(*img.size, monitors, **(crop or {}))
                    for n, m in enumerate(monitors):
                        tile = img.resize(m.size, Image.Resampling.LANCZOS, box=plan["crops"][m.id])
                        if plan["native_ratio"] >= 0.85:
                            tile = tile.filter(ImageFilter.UnsharpMask(radius=0.8, percent=40, threshold=2))
                        tile.save(folder / f"{n}.png", compress_level=4)
                before = snapshot(desktop, raw_monitors)
                # Persist recovery information even if the process dies midway through COM calls.
                old_history = self.store.read()["history"]
                self.store.push_history(before)
                try:
                    if isinstance(desktop, Desktop):
                        ensure_lossless_wallpaper_quality()
                    desktop.set_position(4)  # DWPOS_FILL
                    primary_slice = str((folder / "0.png").resolve())
                    active_ids = {m.id for m in monitors}
                    for n, m in enumerate(monitors):
                        desktop.set_wallpaper(m.id, str((folder / f"{n}.png").resolve()))
                    # Also sync remembered/disconnected virtual displays (e.g. remote desktop IDD like UU Remote)
                    if hasattr(desktop, "all_monitor_ids"):
                        for mid in desktop.all_monitor_ids():
                            if mid and mid not in active_ids:
                                try:
                                    desktop.set_wallpaper(mid, primary_slice)
                                except OSError:
                                    pass
                    if item_id is not None:
                        with self.store.edit() as s:
                            s["settings"]["last_item"] = item_id
                except Exception:
                    keep = True
                    restore(desktop, before)
                    keep = False
                    with self.store.edit() as s:
                        s["history"] = old_history
                    raise
                keep = True
                return {"sharpness": plan["sharpness"], "native_ratio": plan["native_ratio"]}
            finally:
                if not keep:
                    shutil.rmtree(folder)

    def undo(self):
        with self.lock, self.desktop() as desktop:
            history = self.store.read()["history"]
            if not history:
                raise ValueError("没有可撤销的壁纸")
            target = history[-1]
            monitors = desktop.monitors()
            if set(target["paths"]) != {m.id for m in monitors}:
                raise ValueError("显示器布局已改变；恢复原连接后可以撤销")
            if any(p and not Path(p).is_file() for p in target["paths"].values()):
                raise ValueError("原壁纸文件已移动，未更改桌面")
            before = snapshot(desktop, monitors)
            try:
                restore(desktop, target)
                with self.store.edit() as s:
                    s["history"].pop()
            except Exception:
                restore(desktop, before)
                raise

    def clear_unused_slices(self):
        with self.lock, self.desktop() as desktop:
            history = self.store.read()["history"] + [snapshot(desktop, desktop.monitors())]
            keep = {Path(p).resolve().parent for h in history for p in h["paths"].values() if p}
            for folder in self.slices.glob("*"):
                if (folder.is_dir() and not folder.is_symlink() and not folder.is_junction()
                        and len(folder.name) == 32 and all(c in "0123456789abcdef" for c in folder.name)
                        and folder.resolve().parent == self.slices.resolve() and folder.resolve() not in keep):
                    shutil.rmtree(folder)
