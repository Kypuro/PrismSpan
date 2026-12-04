"""Physical display topology and inverse mapping from desktop to source pixels."""
import ctypes as C
import math
from ctypes import wintypes as W
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Monitor:
    id: str
    left: int
    top: int
    right: int
    bottom: int

    @property
    def size(self):
        return (self.right - self.left, self.bottom - self.top)


def bounds(monitors):
    if not monitors or any(min(m.size) <= 0 for m in monitors):
        raise ValueError("No active display with a valid physical rectangle")
    return (min(m.left for m in monitors), min(m.top for m in monitors),
            max(m.right for m in monitors), max(m.bottom for m in monitors))


def clamp(value, low, high):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("Crop parameters must be finite")
    return max(low, min(high, value))


def crop_params(offset_x=0, offset_y=0, zoom=1):
    return dict(offset_x=clamp(offset_x, -1, 1), offset_y=clamp(offset_y, -1, 1),
                zoom=clamp(zoom, 1, 3))


def clean_offsets(offsets):
    result = {}
    if not isinstance(offsets, dict):
        return result
    for key, val in offsets.items():
        if not isinstance(key, str) or not isinstance(val, dict):
            continue
        dx = int(round(clamp(val.get("dx", 0), -800, 800)))
        dy = int(round(clamp(val.get("dy", 0), -800, 800)))
        if dx or dy:
            result[key] = {"dx": dx, "dy": dy}
    return result


def apply_monitor_offsets(monitors, offsets=None):
    cleaned = clean_offsets(offsets)
    if not cleaned:
        return list(monitors)
    out = []
    for m in monitors:
        delta = cleaned.get(m.id)
        if delta:
            dx, dy = delta["dx"], delta["dy"]
            out.append(Monitor(m.id, m.left + dx, m.top + dy, m.right + dx, m.bottom + dy))
        else:
            out.append(m)
    return out


def compute_viewport_crops(img_w, img_h, monitors, offset_x=0.0, offset_y=0.0, zoom=1.0):
    if min(img_w, img_h) <= 0:
        raise ValueError("Invalid source dimensions")
    l, t, r, b = bounds(monitors)
    w, h = r - l, b - t
    p = crop_params(offset_x, offset_y, zoom)
    scale = max(w / img_w, h / img_h) * p["zoom"]
    # Positive pan moves the image right/down, so the visible source origin shrinks.
    x = max(0, img_w - w / scale) * (1 - p["offset_x"]) / 2
    y = max(0, img_h - h / scale) * (1 - p["offset_y"]) / 2
    rects = {m.id: (clamp(x + (m.left - l) / scale, 0, img_w),
                    clamp(y + (m.top - t) / scale, 0, img_h),
                    clamp(x + (m.right - l) / scale, 0, img_w),
                    clamp(y + (m.bottom - t) / scale, 0, img_h)) for m in monitors}
    ratio = 1 / scale
    return dict(crops=rects, native_ratio=ratio,
                sharpness="ultra" if ratio >= 1 else "good" if ratio >= .85 else "warning")


def enable_physical_pixels():
    user = C.WinDLL("user32", use_last_error=True)
    try:
        if user.SetProcessDpiAwarenessContext(C.c_void_p(-4)):
            return
    except AttributeError:
        pass
    try:
        C.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        pass


class Desktop:
    """One apartment-bound IDesktopWallpaper; open and release on the calling thread."""
    def __enter__(self):
        enable_physical_pixels()
        self.ole = C.windll.ole32
        hr = self.ole.CoInitializeEx(None, 2)
        # RPC_E_CHANGED_MODE means this thread already owns a usable apartment.
        if hr not in (0, 1, -2147417850):
            self._check(hr)
        self.uninit = hr in (0, 1)
        self.ptr = C.c_void_p()
        clsid = UUID("C2CF3110-460E-4fc1-B9D0-8A1C0C9CC4BD").bytes_le
        iid = UUID("B92B56A9-8B55-4E14-9A89-0199BBB6F93B").bytes_le
        try:
            self._check(self.ole.CoCreateInstance(clsid, None, 23, iid, C.byref(self.ptr)))
        except BaseException:
            if self.uninit:
                self.ole.CoUninitialize()
            raise
        self.table = C.cast(self.ptr, C.POINTER(C.POINTER(C.c_void_p))).contents
        return self

    @staticmethod
    def _check(hr):
        if hr < 0:
            raise OSError(hr & 0xffffffff, f"IDesktopWallpaper HRESULT 0x{hr & 0xffffffff:08X}")
        return hr

    def _call(self, index, types, *args):
        fn = C.WINFUNCTYPE(C.c_long, C.c_void_p, *types)(self.table[index])
        return self._check(fn(self.ptr, *args))

    def _string(self, index, arg_type, arg):
        out = C.c_void_p()
        self._call(index, (arg_type, C.POINTER(C.c_void_p)), arg, C.byref(out))
        try:
            return C.wstring_at(out) if out.value else ""
        finally:
            self.ole.CoTaskMemFree(out)

    def all_monitor_ids(self):
        count = C.c_uint()
        self._call(6, (C.POINTER(C.c_uint),), C.byref(count))
        return [self._string(5, C.c_uint, n) for n in range(count.value)]

    def monitors(self):
        count = C.c_uint()
        self._call(6, (C.POINTER(C.c_uint),), C.byref(count))
        result = []
        for n in range(count.value):
            key = self._string(5, C.c_uint, n)
            rect = W.RECT()
            try:
                hr = self._call(7, (C.c_wchar_p, C.POINTER(W.RECT)), key, C.byref(rect))
            except OSError as exc:
                if exc.errno == 0x80004005:  # Remembered, disconnected display.
                    continue
                raise
            if hr == 0 and rect.right > rect.left and rect.bottom > rect.top:
                result.append(Monitor(key, rect.left, rect.top, rect.right, rect.bottom))
        bounds(result)
        return result

    def wallpaper(self, key):
        return self._string(4, C.c_wchar_p, key)

    def set_wallpaper(self, key, path):
        self._call(3, (C.c_wchar_p, C.c_wchar_p), key, path)

    def position(self):
        out = C.c_int()
        self._call(11, (C.POINTER(C.c_int),), C.byref(out))
        return out.value

    def set_position(self, value):
        self._call(10, (C.c_int,), value)

    def enable(self, enabled=True):
        self._call(15, (W.BOOL,), 1 if enabled else 0)

    def __exit__(self, *_):
        C.WINFUNCTYPE(C.c_ulong, C.c_void_p)(self.table[2])(self.ptr)
        if self.uninit:
            self.ole.CoUninitialize()


def set_system_wallpaper_fallback(path):
    """Fallback via SystemParametersInfoW(SPI_SETDESKWALLPAPER) when IDesktopWallpaper fails."""
    SPI_SETDESKWALLPAPER = 0x0014
    SPIF_UPDATEINIFILE = 0x01
    SPIF_SENDCHANGE = 0x02
    user32 = C.WinDLL("user32", use_last_error=True)
    ok = user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, str(path), SPIF_UPDATEINIFILE | SPIF_SENDCHANGE)
    if not ok:
        raise C.WinError(C.get_last_error())
