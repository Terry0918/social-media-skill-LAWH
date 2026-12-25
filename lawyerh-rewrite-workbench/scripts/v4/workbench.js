/* 改写对比工作台 v4 · workbench.js — 视图渲染与交互（看板 / 工作台 / 总览、浮窗、列区滚动）。 */
/* ---------- hover card ---------- */
function hideHoverCard(){ clearTimeout(hoverTimer); const hc = document.getElementById('hoverCard'); if (hc) hc.hidden = true; }
function scheduleHideHover(){ clearTimeout(hoverTimer); hoverTimer = setTimeout(() => { const hc = document.getElementById('hoverCard'); if (hc && hc.matches(':hover')) return; hideHoverCard(); }, 260); }
function showHoverCard(anchor, html){
  const hc = document.getElementById('hoverCard'); if (!hc) return;
  hc.innerHTML = html; hc.hidden = false;
  const r = anchor.getBoundingClientRect(); const vw = window.innerWidth, vh = window.innerHeight;
  const cw = hc.offsetWidth, ch = hc.offsetHeight;
  let left = Math.min(Math.max(8, r.left), Math.max(8, vw - cw - 8));
  let top = r.bottom + 8;
  if (top + ch > vh - 8) top = r.top - ch - 8;
  if (top < 8) top = Math.max(8, vh - ch - 8);
  hc.style.left = left + 'px'; hc.style.top = top + 'px';
  clearTimeout(hoverTimer);
}
function fmtTime(ts){ return String(ts || '').replace('T', ' ').replace(/\+\d\d:\d\d$/, ''); }
function sentHoverHtml(k, model, p, si, orig){
  const rec = sRec(k, model, p, si) || {};
  const ed = rec.edited && rec.edited.trim() && rec.edited.trim() !== orig ? rec.edited.trim() : '';
  let h = '';
  if (ed) {
    h += '<div class="hc-row"><span class="hc-k">改后句</span><span class="hc-v hc-new">' + esc(ed) + '</span></div>';
    h += '<div class="hc-row"><span class="hc-k">原句</span><span class="hc-v hc-old">' + esc(orig) + '</span></div>';
  } else {
    h += '<div class="hc-tip">单击逐句精校 · 段尾「→ 整段」可整段改写 · Alt+单击加入/移出候选句</div>';
  }
  if (rec.rating) h += '<div class="hc-row"><span class="hc-k">五档</span><span class="hc-v">' + RATINGS[rec.rating] + '（' + rec.rating + '）</span></div>';
  if (rec.tags && rec.tags.length) h += '<div class="hc-row"><span class="hc-k">标签</span><span class="hc-v">' + esc(rec.tags.join('、')) + '</span></div>';
  if (rec.note) h += '<div class="hc-row"><span class="hc-k">评语</span><span class="hc-v">' + esc(rec.note) + '</span></div>';
  if (rec.updatedAt) h += '<div class="hc-meta">修改时间 ' + esc(fmtTime(rec.updatedAt)) + (rec.starred ? ' ｜ ★ 重点摘录' : '') + '</div>';
  return h;
}
function paraHoverHtml(k, model, p){
  const br = paraRecR(k, model, p);
  if (!br || (!br.rating && !br.note)) return '<div class="hc-tip">段评：未评 · 点五档按钮给本段打分（存 para 键）</div>';
  let h = '<div class="hc-row"><span class="hc-k">段评</span><span class="hc-v">' + (br.rating ? RATINGS[br.rating] + '（' + br.rating + '）' : '未打分') + '</span></div>';
  if (br.note) h += '<div class="hc-row"><span class="hc-k">评语</span><span class="hc-v">' + esc(br.note) + '</span></div>';
  if (br.updatedAt) h += '<div class="hc-meta">修改时间 ' + esc(fmtTime(br.updatedAt)) + '</div>';
  return h;
}
function blockRateHoverHtml(k, model, key, text, type){
  const rec = blockRecR(k, model, key) || {};
  const lab = BLOCK_LABEL[type] || '块';
  let h = '<div class="hc-row"><span class="hc-k">' + esc(lab) + '</span><span class="hc-v">' + esc(text.length > 90 ? text.slice(0, 90) + '…' : text) + '</span></div>';
  if (rec.rating) h += '<div class="hc-row"><span class="hc-k">五档</span><span class="hc-v">' + RATINGS[rec.rating] + '（' + rec.rating + '）</span></div>';
  if (rec.note) h += '<div class="hc-row"><span class="hc-k">评语</span><span class="hc-v">' + esc(rec.note) + '</span></div>';
  if (rec.updatedAt) h += '<div class="hc-meta">修改时间 ' + esc(fmtTime(rec.updatedAt)) + ' · 键 block.' + esc(key) + '</div>';
  if (!rec.rating && !rec.note) h += '<div class="hc-tip">点下方五档给' + esc(lab) + '打分 · 可填评语（存 block 键 ' + esc(key) + '）</div>';
  return h;
}
function wholeHoverHtml(k, model, p){
  const rec = wholeRecR(k, model, p) || {};
  const orig = parasOf(k, model)[p] || '';
  let h = '';
  if (rec.edited && rec.edited.trim()) {
    h += '<div class="hc-row"><span class="hc-k">改后段</span><span class="hc-v hc-new">' + esc(rec.edited.trim()) + '</span></div>';
    h += '<div class="hc-row"><span class="hc-k">原段</span><span class="hc-v hc-old">' + esc(orig) + '</span></div>';
  } else {
    h += '<div class="hc-tip">单击「→ 整段」打开整段编辑浮窗</div>';
  }
  if (rec.rating) h += '<div class="hc-row"><span class="hc-k">五档</span><span class="hc-v">' + RATINGS[rec.rating] + '（' + rec.rating + '）</span></div>';
  if (rec.note) h += '<div class="hc-row"><span class="hc-k">评语</span><span class="hc-v">' + esc(rec.note) + '</span></div>';
  if (rec.updatedAt) h += '<div class="hc-meta">修改时间 ' + esc(fmtTime(rec.updatedAt)) + ' · 单击可编辑整段/还原</div>';
  return h;
}

function buildLedger(topic){
  const el = document.createElement('article');
  el.className = 'card ledger-card' + (ledgerCollapsed ? ' collapsed' : '');
  el.id = 'ledgerCard';
  if (ledgerCollapsed) {
    el.innerHTML = '<button class="ledger-expand" id="ledgerToggle" title="展开原文原稿 · 事实台账">展开<br>原稿<br>⏵</button>';
  } else {
    const l = DATA.ledger[topic];
    el.innerHTML = '<div class="card-head ledger-head"><div class="mrow"><b class="ledger-title">原文原稿 · 事实台账</b><span class="hint">只读参考 · 不可评分</span><span class="ch-spacer"></span><button class="mini" id="ledgerToggle" title="收起原文原稿（对比列区变宽）">收起 ⏴</button></div><div class="sub">' + esc(l.source) + '</div></div>' +
      '<div class="card-body ledger-body" id="ledgerBody">' + l.html + '</div>';
  }
  el.querySelector('#ledgerToggle').addEventListener('click', () => { ledgerCollapsed = !ledgerCollapsed; persistReview(); renderBoard(); });
  return el;
}

