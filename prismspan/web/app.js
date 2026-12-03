const $ = id => document.getElementById(id);
const categories = {nature:"自然风光", pattern:"极简抽象", anime:"动漫插画", space:"星海宇宙", city:"城市建筑", art:"数字艺术", people:"人像摄影", general:"精选壁纸", local:"本地作品"};
const views = {daily:"今日精选", favorites:"我的收藏", local:"本地图库"};
const origins = {seed:"本地精选", local:"本地导入", wallhaven:"Wallhaven", wikimedia:"Wikimedia", nasa:"NASA"};
const weightKeys = ["nature","pattern","anime","space","city","art"];
const base = () => ({offset_x:0, offset_y:0, zoom:1});
const clip = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
let topology, items = [], selected, crop = base(), view = "daily", ticket = 0, frame = 0;
let dragging, pendingApply = false, busyRefresh = false, importing = false, toastTimer, date = "";
let activeLayer = 0, previousImage = "", saveQueue = Promise.resolve();
let alignMode = false, activeMonitor = 1, monitorOffsets = {};
let layoutMode = localStorage.getItem("prismspan.layout") === "masonry" ? "masonry" : "grid", busyMore = false;
let masonryCols = [], masonryHeights = [], masonryColCount = 0;
let idleTimer = null, idlePrefetches = 0, lastMoreAt = 0, activeCat = "", activeQuery = "";
let searchPage = 1, searchHasMore = true;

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
function toast(message) {
  $("toast").textContent = message;
  $("toast").classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("toast").classList.remove("show"), 3600);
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
function updateAlignHint() {
  const hasOffset = Object.values(monitorOffsets).some(o => o && (o.dx || o.dy));
  $("align-reset").hidden = !alignMode && !hasOffset;
  $("align-hint").hidden = !alignMode;
  if (!alignMode || !topology) return;
  const idx = clip(activeMonitor, 0, topology.monitors.length - 1);
  const m = topology.monitors[idx];
  const o = monitorOffsets[m.id] || {dx:0, dy:0};
  const sx = (o.dx >= 0 ? "+" : "") + o.dx, sy = (o.dy >= 0 ? "+" : "") + o.dy;
  $("align-hint").textContent = "屏幕 " + String(idx + 1).padStart(2, "0") + " · X " + sx + "px · Y " + sy + "px（拖动或方向键微调）";
  Array.from($("stage").children).forEach((el, i) => el.classList.toggle("active-monitor", i === idx));
}
function setAlignMode(on) {
  alignMode = on;
  $("mode-pan").classList.toggle("active", !on);
  $("mode-align").classList.toggle("active", on);
  $("stage").classList.toggle("align-mode", on);
  if (topology && activeMonitor >= topology.monitors.length) activeMonitor = topology.monitors.length - 1;
  updateAlignHint();
}
function saveCalibration() {
  const payload = {};
  for (const [k, v] of Object.entries(monitorOffsets)) {
    if (v && (v.dx || v.dy)) payload[k] = {dx: v.dx, dy: v.dy};
  }
  saveQueue = saveQueue.then(() => api("calibration", {offsets: payload})).catch(e => toast(e.message));
}
function setupTopology(top) {
  topology = top;
  monitorOffsets = {};
  for (const [k, v] of Object.entries(top.offsets || {})) monitorOffsets[k] = {dx: v.dx || 0, dy: v.dy || 0};
  $("display-status").textContent = top.monitors.length + " 台显示器已连接";
  $("display-status").classList.add("online");
  $("canvas-size").textContent = top.width + " × " + top.height;
  $("stage").replaceChildren(...top.monitors.map((m, i) => {
    const el = element("div", "monitor"), img = element("img");
    el.dataset.index = String(i);
    img.alt = ""; img.draggable = false;
    el.append(img, element("b", "", String(i + 1).padStart(2, "0")));
    el.title = "显示器 " + (i+1) + " · " + (m.right-m.left) + " × " + (m.bottom-m.top);
    return el;
  }));
  $("stage").tabIndex = 0;
  if (activeMonitor >= top.monitors.length) activeMonitor = Math.max(0, top.monitors.length - 1);
  updateAlignHint();
  showSelection();
}
function geometry() {
  const t = topology, fit = $("fit");
  const display = Math.min(fit.clientWidth/t.width, fit.clientHeight/t.height);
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
  t.monitors.forEach((m,i) => {
    const rect = stage.children[i], img = rect.firstChild, l = m.left-t.left, top = m.top-t.top;
    Object.assign(rect.style,{left:l*d+"px",top:top*d+"px",width:(m.right-m.left)*d+"px",height:(m.bottom-m.top)*d+"px"});
    Object.assign(img.style,{width:w*d+"px",height:h*d+"px",left:(x-l)*d+"px",top:(y-top)*d+"px"});
  });
  const ratio = 1/scale, grade = ratio>=1 ? "ultra" : ratio>=.85 ? "good" : "warning";
  $("quality").className = "quality " + grade;
  $("quality").textContent = selected ? ratio.toFixed(2) + "× · " + ({ultra:"原生极清",good:"高清",warning:"低于原生"})[grade] : "待检测";
  $("quality").title = grade==="warning" ? "低于原生分辨率，可能发糊" : "源图像素 / 屏幕像素";
  $("zoom-value").value = crop.zoom.toFixed(2) + "×";
  $("zoom").value = crop.zoom; range($("zoom"));
}
function redraw() { if (!frame) frame = requestAnimationFrame(draw); }
new ResizeObserver(redraw).observe($("fit"));
function showSelection() {
  const i = selected, available = Boolean(i?.available);
  $("title").textContent = i?.title || "未选择作品"; $("title").title = i?.title || "";
  $("category").textContent = i ? categories[i.category] : "作品";
  $("origin").textContent = i ? origins[i.origin] : "";
  $("dimensions").textContent = i ? i.width + " × " + i.height + " px" : "";
  $("apply").disabled = !available || !topology || pendingApply;
  $("favorite").disabled = !i;
  $("reset").disabled = $("zoom").disabled = !available;
  toggled($("favorite"), Boolean(i?.favorite));
  $("favorite").title = i?.favorite ? "取消收藏" : "收藏当前构图";
  $("favorite").setAttribute("aria-label", $("favorite").title);
  const thumbUrl = available ? "/api/thumbnail/" + i.id : "";
  const fullUrl = available ? "/api/image/" + i.id : "";
  for (const img of $("stage").querySelectorAll("img")) {
    if (available) {
      if (img.dataset.loadedId !== i.id) {
        img.src = thumbUrl;
        const hi = new Image();
        hi.onload = () => { if (selected?.id === i.id) { img.src = fullUrl; img.dataset.loadedId = i.id; } };
        hi.src = fullUrl;
      }
    } else {
      img.removeAttribute("src");
      delete img.dataset.loadedId;
    }
    img.hidden = !available;
  }
  $("stage-empty").hidden = available;
  $("stage-empty").textContent = i ? "原图已移动或删除" : "尚未选择作品";
  ambient(thumbUrl); redraw();
}
function select(item) {
  flushWheelSave();
  const prevId = selected?.id;
  selected = item; crop = {...base(), ...item?.crop};
  showSelection();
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
function cardButton(label, glyph, fn) {
  const b = element("button","card-button"); b.title = label; b.setAttribute("aria-label",label);
  b.append(icon(glyph)); b.onclick = act(fn); return b;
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
function setLayout(mode) {
  const next = mode === "masonry" ? "masonry" : "grid";
  const changed = next !== layoutMode;
  layoutMode = next;
  localStorage.setItem("prismspan.layout", layoutMode);
  $("layout-grid").classList.toggle("active", layoutMode === "grid");
  $("layout-masonry").classList.toggle("active", layoutMode === "masonry");
  $("gallery").classList.toggle("masonry", layoutMode === "masonry");
  $("more-wrap").hidden = view !== "daily" || items.length === 0;
  if (changed && items.length) renderGrid();
}
function buildTile(i) {
  const current = selected?.id===i.id;
  const tile = element("article","tile"+(current?" selected":""));
  tile.dataset.id = i.id;
  const btn = element("button","tile-main"), art = element("div","art");
  if (i.width && i.height) art.style.setProperty("--ratio", String(clip(i.width / i.height, 0.72, 2.2)));
  btn.setAttribute("aria-label",i.title); btn.setAttribute("aria-pressed",String(current));
  if (i.available) {
    const img = element("img"); img.loading = "lazy"; img.decoding = "async"; img.alt = ""; img.src = "/api/thumbnail/" + i.id;
    art.append(img);
  } else { art.classList.add("unavailable"); art.textContent = "原图缺失"; }
  const res = Math.max(i.width,i.height);
  const badge=res>=10000?Math.floor(res/1000)+"K":res>=7680?"8K":res>=6000?"6K":res>=4608?"5K":res>=3840?"4K":res+"px";
  art.append(element("span","res", badge),element("span","card-tag",categories[i.category]||"精选"));
  if (current) { const tick = element("span","selected-tick"); tick.append(icon("check")); art.append(tick); }
  btn.append(art);
  btn.title = i.available ? i.width + " × " + i.height + " · 双击直接上屏" : i.title;
  btn.onclick = () => select(i);
  btn.ondblclick = act(() => applyItem(i));
  tile.append(btn);
  const quick = element("div","quick");
  if (i.available) quick.append(cardButton("直接上屏","monitor-up",()=>applyItem(i)));
  const heart = cardButton(i.favorite?"取消收藏":"收藏","heart",()=>favorite(i));
  toggled(heart,i.favorite); quick.append(heart);
  if (view==="daily") quick.append(cardButton("不再推荐","x",async()=>{
    await api("dismiss",{id:i.id}); await loadView(view); toast("已从精选中隐藏");
  }));
  tile.append(quick); return tile;
}
async function loadMore(opts = {}) {
  const silent = Boolean(opts.silent);
  const inSearch = Boolean(activeCat || activeQuery);
  if (busyMore || busyRefresh || view !== "daily" || items.length >= 160) return false;
  if (inSearch && !searchHasMore) return false;
  if (silent && Date.now() - lastMoreAt < 2000) return false;
  busyMore = true;
  lastMoreAt = Date.now();
  $("load-more").disabled = true;
  $("load-more").textContent = "正在加载更多…";
  try {
    const data = inSearch
      ? await api("search", {q: activeQuery, category: activeCat, page: ++searchPage})
      : await api("more", {});
    if (inSearch) searchHasMore = Boolean(data.has_more);
    const existing = new Set(items.map(i => i.id));
    const fresh = (data.items || []).filter(i => !existing.has(i.id));
    if (fresh.length) {
      items = [...items, ...fresh];
      $("count").textContent = items.length;
      if (layoutMode === "masonry" && masonryCols.length) {
        appendMasonryItems(fresh);
      } else {
        const frag = document.createDocumentFragment();
        for (const item of fresh) frag.append(buildTile(item));
        $("gallery").append(frag);
      }
      for (const item of fresh) {
        if (item.available) { const pre = new Image(); pre.src = "/api/thumbnail/" + item.id; }
      }
      if (!silent) toast("已追加 " + fresh.length + " 张新精选");
      return true;
    } else {
      if (inSearch) searchHasMore = false;
      if (!silent) toast(data.notice || "暂时没有更多新作品");
    }
    return false;
  } finally {
    busyMore = false;
    $("load-more").disabled = false;
    $("load-more").textContent = (items.length >= 160 || (inSearch && !searchHasMore)) ? "已加载全部结果" : "加载更多精选";
  }
}
function remainingScrollPx() {
  return document.documentElement.scrollHeight - (window.scrollY + window.innerHeight);
}
function checkScrollLoad() {
  if (view !== "daily" || items.length === 0 || items.length >= 120) return;
  if (remainingScrollPx() < 1200) act(() => loadMore({silent: true}))();
}
function scheduleIdlePrefetch() {
  clearTimeout(idleTimer);
  if (view !== "daily" || items.length === 0 || items.length >= 120) return;
  idleTimer = setTimeout(async () => {
    if (document.hidden || view !== "daily" || idlePrefetches >= 3 || remainingScrollPx() > 3600) return;
    idlePrefetches++;
    const ok = await loadMore({silent: true}).catch(() => false);
    if (ok && idlePrefetches < 3 && remainingScrollPx() < 3000) scheduleIdlePrefetch();
  }, 1800);
}
function renderGrid() {
  $("count").textContent = items.length;
  const gallery = $("gallery");
  gallery.classList.toggle("masonry", layoutMode === "masonry");
  if (layoutMode === "masonry") {
    masonryColCount = calcMasonryCols();
    masonryCols = Array.from({length: masonryColCount}, () => element("div", "masonry-col"));
    masonryHeights = new Array(masonryColCount).fill(0);
    gallery.replaceChildren(...masonryCols);
    appendMasonryItems(items);
  } else {
    masonryCols = [];
    masonryHeights = [];
    masonryColCount = 0;
    gallery.replaceChildren(...items.map(buildTile));
  }
  $("empty").hidden = items.length!==0;
  $("more-wrap").hidden = view !== "daily" || items.length === 0;
  $("empty").querySelector("h3").textContent = {daily:"暂无匹配当前画布的精选",favorites:"还没有收藏的构图",local:"本地图库为空"}[view];
  $("empty-action").textContent = view==="favorites" ? "查看今日精选" : "导入本地图片";
}
async function runSearch(cat = activeCat, q = activeQuery) {
  activeCat = cat;
  activeQuery = (q || "").trim();
  searchPage = 1;
  searchHasMore = true;
  idlePrefetches = 0;
  document.querySelectorAll("#cat-chips .chip").forEach(c => c.classList.toggle("active", c.dataset.cat === activeCat));
  $("search-input").value = activeQuery;
  if (!activeCat && !activeQuery) return loadView("daily");
  const n = ++ticket;
  $("gallery-loading").hidden = false;
  $("empty").hidden = true;
  try {
    const data = await api("search", {q: activeQuery, category: activeCat, page: 1});
    if (n !== ticket) return;
    view = "daily";
    items = data.items || [];
    searchHasMore = Boolean(data.has_more);
    $("gallery-title").textContent = activeQuery ? "搜索 · " + activeQuery : categories[activeCat] || "今日精选";
    renderGrid();
    $("more-wrap").hidden = items.length === 0 || !searchHasMore;
    $("load-more").textContent = "加载更多结果";
    if (items.length) select(items[0]);
    if (data.notice) toast(data.notice);
    scheduleIdlePrefetch();
  } finally {
    if (n === ticket) $("gallery-loading").hidden = true;
  }
}
async function loadView(next, preferred=null, refresh=false) {
  const n = ++ticket, oldId = selected?.id;
  activeCat = ""; activeQuery = "";
  document.querySelectorAll("#cat-chips .chip").forEach(c => c.classList.toggle("active", c.dataset.cat === ""));
  if ($("search-input")) $("search-input").value = "";
  $("discover-bar").hidden = next !== "daily";
  if (items.length === 0 || refresh) $("gallery-loading").hidden = false;
  flushWheelSave();
  await saveQueue;
  try {
    const data = await api(refresh?"refresh":next,refresh?{}:undefined);
    if (n!==ticket) return;
    view=next; items=data.items; date=data.date || "";
    document.querySelectorAll(".tab").forEach((b,i)=>{
      b.classList.toggle("active",b.dataset.view===view);
      if (b.dataset.view===view) { b.setAttribute("aria-current","page"); document.querySelector("nav").style.setProperty("--tab",i); }
      else b.removeAttribute("aria-current");
    });
    $("gallery-title").textContent=views[view]; $("gallery-date").textContent=date.replaceAll("-"," / ");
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
document.querySelectorAll(".tab").forEach(b=>b.onclick = act(()=>loadView(b.dataset.view)));
$("refresh").onclick = act(async()=>{
  if (busyRefresh) return;
  busyRefresh=true; $("refresh").disabled=true; $("refresh").classList.add("spinning");
  try { await loadView("daily",null,true); } finally { busyRefresh=false; $("refresh").disabled=false; $("refresh").classList.remove("spinning"); }
});
$("favorite").onclick = act(()=>favorite(selected));
async function applyItem(item) {
  if (!item?.available || !topology || pendingApply) return;
  if (selected?.id !== item.id) select(item);
  pendingApply=true; $("apply").disabled=true; $("apply").lastElementChild.textContent="正在上屏";
  toast("正在准备原图并上屏：" + item.title + "…");
  try {
    await api("apply",{id:item.id,crop:{...crop},monitors:topology.monitors});
    $("undo").disabled=false; toast("已应用到 "+topology.monitors.length+" 台显示器：" + item.title);
  } catch(e) { setupTopology(await api("topology")); throw e; }
  finally { pendingApply=false; $("apply").lastElementChild.textContent="一键上屏"; showSelection(); }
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
$("align-reset").onclick=act(async()=>{
  monitorOffsets={};
  const t = await api("calibration",{offsets:{}});
  setupTopology(t);
  toast("已重置屏幕位置校准");
});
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
  const label=element("label","weight-name",categories[key]), output=element("output"), input=element("input");
  input.type="range";input.min=0;input.max=100;input.step=1;input.id="weight-"+key;label.htmlFor=input.id;
  input.oninput=()=>{output.value=input.value+"%";range(input);};label.append(output);$("weights").append(label,input);
}
$("settings").onclick=act(async()=>{
  const s=await api("settings");
  $("orientation").value=s.orientation || "auto";
  $("rotate").checked=s.rotate;$("startup").checked=s.startup;$("source").value=s.source;
  $("proxy").value=s.proxy || "";
  $("proxy-status").textContent = s.system_proxy ? "已检测到系统代理：" + s.system_proxy + "（留空会自动使用）" : "未检测到系统代理（留空为直连）";
  for(const k of weightKeys){const el=$("weight-"+k);if(el){el.value=Math.round((s.weights[k]||0)*100);el.oninput();}}
  $("drawer").showModal();
});
$("drawer-close").onclick=()=>$("drawer").close();
$("drawer").onclick=e=>{if(e.target===$("drawer")){const b=$("drawer").getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)$("drawer").close();}};
$("settings-form").onsubmit=e=>{
  e.preventDefault(); act(async()=>{
    const weights={};for(const k of weightKeys)weights[k]=Number($("weight-"+k).value)/100;
    await api("settings",{orientation:$("orientation").value,rotate:$("rotate").checked,source:$("source").value,startup:$("startup").checked,proxy:$("proxy").value.trim(),weights});
    $("drawer").close();toast("设置已保存");
    if (view === "daily") await loadView("daily");
  })();
};
$("cleanup").onclick=act(async()=>{await api("cleanup",{});toast("缓存已清理，收藏与本地原图已保留");});
$("import-btn").onclick=()=>$("files").click();
$("empty-action").onclick=act(()=>view==="favorites"?loadView("daily"):$("files").click());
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
$("layout-grid").onclick=()=>setLayout("grid");
$("layout-masonry").onclick=()=>setLayout("masonry");
$("load-more").onclick=act(()=>loadMore({silent:false}));
window.addEventListener("resize", () => {
  if (layoutMode === "masonry" && items.length && calcMasonryCols() !== masonryColCount) renderGrid();
});
window.addEventListener("scroll", () => {
  idlePrefetches = 0;
  checkScrollLoad();
  scheduleIdlePrefetch();
}, {passive: true});
window.addEventListener("pointerdown", () => { idlePrefetches = 0; scheduleIdlePrefetch(); }, {passive: true});
new IntersectionObserver(entries => {
  if (view === "daily" && entries.some(e => e.isIntersecting)) act(() => loadMore({silent: true}))();
}, {rootMargin: "1200px"}).observe($("more-wrap"));
setLayout(layoutMode);
act(async()=>{const [t,s]=await Promise.all([api("topology"),api("settings")]);setupTopology(t);$("undo").disabled=!s.canUndo;await loadView("daily");scheduleIdlePrefetch();})();
