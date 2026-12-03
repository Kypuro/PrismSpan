# PrismSpan — Architecture & Engineering Specification

## 1. Product Vision (First Principles & Occam's Razor)
**Core Problem**: Asymmetric multi-monitor users (e.g., 27" 2K landscape left + 27" 2K portrait right, bounding box `4000×2560`) cannot use standard dual-monitor wallpapers without severe blurring or bezel misalignment.

**First-Principles Solution**: Treat all physical monitors as **Viewports over a Unified Virtual Canvas**. Fetch/accept only high-resolution originals (`>= bounding box` whenever online), let the user interactively frame the canvas behind their real monitor topology, and slice lossless 1:1 native PNGs applied per-monitor via Windows `IDesktopWallpaper`.

**Occam's Razor Scope (No Bloat)**:
- **3 Views**: `今日精选 (Daily)`, `我的收藏 (Favorites)`, `本地导入 (Local Drop)`
- **1 Interactive Dual-Screen Stage**: Real-time multi-monitor viewport preview with drag-to-pan, zoom slider, sharpness indicator, 1-click **一键上屏 (Apply)**, **收藏 (Favorite)**, and **撤销 (Undo)**.
- **1 Minimal Settings Drawer**: Daily auto-rotate toggle & source (`精选` / `收藏`), category preference weights (`自然风光`, `极简图案`, `低调二次元`), Windows startup toggle, cache cleanup.
- **System Tray**: Silent resident tray icon (`pystray`) with quick actions (`打开画廊`, `换一张精选`, `撤销上次壁纸`, `退出`). Closing window hides to tray.

---

## 2. Target Platform & Environment
- **OS**: Windows 10/11
- **Python**: `C:\Python314\python.exe` (Pillow already installed; install `pywebview`, `pystray`, `pytest` as needed).
- **Important Python 3.14 Compatibility Check**:
  - Verify `pywebview` imports and opens an Edge WebView2 window cleanly on Python 3.14 FIRST.
  - If `pywebview` has a `pythonnet`/WinForms wheel incompatibility on Python 3.14, cleanly fall back to a dedicated local HTTP/API server + Microsoft Edge `--app=http://127.0.0.1:<port>` native app window (or Win32/pywebview alternate backend) while keeping the **exact same** backend API, `pystray` tray, and Liquid Glass frontend. Document clearly which window host is active.

---

## 3. Directory Structure
```text
prismspan/
├── SPEC.md
├── pyproject.toml / requirements.txt
├── launch_prismspan.bat          # Double-click launcher
├── launch_prismspan.vbs          # Silent (no-console) launcher
├── prismspan/
│   ├── __init__.py
│   ├── main.py                   # Entrypoint: tray + window + daily scheduler
│   ├── topology.py               # DPI-aware Windows IDesktopWallpaper COM + viewport math
│   ├── processor.py              # Lossless Pillow slicing, sharpness metrics, atomic apply + undo
│   ├── sources.py                # Wallhaven 5K-8K curated daily engine + local import
│   ├── store.py                  # Atomic JSON store (favorites, history, taste weights, settings)
│   ├── server.py                 # Local HTTP API (127.0.0.1 ephemeral port) + static UI server
│   ├── tray.py                   # System tray icon & menu
│   └── web/                      # Apple Liquid Glass frontend (vanilla HTML/CSS/ES modules, zero build fragility)
│       ├── index.html
│       ├── styles.css
│       └── app.js
└── tests/
    ├── test_topology.py          # Murphy's Law coordinate, DPI, negative offset, clamp tests
    ├── test_store.py             # Corrupt JSON recovery, atomic writes, undo stack, taste weights
    ├── test_sources.py           # 429 rate limit, 404, offline cache, resolution gate, local import
    └── test_processor.py         # End-to-end slicing geometry, sharpness badge, concurrency lock
```

---

## 4. Core Module Contracts

### 4.1 `topology.py` — Monitor Topology & Viewport Math
- Must call `SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)` (with fallback to `SetProcessDpiAwareness(2)`) so `GetMonitorRECT` returns **true physical pixels**, never DPI-scaled virtual pixels.
- Read monitors via Windows `IDesktopWallpaper` COM (`B92B56A9-8B55-4E14-9A89-0199BBB6F93B` / CLSID `C2CF3110-460E-4fc1-B9D0-8A1C0C9CC4BD`).
  - Example real machine topology:
    - Monitor 0: `(0, 0)-(2560, 1440)` (`2560×1440` landscape)
    - Monitor 1: `(2560, -538)-(4000, 2022)` (`1440×2560` portrait)
    - Combined bounding box: `4000×2560` (`min_x=0, min_y=-538`).
- `compute_viewport_crops(img_w, img_h, monitors, offset_x=0.0, offset_y=0.0, zoom=1.0)`:
  - `zoom` clamped to `[1.0, 3.0]`.
  - Base cover scale: `base_scale = max(bbox_w / img_w, bbox_h / img_h)` so the image ALWAYS completely covers the bounding box.
  - Effective image size in canvas coords: `scaled_w = img_w * base_scale * zoom`, `scaled_h = img_h * base_scale * zoom`.
  - Maximum pan allowance: `max_dx = (scaled_w - bbox_w) / 2`, `max_dy = (scaled_h - bbox_h) / 2`.
  - `offset_x, offset_y` in `[-1.0, 1.0]` mapped to `[-max_dx, +max_dx]` and `[-max_dy, +max_dy]`, **strictly clamped** so every monitor's inverse-mapped crop rect stays inside `[0, img_w] × [0, img_h]` — **zero black borders ever**.
  - Sharpness ratio: `native_ratio = 1.0 / (base_scale * zoom)`.
    - `>= 1.0`: `ultra` (原生超采/1:1极清)
    - `0.85 .. 0.99`: `good` (高清)
    - `< 0.85`: `warning` (低于原生分辨率，可能发糊)