/* ---------- block rating / whole edit ---------- */
function rateBarFor(k, model, key, label, rec, type){
  const bar = document.createElement('div');
  bar.className = 'rate-bar block-bar' + (rec && (rec.rating || rec.note) ? ' has' : '');
  const lbl = document.createElement('span'); lbl.className = 'bbl'; lbl.textContent = label; bar.appendChild(lbl);
  RKEYS.forEach(r => {
    const b = document.createElement('button'); b.type = 'button';
    b.className = 'rb' + (rec && rec.rating === +r ? ' on r' + r : '');
    b.textContent = RATINGS[r]; b.dataset.br = r;
    b.title = label + '：' + RATINGS[r];
    b.addEventListener('click', ev => { ev.stopPropagation(); toggleBlockRating(k, model, key, +r); });
    bar.appendChild(b);
  });
  const note = document.createElement('input');
  note.type = 'text'; note.className = 'bnote inline'; note.placeholder = label + '评语（选填）';
  note.value = (rec && rec.note) || '';
  note.addEventListener('click', ev => ev.stopPropagation());
  note.addEventListener('change', () => setBlockNote(k, model, key, note.value.trim()));
  bar.appendChild(note);
  const origText = blockOrigOf(k, model, key) || '';
  bar.addEventListener('mouseenter', () => { if (dlg || wd) return; showHoverCard(bar, blockRateHoverHtml(k, model, key, origText, type)); });
  bar.addEventListener('mouseleave', scheduleHideHover);
  return bar;
}
function toggleBlockRating(k, model, key, r){
  const cur = Object.assign({ rating: 0, note: '', tags: [] }, blockRec(k, model, key) || {});
  cur.rating = cur.rating === r ? 0 : r; cur.updatedAt = iso8();
  saveBlockRec(k, model, key, cur);
  rerenderKeepScroll();
}
function setBlockNote(k, model, key, text){
  const cur = Object.assign({ rating: 0, note: '', tags: [] }, blockRec(k, model, key) || {});
  cur.note = text; cur.updatedAt = iso8();
  saveBlockRec(k, model, key, cur);
  rerenderKeepScroll();
}
function blockHeading(k, model, key, text, type){
  const wrap = document.createElement('div');
  wrap.className = 'blk blk-' + type;
  const rec = blockRec(k, model, key);
  let el;
  if (type === 'h1') { el = document.createElement('h1'); el.className = 'art-title'; }
  else if (type === 'h2') { el = document.createElement('h2'); el.className = 'art-h'; }
  else if (type === 'quote') { el = document.createElement('blockquote'); el.className = 'art-q'; }
  else { el = document.createElement('p'); el.className = 'art-em'; const st = document.createElement('strong'); st.textContent = text; el.appendChild(st); }
  if (type !== 'em') el.textContent = text;
  el.classList.add('rate-target');
  if (rec && rec.rating) el.classList.add('rated', 'r' + rec.rating);
  el.dataset.card = k; el.dataset.model = model; el.dataset.block = key; el.dataset.blockType = type;
  el.dataset.mid = k + '|' + model + '|' + key;               // 如 A|gzh|claude|h2:0
  el.title = BLOCK_LABEL[type] + '：点一下高亮下方评分条，五档 + 评语存 block.' + key;
  el.addEventListener('mouseenter', () => { if (dlg || wd) return; showHoverCard(el, blockRateHoverHtml(k, model, key, text, type)); });
  el.addEventListener('mouseleave', scheduleHideHover);
  el.addEventListener('click', () => { const bar = wrap.querySelector('.rate-bar'); if (bar) { bar.classList.remove('flash'); void bar.offsetWidth; bar.classList.add('flash'); } });
  wrap.appendChild(el);
  wrap.appendChild(rateBarFor(k, model, key, BLOCK_LABEL[type], rec, type));
  return wrap;
}

/* ---------- paragraph / sentence / whole ---------- */
function sentSpan(k, model, p, si, text){
  const sp = document.createElement('span');
  const rec = sRec(k, model, p, si);
  const edited = rec && rec.edited && rec.edited.trim() && rec.edited.trim() !== text;
  sp.className = 'sent';
  if (edited) sp.classList.add('edited');
  sp.textContent = edited ? rec.edited : text;
  sp.dataset.card = k; sp.dataset.model = model; sp.dataset.p = p; sp.dataset.s = si;
  // 跨列唯一 key：选题|体裁|列|段-句（如 A|gzh|dsh_cheap|3-1），各列互不串
  sp.dataset.mid = k + '|' + model + '|' + p + '-' + si;
  sp.dataset.bid = sp.dataset.mid;
  if (byId.has(sp.dataset.bid)) sp.classList.add('cand');
  sp.addEventListener('mouseenter', () => { if (dlg || wd) return; showHoverCard(sp, sentHoverHtml(k, model, p, si, text)); });
  sp.addEventListener('mouseleave', scheduleHideHover);
  if (rec && rec.rating) { const b = document.createElement('sup'); b.className = 'rbadge r' + rec.rating; b.textContent = RATINGS[rec.rating]; sp.appendChild(b); }
  if (rec && rec.starred) { const t = document.createElement('sup'); t.className = 'rbadge r3'; t.textContent = '★'; sp.appendChild(t); }
  sp.addEventListener('click', ev => {
    if (ev.altKey) { toggleBasket(sp.dataset.bid, edited ? rec.edited : text, srcOf(k, model), model, k.split('|')[0], k.split('|')[1]); return; }
    openDialog(k, model, p, si);
  });
  return sp;
}
function makeWholeSpan(k, model, p, s){
  const sp = document.createElement('span');
  sp.className = 'sent whole-sent';
  sp.textContent = s;
  sp.dataset.card = k; sp.dataset.model = model; sp.dataset.p = p; sp.dataset.whole = '1';
  sp.dataset.mid = k + '|' + model + '|' + p + '-w';
  sp.dataset.bid = sp.dataset.mid;
  if (byId.has(sp.dataset.bid)) sp.classList.add('cand');
  sp.addEventListener('mouseenter', () => { if (dlg || wd) return; showHoverCard(sp, wholeHoverHtml(k, model, p)); });
  sp.addEventListener('mouseleave', scheduleHideHover);
  sp.addEventListener('click', ev => {
    ev.stopPropagation();
    if (ev.altKey) { toggleBasket(sp.dataset.bid, s, srcOf(k, model), model, k.split('|')[0], k.split('|')[1]); return; }
    openWholeDlg(k, model, p);
  });
  return sp;
}
function toggleParaRating(k, model, p, r){
  const cur = Object.assign({ rating: 0, note: '', tags: [] }, paraRec(k, model, p) || {});
  cur.rating = cur.rating === r ? 0 : r; cur.updatedAt = iso8();
  saveParaRec(k, model, p, cur);
  rerenderKeepScroll();
}
function setParaNote(k, model, p, text){
  const cur = Object.assign({ rating: 0, note: '', tags: [] }, paraRec(k, model, p) || {});
  cur.note = text; cur.updatedAt = iso8();
  saveParaRec(k, model, p, cur);
  rerenderKeepScroll();
}
function paraBar(k, model, p, showNote){
  const rec = paraRec(k, model, p) || {};
  const bar = document.createElement('div');
  bar.className = 'rate-bar block-bar para-bar' + ((rec.rating || rec.note) ? ' has' : '');
  bar.dataset.paraBar = k + '|' + model + '|' + p;
  const lbl = document.createElement('span'); lbl.className = 'bbl'; lbl.textContent = '段评'; bar.appendChild(lbl);
  RKEYS.forEach(r => {
    const b = document.createElement('button'); b.type = 'button';
    b.className = 'rb' + (rec.rating === +r ? ' on r' + r : ''); b.textContent = RATINGS[r]; b.dataset.br = r;
    b.title = '本段段评：' + RATINGS[r] + '（存 para.' + p + '）';
    b.addEventListener('click', ev => { ev.stopPropagation(); toggleParaRating(k, model, p, +r); });
    bar.appendChild(b);
  });
  if (showNote) {
    const note = document.createElement('input');
    note.type = 'text'; note.className = 'bnote inline'; note.placeholder = '段评语（选填）';
    note.value = rec.note || '';
    note.addEventListener('click', ev => ev.stopPropagation());
    note.addEventListener('change', () => setParaNote(k, model, p, note.value.trim()));
    bar.appendChild(note);
  } else if (rec.note) {
    const n = document.createElement('span'); n.className = 'hint'; n.style.marginLeft = '6px'; n.textContent = '评语：' + rec.note; bar.appendChild(n);
  }
  const pp = p;
  bar.addEventListener('mouseenter', () => { if (dlg || wd) return; showHoverCard(bar, paraHoverHtml(k, model, pp)); });
  bar.addEventListener('mouseleave', scheduleHideHover);
  return bar;
}
function paragraphBlock(k, model, p){
  const wrap = document.createElement('div'); wrap.className = 'para-wrap'; wrap.dataset.para = k + '|' + model + '|' + p;
  const rec = wholeRec(k, model, p);
  const hasWhole = !!(rec && rec.edited && rec.edited.trim());
  const para = document.createElement('p'); para.className = 'art-p';
  if (hasWhole) {
    para.classList.add('whole-edited');
    para.dataset.wholeMid = k + '|' + model + '|' + p;
    splitSents(rec.edited.trim()).forEach(s => para.appendChild(makeWholeSpan(k, model, p, s)));
  } else {
    (sentsOf(k, model)[p] || []).forEach((s, si) => para.appendChild(sentSpan(k, model, p, si, s)));
  }
  const wbtn = document.createElement('button');
  wbtn.type = 'button';
  wbtn.className = 'whole-btn' + (hasWhole ? ' on' : '');
  wbtn.textContent = hasWhole ? '✎ 整段已改' : '→ 整段';
  wbtn.title = hasWhole ? '已整段改写：点开可修改或还原' : '整段改写（整段编辑浮窗）';
  wbtn.dataset.wholeBtn = k + '|' + model + '|' + p;
  wbtn.addEventListener('click', ev => { ev.stopPropagation(); openWholeDlg(k, model, p); });
  para.appendChild(wbtn);
  wrap.appendChild(para);
  wrap.appendChild(paraBar(k, model, p, true));
  return wrap;
}

