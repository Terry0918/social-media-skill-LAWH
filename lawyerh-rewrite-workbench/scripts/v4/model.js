/* 改写对比工作台 v4 · model.js — 数据模型、列配置、句/段/块/整段记录读取。
   模板固定；数据由单独的数据文件提供：window.BOARD_DATA = {...}。 */
const DATA = window.BOARD_DATA;
if (!DATA || !DATA.cards || !DATA.models) throw new Error('BOARD_DATA 未加载：请确认数据文件与页面在同一目录');
const VERSION_TAG = DATA.versionTag || 'v4';
const MKEYS = DATA.modelOrder;                       // 5 个模型键：claude / dsh_direct / dsh_cheap / wb / zcode
const GENRE_KEYS = Object.keys(DATA.genres);          // ['gzh','lv','sv']
const ALLCOLS = DATA.allCols;                         // 15 个（体裁|模型）列标识
const DEFAULT_SHOW = DATA.defaultCols.slice();        // 默认 6 列（业主序）
const STORE = Object.assign({}, DATA.storage || {});
const BOARD_ID = String(DATA.boardId || DATA.date || 'board').replace(/\D/g, '') || 'board';
const RKEY = STORE.reviewKey || ('wh' + BOARD_ID + '_v4_review');
const BKEY = STORE.basketKey || ('wh' + BOARD_ID + '_v4_basket');
const LEGACY_RKEYS = Array.isArray(STORE.legacyReviewKeys) ? STORE.legacyReviewKeys : [];
const LEGACY_BKEYS = Array.isArray(STORE.legacyBasketKeys) ? STORE.legacyBasketKeys : [];
const REVIEW_FILE = STORE.reviewFile || ('review_' + BOARD_ID + '_' + (DATA.versionTag || 'v4') + '.json');
const SCHEMA = 'lawyerh-rewrite-feedback-v5';
const RATINGS = { 5: '很好', 4: '较好', 3: '一般', 2: '不好', 1: '差' };
const RKEYS = ['5', '4', '3', '2', '1'];
const TAGSET = ['很自然', '有画面', '金句', '像律师说话', 'AI 味重', '太绕', '太散', '要删', '事实待核'];
const COLORS = { claude: 'var(--cl)', dsh_direct: 'var(--dd)', dsh_cheap: 'var(--dc)', wb: 'var(--wb)', zcode: 'var(--zc)', m0: 'var(--c5)', m1: 'var(--c6)', m2: 'var(--c7)', m3: 'var(--c8)' };
const BLOCK_LABEL = { h1: '标题', h2: '小标题', quote: '引句', em: '强调句' };
const MID = {};
MKEYS.forEach(k => { MID[k] = { name: DATA.models[k].tag, short: DATA.models[k].short || k }; });
const state = {
  topic: DATA.defaultTopic || Object.keys(DATA.topics)[0] || 'A',
  genre: DATA.defaultGenre || Object.keys(DATA.genres)[0] || 'gzh',
  view: DATA.defaultView || 'board',
  wbDraft: true, wbDiff: false, wbOnlyUnrated: false, curRow: 0,
  colDrag: null
};
let ledgerCollapsed = (window.innerWidth <= 760);

