<div align="center">

<img src="prismspan/web/prism.svg" width="76" height="76" alt="PrismSpan Logo" />

# PrismSpan

**A modern Liquid Glass wallpaper gallery & lossless multi-monitor viewport projector for Windows.**

[![Release](https://img.shields.io/github/v/release/Kypuro/PrismSpan?style=flat-square&color=9bf4dc&labelColor=181c24)](https://github.com/Kypuro/PrismSpan/releases)
[![Build](https://img.shields.io/github/actions/workflow/status/Kypuro/PrismSpan/release.yml?style=flat-square&label=build&labelColor=181c24)](https://github.com/Kypuro/PrismSpan/actions)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%2F%2011-87a5f8?style=flat-square&labelColor=181c24)](https://github.com/Kypuro/PrismSpan/releases)
[![License](https://img.shields.io/github/license/Kypuro/PrismSpan?style=flat-square&color=c7b4ff&labelColor=181c24)](LICENSE)

**English** · [简体中文](README_CN.md)

<br />

<img src="gallery.png" alt="PrismSpan Liquid Glass Gallery" width="92%" />

</div>

---

## Why PrismSpan?

Running an **asymmetric multi-monitor setup** (e.g., a 27" 2K landscape monitor paired with a 27" 2K vertical monitor, `4000 × 2560` combined canvas)? Standard wallpaper tools fall apart:

| | Windows **Fill** | Windows **Span** | **PrismSpan** |
| :--- | :---: | :---: | :---: |
| True cross-monitor continuity | ❌ Duplicates same image | ⚠️ Stretches without framing | ✅ **Unified Canvas → Viewport Projection** |
| Interactive pan & zoom framing | ❌ | ❌ | ✅ **60fps drag & zoom preview** |
| Physical height & bezel calibration | ❌ | ❌ | ✅ **Drag / 1px arrow-key calibration** |
| Lossless wallpaper quality | ❌ Silent 85% JPEG compression | ❌ Silent 85% JPEG compression | ✅ **Sets `JPEGImportQuality = 100` + 1:1 PNG** |
| Built-in 5K–8K curated sources | ❌ | ❌ | ✅ **Wallhaven + Wikimedia + NASA + `dHash` dedupe** |

---

## Features

- **Automatic DPI-Aware Topology Detection**  
  Reads real physical pixel rectangles via Windows `IDesktopWallpaper` COM (`Per-Monitor DPI Aware V2`), handling negative coordinate offsets, mixed orientations, and disconnected displays automatically.
- **Interactive Physical Bezel & Height Calibration**  
  Switch the preview stage to **Calibrate Screens** to drag any monitor frame (or nudge 1px with `Shift + Arrow`) so horizons and diagonal lines flow seamlessly across your real physical desk gap. Saved globally once and applied to every wallpaper.
- **5K–8K Multi-Source Discovery & Visual Deduplication**  
  Built-in zero-API-key integration with **Wallhaven**, **Wikimedia Commons Featured Pictures**, and **NASA Image Library**, with 64-bit perceptual **`dHash`** deduplication that catches identical re-uploads across different IDs.
- **Clean Four-View Liquid Glass Gallery**  
  - **Today's Picks**: Calm, finite daily curation of 8 high-res wallpapers.
  - **Discover**: Endless multi-column masonry feed with category chips, keyword search, predictive scroll loading, and idle background prefetch.
  - **Favorites**: Non-destructive bookmarks that store original references + crop coordinates (re-projects cleanly even if you change monitors later).
  - **Local Library**: Drag-and-drop any local high-res image anywhere on the window.
- **Effortless Daily Workflow**  
  **Double-click any card** to slice and apply immediately, **1-click Undo** to restore your previous desktop, optional custom HTTP proxy (auto-detects Windows system proxy by default), and a silent system tray resident mode with optional daily auto-rotation.

---

## Quick Start

### Option 1: Portable `.exe` (Recommended)
1. Download the latest `PrismSpan.exe` from [**GitHub Releases**](https://github.com/Kypuro/PrismSpan/releases).
2. Double-click `PrismSpan.exe` to launch (Windows 10 / 11 with built-in Edge WebView2).
3. Close the window anytime to minimize quietly to the system tray.

### Option 2: Run from Source
```bash
git clone https://github.com/Kypuro/PrismSpan.git
cd PrismSpan
pip install -r requirements.txt
python -m prismspan.main
```

### Build Standalone `.exe` Locally
```bash
pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name PrismSpan --icon prismspan.ico --add-data "prismspan/web;prismspan/web" --collect-all webview --collect-all clr_loader --collect-all pythonnet --hidden-import pystray._win32 run_prismspan.py
```

---

## Controls & Shortcuts

| Action | Gesture / Shortcut |
| :--- | :--- |
| Apply wallpaper immediately | **Double-click** any gallery card (or hover → top-right apply button) |
| Pan wallpaper framing | Drag inside the **Preview Stage** (`Pan` mode) or `Arrow` keys |
| Zoom wallpaper | Mouse wheel over preview stage or zoom slider (`1.00×` – `2.50×`) |
| Calibrate physical monitors | Switch to **Calibrate** → drag monitor frames or `Arrow` (4px) / `Shift + Arrow` (1px) |
| Import local wallpapers | Drag & drop image files anywhere onto the window |

---

## Architecture & Testing

PrismSpan treats connected monitors as **viewports over a unified virtual canvas**, avoiding Windows' built-in spanning distortion entirely:

```text
5K–8K Original ──▶ Unified Virtual Canvas (DPI-aware RECTs + Physical Calibration)
                         ├──▶ Monitor 01: Lossless 1:1 PNG ──▶ IDesktopWallpaper::SetWallpaper
                         └──▶ Monitor 02: Lossless 1:1 PNG ──▶ IDesktopWallpaper::SetWallpaper
```

Includes **57 automated tests** covering negative monitor coordinates, extreme pan/zoom clamping (zero black borders), 5-way concurrent apply locking, partial COM failure rollback, undo restoration, corrupt JSON recovery, and offline/429 resilience:

```bash
pip install pytest
pytest -v
```

---

## Roadmap

- [ ] Physical PPI scaling compensation for mixed screen sizes (e.g., 27" 2K + 24" 1080p)
- [x] Built-in UI language switcher (English / 简体中文)
- [ ] Optional Wallhaven API key support for personal collections & NSFW toggle

---

## License

Released under the [MIT License](LICENSE).