/* ---------- board cards ---------- */
function buildCardBoard(topic, g, model){
  const k = topic + '|' + g;
  const mm = DATA.cards[k][model];
  const colId = g + '|' + model;
  const el = document.createElement('article');
  el.className = 'card col-card ' + model;
  el.dataset.col = colId; el.dataset.topic = topic; el.dataset.model = model; el.dataset.genre = g;
  const starred = isStarred(topic, g, model);
  const head = document.createElement('div');
  head.className = 'card-head col-head'; head.draggable = true; head.dataset.col = colId;
  let subTxt = mm.sub + ' ｜ ' + mm.file;
  if (mm.elapsed_s !== null && mm.elapsed_s !== undefined) subTxt += ' ｜ 耗时 ' + mm.elapsed_s + 's';
  if (mm.skill_short) subTxt += ' ｜ skill：' + mm.skill_short;
  head.innerHTML =
    '<div class="mrow ch-row1">' +
      '<span class="drag-handle" title="按住拖动排序">⠿</span>' +
      '<span class="genre-tag">' + esc(DATA.genres[g]) + '</span>' +
      '<span class="badge ' + model + '">' + esc(MID[model].name) + '</span>' +
      '<span class="ch-spacer"></span>' +
      '<button class="star-btn' + (starred ? ' on' : '') + '" title="星标选定最终版（可多选，金色＝已选）">' + (starred ? '★' : '☆') + '</button>' +
      '<button class="mini copy-col-btn" title="复制本列纯文本（含【题｜体裁｜列】开头）">复制本列</button>' +
    '</div>' +
    '<div class="mrow ch-row2">' +
      '<span class="cnt">' + mm.count_ws + ' 字（不含空白） · 纯字数 ' + mm.count_pure + '</span>' +
      '<span class="ch-move"><button class="mini mv" data-dir="-1" title="左移一列">◀</button><button class="mini mv" data-dir="1" title="右移一列">▶</button></span>' +
    '</div>' +
    '';
  head.title = subTxt;
  head.querySelector('.star-btn').addEventListener('click', ev => { ev.stopPropagation(); toggleStar(topic, g, model); });
  head.querySelector('.copy-col-btn').addEventListener('click', ev => { ev.stopPropagation(); copyColumn(topic, g, model); });
  head.querySelectorAll('.mv').forEach(b => b.addEventListener('click', ev => { ev.stopPropagation(); moveCol(colId, +b.dataset.dir); }));
  attachColDrag(head, colId);
  el.appendChild(head);
  const body = document.createElement('div'); body.className = 'card-body';
  let h2i = 0, qi = 0, ei = 0, p = -1;
  (mm.blocks || []).forEach(b => {
    if (b.h !== undefined) { body.appendChild(blockHeading(k, model, 'h2:' + (h2i++), b.h, 'h2')); return; }
    if (b.q !== undefined) { body.appendChild(blockHeading(k, model, 'quote:' + (qi++), b.q, 'quote')); return; }
    if (b.em !== undefined) { body.appendChild(blockHeading(k, model, 'em:' + (ei++), b.em, 'em')); return; }
    p++;
    body.appendChild(paragraphBlock(k, model, p));
  });
  body.insertBefore(blockHeading(k, model, 'h1', mm.title, 'h1'), body.firstChild);
  el.appendChild(body);
  const foot = document.createElement('div'); foot.className = 'card-foot';
  const cpb = document.createElement('button'); cpb.className = 'mini'; cpb.textContent = '复制本篇';
  cpb.title = '复制本篇纯文本（去 Markdown 符号，套用整段/逐句改写）';
  cpb.addEventListener('click', () => copyColumn(topic, g, model));
  foot.appendChild(cpb);
  el.appendChild(foot);
  return el;
}
function renderBoard(){
  const topic = state.topic;
  const t = DATA.topics[topic];
  const vis = visibleCols();
  const wrap = document.getElementById('compare');
  const sl = wrap.scrollLeft;
  wrap.innerHTML = '';
  wrap.appendChild(buildLedger(topic));
  vis.forEach(id => { const g = id.split('|')[0], m = id.split('|')[1]; wrap.appendChild(buildCardBoard(topic, g, m)); });
  wrap.scrollLeft = sl;
}
function rerenderKeepScroll(){
  const wrap = document.getElementById('compare');
  const sl = wrap ? wrap.scrollLeft : 0;
  const wb = document.getElementById('wbScroll');
  const wl = wb ? wb.scrollLeft : 0, wt = wb ? wb.scrollTop : 0;
  const sy = window.scrollY;
  render();
  if (wrap) wrap.scrollLeft = sl;
  if (wb) { wb.scrollLeft = wl; wb.scrollTop = wt; }
  window.scrollTo(0, sy);
}

/* ---------- column panel ---------- */
function renderColPanel(){
  const list = document.getElementById('colList');
  if (!list) return;
  list.innerHTML = '';
  review.columnOrder.forEach(p => {
    const id = p[0] + '|' + p[1];
    const on = review.showCols.indexOf(id) >= 0;
    const row = document.createElement('div');
    row.className = 'cp-row' + (on ? ' on' : '');
    row.draggable = true; row.dataset.col = id;
    row.innerHTML = '<span class="drag-handle" title="拖动排序">⠿</span>' +
      '<label><input type="checkbox" ' + (on ? 'checked' : '') + '> <span class="col-dot" style="background:' + COLORS[p[1]] + '"></span>' + esc(DATA.genres[p[0]] + ' · ' + MID[p[1]].name) + '</label>' +
      '<span class="cp-ops"><button class="mini cp-up" title="上移">▲</button><button class="mini cp-down" title="下移">▼</button></span>';
    row.querySelector('input').addEventListener('change', ev => {
      if (ev.target.checked) { if (review.showCols.indexOf(id) < 0) review.showCols.push(id); }
      else {
        if (review.showCols.length <= 1) { ev.target.checked = true; toast('至少保留一列'); return; }
        review.showCols = review.showCols.filter(x => x !== id);
      }
      persistReview(); render();
    });
    row.querySelector('.cp-up').addEventListener('click', () => moveCol(id, -1));
    row.querySelector('.cp-down').addEventListener('click', () => moveCol(id, 1));
    attachColDrag(row, id);
    list.appendChild(row);
  });
  document.getElementById('colCount').textContent = review.showCols.length;
}

/* ---------- presets ---------- */
function presetOwner(){
  applyColMeta({ columnOrder: orderWithFirst(DEFAULT_SHOW), showCols: DEFAULT_SHOW.slice() });
  persistReview(); render(); toast('已切到业主序 6 列');
}
function presetGenreCols(g){
  const ids = MKEYS.map(m => g + '|' + m);
  applyColMeta({ columnOrder: orderWithFirst(ids), showCols: ids });
  persistReview(); render();
}
function presetGenre(){
  presetGenreCols(state.genre); toast('已切到「' + DATA.genres[state.genre] + '」5 模型');
}
function presetAll(){
  applyColMeta({ columnOrder: ALLCOLS.slice(), showCols: ALLCOLS.slice() });
  persistReview(); render(); toast('已显示全部 15 列');
}

