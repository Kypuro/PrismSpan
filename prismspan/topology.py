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


def read_monitor_mm(monitor_id, px_w, px_h):
    """Read physical panel dimensions (mm) and PPI from Windows EDID registry (<1ms)."""
    if not isinstance(monitor_id, str) or px_w <= 0 or px_h <= 0:
        return None
    parts = monitor_id.split("#")
    if len(parts) < 3 or not parts[0].upper().endswith("DISPLAY"):
        return None
    try:
        import winreg
        reg_path = rf"SYSTEM\CurrentControlSet\Enum\DISPLAY\{parts[1]}\{parts[2]}\Device Parameters"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, reg_path) as key:
            edid, _ = winreg.QueryValueEx(key, "EDID")
        if not isinstance(edid, (bytes, bytearray)) or len(edid) < 23:
            return None
        cm_w, cm_h = int(edid[21]), int(edid[22])
        mm_w = mm_h = 0
        if len(edid) >= 69:
            dtd_w = int(edid[66]) | ((int(edid[68]) & 0xF0) << 4)
            dtd_h = int(edid[67]) | ((int(edid[68]) & 0x0F) << 8)
            if 100 <= dtd_w <= 2500 and 100 <= dtd_h <= 2500:
                if not (cm_w and cm_h) or (abs(dtd_w - cm_w * 10) <= 30 and abs(dtd_h - cm_h * 10) <= 30):
                    mm_w, mm_h = dtd_w, dtd_h
        if not (mm_w and mm_h) and cm_w > 0 and cm_h > 0:
            mm_w, mm_h = cm_w * 10, cm_h * 10
        if not (mm_w and mm_h):
            return None
        # Align panel physical orientation with current Windows display rotation (e.g. portrait).
        if (px_w < px_h) != (mm_w < mm_h):
            mm_w, mm_h = mm_h, mm_w
        ppi = ((px_w / (mm_w / 25.4)) + (px_h / (mm_h / 25.4))) / 2.0
        return (mm_w, mm_h, round(ppi, 1))
    except Exception:
        return None


def monitor_ppi_map(monitors):
    """Return {monitor_id: ppi} for monitors whose physical size can be read."""
    out = {}
    for m in monitors:
        info = read_monitor_mm(m.id, *m.size)
        if info:
            out[m.id] = info[2]
    return out


