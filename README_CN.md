<div align="center">

<img src="prismspan/web/prism.svg" width="76" height="76" alt="PrismSpan Logo" />

# PrismSpan

**专为异形多屏（横屏 + 竖屏 / 不规则拼接）打造的现代液态玻璃跨屏壁纸画廊**

[![Release](https://img.shields.io/github/v/release/Kypuro/PrismSpan?style=flat-square&color=9bf4dc&labelColor=181c24)](https://github.com/Kypuro/PrismSpan/releases)
[![Build](https://img.shields.io/github/actions/workflow/status/Kypuro/PrismSpan/release.yml?style=flat-square&label=build&labelColor=181c24)](https://github.com/Kypuro/PrismSpan/actions)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%2F%2011-87a5f8?style=flat-square&labelColor=181c24)](https://github.com/Kypuro/PrismSpan/releases)
[![License](https://img.shields.io/github/license/Kypuro/PrismSpan?style=flat-square&color=c7b4ff&labelColor=181c24)](LICENSE)

[English](README.md) · **简体中文**

<br />

<img src="gallery_cn.png" alt="PrismSpan 液态玻璃画廊预览" width="92%" />

</div>

---

## 为什么做 PrismSpan？

当你使用 **横屏 + 竖屏**（例如两台 27 寸 2K 拼出 `4000 × 2560` 的异形画布）或任意不规则多屏组合时，系统自带设置几乎都会翻车：

| 对比维度 | Windows「填充」 | Windows「跨区」 | **PrismSpan** |
| :--- | :---: | :---: | :---: |
| 双屏跨屏连贯性 | ❌ 两块屏重复显示同一张图 | ⚠️ 强行铺满，主体常被劈在黑边里 | ✅ **统一画布 → 多视口精准投影** |
| 构图拖拽与缩放 | ❌ 不支持 | ❌ 不支持 | ✅ **60fps 实时拖拽取景与缩放** |
| 物理高度差 / 黑边补偿 | ❌ 不支持 | ❌ 接缝处海平线/斜线错位 | ✅ **可视化拖拽 / 1px 方向键微调校准** |
| 真实壁纸清晰度 | ❌ 系统暗中 85% JPEG 压缩 | ❌ 系统暗中 85% JPEG 压缩 | ✅ **自动开启 `JPEGImportQuality = 100` + 1:1 无损 PNG** |
| 5K~8K 高分找图体验 | ❌ 全靠手动翻找 | ❌ 全靠手动翻找 | ✅ **Wallhaven + Wikimedia + NASA 多源 + `dHash` 视觉去重** |

---

## 核心特性

- **全自动识别多屏物理拓扑**  
  开启 `Per-Monitor DPI Aware V2`，直接通过 Windows `IDesktopWallpaper` COM 接口读取每台显示器的真实物理像素分辨率与相对坐标（完美适配负坐标、横竖混排、多屏拼接，自动忽略已断开的显示器）。
- **可视化物理校准（支架高度差 + 中间黑边）**  
  在构图工作台切换至 **「校准屏幕」**，直接用鼠标拖动任意屏幕框，或使用方向键（`Shift + 方向键` 为 1px 微调）对齐现实桌面的物理黑边与高低差；全局保存，一次校准终身生效。
- **5K~8K 多源精选 + 64 位 `dHash` 像素级视觉去重**  
  内置 **Wallhaven**、**Wikimedia Commons 精选摄影** 与 **NASA 深空图库** 三大免 Key 图源，自动按当前屏幕方向与分辨率门槛过滤，并用 64 位感知哈希拦截不同 ID 的同图搬运重复。
- **清爽四视图液态玻璃画廊**  
  - **今日精选**：克制的每日 8 张策展精选，不打扰、不刷屏；
  - **探索发现**：专属的无限多列瀑布流，支持 6 大标准分类筛选、中英文关键词搜索、提前续刷与停顿后台预加载；
  - **我的收藏**：非破坏性收藏（只存原图引用与构图坐标，日后换屏幕布局仍可无损重切）；
  - **本地图库**：任意本地高清图直接拖进窗口即可按双屏裁切上屏。
- **顺手的日常工作流**  
  **双击任意卡片直接上屏**、支持**一键撤销回滚**上一张壁纸、自动识别系统代理（亦支持自定义代理）、关闭窗口静默常驻系统托盘，支持可选每日自动轮换与开机自启。

---

## 快速开始

### 方式一：直接下载单文件 `.exe`（推荐）
1. 前往 [**GitHub Releases**](https://github.com/Kypuro/PrismSpan/releases) 下载最新版 `PrismSpan.exe`。
2. 双击即可运行（支持 Windows 10 / 11，复用系统自带 Edge WebView2）。
3. 关闭窗口会自动收进右下角系统托盘，双击托盘随时唤回。

### 方式二：从源码运行
```bash
git clone https://github.com/Kypuro/PrismSpan.git
cd PrismSpan
pip install -r requirements.txt
python -m prismspan.main
```

### 本地打包单文件 `.exe`
```bash
pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name PrismSpan --icon prismspan.ico --add-data "prismspan/web;prismspan/web" --collect-all webview --collect-all clr_loader --collect-all pythonnet --hidden-import pystray._win32 run_prismspan.py
```

---

## 常用交互与快捷键

| 操作 | 交互方式 |
| :--- | :--- |
| 一键快速上屏 | **双击**任意壁纸卡片（或悬停点右上角上屏按钮） |
| 调整壁纸构图 | 在构图台直接**鼠标拖拽**，或使用方向键微调 |
| 缩放画面 | 在构图台滚动鼠标滚轮，或拖动右侧缩放滑块（`1.00×` – `2.50×`） |
| 校准物理屏幕位置 | 切换到 **「校准屏幕」** → 拖拽屏幕框，或方向键（4px）/ `Shift + 方向键`（1px） |
| 导入本地大图 | 将图片文件直接拖入软件窗口任意位置 |

---

## 原理与测试

PrismSpan 将所有物理显示器抽象为**统一虚拟画布上的多个视口**，完全绕过 Windows 原生跨区的拉伸失真与压缩：

```text
5K~8K 高清原图 ──▶ 统一虚拟画布（DPI 真实物理坐标 + 物理黑边/高度校准）
                       ├──▶ 显示器 01：1:1 无损 PNG ──▶ IDesktopWallpaper::SetWallpaper
                       └──▶ 显示器 02：1:1 无损 PNG ──▶ IDesktopWallpaper::SetWallpaper
```

项目内置 **57 项墨菲定律自动化测试**（覆盖负坐标拓扑、极端缩放防黑边、五路并发上屏锁、COM 部分失败回滚、一键撤销、损坏 JSON 恢复与断网/429 降级）：

```bash
pip install pytest
pytest -v
```

---

## Roadmap

- [ ] 异物理尺寸屏幕的 PPI 缩放补偿（如 27 寸 2K 拼 24 寸 1080P / 笔记本副屏）
- [x] 界面多语言切换（简体中文 / English）
- [ ] 可选 Wallhaven API Key 支持（个人收藏同步与高级筛选）

---

## 开源协议

基于 [MIT License](LICENSE) 开源。
