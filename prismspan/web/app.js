const $ = id => document.getElementById(id);
const I18N = {
  zh: {
    categories: {nature:"自然风光", pattern:"极简抽象", anime:"动漫插画", space:"星海宇宙", city:"城市建筑", art:"数字艺术", people:"人像摄影", general:"精选壁纸", local:"本地作品"},
    views: {daily:"今日精选", discover:"探索发现", favorites:"我的收藏", applied:"已用历史", local:"本地图库"},
    origins: {seed:"本地精选", local:"本地导入", wallhaven:"Wallhaven", wikimedia:"Wikimedia", nasa:"NASA"},
    studio: "构图工作台", connected: n => n + " 台显示器已连接", detecting: "正在检测显示器",
    modePan: "移动画面", modeAlign: "实景校准", alignReset: "重置校准",
    calNeedMulti: "当前仅检测到 1 台显示器，连接多台显示器后可进行跨屏校准",
    calTitle: "实景跨屏校准", calSub: "盯着桌上两块真实屏幕直接微调，完成后自动记住物理位置",
    calStep1V: () => "上下高度对齐",
    calStep1H: "左右位置对齐",
    calStep2: "中间黑边宽度",
    calUpBig: "↑ +10mm", calUpSm: "↑ +2mm", calDownSm: "↓ −2mm", calDownBig: "↓ −10mm",
    calLeftBig: "← +10mm", calLeftSm: "← +2mm", calRightSm: "→ −2mm", calRightBig: "→ −10mm",
    calShiftZero: "看真实屏幕金色水平线：偏低点「↑」，偏高点「↓」· 键盘 ↑↓",
    calShiftUp: (side, mm) => side + "画面上移 " + mm + " mm（相当于" + side + "物理位置低 " + mm + " mm）",
    calShiftDown: (side, mm) => side + "画面下移 " + mm + " mm（相当于" + side + "物理位置高 " + mm + " mm）",
    calShiftLeft: (side, mm) => side + "画面左移 " + mm + " mm",
    calShiftRight: (side, mm) => side + "画面右移 " + mm + " mm",
    calBezelDesc: "看接缝处粉色主斜线（普通窄边两块合计约 12~18 mm）· 键盘 ←→",
    calSides: {right:"右屏", left:"左屏", bottom:"下屏", top:"上屏"},
    calShowWp: "切换看当前壁纸", calShowGrid: "切换看标尺线", calResetZero: "重置为 0", calDone: "完成校准",
    zoom: "画面缩放", reset: "复位", apply: "一键上屏", applying: "正在上屏",
    stConnect: "连接下载…", stSlicing: "正在切片…", stApplying: "正在上屏…",
    tCalPattern: "跨屏标尺已上屏：请盯着真实屏幕，先对准金色水平线，再调黑边宽度对准 45° 斜线",
    tCalSaved: "校准已保存，点「一键上屏」即可应用",
    slowProxyHint: " · 代理较慢，切更快节点可秒级上屏",
    pending: "待检测", ultra: "原生极清", good: "高清", warning: "低于原生",
    noSelection: "未选择作品", stageEmpty: "尚未选择作品", missingRaw: "原图已移动或删除",
    all: "全部", searchPh: "搜索 5K+ 关键词，如 aurora / tokyo…", searchBtn: "搜索",
    loading: "正在为你精选高分辨率壁纸…", loadMore: "加载更多作品", loadingMore: "正在加载更多…", allLoaded: "已加载全部结果",
    importBtn: "导入图片", dblHint: "双击直接上屏", quickApply: "直接上屏", favAdd: "收藏当前构图", favDel: "取消收藏", shareLink: "复制原壁纸链接", shareNoLink: "本地图片暂无在线链接", dismiss: "不再推荐", removeApplied: "移出已用历史",
    refreshTip: "换一批精选", undoTip: "撤销上次壁纸", settingsTip: "设置",
    modalCloseTip: "关闭预览 (Esc)", modalPrevTip: "上一张", modalNextTip: "下一张",
    settingsTitle: "设置", secDesktop: "桌面", secWeights: "精选偏好", secNet: "网络", secStore: "存储",
    optOrient: "画面方向", optPpiAlign: "物理尺寸对齐 (PPI 补偿)", orientOpts: {auto:"自动适配屏幕", landscape:"仅横屏", portrait:"仅竖屏", all:"不限方向"},
    optRotate: "每日自动轮换", optSource: "轮换来源", optStartup: "登录 Windows 时启动",
    optProxy: "自定义代理（留空自动跟随系统）", proxyPh: "留空即可，或填 http://127.0.0.1:7890",
    proxySys: p => "已检测到系统代理：" + p + "（留空会自动使用）", proxyNone: "未检测到系统代理（留空为直连）",
    optCache: "未使用的在线原图与缓存", cleanup: "清理缓存", saveSettings: "保存设置",
    dropTitle: "导入本地壁纸", dropSub: "松开以加入图库",
    empty: {daily:"暂无匹配当前画布的今日精选", discover:"暂未找到匹配的壁纸", favorites:"还没有收藏的构图", applied:"还没有应用过的壁纸", local:"本地图库为空"},
    emptyAct: {favorites:"逛逛今日精选", applied:"逛逛今日精选", discover:"重置筛选", other:"导入本地图片"},
    discoverPrefix: "探索 · ",
    tFavOn: "已收藏当前构图", tFavOff: "已取消收藏", tCopied: "已复制原壁纸链接", tCopyFail: "复制链接失败", tDismiss: "已从精选中隐藏", tRemoveApplied: "已移出已用历史",
    tApplying: t => "正在准备原图并上屏：" + t + "…", tApplied: (n, t) => "已应用到 " + n + " 台显示器：" + t,
    tUndo: "已恢复上次壁纸", tAlignReset: "已重置屏幕位置校准", tSaved: "设置已保存",
    tCleaned: "缓存已清理，收藏、已用历史与本地原图已保留", tAppended: n => "已追加 " + n + " 张新作品", tNoMore: "暂时没有更多新作品",
    langToggle: "EN",
  },
  en: {
    categories: {nature:"Nature", pattern:"Minimal", anime:"Anime", space:"Space", city:"City", art:"Digital Art", people:"Portrait", general:"Featured", local:"Local"},
    views: {daily:"Today's Picks", discover:"Discover", favorites:"Favorites", applied:"History", local:"Local"},
    origins: {seed:"Curated", local:"Local Import", wallhaven:"Wallhaven", wikimedia:"Wikimedia", nasa:"NASA"},
    studio: "Viewport Studio", connected: n => n + (n === 1 ? " Display Connected" : " Displays Connected"), detecting: "Detecting displays",
    modePan: "Pan Image", modeAlign: "Calibrate", alignReset: "Reset",
    calNeedMulti: "Connect at least 2 displays to run cross-screen calibration",
    calTitle: "Real-World Display Calibration", calSub: "Watch your physical monitors directly — layout saves automatically",
    calStep1V: () => "Vertical Height",
    calStep1H: "Horizontal Alignment",
    calStep2: "Bezel Gap Width",
    calUpBig: "↑ +10mm", calUpSm: "↑ +2mm", calDownSm: "↓ −2mm", calDownBig: "↓ −10mm",
    calLeftBig: "← +10mm", calLeftSm: "← +2mm", calRightSm: "→ −2mm", calRightBig: "→ −10mm",
    calShiftZero: "Match the gold horizon line: click ↑ if too low, ↓ if too high · ↑↓ keys",
    calShiftUp: (side, mm) => side + " shifted UP " + mm + " mm (physical screen sits " + mm + " mm lower)",
    calShiftDown: (side, mm) => side + " shifted DOWN " + mm + " mm (physical screen sits " + mm + " mm higher)",
    calShiftLeft: (side, mm) => side + " shifted LEFT " + mm + " mm",
    calShiftRight: (side, mm) => side + " shifted RIGHT " + mm + " mm",
    calBezelDesc: "Align the bright pink seam X-cross (typical bezels: 12–18 mm) · ←→ keys",
    calSides: {right:"Right display", left:"Left display", bottom:"Bottom display", top:"Top display"},
    calShowWp: "Preview Wallpaper", calShowGrid: "Show Test Grid", calResetZero: "Reset to 0", calDone: "Finish Calibration",
    zoom: "Zoom", reset: "Reset", apply: "Apply to Displays", applying: "Applying…",
    stConnect: "Connecting…", stSlicing: "Slicing…", stApplying: "Applying…",
    tCalPattern: "Test grid live on your displays: match the gold line first, then slide bezel width until 45° lines connect",
    tCalSaved: "Calibration saved — click Apply to update wallpaper",
    slowProxyHint: " · slow proxy, switch node for faster apply",
    pending: "Pending", ultra: "Native Sharp", good: "HD", warning: "Below Native",
    noSelection: "No Wallpaper Selected", stageEmpty: "Select a wallpaper", missingRaw: "Source image missing",
    all: "All", searchPh: "Search 5K+ keywords, e.g. aurora / tokyo…", searchBtn: "Search",
    loading: "Curating high-resolution wallpapers…", loadMore: "Load More", loadingMore: "Loading…", allLoaded: "All Results Loaded",
    importBtn: "Import Images", dblHint: "Double-click to apply", quickApply: "Apply now", favAdd: "Save to Favorites", favDel: "Remove Favorite", shareLink: "Copy original link", shareNoLink: "Local image has no online link", dismiss: "Hide from picks", removeApplied: "Remove from history",
    refreshTip: "Refresh picks", undoTip: "Undo last wallpaper", settingsTip: "Settings",
    modalCloseTip: "Close preview (Esc)", modalPrevTip: "Previous wallpaper", modalNextTip: "Next wallpaper",
    settingsTitle: "Settings", secDesktop: "Desktop", secWeights: "Curated Weights", secNet: "Network", secStore: "Storage",
    optOrient: "Orientation Filter", optPpiAlign: "Physical Size Match (PPI)", orientOpts: {auto:"Auto-match Displays", landscape:"Landscape Only", portrait:"Portrait Only", all:"All Orientations"},
    optRotate: "Daily Auto-Rotate", optSource: "Rotation Source", optStartup: "Launch at Windows Login",
    optProxy: "Custom Proxy (empty = system proxy)", proxyPh: "Leave empty, or e.g. http://127.0.0.1:7890",
    proxySys: p => "System proxy detected: " + p + " (used when empty)", proxyNone: "No system proxy detected (direct)",
    optCache: "Unused cached originals & thumbnails", cleanup: "Clear Cache", saveSettings: "Save Settings",
    dropTitle: "Import Local Wallpapers", dropSub: "Release to add to library",
    empty: {daily:"No picks matching your display canvas", discover:"No matching wallpapers found", favorites:"No saved favorites yet", applied:"No applied wallpapers yet", local:"Local library is empty"},
    emptyAct: {favorites:"Browse Today's Picks", applied:"Browse Today's Picks", discover:"Reset Filters", other:"Import Local Images"},
    discoverPrefix: "Discover · ",
    tFavOn: "Saved to Favorites", tFavOff: "Removed from Favorites", tCopied: "Copied original wallpaper link", tCopyFail: "Failed to copy link", tDismiss: "Hidden from picks", tRemoveApplied: "Removed from history",
    tApplying: t => "Preparing & applying: " + t + "…", tApplied: (n, t) => "Applied to " + n + " display(s): " + t,
    tUndo: "Restored previous wallpaper", tAlignReset: "Display calibration reset", tSaved: "Settings saved",
    tCleaned: "Cache cleared (favorites, history & local files kept)", tAppended: n => "Loaded " + n + " more wallpapers", tNoMore: "No more wallpapers right now",
    langToggle: "中文",
  }
};
const urlLang = new URLSearchParams(location.search).get("lang");
let lang = (urlLang === "en" || urlLang === "zh") ? urlLang : (localStorage.getItem("prismspan.lang") || (navigator.language.toLowerCase().startsWith("zh") ? "zh" : "en"));
const L = () => I18N[lang] || I18N.zh;
const weightKeys = ["nature","pattern","anime","space","city","art"];
const base = () => ({offset_x:0, offset_y:0, zoom:1});
const clip = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
let topology, items = [], selected, crop = base(), view = "daily", ticket = 0, frame = 0;
let dragging, pendingApply = false, busyRefresh = false, importing = false, toastTimer, date = "";
let activeLayer = 0, previousImage = "", saveQueue = Promise.resolve();
let alignMode = false, activeMonitor = 1, monitorOffsets = {}, calPatternActive = false, liveAlignTimer = null;
let busyMore = false, masonryCols = [], masonryHeights = [], masonryColCount = 0;
let idleTimer = null, idlePrefetches = 0, lastMoreAt = 0, activeCat = "", activeQuery = "";
let searchPage = 1, searchHasMore = true, prefetchTimer = null, stageUpgradeImg = null;
let previewModalOpen = false;