/* ---------- copy ---------- */
function stripMd(s){ return String(s || '').replace(/\*\*([^*]+)\*\*/g, '$1').replace(/`([^`]+)`/g, '$1').replace(/^#+\s*/, '').replace(/^>\s?/, '').trim(); }
function plainDocLines(k, m){
  const doc = DATA.cards[k][m];
  const out = [stripMd(doc.title), ''];
  let p = -1;
  (doc.blocks || []).forEach(b => {
    if (b.h !== undefined) { out.push(stripMd(b.h), ''); return; }
    if (b.q !== undefined) { out.push(stripMd(b.q), ''); return; }
    if (b.em !== undefined) { out.push(stripMd(b.em), ''); return; }
    p++;
    const w = wholeRec(k, m, p);
    if (w && w.edited && w.edited.trim()) { out.push(stripMd(w.edited.trim()), ''); return; }
    const ss = sentsOf(k, m)[p] || [];
    out.push(ss.map((s, si) => { const r = sRec(k, m, p, si); return stripMd(r && r.edited && r.edited.trim() ? r.edited.trim() : s); }).join(''), '');
  });
  return out.join('\n').trim() + '\n';
}
function colPlainText(topic, g, m){
  const k = topic + '|' + g;
  const head = '【' + topic + ' ' + DATA.topics[topic].short + '｜' + DATA.genres[g] + '｜' + DATA.models[m].tag + '】';
  return head + '\n\n' + plainDocLines(k, m);
}
function copyColumn(topic, g, m){ copyText(colPlainText(topic, g, m), '已复制：' + DATA.genres[g] + ' · ' + MID[m].short); }
function copyFullTopic(){
  const vis = visibleCols(); const parts = [];
  vis.forEach(id => { const g = id.split('|')[0], m = id.split('|')[1]; parts.push(colPlainText(state.topic, g, m)); });
  if (!parts.length) { toast('当前没有显示列'); return; }
  copyText(parts.join('\n\n————————————\n\n'), '已复制全文（' + vis.length + ' 列）');
}

/* ---------- sentence dialog ---------- */
let dlg = null;
function renderDlgRates(){
  const box = document.getElementById('dlgRates'); box.innerHTML = '';
  RKEYS.forEach(r => {
    const b = document.createElement('button'); b.type = 'button';
    b.className = 'rb' + (dlg.rating === +r ? ' on r' + r : '');
    b.textContent = RATINGS[r];
    b.addEventListener('click', () => { dlg.rating = dlg.rating === +r ? 0 : +r; renderDlgRates(); });
    box.appendChild(b);
  });
  const tip = document.createElement('span'); tip.className = 'hint'; tip.textContent = '（再点一次取消）'; box.appendChild(tip);
}
function renderDlgTags(){
  const box = document.getElementById('dlgTags'); box.innerHTML = '';
  const all = TAGSET.concat(dlg.tags.filter(x => TAGSET.indexOf(x) < 0));
  all.forEach(t => {
    const c = document.createElement('span');
    c.className = 'tagchip' + (dlg.tags.indexOf(t) >= 0 ? ' on' : '');
    c.textContent = t;
    c.addEventListener('click', () => { const i = dlg.tags.indexOf(t); if (i >= 0) dlg.tags.splice(i, 1); else dlg.tags.push(t); renderDlgTags(); });
    box.appendChild(c);
  });
  const input = document.createElement('input');
  input.type = 'text'; input.placeholder = '自定义标签 + 回车'; input.style.cssText = 'font:inherit;font-size:11.5px;padding:2px 6px;border:1px solid var(--line);border-radius:999px;width:120px;';
  input.addEventListener('keydown', ev => { if (ev.key === 'Enter') { const v = input.value.trim(); if (v && dlg.tags.indexOf(v) < 0) dlg.tags.push(v); input.value = ''; ev.preventDefault(); renderDlgTags(); } });
  box.appendChild(input);
}
function updateDlgButtons(){
  if (!dlg) return;
  document.getElementById('dlgStar').textContent = dlg.starred ? '★ 重点摘录' : '☆ 重点摘录';
  const inB = byId.has(basketId(dlg.k, dlg.model, dlg.p, dlg.s));
  document.getElementById('dlgBasket').textContent = inB ? '★ 已在候选句' : '☆ 加入候选句';
}
function openDialog(k, model, p, s){
  hideHoverCard();
  const orig = sentsOf(k, model)[p][s];
  const rec = sRec(k, model, p, s) || {};
  dlg = { k, model, p, s, rating: rec.rating || 0, tags: (rec.tags || []).slice(), starred: !!rec.starred };
  document.getElementById('dlgSrc').innerHTML = '<span class="badge ' + model + '">' + esc(MID[model].name) + '</span> &nbsp;<span>' + esc(DATA.topics[k.split('|')[0]].label) + ' · ' + esc(DATA.genres[k.split('|')[1]]) + '</span>';
  document.getElementById('dlgLoc').textContent = '第 ' + (p + 1) + ' 段 · 第 ' + (s + 1) + ' 句（本段共 ' + sentsOf(k, model)[p].length + ' 句） · 逐句精校（sentence 键 ' + p + '-' + s + '）';
  document.getElementById('dlgOrig').textContent = orig;
  const ta = document.getElementById('dlgText');
  ta.value = rec.edited && rec.edited.trim() ? rec.edited : orig;
  document.getElementById('dlgNote').value = rec.note || '';
  renderDlgRates(); renderDlgTags(); updateDlgButtons();
  const card = document.getElementById('dlgCard'); card.style.transform = '';
  document.getElementById('dlg').hidden = false;
  document.body.classList.add('modal-open');
  card.focus();
}
function closeDialog(){
  dlg = null;
  document.getElementById('dlg').hidden = true;
  document.body.classList.remove('modal-open');
}
function saveDialog(close){
  if (!dlg) return;
  const orig = sentsOf(dlg.k, dlg.model)[dlg.p][dlg.s];
  const ta = document.getElementById('dlgText');
  const edited = ta.value.trim() !== orig ? ta.value : '';
  const note = document.getElementById('dlgNote').value.trim();
  const rec = { rating: dlg.rating || 0, edited, tags: dlg.tags.slice(), note, starred: !!dlg.starred, updatedAt: iso8() };
  saveSRec(dlg.k, dlg.model, dlg.p, dlg.s, rec);
  if (close) { closeDialog(); render(); }
}
function sentList(k){
  const g = k.split('|')[1];
  let ms = visibleCols().filter(id => id.split('|')[0] === g).map(id => id.split('|')[1]);
  if (!ms.length) ms = MKEYS.slice();
  const out = [];
  ms.forEach(m => { sentsOf(k, m).forEach((para, p) => para.forEach((_, s) => out.push({ m, p, s }))); });
  return out;
}
function goDlg(delta){
  if (!dlg) return;
  const k = dlg.k, cm = dlg.model, cp = dlg.p, cs = dlg.s;
  saveDialog(false);
  const list = sentList(k);
  let idx = list.findIndex(x => x.m === cm && x.p === cp && x.s === cs);
  if (idx < 0) idx = 0;
  const nx = list[(idx + delta + list.length) % list.length];
  render();
  openDialog(k, nx.m, nx.p, nx.s);
}
function applyRate(r){
  if (!dlg) return;
  dlg.rating = r;
  renderDlgRates();
  saveDialog(false);
  toast(RATINGS[r] + ' 已保存');
  const cur = dlg;
  setTimeout(() => { if (!dlg || dlg !== cur) return; goDlg(1); }, 180);
}

/* ---------- whole paragraph dialog ---------- */
let wd = null;
function openWholeDlg(k, model, p){
  hideHoverCard();
  const orig = parasOf(k, model)[p] || '';
  const rec = wholeRec(k, model, p) || {};
  wd = { k, model, p, rating: rec.rating || 0 };
  document.getElementById('wSrc').innerHTML = '<span class="badge ' + model + '">' + esc(MID[model].name) + '</span> &nbsp;<span>' + esc(DATA.topics[k.split('|')[0]].label) + ' · ' + esc(DATA.genres[k.split('|')[1]]) + '</span>';
  document.getElementById('wLoc').textContent = '第 ' + (p + 1) + ' 段（共 ' + parasOf(k, model).length + ' 段） · 整段编辑：改写 / 五档 / 评语（whole 键 ' + p + '）';
  document.getElementById('wOrig').textContent = orig;
  document.getElementById('wText').value = (rec.edited && rec.edited.trim()) ? rec.edited : orig;
  document.getElementById('wNote').value = rec.note || '';
  renderWRates();
  const card = document.getElementById('wCard'); card.style.transform = '';
  document.getElementById('wholeDlg').hidden = false;
  document.body.classList.add('modal-open');
  card.focus();
}
function renderWRates(){
  const box = document.getElementById('wRates'); box.innerHTML = '';
  RKEYS.forEach(r => {
    const b = document.createElement('button'); b.type = 'button';
    b.className = 'rb big' + (wd.rating === +r ? ' on r' + r : '');
    b.textContent = RATINGS[r];
    b.addEventListener('click', () => { if (!wd) return; wd.rating = wd.rating === +r ? 0 : +r; renderWRates(); });
    box.appendChild(b);
  });
  const tip = document.createElement('span'); tip.className = 'hint'; tip.textContent = '（再点一次取消）'; box.appendChild(tip);
}
function closeWholeDlg(){ wd = null; document.getElementById('wholeDlg').hidden = true; document.body.classList.remove('modal-open'); }
function saveWholeDlg(close){
  if (!wd) return;
  const orig = parasOf(wd.k, wd.model)[wd.p] || '';
  const ta = document.getElementById('wText');
  const val = ta.value.trim();
  const edited = val && val !== orig.trim() ? ta.value : '';
  const note = document.getElementById('wNote').value.trim();
  const rec = { edited, rating: wd.rating || 0, note, updatedAt: iso8() };
  saveWholeRec(wd.k, wd.model, wd.p, rec);
  if (close) { closeDialogless(); render(); }
}
function closeDialogless(){ closeWholeDlg(); }

document.addEventListener('keydown', e => {
  const tag = (e.target && e.target.tagName || '').toLowerCase();
  if (wd) {
    if (e.key === 'Escape') { e.preventDefault(); saveWholeDlg(true); return; }
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); saveWholeDlg(true); return; }
    return;
  }
  if (!dlg) return;
  if (e.key === 'Escape') { e.preventDefault(); saveDialog(true); return; }
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); saveDialog(true); return; }
  if (e.altKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) { e.preventDefault(); goDlg(e.key === 'ArrowRight' ? 1 : -1); return; }
  if (tag === 'textarea' || tag === 'input' || tag === 'select') return;
  if (/^[1-5]$/.test(e.key)) { e.preventDefault(); applyRate(+e.key); }
});

/* ---------- basket ---------- */
let basket = [];
try { basket = JSON.parse(localStorage.getItem(BKEY) || '[]') || []; } catch(e){ basket = []; }
const byId = new Map(basket.map(x => [x.id, x]));
function persistBasket(){ saveJSON(BKEY, basket); }
function basketId(k, model, p, s){ return k + '|' + model + '|' + p + '-' + s; }
function srcOf(k, model){ const t = DATA.topics[k.split('|')[0]]; return MID[model].name + '｜' + t.label.replace('｜', ' · ') + '｜' + DATA.genres[k.split('|')[1]]; }
function basketAdd(item){ byId.set(item.id, item); basket.push(item); persistBasket(); renderBasket(); }
function basketRemove(id){ byId.delete(id); const i = basket.findIndex(x => x.id === id); if (i >= 0) basket.splice(i, 1); persistBasket(); renderBasket(); }
function toggleBasket(id, text, src, model, topic, genre){
  if (byId.has(id)) basketRemove(id); else basketAdd({ id, text, src, model, topic, genre });
  const on = byId.has(id);
  document.querySelectorAll('.sent').forEach(el => { if (el.dataset.bid === id) el.classList.toggle('cand', on); });
  return on;
}
function renderBasket(){
  document.getElementById('basketCount').textContent = basket.length;
  document.getElementById('bkNum').textContent = basket.length;
  const list = document.getElementById('bkList');
  if (!basket.length) {
    list.innerHTML = '<div class="bk-empty">还没有选句子。<br>在浮窗里点「☆ 加入候选句」，或 Alt+单击任意句子；再点一次取消。<br>可以按体裁/列挑，最后导出成 Markdown 交给改稿。</div>';
    return;
  }
  list.innerHTML = '';
  basket.forEach((it, idx) => {
    const d = document.createElement('div'); d.className = 'bitem';
    const bs = document.createElement('div'); bs.className = 'bs'; bs.textContent = (idx + 1) + '. ' + it.src;
    const bt = document.createElement('div'); bt.className = 'bt'; bt.textContent = it.text;
    const bx = document.createElement('button'); bx.className = 'bx'; bx.textContent = '×'; bx.title = '移出篮子';
    bx.onclick = () => {
      byId.delete(it.id); const i = basket.findIndex(x => x.id === it.id); if (i >= 0) basket.splice(i, 1);
      persistBasket(); document.querySelectorAll('.sent.cand').forEach(el => { if (el.dataset.bid === it.id) el.classList.remove('cand'); }); renderBasket();
    };
    d.appendChild(bs); d.appendChild(bx); d.appendChild(bt); list.appendChild(d);
  });
}
function copyAllBasket(){
  if (!basket.length) { toast('篮子还是空的'); return; }
  const text = basket.map((b, i) => (i + 1) + '. ' + b.text + '\n   —— ' + b.src).join('\n');
  copyText(text, '已复制 ' + basket.length + ' 句');
}
function exportBasketMd(){
  if (!basket.length) { toast('篮子还是空的'); return; }
  const lines = ['# 候选句 · ' + DATA.date, ''];
  basket.forEach((b, i) => { lines.push('## ' + (i + 1) + '. ' + b.text); lines.push('- 来源：' + b.src); lines.push(''); });
  download(lines.join('\n'), '候选句_' + DATA.date.replace(/-/g, '') + '_' + VERSION_TAG + '.md', 'text/markdown;charset=utf-8');
  toast('已导出 Markdown');
}

/* ---------- draft ---------- */
function draftMd(k){
  const c = rcard(k); const base = c.draftBase;
  const mm = DATA.cards[k][base];
  const lines = ['# ' + mm.title, ''];
  let p = -1;
  (mm.blocks || []).forEach(b => {
    if (b.h !== undefined) { lines.push('## ' + b.h, ''); return; }
    if (b.q !== undefined) { lines.push('> ' + b.q, ''); return; }
    if (b.em !== undefined) { lines.push('**' + b.em + '**', ''); return; }
    p++;
    const w = wholeRec(k, base, p);
    if (w && w.edited && w.edited.trim()) { lines.push(w.edited.trim(), ''); return; }
    const ss = sentsOf(k, base)[p] || [];
    lines.push(ss.map((s, si) => { const r = sRec(k, base, p, si); return (r && r.edited && r.edited.trim()) ? r.edited.trim() : s; }).join(''), '');
  });
  return lines.join('\n').trim() + '\n';
}
function openDraftModal(){
  const k = state.topic + '|' + state.genre;
  const c = rcard(k); const base = c.draftBase;
  document.getElementById('draftInfo').textContent = DATA.topics[state.topic].label + ' · ' + DATA.genres[state.genre] + ' ｜ 底稿：' + MID[base].name + ' ｜ 已改 ' + editCount(k, base) + ' 处';
  const bb = document.getElementById('draftBase'); bb.innerHTML = '';
  MKEYS.forEach(m => {
    const b = document.createElement('button'); b.type = 'button';
    b.className = 'rb' + (base === m ? ' on r4' : '');
    b.textContent = '底稿：' + MID[m].short + '（已改 ' + editCount(k, m) + ' 处）';
    b.addEventListener('click', () => { rcard(k).draftBase = m; persistReview(); render(); openDraftModal(); });
    bb.appendChild(b);
  });
  document.getElementById('draftText').value = draftMd(k);
  document.getElementById('draftModal').hidden = false;
}
function closeDraftModal(){ document.getElementById('draftModal').hidden = true; }

/* ---------- workbench ---------- */
function wbCols(){
  const vis = visibleCols().filter(id => id.split('|')[0] === state.genre);
  if (vis.length) return vis;
  return MKEYS.map(m => state.genre + '|' + m);
}
function buildModelCell(td, k, m, p, otherParas){
  const rec = paraRec(k, m, p) || {};
  const head = document.createElement('div'); head.className = 'wb-bh';
  const lab = document.createElement('span'); lab.className = 'pnum'; lab.textContent = '段 ' + (p + 1); head.appendChild(lab);
  RKEYS.forEach(r => {
    const b = document.createElement('button'); b.type = 'button';
    b.className = 'rb' + (rec.rating === +r ? ' on r' + r : ''); b.textContent = RATINGS[r]; b.dataset.br = r;
    b.addEventListener('click', ev => { ev.stopPropagation(); toggleParaRating(k, m, p, +r); });
    head.appendChild(b);
  });
  const wbtn = document.createElement('button'); wbtn.type = 'button'; wbtn.className = 'mini whole-btn wb-whole-btn'; wbtn.textContent = '→ 整段';
  wbtn.addEventListener('click', ev => { ev.stopPropagation(); openWholeDlg(k, m, p); });
  head.appendChild(wbtn);
  head.addEventListener('mouseenter', () => { if (dlg || wd) return; showHoverCard(head, paraHoverHtml(k, m, p)); });
  head.addEventListener('mouseleave', scheduleHideHover);
  td.appendChild(head);
  const ss = sentsOf(k, m)[p];
  if (!ss) { const d = document.createElement('div'); d.className = 'wb-miss'; d.textContent = '（此列无此段）'; td.appendChild(d); return; }
  const wrap = document.createElement('div'); wrap.className = 'wb-text';
  const otherNorm = (otherParas || []).filter(Boolean).reduce((acc, arr) => acc.concat(arr), []).map(norm);
  const w = wholeRec(k, m, p);
  const hasWhole = !!(w && w.edited && w.edited.trim());
  const arr = hasWhole ? splitSents(w.edited.trim()) : ss;
  if (hasWhole) wrap.classList.add('whole-edited-text');
  arr.forEach((s, si) => {
    const sp = hasWhole ? makeWholeSpan(k, m, p, s) : sentSpan(k, m, p, si, s);
    if (state.wbDiff) { const ns = norm(s); let hit = false; for (let j = 0; j < otherNorm.length; j++) { if (sim(ns, otherNorm[j]) >= 0.45) { hit = true; break; } } if (!hit) sp.classList.add('diff'); }
    wrap.appendChild(sp);
  });
  td.appendChild(wrap);
  const note = document.createElement('input');
  note.className = 'bnote'; note.type = 'text'; note.placeholder = '段评语（选填，回车或失焦保存）';
  note.value = rec.note || '';
  note.addEventListener('change', () => setParaNote(k, m, p, note.value.trim()));
  td.appendChild(note);
}
function buildDraftCell(td, k, p, base){
  const ss = sentsOf(k, base)[p];
  const lbl = document.createElement('span'); lbl.className = 'rowlabel'; lbl.textContent = '段 ' + (p + 1); td.appendChild(lbl);
  if (!ss) { const d = document.createElement('div'); d.className = 'wb-miss'; d.textContent = '（底稿无此段）'; td.appendChild(d); return; }
  const wrap = document.createElement('div'); wrap.className = 'wb-text';
  const w = wholeRec(k, base, p);
  if (w && w.edited && w.edited.trim()) { wrap.textContent = w.edited.trim(); wrap.classList.add('whole-edited-text'); }
  else wrap.textContent = ss.map((s, si) => { const r = sRec(k, base, p, si); return (r && r.edited && r.edited.trim()) ? r.edited : s; }).join('');
  td.appendChild(wrap);
}
function renderWorkbench(){
  const k = state.topic + '|' + state.genre;
  const sc = document.getElementById('wbScroll');
  const sl = sc.scrollLeft, st = sc.scrollTop;
  const cols = wbCols();
  const sameGenre = visibleCols().filter(id => id.split('|')[0] === state.genre).length > 0;
  document.getElementById('wbColsHint').textContent = '列：' + cols.map(id => DATA.genres[id.split('|')[0]] + '·' + MID[id.split('|')[1]].short).join(' · ') + (state.wbDraft ? ' · 定稿' : '') + (sameGenre ? '' : '（当前体裁未勾选列，暂显示全部）');
  const base = rcard(k).draftBase;
  const allS = {}; cols.forEach(id => { const m = id.split('|')[1]; allS[id] = sentsOf(k, m); });
  let maxP = parasOf(k, base).length;
  cols.forEach(id => { if (allS[id].length > maxP) maxP = allS[id].length; });
  const order = cols.slice(); if (state.wbDraft) order.push('draft');
  const table = document.createElement('table'); table.className = 'wb';
  const thead = document.createElement('thead'); const hr = document.createElement('tr');
  order.forEach((m, ci) => {
    const th = document.createElement('th'); th.className = 'wb-th' + (ci === 0 ? ' freeze' : '');
    if (m === 'draft') th.innerHTML = '我的定稿 <span class="hint">· 底稿 ' + esc(MID[base].short) + ' · 已改 ' + editCount(k, base) + ' 处</span>';
    else { const idm = m.split('|')[1]; const mm = DATA.cards[k][idm]; th.innerHTML = esc(DATA.genres[m.split('|')[0]] + ' · ' + MID[idm].name) + ' <span class="hint">· ' + mm.count_ws + ' 字 · ' + sentsOf(k, idm).length + ' 段</span>'; th.style.borderBottom = '3px solid ' + COLORS[idm]; }
    hr.appendChild(th);
  });
  thead.appendChild(hr); table.appendChild(thead);
  const tbody = document.createElement('tbody');
  const trT = document.createElement('tr'); trT.className = 'wb-title-row'; trT.dataset.row = 'title';
  order.forEach((m, ci) => {
    const td = document.createElement('td'); td.className = 'wb-cell' + (ci === 0 ? ' freeze' : '') + (m === 'draft' ? ' draft' : '');
    const idm = m === 'draft' ? base : m.split('|')[1];
    td.innerHTML = '<span class="rowlabel">标题</span><div class="wb-title">' + esc(DATA.cards[k][idm].title) + '</div>';
    trT.appendChild(td);
  });
  tbody.appendChild(trT);
  for (let p = 0; p < maxP; p++) {
    const tr = document.createElement('tr'); tr.className = 'wb-row'; tr.dataset.row = p;
    order.forEach((m, ci) => {
      const td = document.createElement('td'); td.className = 'wb-cell' + (ci === 0 ? ' freeze' : '') + (m === 'draft' ? ' draft' : '');
      if (m === 'draft') buildDraftCell(td, k, p, base);
      else { const other = cols.filter(x => x !== m).map(x => allS[x][p]).filter(Boolean); buildModelCell(td, k, m.split('|')[1], p, other); }
      tr.appendChild(td);
    });
    if (state.wbOnlyUnrated) {
      let allRated = true, any = false;
      cols.forEach(id => {
        const mm = id.split('|')[1]; const ss = sentsOf(k, mm)[p]; if (!ss) return; any = true;
        const w = wholeRec(k, mm, p); if (w && (w.rating || w.edited)) return;
        ss.forEach((_, si) => { const r = sRec(k, mm, p, si); if (!r || !r.rating) allRated = false; });
      });
      if (any && allRated) tr.hidden = true;
    }
    tbody.appendChild(tr);
  }
  table.appendChild(tbody);
  sc.innerHTML = ''; sc.appendChild(table);
  const cur = sc.querySelector('tr.wb-row[data-row="' + state.curRow + '"]');
  if (cur) cur.classList.add('cur');
  sc.scrollLeft = sl; sc.scrollTop = st;
  document.getElementById('colDraft').checked = !!state.wbDraft;
  document.getElementById('wbDiff').checked = !!state.wbDiff;
  document.getElementById('wbOnlyUnrated').checked = !!state.wbOnlyUnrated;
}
function gotoRow(p){
  const sc = document.getElementById('wbScroll');
  const rows = sc.querySelectorAll('tr.wb-row');
  if (!rows.length) return;
  if (p < 0) p = 0; if (p > rows.length - 1) p = rows.length - 1;
  state.curRow = p;
  sc.querySelectorAll('tr.cur').forEach(x => x.classList.remove('cur'));
  const tr = sc.querySelector('tr.wb-row[data-row="' + p + '"]');
  if (!tr) return;
  tr.classList.add('cur');
  sc.scrollTo({ top: tr.offsetTop - 46, behavior: 'smooth' });
}

/* ---------- overview: 列 × 题 覆盖表 ---------- */
function renderOverview(){
  const sec = document.getElementById('overviewView');
  const vis = visibleCols();
  const cols = vis.length ? vis : DEFAULT_SHOW.slice();
  const topics = Object.keys(DATA.topics);
  let html = '<div class="cmp-head"><b>总览：列 × 题 覆盖表（' + cols.length + ' 列）</b><span class="hint">每格：该列该题字数 · 已评句/总句 · 段评 · 块评 · 整段改 · ★（星标）；点「打开对照」切到看板</span></div>';
  html += '<div class="ov-wrap"><table class="ov-table"><thead><tr><th>列（体裁 · 模型）</th>' + topics.map(t => '<th>' + esc(DATA.topics[t].label) + '</th>').join('') + '</tr></thead><tbody>';
  cols.forEach(id => {
    const g = id.split('|')[0], m = id.split('|')[1];
    html += '<tr><td class="ov-col"><span class="col-dot" style="background:' + COLORS[m] + '"></span>' + esc(DATA.genres[g]) + ' · ' + esc(MID[m].name) + '</td>';
    topics.forEach(t => {
      const k = t + '|' + g; const mm = DATA.cards[k][m];
      let done = 0, tot = 0;
      sentsOf(k, m).forEach((arr, p) => arr.forEach((_, s) => { tot++; const r = sRecR(k, m, p, s); if (r && r.rating) done++; }));
      const st = isStarred(t, g, m);
      const cnt = countRecs(k, m);
      html += '<td class="ov-cell' + (st ? ' starred' : '') + '"><div class="ov-t">' + (st ? '★ ' : '') + esc(mm.title) + '</div><div class="ov-n">' + mm.count_ws + ' 字（纯 ' + mm.count_pure + '）｜ 已评句 ' + done + '/' + tot + ' ｜ 段评 ' + cnt.para + ' ｜ 块评 ' + cnt.block + ' ｜ 整段改 ' + cnt.whole + (cnt.edits ? ' ｜ 句改 ' + cnt.edits : '') + '</div><div class="ov-ops"><button class="mini ov-open" data-topic="' + t + '" data-genre="' + g + '">打开对照</button></div></td>';
    });
    html += '</tr>';
  });
  html += '</tbody></table></div>';
  sec.innerHTML = html;
  sec.querySelectorAll('.ov-open').forEach(b => b.addEventListener('click', () => {
    const t = b.dataset.topic, g = b.dataset.genre;
    state.topic = t; state.genre = g; state.view = 'board';
    if (!visibleCols().some(id => id.split('|')[0] === g)) presetGenreCols(g);
    render();
  }));
}

/* ---------- export / import ---------- */
function bySentKey(a, b){ const A = a.split('-').map(Number), B = b.split('-').map(Number); return A[0] - B[0] || A[1] - B[1]; }

/* ---------- progress & render ---------- */
function renderProgress(){
  let done = 0, tot = 0, para = 0, blk = 0, whole = 0, edits = 0;
  DATA.keys.forEach(k => MKEYS.forEach(m => {
    sentsOf(k, m).forEach((arr, p) => arr.forEach((_, s) => { tot++; const r = sRecR(k, m, p, s); if (r && r.rating) done++; }));
    const c = countRecs(k, m); para += c.para; blk += c.block; whole += c.whole; edits += c.edits;
  }));
  document.getElementById('prog').innerHTML = '已评句 <b>' + done + '</b>/' + tot + ' ｜ 段评 ' + para + ' ｜ 块评 ' + blk + ' ｜ 整段改 ' + whole + ' ｜ 已改句 ' + edits;
  document.getElementById('colCount').textContent = visibleCols().length;
}
function renderSeg(id, items, activeVal, onPick){
  const box = document.getElementById(id); box.innerHTML = '';
  items.forEach(it => {
    const b = document.createElement('button');
    b.textContent = it.label;
    if (it.val === activeVal) b.classList.add('active');
    b.onclick = () => onPick(it.val);
    box.appendChild(b);
  });
}
function renderTabs(){
  renderSeg('topicSeg', Object.keys(DATA.topics).map(t => ({ val: t, label: DATA.topics[t].tab || DATA.topics[t].short || DATA.topics[t].label })), state.topic, v => { state.topic = v; render(); });
  renderSeg('genreSeg', GENRE_KEYS.map(g => ({ val: g, label: DATA.genres[g] })), state.genre, v => { state.genre = v; render(); });
  document.querySelectorAll('#viewSeg button').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));
  const vis = visibleCols();
  document.getElementById('presetOwner').classList.toggle('active', vis.length === DEFAULT_SHOW.length && vis.every((id, i) => id === DEFAULT_SHOW[i]));
  document.getElementById('presetGenre').classList.toggle('active', vis.length === MKEYS.length && vis.every(id => id.split('|')[0] === state.genre));
  document.getElementById('presetAll').classList.toggle('active', vis.length === ALLCOLS.length);
  document.getElementById('colCount').textContent = vis.length;
}
function render(){
  renderTabs();
  document.getElementById('compareView').hidden = state.view !== 'board';
  document.getElementById('workbenchView').hidden = state.view !== 'workbench';
  document.getElementById('overviewView').hidden = state.view !== 'overview';
  document.getElementById('wbToolbar').hidden = state.view !== 'workbench';
  renderProgress();
  const cp = document.getElementById('colPanel');
  if (!cp.hidden) renderColPanel();
  if (state.view === 'board') renderBoard();
  else if (state.view === 'workbench') renderWorkbench();
  else renderOverview();
}

/* ---------- init ---------- */
document.querySelectorAll('#viewSeg button').forEach(b => { b.onclick = () => { state.view = b.dataset.view; render(); }; });
document.getElementById('btnCopyFull').onclick = copyFullTopic;
document.getElementById('btnBasket').onclick = () => document.getElementById('basketPanel').classList.add('open');
document.getElementById('btnCloseBasket').onclick = () => document.getElementById('basketPanel').classList.remove('open');
document.getElementById('btnCopyAll').onclick = copyAllBasket;
document.getElementById('btnExport').onclick = exportBasketMd;
document.getElementById('btnClear').onclick = () => {
  if (!basket.length) return;
  if (!confirm('清空全部候选句？')) return;
  basket = []; byId.clear(); persistBasket(); document.querySelectorAll('.sent.cand').forEach(el => el.classList.remove('cand')); renderBasket();
};
document.getElementById('presetOwner').onclick = presetOwner;
document.getElementById('presetGenre').onclick = presetGenre;
document.getElementById('presetAll').onclick = presetAll;
document.getElementById('btnDraft').onclick = openDraftModal;
document.getElementById('draftClose').onclick = closeDraftModal;
document.getElementById('draftCopy').onclick = () => copyText(document.getElementById('draftText').value, '定稿已复制');
document.getElementById('draftExport').onclick = () => {
  const k = state.topic + '|' + state.genre;
  download(draftMd(k), '我的定稿_' + k.replace('|', '_') + '_' + DATA.date.replace(/-/g, '') + '.md', 'text/markdown;charset=utf-8');
  toast('已导出定稿 Markdown');
};
document.getElementById('btnExportJsonl').onclick = exportJsonl;
document.getElementById('btnExportReview').onclick = exportReviewMd;
document.getElementById('btnImport').onclick = () => { document.getElementById('fileImport').value = ''; document.getElementById('fileImport').click(); };
document.getElementById('fileImport').onchange = ev => { const f = ev.target.files[0]; if (!f) return; const fr = new FileReader(); fr.onload = () => importText(String(fr.result)); fr.readAsText(f, 'utf-8'); };
document.getElementById('btnBackupJson').onclick = backupJson;
document.getElementById('btnClearReview').onclick = clearReview;
document.getElementById('colDraft').onchange = ev => { state.wbDraft = ev.target.checked; render(); };
document.getElementById('wbDiff').onchange = ev => { state.wbDiff = ev.target.checked; render(); };
document.getElementById('wbOnlyUnrated').onchange = ev => { state.wbOnlyUnrated = ev.target.checked; render(); };
document.getElementById('wbPrev').onclick = () => gotoRow(state.curRow - 1);
document.getElementById('wbNext').onclick = () => gotoRow(state.curRow + 1);
document.getElementById('wbLeft').onclick = () => { const sc = document.getElementById('wbScroll'); sc.scrollBy({ left: -Math.round(sc.clientWidth * 0.7), behavior: 'smooth' }); };
document.getElementById('wbRight').onclick = () => { const sc = document.getElementById('wbScroll'); sc.scrollBy({ left: Math.round(sc.clientWidth * 0.7), behavior: 'smooth' }); };
document.getElementById('wbFit').onclick = () => { document.getElementById('wbScroll').classList.toggle('fit'); };
document.getElementById('dlgClose').onclick = () => saveDialog(true);
document.getElementById('dlgSave').onclick = () => saveDialog(true);
document.getElementById('dlgPrev').onclick = () => goDlg(-1);
document.getElementById('dlgNext').onclick = () => goDlg(1);
document.getElementById('dlgRestore').onclick = () => { if (dlg) document.getElementById('dlgText').value = sentsOf(dlg.k, dlg.model)[dlg.p][dlg.s]; };
document.getElementById('dlgStar').onclick = () => { if (!dlg) return; dlg.starred = !dlg.starred; updateDlgButtons(); };
document.getElementById('dlgBasket').onclick = () => {
  if (!dlg) return;
  const orig = sentsOf(dlg.k, dlg.model)[dlg.p][dlg.s];
  const ta = document.getElementById('dlgText');
  const text = ta.value.trim() ? ta.value : orig;
  const id = basketId(dlg.k, dlg.model, dlg.p, dlg.s);
  toggleBasket(id, text, srcOf(dlg.k, dlg.model), dlg.model, dlg.k.split('|')[0], dlg.k.split('|')[1]);
  updateDlgButtons();
};
document.getElementById('dlg').addEventListener('click', ev => { if (ev.target === document.getElementById('dlg')) saveDialog(true); });
document.getElementById('wClose').onclick = () => saveWholeDlg(true);
document.getElementById('wClose2').onclick = closeWholeDlg;
document.getElementById('wSave').onclick = () => saveWholeDlg(true);
document.getElementById('wRestore').onclick = () => { if (!wd) return; document.getElementById('wText').value = parasOf(wd.k, wd.model)[wd.p] || ''; toast('已填回原段，点「保存并收起」生效'); };
document.getElementById('wClear').onclick = () => { if (!wd) return; saveWholeRec(wd.k, wd.model, wd.p, null); closeWholeDlg(); render(); toast('已清除本段整段改写/评分'); };
document.getElementById('wholeDlg').addEventListener('click', ev => { if (ev.target === document.getElementById('wholeDlg')) saveWholeDlg(true); });
document.getElementById('draftModal').addEventListener('click', ev => { if (ev.target === document.getElementById('draftModal')) closeDraftModal(); });
document.getElementById('dlgCard').setAttribute('tabindex', '-1');
document.getElementById('wCard').setAttribute('tabindex', '-1');
['dlgHead', 'wHead'].forEach(hid => {
  const head = document.getElementById(hid); const card = document.getElementById(hid === 'dlgHead' ? 'dlgCard' : 'wCard');
  let drag = false, sx = 0, sy = 0;
  head.addEventListener('mousedown', e => { if (e.target.closest('button')) return; drag = true; sx = e.clientX; sy = e.clientY; e.preventDefault(); });
  window.addEventListener('mousemove', e => { if (!drag) return; card.style.transform = 'translate(' + (e.clientX - sx) + 'px,' + (e.clientY - sy) + 'px)'; });
  window.addEventListener('mouseup', () => { drag = false; });
});

/* ---------- local file persistence (File System Access API) ---------- */
document.getElementById('btnSaveFile').onclick = async () => {
  if (typeof window.showSaveFilePicker !== 'function') { toast('此浏览器不支持直接写本地文件：记录只存浏览器本地，请用「导出 JSONL」备份'); return; }
  try {
    fileHandle = await window.showSaveFilePicker({ suggestedName: REVIEW_FILE, types: [{ description: '审稿记录 JSON（v5）', accept: { 'application/json': ['.json'] } }] });
    await writeFileNow(); toast('已开始自动保存到 ' + fileHandle.name);
  } catch(e) { if (e && e.name !== 'AbortError') toast('选择文件失败：' + ((e && e.message) || e)); }
};
document.getElementById('btnOpenFile').onclick = async () => {
  if (typeof window.showOpenFilePicker !== 'function') { toast('此浏览器不支持直接读本地文件：请用「导入 JSONL」'); return; }
  try {
    const hs = await window.showOpenFilePicker({ multiple: false, types: [{ description: '审稿记录 JSON（v5 / 兼容 v4）', accept: { 'application/json': ['.json'] } }] });
    const h = hs[0]; const f = await h.getFile(); const obj = JSON.parse(await f.text());
    if (!setReviewObj(obj)) { toast('文件不是审稿记录（schema 不符）'); return; }
    fileHandle = h; lastSavedAt = hhmmss(); renderSaveStatus(); toast('已读入 ' + h.name + '，之后的修改会自动写回该文件');
  } catch(e) { if (e && e.name !== 'AbortError') toast('读入失败：' + ((e && e.message) || e)); }
};
document.getElementById('hoverCard').addEventListener('mouseenter', () => clearTimeout(hoverTimer));
document.getElementById('hoverCard').addEventListener('mouseleave', scheduleHideHover);
window.addEventListener('scroll', () => { const hc = document.getElementById('hoverCard'); if (hc && !hc.hidden && !hc.matches(':hover')) hideHoverCard(); }, true);
renderSaveStatus();

render();
renderBasket();

/* ---------- v4 UI: 顶栏菜单、横向滚轮、帮助 ---------- */
function syncBrand(){
  document.title = (DATA.title || '改写对比工作台') + (DATA.date ? ' · ' + DATA.date : '');
  const box = document.getElementById('brandTitle'); if (!box) return;
  box.textContent = '';
  const name = document.createElement('b'); name.textContent = DATA.titleShort || DATA.title || '改写对比工作台';
  box.appendChild(name);
  if (DATA.date) { const d = document.createElement('span'); d.className = 'brand-date'; d.textContent = DATA.date; box.appendChild(d); }
  const meta = document.getElementById('helpMeta');
  if (meta) meta.textContent = [DATA.credit, DATA.license].filter(Boolean).join(' · ');
  const repo = document.getElementById('helpRepo');
  if (repo && DATA.repo) { repo.href = DATA.repo; repo.hidden = false; }
  if (DATA.subtitle) { const sub = document.getElementById('helpSub'); if (sub) sub.textContent = DATA.subtitle; }
}
syncBrand();
function setMenu(btnId, menuId, open){
  const btn = document.getElementById(btnId), menu = document.getElementById(menuId);
  if (!btn || !menu) return;
  menu.hidden = !open;
  btn.setAttribute('aria-expanded', String(open));
}
function closeMenus(except){
  [['btnColPanel', 'colPanel'], ['btnSaveMenu', 'saveMenu']].forEach(pair => { if (pair[1] !== except) setMenu(pair[0], pair[1], false); });
}
document.getElementById('btnColPanel').onclick = ev => {
  ev.stopPropagation();
  const menu = document.getElementById('colPanel'); const open = menu.hidden;
  closeMenus('colPanel'); setMenu('btnColPanel', 'colPanel', open);
  if (open) renderColPanel();
};
document.getElementById('btnSaveMenu').onclick = ev => {
  ev.stopPropagation();
  const menu = document.getElementById('saveMenu'); const open = menu.hidden;
  closeMenus('saveMenu'); setMenu('btnSaveMenu', 'saveMenu', open);
};
document.getElementById('btnColPanelClose').onclick = ev => { ev.stopPropagation(); setMenu('btnColPanel', 'colPanel', false); };
['colPanel', 'saveMenu'].forEach(id => document.getElementById(id).addEventListener('click', ev => ev.stopPropagation()));
document.addEventListener('click', () => closeMenus());
document.addEventListener('keydown', ev => { if (ev.key === 'Escape') closeMenus(); });

const btnHelp = document.getElementById('btnHelp'), helpDlg = document.getElementById('helpDlg');
if (btnHelp && helpDlg) {
  btnHelp.onclick = () => { closeMenus(); helpDlg.hidden = false; };
  document.getElementById('helpClose').onclick = () => { helpDlg.hidden = true; };
  helpDlg.addEventListener('click', ev => { if (ev.target === helpDlg) helpDlg.hidden = true; });
}

/* 列区滚轮：竖直滚轮 → 横向 scrollLeft（Shift / 触摸板横滑同样）；Alt+滚轮 → 上下滚动。 */
function bindColumnScroll(el){
  if (!el) return;
  el.addEventListener('wheel', ev => {
    if (ev.ctrlKey) return;
    const max = el.scrollWidth - el.clientWidth;
    if (max <= 1) return;
    const ax = Math.abs(ev.deltaX), ay = Math.abs(ev.deltaY);
    const unit = ev.deltaMode === 1 ? 32 : ev.deltaMode === 2 ? el.clientWidth : 1;
    if (ev.altKey) { el.scrollTop += ev.deltaY * unit; ev.preventDefault(); return; }
    const d = ax > ay ? ev.deltaX : ev.deltaY;
    if (!d) return;
    el.scrollLeft = Math.max(0, Math.min(max, el.scrollLeft + d * unit));
    ev.preventDefault();
  }, { passive: false });
  el.addEventListener('keydown', ev => {
    if (ev.target !== el) return;
    if (ev.key === 'ArrowLeft') { el.scrollLeft -= 220; ev.preventDefault(); }
    else if (ev.key === 'ArrowRight') { el.scrollLeft += 220; ev.preventDefault(); }
    else if (ev.key === 'PageDown') { el.scrollTop += el.clientHeight * 0.85; ev.preventDefault(); }
    else if (ev.key === 'PageUp') { el.scrollTop -= el.clientHeight * 0.85; ev.preventDefault(); }
  });
}
bindColumnScroll(document.getElementById('compare'));
bindColumnScroll(document.getElementById('wbScroll'));
/* 列区可聚焦，给键盘一个入口（点击列区空白处即可用 ←/→、PageUp/PageDown）。 */
['compare', 'wbScroll'].forEach(id => { const el = document.getElementById(id); if (el) el.title = '滚轮横向滚动 · Alt+滚轮上下 · ←/→ 横移'; });