function esc(s){ return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function toast(msg){ const t = document.getElementById('toast'); t.textContent = msg; t.classList.add('show'); clearTimeout(toast._tm); toast._tm = setTimeout(() => t.classList.remove('show'), 1600); }
function pad2(n){ return (n < 10 ? '0' : '') + n; }
function iso8(){ const d = new Date(); const off = -d.getTimezoneOffset(); const s = new Date(d.getTime() + off * 60000).toISOString().slice(0, 19); const sg = off >= 0 ? '+' : '-'; return s + sg + pad2(Math.floor(Math.abs(off) / 60)) + ':' + pad2(Math.abs(off) % 60); }
function saveJSON(key, val){ try { localStorage.setItem(key, JSON.stringify(val)); return true; } catch(e) { toast('本地保存失败（存储可能已满），请先导出备份'); return false; } }
function download(text, filename, mime){
  const blob = new Blob([text], { type: mime });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = filename;
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}
function fallbackCopy(text, cb){
  try {
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', '');
    ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0;font-size:12px;';
    document.body.appendChild(ta);
    ta.focus(); ta.select();
    try { ta.setSelectionRange(0, ta.value.length); } catch(e){}
    let ok = false;
    try { ok = document.execCommand('copy'); } catch(e) { ok = false; }
    document.body.removeChild(ta);
    if (ok) cb(); else toast('复制失败，请长按/手动选择复制');
  } catch(e) { toast('复制失败：' + (e && e.message ? e.message : e)); }
}
function copyText(text, okMsg){
  const ok = () => toast(okMsg || '已复制');
  const fb = () => fallbackCopy(text, ok);
  if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
    try { navigator.clipboard.writeText(text).then(ok).catch(fb); } catch(e) { fb(); }
  } else fb();
}
function norm(s){ return String(s).replace(/[\s，。、！？；：""''（）()《》—…·,\.!?;:"'\-]/g, '').toLowerCase(); }
function bigrams(s){ const m = new Map(); for (let i = 0; i < s.length - 1; i++) { const g = s.slice(i, i + 2); m.set(g, (m.get(g) || 0) + 1); } return m; }
function sim(a, b){ if (!a || !b) return 0; if (a === b) return 1; const A = bigrams(a), B = bigrams(b); let inter = 0, ta = 0, tb = 0; A.forEach((v, k) => { ta += v; const w = B.get(k) || 0; if (w) inter += Math.min(v, w); }); B.forEach(v => { tb += v; }); return ta && tb ? (2 * inter) / (ta + tb) : 0; }
function splitSents(text){
  const close = '」』”’）)\'"';
  const out = []; let cur = '';
  for (let i = 0; i < text.length; i++) {
    cur += text[i];
    if ('。！？!?'.includes(text[i])) {
      let j = i + 1;
      while (j < text.length && close.includes(text[j])) { cur += text[j]; i = j; j++; }
      out.push(cur.trim()); cur = '';
    }
  }
  if (cur.trim()) out.push(cur.trim());
  return out.filter(Boolean);
}

/* ---------- review store (schema v5) ---------- */
function defaultColumnOrder(){ const first = DEFAULT_SHOW.slice(); ALLCOLS.forEach(id => { if (first.indexOf(id) < 0) first.push(id); }); return first.map(id => id.split('|')); }
function defaultReview(){ return { schema: SCHEMA, cards: {}, stars: [], columnOrder: defaultColumnOrder(), showCols: DEFAULT_SHOW.slice() }; }
let review = defaultReview();

function normalizeCards(cards){
  const out = {};
  Object.keys(cards || {}).forEach(k => {
    if (!DATA.cards[k]) return;
    const src = cards[k] || {};
    const dst = out[k] = { draftBase: MKEYS.indexOf(src.draftBase) >= 0 ? src.draftBase : MKEYS[0] };
    MKEYS.forEach(m => {
      const s = (src[m] && typeof src[m] === 'object') ? src[m] : {};
      const rm = dst[m] = { sentence: {}, para: {}, block: {}, whole: {} };
      ['sentence', 'para', 'whole'].forEach(f => {
        const map = s[f];
        if (map && typeof map === 'object') Object.keys(map).forEach(kk => {
          if (map[kk] && typeof map[kk] === 'object') { const rec = Object.assign({}, map[kk]); delete rec.original; rm[f][kk] = rec; }
        });
      });
      if (s.block && typeof s.block === 'object') Object.keys(s.block).forEach(bk => {
        const rec = s.block[bk]; if (!rec || typeof rec !== 'object') return;
        const c = Object.assign({}, rec); delete c.original;
        if (/^\d+$/.test(bk)) { if (!rm.para[bk]) rm.para[bk] = c; }                       // v4 段评 block['0'] → para['0']
        else if (/^(h1|h2:\d+|quote:\d+|em:\d+)$/.test(bk)) rm.block[bk] = c;             // v5 标题/小标题/引句/强调句
      });
    });
  });
  return out;
}

function validStarId(s){ const a = String(s || '').split('|'); return a.length === 3 && !!DATA.topics[a[0]] && !!DATA.genres[a[1]] && MKEYS.indexOf(a[2]) >= 0; }
function applyColMeta(src){
  const ord = [];
  (src.columnOrder || []).forEach(p => { const id = Array.isArray(p) ? p[0] + '|' + p[1] : String(p); if (ALLCOLS.indexOf(id) >= 0 && ord.indexOf(id) < 0) ord.push(id); });
  ALLCOLS.forEach(id => { if (ord.indexOf(id) < 0) ord.push(id); });
  review.columnOrder = ord.map(id => id.split('|'));
  const show = [];
  (src.showCols || []).forEach(x => { const id = Array.isArray(x) ? x[0] + '|' + x[1] : String(x); if (ALLCOLS.indexOf(id) >= 0 && show.indexOf(id) < 0) show.push(id); });
  review.showCols = show.length ? show : DEFAULT_SHOW.slice();
}
(function loadLocalReview(){
  let raw = null, fromLegacy = false;
  try { raw = JSON.parse(localStorage.getItem(RKEY) || 'null'); } catch(e) { raw = null; }
  if (!raw) {
    for (const key of LEGACY_RKEYS) {
      try { const old = JSON.parse(localStorage.getItem(key) || 'null'); if (old && old.cards) { raw = old; fromLegacy = true; break; } } catch(e) {}
    }
  }
  if (raw && raw.cards) {
    review = defaultReview();
    review.cards = normalizeCards(raw.cards);
    if (Array.isArray(raw.stars)) review.stars = raw.stars.filter(validStarId);
    if (raw.columnOrder || raw.showCols) applyColMeta(raw);
    if (typeof raw.ledgerCollapsed === 'boolean') ledgerCollapsed = raw.ledgerCollapsed;
    // First run after an older build: copy the legacy record into this build's key (legacy key is never modified).
    if (fromLegacy) { try { saveJSON(RKEY, reviewSnap(true)); } catch(e) {} }
  }
})();

/* 旧版候选句键（如 v3）在首次打开时并入当前篮子；不改写旧键。 */
(function migrateLegacyBasket(){
  try {
    if (localStorage.getItem(BKEY)) return;
    for (const key of LEGACY_BKEYS) {
      const old = JSON.parse(localStorage.getItem(key) || 'null');
      if (Array.isArray(old) && old.length) { localStorage.setItem(BKEY, JSON.stringify(old)); return; }
    }
  } catch(e) {}
})();

function rcard(k){
  let c = review.cards[k];
  if (!c) c = review.cards[k] = { draftBase: MKEYS[0] };
  if (!c.draftBase || MKEYS.indexOf(c.draftBase) < 0) c.draftBase = MKEYS[0];
  MKEYS.forEach(m => {
    if (!c[m] || typeof c[m] !== 'object') c[m] = {};
    const rm = c[m];
    ['sentence', 'para', 'block', 'whole'].forEach(f => { if (!rm[f] || typeof rm[f] !== 'object') rm[f] = {}; });
  });
  return c;
}
function rmodel(k, m){ return rcard(k)[m]; }
function rmOf(k, m){ const c = review.cards[k]; return (c && c[m] && typeof c[m] === 'object') ? c[m] : null; }
function sRec(k, m, p, s){ return rmodel(k, m).sentence[p + '-' + s] || null; }
function paraRec(k, m, p){ return rmodel(k, m).para[String(p)] || null; }
function blockRec(k, m, key){ return rmodel(k, m).block[key] || null; }
function wholeRec(k, m, p){ return rmodel(k, m).whole[String(p)] || null; }
function sRecR(k, m, p, s){ const rm = rmOf(k, m); return (rm && rm.sentence && rm.sentence[p + '-' + s]) || null; }
function paraRecR(k, m, p){ const rm = rmOf(k, m); return (rm && rm.para && rm.para[String(p)]) || null; }
function blockRecR(k, m, key){ const rm = rmOf(k, m); return (rm && rm.block && rm.block[key]) || null; }
function wholeRecR(k, m, p){ const rm = rmOf(k, m); return (rm && rm.whole && rm.whole[String(p)]) || null; }

function saveSRec(k, m, p, s, rec){
  if (rec && (rec.rating || (rec.edited && rec.edited.trim()) || rec.note || rec.starred || (rec.tags && rec.tags.length))) rmodel(k, m).sentence[p + '-' + s] = rec;
  else delete rmodel(k, m).sentence[p + '-' + s];
  persistReview();
}
function saveParaRec(k, m, p, rec){
  if (rec && (rec.rating || rec.note || (rec.tags && rec.tags.length))) rmodel(k, m).para[String(p)] = rec;
  else delete rmodel(k, m).para[String(p)];
  persistReview();
}
function saveBlockRec(k, m, key, rec){
  if (rec && (rec.rating || rec.note || (rec.tags && rec.tags.length))) rmodel(k, m).block[key] = rec;
  else delete rmodel(k, m).block[key];
  persistReview();
}
function saveWholeRec(k, m, p, rec){
  if (rec && ((rec.edited && rec.edited.trim()) || rec.rating || rec.note)) rmodel(k, m).whole[String(p)] = rec;
  else delete rmodel(k, m).whole[String(p)];
  persistReview();
}

/* ---------- columns / board helpers ---------- */
function visibleCols(){
  const show = new Set(review.showCols);
  const out = [];
  review.columnOrder.forEach(p => { const id = p[0] + '|' + p[1]; if (show.has(id)) out.push(id); });
  return out;
}
function colOrderIds(){ return review.columnOrder.map(p => p[0] + '|' + p[1]); }
function setColOrder(ids){ review.columnOrder = ids.map(id => id.split('|')); }
function orderWithFirst(first){
  const ord = first.slice();
  colOrderIds().forEach(id => { if (ord.indexOf(id) < 0) ord.push(id); });
  ALLCOLS.forEach(id => { if (ord.indexOf(id) < 0) ord.push(id); });
  return ord.map(id => id.split('|'));
}
function isStarred(topic, g, m){ return review.stars.indexOf(topic + '|' + g + '|' + m) >= 0; }
function toggleStar(topic, g, m){
  const id = topic + '|' + g + '|' + m; const i = review.stars.indexOf(id);
  if (i >= 0) review.stars.splice(i, 1); else review.stars.push(id);
  persistReview(); rerenderKeepScroll();
  toast(i >= 0 ? '已取消星标' : '★ 已选定最终版：' + DATA.genres[g] + ' · ' + MID[m].short);
}
function moveCol(id, dir){
  const ids = colOrderIds(); const i = ids.indexOf(id); if (i < 0) return;
  const j = i + dir; if (j < 0 || j >= ids.length) return;
  const t = ids[i]; ids[i] = ids[j]; ids[j] = t;
  setColOrder(ids); persistReview(); render();
}
function attachColDrag(el, id){
  el.addEventListener('dragstart', ev => {
    state.colDrag = id;
    try { ev.dataTransfer.effectAllowed = 'move'; ev.dataTransfer.setData('text/plain', id); } catch(e){}
    el.classList.add('dragging');
  });
  el.addEventListener('dragend', () => { state.colDrag = null; el.classList.remove('dragging'); document.querySelectorAll('.drop-before,.drop-after').forEach(x => x.classList.remove('drop-before', 'drop-after')); });
  el.addEventListener('dragover', ev => {
    if (!state.colDrag || state.colDrag === id) return;
    ev.preventDefault();
    try { ev.dataTransfer.dropEffect = 'move'; } catch(e){}
    const r = el.getBoundingClientRect(); const after = (ev.clientX - r.left) > r.width / 2;
    el.classList.toggle('drop-after', after); el.classList.toggle('drop-before', !after);
  });
  el.addEventListener('dragleave', () => { el.classList.remove('drop-before', 'drop-after'); });
  el.addEventListener('drop', ev => {
    ev.preventDefault();
    let dragId = state.colDrag;
    try { if (!dragId && ev.dataTransfer) dragId = ev.dataTransfer.getData('text/plain'); } catch(e){}
    const r = el.getBoundingClientRect(); const after = (ev.clientX - r.left) > r.width / 2;
    el.classList.remove('drop-before', 'drop-after');
    if (!dragId || dragId === id || ALLCOLS.indexOf(dragId) < 0) return;
    const ids = colOrderIds().filter(x => x !== dragId);
    const j = ids.indexOf(id); if (j < 0) return;
    ids.splice(after ? j + 1 : j, 0, dragId);
    setColOrder(ids); state.colDrag = null; persistReview(); render();
    toast('列顺序已更新');
  });
}

/* ---------- data helpers ---------- */
const _sents = {}, _split = {};
function splitBlocks(k, m){
  const ck = k + '|' + m;
  if (_split[ck]) return _split[ck];
  const doc = DATA.cards[k][m];
  const out = [{ type: 'h1', key: 'h1', text: doc.title }];
  let p = -1, h = 0, q = 0, e = 0;
  (doc.blocks || []).forEach(b => {
    if (b.h !== undefined) { out.push({ type: 'h2', key: 'h2:' + (h++), text: b.h }); return; }
    if (b.q !== undefined) { out.push({ type: 'quote', key: 'quote:' + (q++), text: b.q }); return; }
    if (b.em !== undefined) { out.push({ type: 'em', key: 'em:' + (e++), text: b.em }); return; }
    if (b.p !== undefined) { p++; out.push({ type: 'p', key: String(p), text: b.p }); }
  });
  _split[ck] = out;
  return out;
}
function blockOrigOf(k, m, key){
  const arr = splitBlocks(k, m);
  for (let i = 0; i < arr.length; i++) if (arr[i].key === key) return arr[i].text;
  return undefined;
}
function parasOf(k, model){ return DATA.cards[k][model].blocks.filter(b => b.p !== undefined).map(b => b.p); }
function sentsOf(k, model){
  const ck = k + '|' + model;
  if (!_sents[ck]) _sents[ck] = parasOf(k, model).map(p => splitSents(p));
  return _sents[ck];
}
function editCount(k, model){
  const rm = rmOf(k, model); if (!rm) return 0;
  let n = 0;
  Object.keys(rm.sentence || {}).forEach(sk => { const rec = rm.sentence[sk]; const a = sk.split('-'); const orig = (sentsOf(k, model)[+a[0]] || [])[+a[1]]; if (rec.edited && rec.edited.trim() && rec.edited.trim() !== orig) n++; });
  Object.keys(rm.whole || {}).forEach(pk => { const rec = rm.whole[pk]; const orig = parasOf(k, model)[+pk]; if (rec.edited && rec.edited.trim() && rec.edited.trim() !== orig) n++; });
  return n;
}
function countRecs(k, model){
  const rm = rmOf(k, model);
  if (!rm) return { para: 0, block: 0, whole: 0, edits: 0 };
  return { para: Object.keys(rm.para || {}).length, block: Object.keys(rm.block || {}).length, whole: Object.keys(rm.whole || {}).length, edits: editCount(k, model) };
}

/* ---------- ledger column ---------- */