function element(tag, cls, value) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (value !== undefined) el.textContent = value;
  return el;
}
function paintIcon(el, name) {
  el.dataset.icon = name;
  el.style.setProperty("--icon", "url('/icons/" + name + ".svg')");
  el.setAttribute("aria-hidden", "true");
  return el;
}
function icon(name) { return paintIcon(element("i"), name); }
document.querySelectorAll("[data-icon]").forEach(el => paintIcon(el, el.dataset.icon));
document.querySelectorAll("button[title]").forEach(el => el.setAttribute("aria-label", el.title));
function toast(message, sticky = false) {
  $("toast").textContent = message;
  $("toast").classList.add("show");
  clearTimeout(toastTimer);
  if (!sticky) toastTimer = setTimeout(() => $("toast").classList.remove("show"), 3600);
}
function formatBytes(n) {
  if (!n || n <= 0) return "";
  return n >= 1024 * 1024 ? (n / (1024 * 1024)).toFixed(1) + " MB" : Math.round(n / 1024) + " KB";
}
function formatSpeed(bps) {
  if (!bps || bps <= 0) return "";
  return bps >= 1024 * 1024 ? (bps / (1024 * 1024)).toFixed(1) + " MB/s" : Math.round(bps / 1024) + " KB/s";
}
function formatAppliedTime(ts) {
  if (!ts) return "";
  const d = new Date(ts * 1000);
  const pad = n => String(n).padStart(2, "0");
  return pad(d.getMonth() + 1) + "/" + pad(d.getDate()) + " " + pad(d.getHours()) + ":" + pad(d.getMinutes());
}
async function api(path, body) {
  const r = await fetch("/api/" + path, body === undefined ? {} : {
    method:"POST", headers:{"Content-Type":"application/json","X-PrismSpan":"1"}, body:JSON.stringify(body)
  });
  const data = await r.json();
  if (!r.ok) throw Error(data.error || "操作未完成");
  return data;
}
function act(fn) { return (...args) => Promise.resolve().then(() => fn(...args)).catch(e => toast(e.message)); }
function toggled(btn, state) {
  btn.classList.toggle("hearted", state);
  btn.setAttribute("aria-pressed", String(state));
}
function range(el) {
  el.style.setProperty("--progress", ((el.value-el.min)/(el.max-el.min)*100) + "%");
}
function ambient(url) {
  if (url === previousImage) return;
  previousImage = url;
  const layers = $("ambient").children;
  activeLayer = 1 - activeLayer;
  layers[activeLayer].style.backgroundImage = url ? "url('" + url + "')" : "none";
  layers[activeLayer].classList.add("on");
  layers[1-activeLayer].classList.remove("on");
}
function recomputeTopologyFromOffsets() {
  const raw = topology.raw_monitors || topology.monitors;
  const monitors = raw.map(m => {
    const o = monitorOffsets[m.id] || {dx:0, dy:0};
    return {...m, left: m.left + o.dx, top: m.top + o.dy, right: m.right + o.dx, bottom: m.bottom + o.dy};
  });
  const left = Math.min(...monitors.map(m => m.left));
  const top = Math.min(...monitors.map(m => m.top));
  const right = Math.max(...monitors.map(m => m.right));
  const bottom = Math.max(...monitors.map(m => m.bottom));
  topology = {...topology, monitors, offsets: {...monitorOffsets}, left, top, width: right - left, height: bottom - top};
  $("canvas-size").textContent = topology.width + " × " + topology.height;
  updateAlignHint();
}
function applyLanguage() {
  const t = L();
  document.documentElement.lang = lang === "en" ? "en" : "zh-CN";
  $("lang-btn").textContent = t.langToggle;
  document.querySelectorAll(".tab").forEach(b => {
    const ic = b.querySelector("i");
    b.replaceChildren(ic, document.createTextNode(t.views[b.dataset.view] || b.dataset.view));
  });
  document.querySelector("main h1").textContent = t.studio;
  $("mode-pan").textContent = t.modePan;
  $("mode-align").textContent = t.modeAlign;
  $("align-reset").textContent = t.alignReset;
  $("cal-title").textContent = t.calTitle;
  $("cal-sub").textContent = t.calSub;
  $("cal-reset-btn").textContent = t.calResetZero;
  $("cal-done").lastElementChild.textContent = t.calDone;
  const zSpan = document.querySelector(".adjust-title span");
  if (zSpan) zSpan.replaceChildren(zSpan.querySelector("i"), document.createTextNode(t.zoom));
  $("reset").replaceChildren($("reset").querySelector("i"), document.createTextNode(t.reset));
  $("apply").lastElementChild.textContent = pendingApply ? t.applying : t.apply;
  $("refresh").title = t.refreshTip; $("undo").title = t.undoTip; $("settings").title = t.settingsTip;
  if ($("modal-close")) { $("modal-close").title = t.modalCloseTip; $("modal-close").setAttribute("aria-label", t.modalCloseTip); }
  if ($("modal-prev")) { $("modal-prev").title = t.modalPrevTip; $("modal-prev").setAttribute("aria-label", t.modalPrevTip); }
  if ($("modal-next")) { $("modal-next").title = t.modalNextTip; $("modal-next").setAttribute("aria-label", t.modalNextTip); }
  $("search-input").placeholder = t.searchPh;
  $("search-form").querySelector("button").textContent = t.searchBtn;
  $("gallery-loading").textContent = t.loading;
  $("import-btn").replaceChildren($("import-btn").querySelector("i"), document.createTextNode(t.importBtn));
  document.querySelectorAll("#cat-chips .chip").forEach(c => {
    c.textContent = c.dataset.cat ? t.categories[c.dataset.cat] : t.all;
  });
  // Settings drawer labels
  document.querySelector("#drawer .drawer-head h2").textContent = t.settingsTitle;
  const legends = document.querySelectorAll("#drawer fieldset legend");
  [t.secDesktop, t.secWeights, t.secNet, t.secStore].forEach((txt, idx) => { if (legends[idx]) legends[idx].textContent = txt; });
  const setLabelText = (inputId, text) => {
    const el = $(inputId);
    if (!el) return;
    const lbl = el.closest("label");
    if (lbl && lbl.firstChild?.nodeType === 3) lbl.firstChild.textContent = text;
  };
  setLabelText("orientation", t.optOrient);
  setLabelText("ppi-align", t.optPpiAlign);
  setLabelText("rotate", t.optRotate);
  setLabelText("source", t.optSource);
  setLabelText("startup", t.optStartup);
  Array.from($("orientation").options).forEach(opt => { if (t.orientOpts[opt.value]) opt.textContent = t.orientOpts[opt.value]; });
  Array.from($("source").options).forEach(opt => { if (t.views[opt.value]) opt.textContent = t.views[opt.value]; });
  const proxyLbl = $("proxy")?.closest("label")?.querySelector("span");
  if (proxyLbl) proxyLbl.textContent = t.optProxy;
  if ($("proxy")) $("proxy").placeholder = t.proxyPh;
  const cleanupRow = $("cleanup")?.parentElement;
  if (cleanupRow && cleanupRow.firstChild?.nodeType === 3) cleanupRow.firstChild.textContent = t.optCache;
  $("cleanup").replaceChildren($("cleanup").querySelector("i"), document.createTextNode(t.cleanup));
  const saveBtn = document.querySelector("#settings-form button[type=submit]");
  if (saveBtn) saveBtn.replaceChildren(saveBtn.querySelector("i"), document.createTextNode(t.saveSettings));
  for (const key of weightKeys) {
    const lbl = document.querySelector("label[for='weight-" + key + "']");
    if (lbl && lbl.firstChild?.nodeType === 3) lbl.firstChild.textContent = t.categories[key];
  }
  const drop = $("drop");
  if (drop) { drop.querySelector("strong").textContent = t.dropTitle; drop.querySelector("span").textContent = t.dropSub; }
  if (topology) {
    $("display-status").textContent = t.connected(topology.monitors.length);
    updateAlignHint();
  } else {
    $("display-status").textContent = t.detecting;
  }
  $("gallery-title").textContent = view === "discover"
    ? (activeQuery ? t.discoverPrefix + activeQuery : activeCat ? t.discoverPrefix + t.categories[activeCat] : t.views.discover)
    : t.views[view];
  showSelection();
  if (items.length) renderGrid();
}
function canvasPxPerMm() {
  const ppis = topology?.ppi ? Object.values(topology.ppi).filter(v => v > 0) : [];
  const refPpi = ppis.length ? Math.min(...ppis) : 109;
  return refPpi / 25.4;
}
function calContext() {
  if (!topology) return null;
  const raw = topology.raw_monitors || topology.monitors;
  if (raw.length < 2) return null;
  let anchorIdx = raw.findIndex(m => m.left === 0 && m.top === 0);
  if (anchorIdx < 0) anchorIdx = 0;
  if (activeMonitor < 0 || activeMonitor >= raw.length || activeMonitor === anchorIdx) {
    activeMonitor = raw.findIndex((_, i) => i !== anchorIdx);
  }
  const anchor = raw[anchorIdx], target = raw[activeMonitor];
  let side = "right";
  if (target.left >= anchor.right - 20) side = "right";
  else if (target.right <= anchor.left + 20) side = "left";
  else if (target.top >= anchor.bottom - 20) side = "bottom";
  else if (target.bottom <= anchor.top + 20) side = "top";
  const isHorizontal = side === "right" || side === "left";
  const bezelSign = (side === "left" || side === "top") ? -1 : 1;
  return {raw, anchorIdx, targetIdx: activeMonitor, anchor, target, side, isHorizontal, bezelSign, pxPerMm: canvasPxPerMm()};
}
function updateAlignHint() {
  const hasOffset = Object.values(monitorOffsets).some(o => o && (o.dx || o.dy));
  $("align-reset").hidden = alignMode || !hasOffset;
  if (!alignMode) return;
  const ctx = calContext();
  if (!ctx) return;
  const t = L(), o = monitorOffsets[ctx.target.id] || {dx:0, dy:0};
  const sideLabel = t.calSides[ctx.side] || ctx.side;
  // Render target display chips when 2+ displays exist
  const nmList = topology.native_monitors || ctx.raw;
  $("cal-targets").replaceChildren(...ctx.raw.map((m, i) => {
    if (i === ctx.anchorIdx) return null;
    const nm = nmList[i] || m;
    const label = (lang === "en" ? "Display " : "调整屏幕 ") + String(i + 1).padStart(2, "0") + " (" + (nm.right - nm.left) + "×" + (nm.bottom - nm.top) + ")";
    const chip = element("button", "chip" + (i === ctx.targetIdx ? " active" : ""), label);
    chip.type = "button";
    chip.onclick = () => { activeMonitor = i; updateAlignHint(); };
    return chip;
  }).filter(Boolean));
  // Step 1: Height (for left/right pair) or horizontal shift (for top/bottom stack)
  const shiftPx = ctx.isHorizontal ? o.dy : o.dx;
  const shiftMm = Math.round(shiftPx / ctx.pxPerMm);
  $("cal-step1-title").textContent = ctx.isHorizontal ? t.calStep1V(sideLabel) : t.calStep1H;
  $("cal-up-big").textContent = ctx.isHorizontal ? t.calUpBig : t.calLeftBig;
  $("cal-up-mid").textContent = ctx.isHorizontal ? t.calUpSm : t.calLeftSm;
  $("cal-down-mid").textContent = ctx.isHorizontal ? t.calDownSm : t.calRightSm;
  $("cal-down-big").textContent = ctx.isHorizontal ? t.calDownBig : t.calRightBig;
  $("cal-up-sm").textContent = ctx.isHorizontal ? "↑" : "←";
  $("cal-down-sm").textContent = ctx.isHorizontal ? "↓" : "→";
  $("cal-shift-val").value = (shiftMm > 0 ? "+" : "") + shiftMm + " mm";
  $("cal-shift-range").value = clip(shiftMm, -150, 150);
  range($("cal-shift-range"));
  if (shiftMm === 0) {
    $("cal-shift-desc").textContent = t.calShiftZero;
  } else if (ctx.isHorizontal) {
    $("cal-shift-desc").textContent = shiftMm > 0 ? t.calShiftUp(sideLabel, shiftMm) : t.calShiftDown(sideLabel, -shiftMm);
  } else {
    $("cal-shift-desc").textContent = shiftMm > 0 ? t.calShiftLeft(sideLabel, shiftMm) : t.calShiftRight(sideLabel, -shiftMm);
  }
  // Step 2: Physical bezel width (mm)
  const bezelPx = ctx.isHorizontal ? (ctx.bezelSign * o.dx) : (ctx.bezelSign * o.dy);
  const bezelMm = clip(Math.round(bezelPx / ctx.pxPerMm), 0, 50);
  $("cal-step2-title").textContent = t.calStep2;
  $("cal-bezel-desc").textContent = t.calBezelDesc;
  $("cal-bezel-val").value = bezelMm + " mm";
  $("cal-bezel-range").value = bezelMm;
  range($("cal-bezel-range"));
  document.querySelectorAll(".cal-preset").forEach(b => b.classList.toggle("active", Number(b.dataset.mm) === bezelMm));
  $("cal-toggle-view").textContent = calPatternActive ? t.calShowWp : t.calShowGrid;
}
function normalizeAnchorOffset() {
  // Always keep anchor display at (0, 0) so stray historical anchor offsets can never create hidden gaps.
  const ctx = calContext();
  if (!ctx) return false;
  const ao = monitorOffsets[ctx.anchor.id];
  if (!ao || (!ao.dx && !ao.dy)) return false;
  for (const m of ctx.raw) {
    if (m.id === ctx.anchor.id) continue;
    const o = monitorOffsets[m.id] || {dx: 0, dy: 0};
    const relDx = o.dx - ao.dx, relDy = o.dy - ao.dy;
    const clampedDx = ctx.isHorizontal ? clip(relDx, -Math.round(50 * ctx.pxPerMm), Math.round(50 * ctx.pxPerMm)) : clip(relDx, -800, 800);
    const clampedDy = ctx.isHorizontal ? clip(relDy, -800, 800) : clip(relDy, -Math.round(50 * ctx.pxPerMm), Math.round(50 * ctx.pxPerMm));
    monitorOffsets[m.id] = {dx: clampedDx, dy: clampedDy};
  }
  delete monitorOffsets[ctx.anchor.id];
  recomputeTopologyFromOffsets();
  return true;
}
function applyCalValues(shiftMm, bezelMm) {
  const ctx = calContext();
  if (!ctx) return;
  delete monitorOffsets[ctx.anchor.id];
  const shiftPx = clip(Math.round(shiftMm * ctx.pxPerMm), -800, 800);
  const bezelPx = clip(Math.round(clip(bezelMm, 0, 50) * ctx.pxPerMm), 0, 800) * ctx.bezelSign;
  monitorOffsets[ctx.target.id] = ctx.isHorizontal
    ? {dx: bezelPx, dy: shiftPx}
    : {dx: shiftPx, dy: bezelPx};
  recomputeTopologyFromOffsets();
  updateAlignHint();
  saveCalibration();
}
function nudgeCalShift(deltaMm) {
  const ctx = calContext();
  if (!ctx) return;
  const o = monitorOffsets[ctx.target.id] || {dx:0, dy:0};
  const curShiftMm = Math.round((ctx.isHorizontal ? o.dy : o.dx) / ctx.pxPerMm);
  const curBezelMm = clip(Math.round((ctx.isHorizontal ? ctx.bezelSign * o.dx : ctx.bezelSign * o.dy) / ctx.pxPerMm), 0, 50);
  applyCalValues(clip(curShiftMm + deltaMm, -150, 150), curBezelMm);
}
function nudgeCalBezel(deltaMm) {
  const ctx = calContext();
  if (!ctx) return;
  const o = monitorOffsets[ctx.target.id] || {dx:0, dy:0};
  const curShiftMm = Math.round((ctx.isHorizontal ? o.dy : o.dx) / ctx.pxPerMm);
  const curBezelMm = clip(Math.round((ctx.isHorizontal ? ctx.bezelSign * o.dx : ctx.bezelSign * o.dy) / ctx.pxPerMm), 0, 50);
  applyCalValues(curShiftMm, clip(curBezelMm + deltaMm, 0, 50));
}
function setAlignMode(on) {
  if (on && (!topology || topology.monitors.length < 2)) {
    toast(L().calNeedMulti);
    return;
  }
  const wasCal = calPatternActive;
  alignMode = on;
  $("mode-pan").classList.toggle("active", !on);
  $("mode-align").classList.toggle("active", on);
  $("stage").classList.toggle("align-mode", on);
  $("fit").hidden = on;
  $("cal-wizard").hidden = !on;
  if (on) {
    calPatternActive = true;
    const cleanedAnchor = normalizeAnchorOffset();
    updateAlignHint();
    if (cleanedAnchor) saveCalibration();
    act(async () => {
      await saveQueue;
      await api("calibration_pattern", {});
      $("undo").disabled = false;
      updateAlignHint();
      toast(L().tCalPattern);
    })();
    return;
  }
  updateAlignHint();
  redraw();
  if (wasCal) {
    calPatternActive = false;
    if (selected?.available && selected?.cached && !pendingApply) {
      act(() => applyItem(selected))();
    } else {
      toast(L().tCalSaved);
    }
  }
}
function scheduleLiveAlignSync() {
  clearTimeout(liveAlignTimer);
  if (!alignMode) return;
  liveAlignTimer = setTimeout(async () => {
    await saveQueue;
    if (pendingApply) return;
    try {
      if (calPatternActive) {
        await api("calibration_pattern", {});
        $("undo").disabled = false;
      } else if (selected?.available && selected?.cached) {
        await api("apply", {id: selected.id, crop: {...crop}, monitors: topology.monitors});
        $("undo").disabled = false;
      }
    } catch (e) {
      toast(e.message);
    }
  }, 360);
}
function saveCalibration() {
  const payload = {};
  for (const [k, v] of Object.entries(monitorOffsets)) {
    if (v && (v.dx || v.dy)) payload[k] = {dx: v.dx, dy: v.dy};
  }
  saveQueue = saveQueue.then(() => api("calibration", {offsets: payload})).catch(e => toast(e.message));
  scheduleLiveAlignSync();
}
function setupTopology(top) {
  topology = top;
  monitorOffsets = {};
  for (const [k, v] of Object.entries(top.offsets || {})) monitorOffsets[k] = {dx: v.dx || 0, dy: v.dy || 0};
  $("display-status").textContent = L().connected(top.monitors.length);
  $("display-status").classList.add("online");
  $("canvas-size").textContent = top.width + " × " + top.height;
  const ghost = element("div", "stage-ghost"), ghostImg = element("img");
  ghostImg.alt = ""; ghostImg.draggable = false; ghost.append(ghostImg);
  $("stage").replaceChildren(ghost, ...top.monitors.map((m, i) => {
    const el = element("div", "monitor"), img = element("img");
    el.dataset.index = String(i);
    img.alt = ""; img.draggable = false;
    el.append(img, element("b", "", String(i + 1).padStart(2, "0")));
    const nm = (top.native_monitors && top.native_monitors[i]) || m;
    const ppi = top.ppi && top.ppi[m.id] ? " · " + top.ppi[m.id] + " PPI" : "";
    el.title = "显示器 " + (i+1) + " · " + (nm.right-nm.left) + " × " + (nm.bottom-nm.top) + ppi;
    return el;
  }));
  $("stage").tabIndex = 0;
  if (activeMonitor >= top.monitors.length) activeMonitor = Math.max(0, top.monitors.length - 1);
  updateAlignHint();
  showSelection();
}
function geometry() {
  const t = topology, fit = $("fit");
  const display = Math.min(fit.clientWidth / t.width, fit.clientHeight / t.height);
  const scale = selected ? Math.max(t.width/selected.width,t.height/selected.height)*crop.zoom : 1;
  return {display, scale, w:(selected?.width||0)*scale, h:(selected?.height||0)*scale};
}
function draw() {
  frame = 0;
  if (!topology) return;
  const t = topology, {display:d,scale,w,h} = geometry(), stage = $("stage");
  stage.style.width = t.width*d + "px";
  stage.style.height = t.height*d + "px";
  const x = (t.width-w)*(1-crop.offset_x)/2, y = (t.height-h)*(1-crop.offset_y)/2;
  const ghostImg = stage.querySelector(".stage-ghost img");
  if (ghostImg) Object.assign(ghostImg.style, {width:w*d+"px", height:h*d+"px", left:x*d+"px", top:y*d+"px"});
  const monEls = stage.querySelectorAll(".monitor");
  t.monitors.forEach((m,i) => {
    const rect = monEls[i], img = rect.firstChild, l = m.left-t.left, top = m.top-t.top;
    Object.assign(rect.style,{left:l*d+"px",top:top*d+"px",width:(m.right-m.left)*d+"px",height:(m.bottom-m.top)*d+"px"});
    Object.assign(img.style,{width:w*d+"px",height:h*d+"px",left:(x-l)*d+"px",top:(y-top)*d+"px"});
  });
  let ratio = 1/scale;
  if (selected && t.native_monitors && t.native_monitors.length === t.monitors.length) {
    ratio = Math.min(...t.monitors.map((m, i) => {
      const nm = t.native_monitors[i];
      const cw = (m.right - m.left) / scale, ch = (m.bottom - m.top) / scale;
      return Math.min(cw / Math.max(1, nm.right - nm.left), ch / Math.max(1, nm.bottom - nm.top));
    }));
  }
  const grade = ratio>=1 ? "ultra" : ratio>=.85 ? "good" : "warning";
  $("quality").className = "quality " + grade;
  $("quality").textContent = selected ? ratio.toFixed(2) + "× · " + ({ultra:L().ultra,good:L().good,warning:L().warning})[grade] : L().pending;
  $("quality").title = grade==="warning" ? "低于原生分辨率，可能发糊" : "源图像素 / 屏幕像素";
  $("zoom-value").value = crop.zoom.toFixed(2) + "×";
  $("zoom").value = crop.zoom; range($("zoom"));
}
function redraw() { if (!frame) frame = requestAnimationFrame(draw); }
new ResizeObserver(redraw).observe($("fit"));
function thumbSrc(item) {
  return item?.thumb_url || ("/api/thumbnail/" + item.id);
}
function showSelection() {
  const t = L(), i = selected, available = Boolean(i?.available);
  $("title").textContent = i?.title || t.noSelection; $("title").title = i?.title || "";
  $("category").textContent = i ? (t.categories[i.category] || i.category) : "";
  $("origin").textContent = i ? (t.origins[i.origin] || i.origin) : "";
  const sizeText = i?.file_size ? " · " + formatBytes(i.file_size) : "";
  $("dimensions").textContent = i ? i.width + " × " + i.height + " px" + sizeText : "";
  $("apply").disabled = !available || !topology || pendingApply;
  $("favorite").disabled = !i;
  const shareBtn = $("share");
  if (shareBtn) {
    const hasLink = Boolean(i?.source_url);
    shareBtn.disabled = !hasLink;
    shareBtn.title = hasLink ? t.shareLink : t.shareNoLink;
    shareBtn.setAttribute("aria-label", shareBtn.title);
  }
  $("reset").disabled = $("zoom").disabled = !available;
  toggled($("favorite"), Boolean(i?.favorite));
  $("favorite").title = i?.favorite ? t.favDel : t.favAdd;
  $("favorite").setAttribute("aria-label", $("favorite").title);
  const thumbUrl = available ? thumbSrc(i) : "";
  const fullUrl = available ? (i.stage_url || ("/api/image/" + i.id)) : "";
  const stageImgs = [...$("stage").querySelectorAll("img")];
  let needUpgrade = false;
  for (const img of stageImgs) {
    if (available) {
      if (img.dataset.loadedId !== i.id) {
        img.referrerPolicy = "no-referrer";
        img.onerror = () => {
          if (img.dataset.fallback === i.id) return;
          img.dataset.fallback = i.id;
          img.src = "/api/thumbnail/" + i.id;
        };
        img.src = thumbUrl;
        if (fullUrl !== thumbUrl) needUpgrade = true;
        else img.dataset.loadedId = i.id;
      }
    } else {
      img.removeAttribute("src");
      delete img.dataset.loadedId;
    }
    img.hidden = !available;
  }
  if (stageUpgradeImg) {
    stageUpgradeImg.onload = null;
    stageUpgradeImg.onerror = null;
    stageUpgradeImg.src = "";
    stageUpgradeImg = null;
  }
  if (available && needUpgrade) {
    const hi = new Image();
    stageUpgradeImg = hi;
    hi.referrerPolicy = "no-referrer";
    hi.onload = () => {
      if (stageUpgradeImg === hi) stageUpgradeImg = null;
      if (!i.stage_url) i.cached = true;
      if (selected?.id !== i.id) return;
      for (const img of $("stage").querySelectorAll("img")) {
        img.src = fullUrl;
        img.dataset.loadedId = i.id;
      }
    };
    hi.onerror = () => {
      if (stageUpgradeImg === hi) stageUpgradeImg = null;
      if (selected?.id !== i.id || !i.stage_url) return;
      const fallbackUrl = "/api/image/" + i.id;
      for (const img of $("stage").querySelectorAll("img")) {
        if (img.dataset.stageFallback === i.id) continue;
        img.dataset.stageFallback = i.id;
        img.src = fallbackUrl;
        img.dataset.loadedId = i.id;
      }
    };
    hi.src = fullUrl;
  }
  $("stage-empty").hidden = available;
  $("stage-empty").textContent = i ? t.missingRaw : t.stageEmpty;
  ambient(thumbUrl); redraw();
}
function isWorkspaceScrolledOut() {
  const slot = $("workspace-slot");
  if (!slot) return false;
  return slot.getBoundingClientRect().bottom < 96;
}
function updateModalNav() {
  if (!previewModalOpen) return;
  const idx = items.findIndex(i => i.id === selected?.id);
  $("modal-prev").disabled = idx <= 0;
  $("modal-next").disabled = idx < 0 || idx >= items.length - 1;
}
function openPreviewModal() {
  if (previewModalOpen) { updateModalNav(); return; }
  const slot = $("workspace-slot"), ws = $("workspace");
  slot.style.minHeight = ws.offsetHeight + "px";
  previewModalOpen = true;
  $("workspace-backdrop").hidden = false;
  $("modal-close").hidden = false;
  $("modal-prev").hidden = items.length <= 1;
  $("modal-next").hidden = items.length <= 1;
  ws.classList.add("modal-open");
  document.body.style.overflow = "hidden";
  updateModalNav();
  redraw();
}
function closePreviewModal() {
  if (!previewModalOpen) return;
  const slot = $("workspace-slot"), ws = $("workspace");
  previewModalOpen = false;
  ws.classList.remove("modal-open");
  $("workspace-backdrop").hidden = true;
  $("modal-close").hidden = true;
  $("modal-prev").hidden = true;
  $("modal-next").hidden = true;
  slot.style.minHeight = "";
  document.body.style.overflow = "";
  redraw();
}
function stepModalItem(delta) {
  if (!previewModalOpen || !items.length) return;
  const idx = items.findIndex(i => i.id === selected?.id);
  const nextIdx = idx + delta;
  if (nextIdx >= 0 && nextIdx < items.length) {
    select(items[nextIdx]);
    updateModalNav();
  }
}
function select(item, opts = {}) {
  flushWheelSave();
  const prevId = selected?.id;
  selected = item; crop = {...base(), ...item?.crop};
  showSelection();
  clearTimeout(prefetchTimer);
  // Wallhaven items already download via /api/image/<id> in showSelection(); only trigger explicit
  // /api/prefetch for direct-stage online items (Wikimedia/NASA) or to cancel stale downloads on switch.
  if (item?.available && (item.stage_url || item.cached || item.origin === "local" || item.origin === "seed")) {
    const pid = item.id;
    prefetchTimer = setTimeout(() => { api("prefetch", {id: pid}).catch(() => {}); }, item.stage_url ? 250 : 0);
  }
  const tiles = $("gallery").querySelectorAll(".tile");
  if (tiles.length === items.length) {
    for (const tile of tiles) {
      const id = tile.dataset.id;
      if (id !== prevId && id !== selected?.id) continue;
      const isCur = id === selected?.id;
      tile.classList.toggle("selected", isCur);
      const btn = tile.querySelector(".tile-main");
      if (btn) btn.setAttribute("aria-pressed", String(isCur));
      const oldTick = tile.querySelector(".selected-tick");
      if (isCur && !oldTick) {
        const tick = element("span", "selected-tick"); tick.append(icon("check"));
        tile.querySelector(".art")?.append(tick);
      } else if (!isCur && oldTick) {
        oldTick.remove();
      }
    }
  } else {
    renderGrid();
  }
  if (opts.fromUserClick && item && isWorkspaceScrolledOut()) {
    openPreviewModal();
  } else if (previewModalOpen) {
    updateModalNav();
  }
}
function saveCrop() {
  if (!selected?.favorite) return;
  const id = selected.id, params = {...crop};
  selected.crop = params;
  saveQueue = saveQueue.then(() => api("crop",{id,crop:params})).catch(e => toast(e.message));
}
async function favorite(item) {
  if (!item) return;
  await saveQueue;
  const enabled = !item.favorite, params = item.id===selected?.id ? {...crop} : item.crop || base();
  await api("favorite",{id:item.id,enabled,crop:params});
  item.favorite = enabled; item.crop = enabled ? params : null;
  if (!enabled && view==="favorites") await loadView(view);
  else {
    showSelection();
    const tile = [...$("gallery").querySelectorAll(".tile")].find(t => t.dataset.id === item.id);
    const heart = [...(tile?.querySelectorAll(".quick .card-button") || [])].find(b => b.querySelector("[data-icon='heart']"));
    if (heart) {
      toggled(heart, enabled);
      heart.title = enabled ? "取消收藏" : "收藏";
      heart.setAttribute("aria-label", heart.title);
    } else {
      renderGrid();
    }
  }
  toast(enabled ? "已收藏当前构图" : "已取消收藏");
}
async function copyText(text, itemId) {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {}
  }
  try {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.cssText = "position:fixed;left:-9999px;top:-9999px;opacity:0;user-select:text;-webkit-user-select:text";
    document.body.append(ta);
    ta.focus();
    ta.select();
    const ok = document.execCommand("copy");
    ta.remove();
    if (ok) return true;
  } catch {}
  if (itemId) {
    try {
      await api("copy_link", {id: itemId});
      return true;
    } catch {}
  }
  return false;
}
function flashCopied(btn) {
  if (!btn) return;
  const ic = btn.querySelector("i");
  clearTimeout(btn._copyTimer);
  btn.classList.add("copied");
  if (ic) paintIcon(ic, "check");
  btn._copyTimer = setTimeout(() => {
    btn.classList.remove("copied");
    if (ic) paintIcon(ic, "share-2");
  }, 1300);
}
async function shareItem(item, btn) {
  const url = item?.source_url;
  if (!url) {
    toast(L().shareNoLink);
    return;
  }
  const ok = await copyText(url, item.id);
  if (ok) {
    flashCopied(btn);
    toast(L().tCopied);
  } else {
    toast(L().tCopyFail);
  }
}
function cardButton(label, glyph, fn) {
  const b = element("button","card-button"); b.title = label; b.setAttribute("aria-label",label);
  b.append(icon(glyph)); b.onclick = act(e => fn(b, e)); return b;
}
function calcMasonryCols() {
  return window.innerWidth <= 780 ? 2 : window.innerWidth <= 1120 ? 3 : 4;
}
function appendMasonryItems(list) {
  for (const item of list) {
    let minIdx = 0;
    for (let c = 1; c < masonryHeights.length; c++) {
      if (masonryHeights[c] < masonryHeights[minIdx]) minIdx = c;
    }
    const ratio = (item.width && item.height) ? clip(item.width / item.height, 0.72, 2.2) : 1.56;
    masonryCols[minIdx].append(buildTile(item));
    masonryHeights[minIdx] += (1 / ratio) + 0.08;
  }
}
function setActiveTab(name) {
  document.querySelectorAll(".tab").forEach((b, i) => {
    b.classList.toggle("active", b.dataset.view === name);
    if (b.dataset.view === name) { b.setAttribute("aria-current", "page"); document.querySelector("nav").style.setProperty("--tab", i); }
    else b.removeAttribute("aria-current");
  });
}
function buildTile(i) {
  const current = selected?.id===i.id;
  const tile = element("article","tile"+(current?" selected":""));
  tile.dataset.id = i.id;
  const btn = element("button","tile-main"), art = element("div","art");
  if (i.width && i.height) art.style.setProperty("--ratio", String(clip(i.width / i.height, 0.72, 2.2)));
  btn.setAttribute("aria-label",i.title); btn.setAttribute("aria-pressed",String(current));
  if (i.available) {
    const img = element("img"); img.loading = "lazy"; img.decoding = "async"; img.referrerPolicy = "no-referrer"; img.alt = "";
    img.onerror = () => {
      if (img.dataset.fallback) return;
      img.dataset.fallback = "1";
      const localFallback = "/api/thumbnail/" + i.id;
      if (!img.src.endsWith(localFallback)) img.src = localFallback;
    };
    img.src = thumbSrc(i);
    art.append(img);
  } else { art.classList.add("unavailable"); art.textContent = "原图缺失"; }
  const res = Math.max(i.width,i.height);
  const badge=res>=10000?Math.floor(res/1000)+"K":res>=7680?"8K":res>=6000?"6K":res>=4608?"5K":res>=3840?"4K":res+"px";
  const tagText = (view === "applied" && i.applied_at) ? formatAppliedTime(i.applied_at) : (L().categories[i.category]||L().categories.general);
  art.append(element("span","res", badge),element("span","card-tag", tagText));
  if (current) { const tick = element("span","selected-tick"); tick.append(icon("check")); art.append(tick); }
  btn.append(art);
  btn.title = i.available ? i.width + " × " + i.height + (i.applied_at ? " · " + formatAppliedTime(i.applied_at) : "") + " · " + L().dblHint : i.title;
  btn.onclick = () => select(i, {fromUserClick: true});
  btn.ondblclick = act(() => applyItem(i));
  tile.append(btn);
  const quick = element("div","quick");
  if (i.available) quick.append(cardButton(L().quickApply,"monitor-up",()=>applyItem(i)));
  const share = cardButton(i.source_url?L().shareLink:L().shareNoLink,"share-2",btn=>shareItem(i,btn));
  if (!i.source_url) share.disabled = true;
  quick.append(share);
  const heart = cardButton(i.favorite?L().favDel:L().favAdd,"heart",()=>favorite(i));
  toggled(heart,i.favorite); quick.append(heart);
  if (view==="daily") quick.append(cardButton(L().dismiss,"x",async()=>{
    await api("dismiss",{id:i.id}); await loadView(view); toast(L().tDismiss);
  }));
  if (view==="applied") quick.append(cardButton(L().removeApplied,"x",async()=>{
    await api("remove_applied",{id:i.id}); await loadView(view); toast(L().tRemoveApplied);
  }));
  tile.append(quick); return tile;
}
async function loadMore(opts = {}) {
  const silent = Boolean(opts.silent);
  const inSearch = Boolean(activeCat || activeQuery);
  const isKeywordSearch = Boolean(activeQuery);
  if (busyMore || busyRefresh || view !== "discover") return false;
  if (silent && items.length >= 480) return false;
  if (isKeywordSearch && !searchHasMore && silent) return false;
  if (silent && Date.now() - lastMoreAt < 2000) return false;
  busyMore = true;
  lastMoreAt = Date.now();
  $("load-more").disabled = true;
  $("load-more").textContent = L().loadingMore;
  try {
    const reqPage = inSearch ? (searchPage + 1) : 1;
    const data = inSearch
      ? await api("search", {q: activeQuery, category: activeCat, page: reqPage})
      : await api("more", {});
    const hadError = Boolean(data.notice);
    if (inSearch && !hadError) searchPage = reqPage;
    if (isKeywordSearch) searchHasMore = hadError ? true : Boolean(data.has_more);
    else searchHasMore = true;
    const existing = new Set(items.map(i => i.id));
    const fresh = (data.items || []).filter(i => !existing.has(i.id));
    if (fresh.length) {
      items = [...items, ...fresh];
      $("count").textContent = items.length;
      if (masonryCols.length) {
        appendMasonryItems(fresh);
      } else {
        renderGrid();
      }
      for (const item of fresh) {
        if (item.available) { const pre = new Image(); pre.referrerPolicy = "no-referrer"; pre.src = thumbSrc(item); }
      }
      if (!silent) toast(L().tAppended(fresh.length));
      return true;
    } else {
      if (!silent) toast(data.notice || L().tNoMore);
    }
    return false;
  } finally {
    busyMore = false;
    $("load-more").disabled = false;
    $("load-more").textContent = (isKeywordSearch && !searchHasMore) ? L().allLoaded : L().loadMore;
  }
}
function remainingScrollPx() {
  return document.documentElement.scrollHeight - (window.scrollY + window.innerHeight);
}
function checkScrollLoad() {
  if (view !== "discover" || items.length === 0 || items.length >= 480) return;
  if (remainingScrollPx() < 1200) act(() => loadMore({silent: true}))();
}
function scheduleIdlePrefetch() {
  clearTimeout(idleTimer);
  if (view !== "discover" || items.length === 0 || items.length >= 480) return;
  idleTimer = setTimeout(async () => {
    if (document.hidden || view !== "discover" || idlePrefetches >= 3 || remainingScrollPx() > 3600) return;
    idlePrefetches++;
    const ok = await loadMore({silent: true}).catch(() => false);
    if (ok && idlePrefetches < 3 && remainingScrollPx() < 3000) scheduleIdlePrefetch();
  }, 1800);
}
function renderGrid() {
  $("count").textContent = items.length;
  const gallery = $("gallery");
  gallery.classList.add("masonry");
  masonryColCount = calcMasonryCols();
  masonryCols = Array.from({length: masonryColCount}, () => element("div", "masonry-col"));
  masonryHeights = new Array(masonryColCount).fill(0);
  gallery.replaceChildren(...masonryCols);
  appendMasonryItems(items);
  $("empty").hidden = items.length!==0;
  $("more-wrap").hidden = view !== "discover" || items.length === 0 || (Boolean(activeQuery) && !searchHasMore);
  $("empty").querySelector("h3").textContent = L().empty[view];
  $("empty-action").textContent = L().emptyAct[view] || L().emptyAct.other;
}
async function runSearch(cat = activeCat, q = activeQuery) {
  activeCat = cat;
  activeQuery = (q || "").trim();
  searchPage = 1;
  searchHasMore = true;
  idlePrefetches = 0;
  view = "discover";
  setActiveTab("discover");
  $("discover-bar").hidden = false;
  $("import-btn").hidden = true;
  $("gallery-date").textContent = "";
  document.querySelectorAll("#cat-chips .chip").forEach(c => c.classList.toggle("active", c.dataset.cat === activeCat));
  $("search-input").value = activeQuery;
  const n = ++ticket;
  $("gallery-loading").hidden = false;
  $("empty").hidden = true;
  try {
    const data = (activeCat || activeQuery)
      ? await api("search", {q: activeQuery, category: activeCat, page: 1})
      : await api("more", {});
    if (n !== ticket) return;
    items = data.items || [];
    searchHasMore = activeQuery ? Boolean(data.has_more) : true;
    $("gallery-title").textContent = activeQuery ? L().discoverPrefix + activeQuery : activeCat ? L().discoverPrefix + L().categories[activeCat] : L().views.discover;
    renderGrid();
    $("load-more").textContent = L().loadMore;
    if (items.length) select(items[0]);
    if (data.notice) toast(data.notice);
    scheduleIdlePrefetch();
  } finally {
    if (n === ticket) $("gallery-loading").hidden = true;
  }
}
async function loadView(next, preferred=null, refresh=false) {
  if (next === "discover") {
    return runSearch(refresh ? "" : activeCat, refresh ? "" : activeQuery);
  }
  const n = ++ticket, oldId = selected?.id;
  clearTimeout(idleTimer);
  $("discover-bar").hidden = true;
  $("more-wrap").hidden = true;
  if (items.length === 0 || refresh) $("gallery-loading").hidden = false;
  flushWheelSave();
  await saveQueue;
  try {
    const data = await api(refresh?"refresh":next,refresh?{}:undefined);
    if (n!==ticket) return;
    view=next; items=data.items; date=data.date || "";
    setActiveTab(view);
    $("gallery-title").textContent=L().views[view]; $("gallery-date").textContent=view==="daily" ? date.replaceAll("-"," / ") : "";
    $("import-btn").hidden=view!=="local";
    const found = items.find(i=>i.id===(preferred||oldId));
    if (found && found.id===oldId && !preferred) {
      selected=found; showSelection(); renderGrid();
    } else select(found || items.find(i=>i.available) || items[0]);
    if (data.notice) toast(data.notice);
  } finally {
    if (n === ticket) $("gallery-loading").hidden = true;
  }
}
document.querySelectorAll(".tab").forEach(b=>b.onclick = act(()=>{ closePreviewModal(); return loadView(b.dataset.view); }));
$("workspace-backdrop").onclick = closePreviewModal;
$("modal-close").onclick = closePreviewModal;
$("modal-prev").onclick = () => stepModalItem(-1);
$("modal-next").onclick = () => stepModalItem(1);
window.addEventListener("keydown", e => {
  if (alignMode && !e.target.matches("input,textarea,select")) {
    if (e.key === "Escape") { e.preventDefault(); setAlignMode(false); return; }
    const step = e.ctrlKey ? 10 : e.shiftKey ? 1 : 2;
    if (e.key === "ArrowUp") { e.preventDefault(); nudgeCalShift(step); return; }
    if (e.key === "ArrowDown") { e.preventDefault(); nudgeCalShift(-step); return; }
    if (e.key === "ArrowLeft") { e.preventDefault(); nudgeCalBezel(-1); return; }
    if (e.key === "ArrowRight") { e.preventDefault(); nudgeCalBezel(1); return; }
  }
  if (!previewModalOpen) return;
  if (e.key === "Escape") { e.preventDefault(); closePreviewModal(); }
  else if (document.activeElement !== $("stage")) {
    if (e.key === "ArrowLeft") { e.preventDefault(); stepModalItem(-1); }
    else if (e.key === "ArrowRight") { e.preventDefault(); stepModalItem(1); }
  }
});
$("refresh").onclick = act(async()=>{
  if (busyRefresh) return;
  busyRefresh=true; $("refresh").disabled=true; $("refresh").classList.add("spinning");
  try {
    if (view === "discover") await runSearch(activeCat, activeQuery);
    else await loadView("daily",null,true);
  } finally { busyRefresh=false; $("refresh").disabled=false; $("refresh").classList.remove("spinning"); }
});
$("favorite").onclick = act(()=>favorite(selected));
$("share").onclick = act(()=>shareItem(selected, $("share")));
async function applyItem(item) {
  if (!item?.available || !topology || pendingApply) return;
  if (selected?.id !== item.id) select(item);
  pendingApply = true;
  $("apply").disabled = true;
  $("apply").lastElementChild.textContent = L().applying;
  toast(L().tApplying(item.title), true);
  const startedAt = Date.now();
  const poll = setInterval(async () => {
    if (!pendingApply) return;
    try {
      const p = await api("progress/" + item.id);
      if (!pendingApply) return;
      const t = L();
      if (p.stage === "downloading") {
        const sp = formatSpeed(p.speed_bps);
        const slow = p.speed_bps > 0 && p.speed_bps < 160 * 1024 && (Date.now() - startedAt) > 4000 ? t.slowProxyHint : "";
        if (p.total > 0) {
          $("apply").lastElementChild.textContent = p.percent + "%" + (sp ? " · " + sp : "");
          toast((lang === "en" ? "Downloading " : "正在下载原图 ") + formatBytes(p.downloaded) + " / " + formatBytes(p.total) + " (" + p.percent + "%" + (sp ? " · " + sp : "") + ")" + slow, true);
        } else if (p.downloaded > 0) {
          $("apply").lastElementChild.textContent = formatBytes(p.downloaded);
          toast((lang === "en" ? "Downloading " : "正在下载原图 ") + formatBytes(p.downloaded) + (sp ? " (" + sp + ")" : "") + slow, true);
        } else {
          $("apply").lastElementChild.textContent = t.stConnect;
        }
      } else if (p.stage === "slicing") {
        $("apply").lastElementChild.textContent = t.stSlicing;
        toast((lang === "en" ? "Slicing lossless tiles: " : "正在极速无损切片：") + item.title, true);
      } else if (p.stage === "applying") {
        $("apply").lastElementChild.textContent = t.stApplying;
        toast((lang === "en" ? "Applying to desktop: " : "正在应用到桌面：") + item.title, true);
      }
    } catch {}
  }, 350);
  try {
    await api("apply", {id: item.id, crop: {...crop}, monitors: topology.monitors});
    item.cached = true;
    item.applied_at = Math.floor(Date.now() / 1000);
    item.crop = {...crop};
    calPatternActive = false;
    updateAlignHint();
    $("undo").disabled = false;
    if (view === "applied") await loadView("applied", item.id);
    toast(L().tApplied(topology.monitors.length, item.title));
  } catch (e) {
    setupTopology(await api("topology"));
    throw e;
  } finally {
    clearInterval(poll);
    pendingApply = false;
    $("apply").lastElementChild.textContent = L().apply;
    showSelection();
  }
}
$("apply").onclick = act(()=>applyItem(selected));
$("undo").onclick = act(async()=>{
  $("undo").disabled=true;
  try { await api("undo",{}); toast("已恢复上次壁纸"); }
  finally { $("undo").disabled=!(await api("settings")).canUndo; }
});
$("reset").onclick=()=>{crop=base();redraw();saveCrop();};
$("zoom").oninput=()=>{crop.zoom=Number($("zoom").value);redraw();};
$("zoom").onchange=saveCrop;
$("mode-pan").onclick=()=>setAlignMode(false);
$("mode-align").onclick=()=>setAlignMode(true);
$("cal-done").onclick=()=>setAlignMode(false);
$("cal-up-big").onclick=()=>nudgeCalShift(10);
$("cal-up-mid").onclick=()=>nudgeCalShift(2);
$("cal-up-sm").onclick=()=>nudgeCalShift(2);
$("cal-down-mid").onclick=()=>nudgeCalShift(-2);
$("cal-down-sm").onclick=()=>nudgeCalShift(-2);
$("cal-down-big").onclick=()=>nudgeCalShift(-10);
$("cal-shift-range").oninput=()=>{
  const v = Number($("cal-shift-range").value);
  $("cal-shift-val").value = (v > 0 ? "+" : "") + v + " mm";
  range($("cal-shift-range"));
};
$("cal-shift-range").onchange=()=>{
  applyCalValues(Number($("cal-shift-range").value), Number($("cal-bezel-range").value));
};
$("cal-bezel-minus").onclick=()=>nudgeCalBezel(-1);
$("cal-bezel-plus").onclick=()=>nudgeCalBezel(1);
$("cal-bezel-range").oninput=()=>{
  $("cal-bezel-val").value = $("cal-bezel-range").value + " mm";
  range($("cal-bezel-range"));
};
$("cal-bezel-range").onchange=()=>{
  applyCalValues(Number($("cal-shift-range").value), Number($("cal-bezel-range").value));
};
document.querySelectorAll(".cal-preset").forEach(btn => {
  btn.onclick = () => applyCalValues(Number($("cal-shift-range").value), Number(btn.dataset.mm));
});
$("cal-toggle-view").onclick=act(async()=>{
  await saveQueue;
  calPatternActive = !calPatternActive;
  updateAlignHint();
  if (calPatternActive) {
    await api("calibration_pattern", {});
    $("undo").disabled = false;
    toast(L().tCalPattern);
  } else if (selected?.available) {
    await applyItem(selected);
  }
});
const doResetCalibration = act(async()=>{
  monitorOffsets={};
  const t = await api("calibration",{offsets:{}});
  setupTopology(t);
  toast(L().tAlignReset);
  scheduleLiveAlignSync();
});
$("align-reset").onclick = doResetCalibration;
$("cal-reset-btn").onclick = doResetCalibration;
const stage=$("stage");
stage.onpointerdown=e=>{
  if (e.button!==0 || !topology) return;
  if (alignMode) {
    const monEl = e.target.closest(".monitor");
    if (!monEl) return;
    const idx = Number(monEl.dataset.index);
    activeMonitor = idx;
    const id = (topology.raw_monitors || topology.monitors)[idx].id;
    const cur = monitorOffsets[id] || {dx:0, dy:0};
    dragging={kind:"align",id:e.pointerId,x:e.clientX,y:e.clientY,monId:id,startDx:cur.dx,startDy:cur.dy,display:geometry().display};
    updateAlignHint();
    stage.focus({preventScroll: true});
    stage.setPointerCapture(e.pointerId);stage.classList.add("drag");
    return;
  }
  if (!selected?.available) return;
  dragging={kind:"pan",id:e.pointerId,x:e.clientX,y:e.clientY,start:{...crop}};
  stage.setPointerCapture(e.pointerId);stage.classList.add("drag");
};
stage.onpointermove=e=>{
  if (dragging?.id!==e.pointerId) return;
  if (dragging.kind==="align") {
    // Drag the physical monitor frame over the fixed continuous wallpaper to match your desk layout.
    const dx = clip(Math.round(dragging.startDx + (e.clientX - dragging.x) / dragging.display), -800, 800);
    const dy = clip(Math.round(dragging.startDy + (e.clientY - dragging.y) / dragging.display), -800, 800);
    monitorOffsets[dragging.monId] = {dx, dy};
    recomputeTopologyFromOffsets();
    redraw();
    return;
  }
  const {display,w,h}=geometry(), dx=(w-topology.width)*display/2, dy=(h-topology.height)*display/2;
  crop.offset_x=dx>.001?clip(dragging.start.offset_x+(e.clientX-dragging.x)/dx,-1,1):0;
  crop.offset_y=dy>.001?clip(dragging.start.offset_y+(e.clientY-dragging.y)/dy,-1,1):0;
  redraw();
};
stage.onlostpointercapture=()=>{
  const kind = dragging?.kind;
  dragging=null;stage.classList.remove("drag");
  if (kind==="align") saveCalibration();
  else if (kind==="pan") saveCrop();
};
let wheelSave;
function flushWheelSave() {
  if (wheelSave) {clearTimeout(wheelSave);wheelSave=null;saveCrop();}
}
stage.addEventListener("wheel",e=>{
  if(!selected?.available)return;
  e.preventDefault();crop.zoom=clip(crop.zoom-Math.sign(e.deltaY)*.05,1,2.5);redraw();
  clearTimeout(wheelSave);
  wheelSave=setTimeout(flushWheelSave,160);
},{passive:false});
stage.onkeydown=e=>{
  if (alignMode && topology) {
    const step = e.shiftKey ? 1 : 4;
    const delta={ArrowLeft:[-step,0],ArrowRight:[step,0],ArrowUp:[0,-step],ArrowDown:[0,step]}[e.key];
    if (!delta) return;
    e.preventDefault();
    const id = (topology.raw_monitors || topology.monitors)[activeMonitor].id;
    const cur = monitorOffsets[id] || {dx:0, dy:0};
    monitorOffsets[id] = {dx: clip(cur.dx + delta[0], -800, 800), dy: clip(cur.dy + delta[1], -800, 800)};
    recomputeTopologyFromOffsets();
    redraw();
    saveCalibration();
    return;
  }
  const delta={ArrowLeft:[-.05,0],ArrowRight:[.05,0],ArrowUp:[0,-.05],ArrowDown:[0,.05]}[e.key];
  if (!delta||!selected?.available)return;
  e.preventDefault();crop.offset_x=clip(crop.offset_x+delta[0],-1,1);crop.offset_y=clip(crop.offset_y+delta[1],-1,1);
  redraw();saveCrop();
};
for(const key of weightKeys){
  const label=element("label","weight-name",L().categories[key]), output=element("output"), input=element("input");
  input.type="range";input.min=0;input.max=100;input.step=1;input.id="weight-"+key;label.htmlFor=input.id;
  input.oninput=()=>{output.value=input.value+"%";range(input);};label.append(output);$("weights").append(label,input);
}
$("lang-btn").onclick=()=>{
  lang = lang === "zh" ? "en" : "zh";
  localStorage.setItem("prismspan.lang", lang);
  applyLanguage();
};
$("settings").onclick=act(async()=>{
  const s=await api("settings");
  $("orientation").value=s.orientation || "auto";
  $("ppi-align").checked = s.ppi_align !== false;
  $("rotate").checked=s.rotate;$("startup").checked=s.startup;$("source").value=s.source;
  $("proxy").value=s.proxy || "";
  $("proxy-status").textContent = s.system_proxy ? L().proxySys(s.system_proxy) : L().proxyNone;
  for(const k of weightKeys){const el=$("weight-"+k);if(el){el.value=Math.round((s.weights[k]||0)*100);el.oninput();}}
  $("drawer").showModal();
});
$("drawer-close").onclick=()=>$("drawer").close();
$("drawer").onclick=e=>{if(e.target===$("drawer")){const b=$("drawer").getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)$("drawer").close();}};
$("settings-form").onsubmit=e=>{
  e.preventDefault(); act(async()=>{
    const weights={};for(const k of weightKeys)weights[k]=Number($("weight-"+k).value)/100;
    await api("settings",{orientation:$("orientation").value,ppi_align:$("ppi-align").checked,rotate:$("rotate").checked,source:$("source").value,startup:$("startup").checked,proxy:$("proxy").value.trim(),weights});
    setupTopology(await api("topology"));
    $("drawer").close();toast(L().tSaved);
    if (view === "daily") await loadView("daily");
  })();
};
$("cleanup").onclick=act(async()=>{await api("cleanup",{});toast(L().tCleaned);});
$("import-btn").onclick=()=>$("files").click();
$("empty-action").onclick=act(()=>(view==="favorites"||view==="applied")?loadView("daily"):view==="discover"?runSearch("",""):$("files").click());
async function upload(files){
  if(importing)return;importing=true;
  let last, count=0, error="";
  try {
    for(const file of files){
      try{
        if(file.size>96*1024*1024)throw Error("文件超过 96 MB");
        const r=await fetch("/api/import?name="+encodeURIComponent(file.name),{method:"POST",headers:{"X-PrismSpan":"1","Content-Type":"application/octet-stream"},body:file});
        const i=await r.json();if(!r.ok)throw Error(i.error);last=i.id;count++;
      }catch(e){error=e.message;}
    }
    if(count)await loadView("local",last);
    toast([count?"已导入 "+count+" 张图片":"",error].filter(Boolean).join(" · "));
  }finally{importing=false;$("files").value="";}
}
$("files").onchange=act(()=>upload([...$("files").files]));
let dragDepth=0;
const fileDrag=e=>Array.from(e.dataTransfer?.types||[]).includes("Files");
window.addEventListener("dragenter",e=>{if(fileDrag(e)){e.preventDefault();dragDepth++;$("drop").hidden=false;}});
window.addEventListener("dragleave",e=>{if(fileDrag(e)&&--dragDepth<=0){dragDepth=0;$("drop").hidden=true;}});
window.addEventListener("dragover",e=>{if(fileDrag(e)){e.preventDefault();e.dataTransfer.dropEffect="copy";}});
window.addEventListener("drop",e=>{e.preventDefault();dragDepth=0;$("drop").hidden=true;if(e.dataTransfer.files.length)act(upload)([...e.dataTransfer.files]);});
window.addEventListener("focus",act(async()=>{
  $("undo").disabled=!(await api("settings")).canUndo;
  const t=await api("topology");if(JSON.stringify(t)!==JSON.stringify(topology))setupTopology(t);
}));
document.querySelectorAll("#cat-chips .chip").forEach(btn => {
  btn.onclick = act(() => runSearch(btn.dataset.cat, $("search-input").value));
});
$("search-form").onsubmit = e => {
  e.preventDefault();
  act(() => runSearch(activeCat, $("search-input").value))();
};
$("load-more").onclick=act(()=>loadMore({silent:false}));
window.addEventListener("resize", () => {
  if (items.length && calcMasonryCols() !== masonryColCount) renderGrid();
});
window.addEventListener("scroll", () => {
  idlePrefetches = 0;
  checkScrollLoad();
  scheduleIdlePrefetch();
}, {passive: true});
window.addEventListener("pointerdown", () => { idlePrefetches = 0; scheduleIdlePrefetch(); }, {passive: true});
new IntersectionObserver(entries => {
  if (view === "discover" && entries.some(e => e.isIntersecting)) act(() => loadMore({silent: true}))();
}, {rootMargin: "1200px"}).observe($("more-wrap"));
applyLanguage();
act(async()=>{const [t,s]=await Promise.all([api("topology"),api("settings")]);setupTopology(t);$("undo").disabled=!s.canUndo;await loadView("daily");})();
