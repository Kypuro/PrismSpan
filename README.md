# PrismSpan

**专为异形多屏（横屏 + 竖屏 / 不规则拼接）打造的现代液态玻璃跨屏壁纸画廊**  
*A modern Liquid Glass wallpaper gallery & lossless multi-monitor viewport projector for Windows.*

![PrismSpan Gallery Preview](gallery.png)

---

## ✨ 核心亮点 / Highlights

- **统一画布 · 多视口无损投影（Unified Canvas Projection）**  
  通过 Windows `IDesktopWallpaper` COM 接口自动读取 Per-Monitor DPI 真实物理像素坐标（完美支持负坐标偏移，如 2K 横屏居中拼接 2K 竖屏的 `4000×2560` 布局）。不再依赖 Windows 原生跨区拉伸，而是按每块屏幕独立切出 1:1 点对点无损 PNG，并自动写入 `JPEGImportQuality = 100` 解除 Windows 暗中 85% 壁纸压缩。
- **可视化屏幕物理校准（Interactive Bezel & Height Calibration）**  
  在构图工作台切到 **「校准屏幕」**，直接用鼠标拖拽任意屏幕框或用方向键（`Shift` 为 1px 微调）对齐现实桌面的物理支架高度差与中间黑边宽度，全局保存、一次校准终身生效。
- **5K~8K 多源精选 + 64 位 `dHash` 像素级视觉去重**  
  内置 **Wallhaven + Wikimedia Commons 精选摄影 + NASA 深空图库** 三大免 Key 图源，覆盖 6 大标准分类（自然风光 / 极简抽象 / 动漫插画 / 星海宇宙 / 城市建筑 / 数字艺术），支持关键词搜索与分类筛选；采用 64 位感知哈希自动筛除不同 ID 的搬运重复图。
- **丝滑瀑布流 · 双击即上屏**  
  真实多列最短栏瀑布流（滚到底部永不跳图错位），支持提前 1200px 静默续刷与停顿后台预加载；**双击任意卡片直接上屏**，支持拖入本地大图、非破坏性收藏与一键撤销回滚。
- **轻驻留系统托盘 + Apple Liquid Glass UI**  
  复用系统原生 Edge WebView2 渲染液态玻璃界面，关闭窗口静默收进系统托盘；支持可选自定义代理、每日自动轮换与开机自启。

---

## 🚀 快速开始 / Quick Start

### 方式一：直接下载单文件 `.exe`（推荐）
前往 [GitHub Releases](../../releases) 下载最新的 `PrismSpan.exe`，双击即可运行（Windows 10 / 11，内置 Edge WebView2）。

### 方式二：从源码运行
```bash
git clone https://github.com/<your-username>/PrismSpan.git
cd PrismSpan
pip install -r requirements.txt
python -m prismspan.main
```

### 自行打包单文件 `.exe`
```bash
pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name PrismSpan --icon prismspan.ico --add-data "prismspan/web;prismspan/web" --collect-all webview --collect-all clr_loader --collect-all pythonnet --hidden-import pystray._win32 run_prismspan.py
```

---

## 🧪 测试 / Testing
内置 57 项面向墨菲定律的自动化测试（涵盖负坐标拓扑、极端缩放防黑边、并发上屏锁、COM 部分失败回滚、断网/429/损坏状态恢复等）：

```bash
pip install pytest
pytest -v
```

---

## 🗺️ Roadmap (v1.1+)
- [ ] 异物理尺寸屏幕的 PPI 缩放补偿（如 27" 2K + 24" 1080P / 笔记本副屏）
- [ ] 中 / 英双语界面切换（i18n）
- [ ] 可选 Wallhaven API Key 支持（同步个人收藏夹与高级筛选）

---

## 📄 License
[MIT](LICENSE)