def normalize_physical_layout(monitors, ppi_map=None):
    """Scale monitor rects into a shared physical-size canvas so mixed-PPI screens align seamlessly.

    Returns (canvas_monitors, ppi_map). Native pixel resolutions remain in the original `monitors`.
    When all monitors have similar PPI (<= 5% diff) or fewer than 2 monitors, returns monitors unchanged.
    """
    if len(monitors) < 2:
        return list(monitors), dict(ppi_map or {})
    ppis = dict(ppi_map) if ppi_map is not None else monitor_ppi_map(monitors)
    if len(ppis) < len(monitors) or any(ppis.get(m.id, 0) <= 0 for m in monitors):
        return list(monitors), ppis
    min_ppi = min(ppis[m.id] for m in monitors)
    max_ppi = max(ppis[m.id] for m in monitors)
    if max_ppi / min_ppi <= 1.05:
        return list(monitors), ppis

    # Anchor on Windows primary (0, 0) or lowest-PPI monitor; scale every monitor by min_ppi / ppi
    # so 1 canvas unit represents the exact same physical length (mm) across all screens.
    anchor_idx = next((i for i, m in enumerate(monitors) if m.left == 0 and m.top == 0),
                      min(range(len(monitors)), key=lambda i: ppis[monitors[i].id]))
    placed = {}

    def scaled_size(m):
        f = min_ppi / ppis[m.id]
        return max(1, int(round(m.size[0] * f))), max(1, int(round(m.size[1] * f))), f

    anc = monitors[anchor_idx]
    aw, ah, _ = scaled_size(anc)
    placed[anc.id] = Monitor(anc.id, anc.left, anc.top, anc.left + aw, anc.top + ah)

    remaining = [m for m in monitors if m.id != anc.id]
    raw_by_id = {m.id: m for m in monitors}
    while remaining:
        progressed = False
        for m in list(remaining):
            # Prefer a placed neighbor that shares a bezel edge in raw pixel space.
            nb_id = None
            relation = None
            for pid in placed:
                nb = raw_by_id[pid]
                if m.left == nb.right:
                    nb_id, relation = pid, "right"
                    break
                if m.right == nb.left:
                    nb_id, relation = pid, "left"
                    break
                if m.top == nb.bottom:
                    nb_id, relation = pid, "bottom"
                    break
                if m.bottom == nb.top:
                    nb_id, relation = pid, "top"
                    break
            if nb_id is None and progressed:
                continue
            if nb_id is None:
                nb_id = anc.id
                relation = "free"
            nb_raw = raw_by_id[nb_id]
            nb_new = placed[nb_id]
            mw, mh, mf = scaled_size(m)
            nb_f = min_ppi / ppis[nb_id]
            avg_f = (nb_f + mf) / 2.0

            def align_axis(m_s, m_len, nb_s, nb_len, nb_ns, nb_nlen, m_nlen):
                # Map top/center/bottom alignment proportionally when raw lengths differ,
                # so top-aligned, center-aligned, and bottom-aligned screens stay exact after PPI scaling.
                if abs(nb_len - m_len) >= 40:
                    t = (m_s - nb_s) / (nb_len - m_len)
                    if 0.0 <= t <= 1.0:
                        return int(round(nb_ns + t * (nb_nlen - m_nlen)))
                    if (m_s >= nb_s and m_len >= nb_len) or (m_s <= nb_s and m_len <= nb_len):
                        return int(round(nb_ns + (m_s - nb_s) * nb_f))
                    return int(round((nb_ns + nb_nlen) - m_nlen - ((nb_s + nb_len) - (m_s + m_len)) * nb_f))
                nb_c = nb_s + nb_len / 2.0
                m_c = m_s + m_len / 2.0
                nb_nc = nb_ns + nb_nlen / 2.0
                return int(round(nb_nc + (m_c - nb_c) * avg_f - m_nlen / 2.0))

            if relation == "right":
                nl = nb_new.right
                nt = align_axis(m.top, m.size[1], nb_raw.top, nb_raw.size[1], nb_new.top, nb_new.size[1], mh)
            elif relation == "left":
                nl = nb_new.left - mw
                nt = align_axis(m.top, m.size[1], nb_raw.top, nb_raw.size[1], nb_new.top, nb_new.size[1], mh)
            elif relation == "bottom":
                nt = nb_new.bottom
                nl = align_axis(m.left, m.size[0], nb_raw.left, nb_raw.size[0], nb_new.left, nb_new.size[0], mw)
            elif relation == "top":
                nt = nb_new.top - mh
                nl = align_axis(m.left, m.size[0], nb_raw.left, nb_raw.size[0], nb_new.left, nb_new.size[0], mw)
            else:
                nl = align_axis(m.left, m.size[0], nb_raw.left, nb_raw.size[0], nb_new.left, nb_new.size[0], mw)
                nt = align_axis(m.top, m.size[1], nb_raw.top, nb_raw.size[1], nb_new.top, nb_new.size[1], mh)
            placed[m.id] = Monitor(m.id, nl, nt, nl + mw, nt + mh)
            remaining.remove(m)
            progressed = True
    return [placed[m.id] for m in monitors], ppis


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


def effective_offsets(settings, ppi_scaled=False):
    """Return calibration offsets valid for the active coordinate space (raw vs PPI-normalized)."""
    space = settings.get("offsets_space")
    expected = "ppi" if ppi_scaled else "raw"
    # Pre-v1.0.8 offsets had no offsets_space (saved in raw pixel space); discard when PPI scaling is active.
    if space is None and ppi_scaled:
        return {}
    if space is not None and space != expected:
        return {}
    return clean_offsets(settings.get("offsets"))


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


def compute_viewport_crops(img_w, img_h, monitors, offset_x=0.0, offset_y=0.0, zoom=1.0, native_sizes=None):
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
    if native_sizes:
        ratios = []
        for m in monitors:
            nw, nh = native_sizes.get(m.id, m.size)
            c = rects[m.id]
            ratios.append(min((c[2] - c[0]) / max(1, nw), (c[3] - c[1]) / max(1, nh)))
        ratio = min(ratios) if ratios else (1 / scale)
    else:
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