### 4.2 `sources.py` — Curated Daily Recommendations (Taste-Aligned)
- User's curated aesthetic defaults:
  - **自然风光 (`nature`, default weight 0.45)**: blue-hour alpine lakes, snowy peaks, misty forests, aurora/night skies (`mountain lake`, `night mountains`, `forest mist`, `aurora`).
  - **极简图案 (`pattern`, default weight 0.30)**: dark obsidian/slate geometry, topographic contours, matte silk waves (`minimalism dark`, `abstract minimalism`).
  - **低调二次元 (`anime`, default weight 0.25)**: scenic painterly anime backgrounds, clouds, dusk coasts — NO prominent character close-ups (`categories=010`, `scenery`, `clouds`, `landscape`).
- Hard Resolution Floor: query Wallhaven with `atleast={bbox_w}x{bbox_h}` and double-check `w >= bbox_w and h >= bbox_h` before admitting to Daily list.
- Daily Pool: 6–8 curated items per calendar day (`YYYY-MM-DD`), cached locally so reopening is instant and works offline. Includes `refresh_daily()` ("换一批") that fetches a fresh non-duplicate batch.
- Taste Learning: Favoriting an item increments its category weight slightly; dismissing/skipping hides it permanently and nudges weight down.
- Pre-seed / import existing `wallpapers_hd/raw/` images if present so even offline on first launch the user immediately sees their curated 6K–8K library!

### 4.3 `processor.py` — Atomic Slicing, Apply & Undo
- Serialized via a `threading.Lock` so rapid double-clicks on "一键上屏" never race or corrupt files.
- Before applying new wallpapers, snapshot current per-monitor wallpaper paths via `IDesktopWallpaper::GetWallpaper` into `history` stack (max 10 entries) for instant **撤销回滚 (Undo)**.
- Save lossless PNG slices per monitor using `Image.Resampling.LANCZOS`, then apply `SetPosition(Fill)` + `SetWallpaper(monitor_id, slice_path)` for every monitor.

### 4.4 `web/` — Apple Liquid Glass Design System
- **Visual Language**:
  - Dark obsidian base (`#0B0D12`) overlaid with a deeply blurred, low-opacity ambient glow of the currently selected wallpaper (`transition: background-image 0.6s ease`).
  - Liquid Glass surfaces: `background: rgba(255, 255, 255, 0.065); backdrop-filter: blur(28px) saturate(180%); border: 1px solid rgba(255, 255, 255, 0.14); box-shadow: inset 0 1px 0 rgba(255,255,255,0.22), 0 16px 40px rgba(0,0,0,0.45); border-radius: 20px;`.
  - Floating top navigation glass pill (segmented control with smooth sliding indicator): `今日精选` · `我的收藏` · `导入本地` + right-side compact actions (`刷新`, `撤销`, `设置`).
  - **Hero Dual-Screen Preview Stage**:
    - Dynamically renders the user's real monitor rectangles in proportional dark bezels (e.g., centered left 16:9 + tall right 9:16).
    - Direct pointer drag on the preview pans `offset_x / offset_y` smoothly at 60fps; wheel or sleek glass slider adjusts `zoom` (`1.0×` – `2.5×`); reset button snaps back to center.
    - Displays live sharpness pill (e.g., `6000×4000 · 1.5× 超采极清`), category tag, Favorite heart button (saves non-destructive crop params!), and prominent luminous **「一键上屏」** button with loading/success toast feedback.
  - **Gallery Strip / Grid**: Clean 16:10 glass cards with resolution badge (`6K`, `8K`), category pill, quick-favorite heart, and dismiss button.
  - **Drag-and-Drop Overlay**: Dragging any local image onto the window lights up a frosted glass dropzone and imports it immediately into the preview stage.

---

## 5. Murphy's Law Acceptance & Test Checklist
Every single one of these must be covered by automated `pytest` tests and verified passing:
1. **Negative & asymmetric coordinates**: `(0,0)-(2560,1440)` + `(2560,-538)-(4000,2022)`, left-portrait + right-landscape, single monitor, 3-monitor L-shape.
2. **Zero black borders**: Extreme `offset_x=±99`, `offset_y=±99`, `zoom=0.1` or `zoom=10.0` are safely clamped; crop rects always stay strictly within `[0, img_w] × [0, img_h]`.
3. **Resolution warning**: Low-res local image (e.g. `1920×1080` on `4000×2560`) triggers `warning` sharpness status instead of silently pretending it's HD.
4. **Network faults**: HTTP 429 rate-limit, HTTP 404, socket timeout / offline mode, malformed JSON, corrupt image bytes — app degrades gracefully to local cache without crashing.
5. **Corrupt state recovery**: Truncated/invalid `store.json` is backed up and re-initialized cleanly; missing cached raw file for a favorite is detected gracefully.
6. **Concurrency safety**: 5 concurrent `apply_wallpaper` calls execute cleanly via lock without file corruption or unhandled exceptions.
7. **Undo rollback**: Applying wallpaper B after A, then calling `undo()` restores A's exact per-monitor paths.
