/* 改写对比工作台 v4 · storage.js — localStorage、可选本地 JSON 自动写盘、导出 / 导入 / 迁移。 */
let fileHandle = null, lastSavedAt = '', hoverTimer = null;
function hhmmss(){ const d = new Date(); return pad2(d.getHours()) + ':' + pad2(d.getMinutes()) + ':' + pad2(d.getSeconds()); }
function renderSaveStatus(){
  const el = document.getElementById('saveStatus'); if (!el) return;
  if (fileHandle) { el.textContent = '已写入 ' + fileHandle.name + ' ' + (lastSavedAt || ''); el.classList.add('ok'); }
  else { el.textContent = '仅浏览器本地'; el.classList.remove('ok'); }
  const btn = document.getElementById('btnSaveMenu'); if (btn) btn.classList.toggle('saved', !!fileHandle);
}
function reviewSnap(withSavedAt){
  const out = { schema: SCHEMA, app: 'rewrite-workbench', appVersion: '4.0.0', boardId: DATA.boardId || '', date: DATA.date, topic: DATA.topic || '', cards: JSON.parse(JSON.stringify(review.cards || {})), stars: review.stars.slice(), columnOrder: review.columnOrder.map(x => x.slice()), showCols: review.showCols.slice() };
  if (withSavedAt) out.savedAt = iso8();
  return out;
}
function buildDiskObj(){
  const out = reviewSnap(false);
  Object.keys(out.cards).forEach(k => {
    if (!DATA.cards[k]) return;
    MKEYS.forEach(m => {
      const rm = out.cards[k][m]; if (!rm) return;
      Object.keys(rm.sentence || {}).forEach(sk => { const a = sk.split('-'); const orig = (sentsOf(k, m)[+a[0]] || [])[+a[1]]; if (orig !== undefined && rm.sentence[sk].original === undefined) rm.sentence[sk].original = orig; });
      Object.keys(rm.para || {}).forEach(pk => { const orig = parasOf(k, m)[+pk]; if (orig !== undefined && rm.para[pk].original === undefined) rm.para[pk].original = orig; });
      Object.keys(rm.block || {}).forEach(bk => { const orig = blockOrigOf(k, m, bk); if (orig !== undefined && rm.block[bk].original === undefined) rm.block[bk].original = orig; });
      Object.keys(rm.whole || {}).forEach(pk => { const orig = parasOf(k, m)[+pk]; if (orig !== undefined && rm.whole[pk].original === undefined) rm.whole[pk].original = orig; });
    });
  });
  out.savedAt = iso8();
  out.date = DATA.date;
  out.modelOrder = MKEYS;
  out.ledgerCollapsed = ledgerCollapsed;
  out.boardId = DATA.boardId || '';
  out.versionTag = VERSION_TAG;
  out.note = 'schema v5：cards[题|体裁][模型键] = {sentence:{p-s:{rating,edited,tags,note,starred,updatedAt,original}}, para:{p:{rating,note,updatedAt,original}}, block:{h1 | h2:{i} | quote:{i} | em:{i}: {rating,note,updatedAt,original}}, whole:{p:{edited,rating,note,updatedAt,original}}}；顶层 stars / columnOrder / showCols = 星标与列配置。';
  return out;
}
function persistReview(){ saveJSON(RKEY, reviewSnap(true)); if (fileHandle) writeFileNow(); }
async function writeFileNow(){
  if (!fileHandle) return;
  try {
    const data = buildDiskObj();
    const w = await fileHandle.createWritable();
    await w.write(JSON.stringify(data, null, 2));
    await w.close();
    lastSavedAt = hhmmss(); renderSaveStatus();
  } catch(e) { toast('写入本地文件失败：' + (e && e.message ? e.message : e)); fileHandle = null; renderSaveStatus(); }
}
function backupJson(){
  download(REVIEW_FILE, 'application/json;charset=utf-8', JSON.stringify(buildDiskObj(), null, 2));
  toast('已导出备份 JSON（' + REVIEW_FILE + '）');
}
function setReviewObj(obj){
  if (!obj || !obj.cards || (obj.schema !== SCHEMA && obj.schema !== 'lawyerh-rewrite-feedback-v4')) return false;
  review = defaultReview();
  review.cards = normalizeCards(obj.cards);
  if (obj.schema === SCHEMA) {
    if (Array.isArray(obj.stars)) review.stars = obj.stars.filter(validStarId);
    if (obj.columnOrder || obj.showCols) applyColMeta(obj);
    if (typeof obj.ledgerCollapsed === 'boolean') ledgerCollapsed = obj.ledgerCollapsed;
  }
  persistReview(); render(); renderBasket();
  return true;
}

function exportJsonl(){
  const rows = [];
  DATA.keys.forEach(k => {
    const t = k.split('|')[0], g = k.split('|')[1];
    MKEYS.forEach(m => {
      const rm = rmOf(k, m); if (!rm) return;
      Object.keys(rm.sentence || {}).sort(bySentKey).forEach(sk => {
        const rec = rm.sentence[sk]; const a = sk.split('-').map(Number);
        const orig = (sentsOf(k, m)[a[0]] || [])[a[1]]; if (orig === undefined) return;
        rows.push({ schema: SCHEMA, type: 'sentence', topic: t, genre: g, model: m, paraIdx: a[0], sentIdx: a[1], original: orig, edited: rec.edited || '', rating: rec.rating || null, ratingLabel: rec.rating ? RATINGS[rec.rating] : '', tags: rec.tags || [], note: rec.note || '', starred: !!rec.starred, updatedAt: rec.updatedAt || '' });
      });
      Object.keys(rm.para || {}).sort((a, b) => +a - +b).forEach(pk => {
        const rec = rm.para[pk]; const p = +pk; const orig = parasOf(k, m)[p]; if (orig === undefined) return;
        rows.push({ schema: SCHEMA, type: 'para', topic: t, genre: g, model: m, paraIdx: p, sentIdx: null, original: orig, edited: '', rating: rec.rating || null, ratingLabel: rec.rating ? RATINGS[rec.rating] : '', tags: rec.tags || [], note: rec.note || '', starred: false, updatedAt: rec.updatedAt || '' });
      });
      Object.keys(rm.block || {}).forEach(bk => {
        const rec = rm.block[bk]; const orig = blockOrigOf(k, m, bk); if (orig === undefined) return;
        rows.push({ schema: SCHEMA, type: 'block', blockKey: bk, blockType: bk.split(':')[0], topic: t, genre: g, model: m, paraIdx: null, sentIdx: null, original: orig, edited: '', rating: rec.rating || null, ratingLabel: rec.rating ? RATINGS[rec.rating] : '', tags: rec.tags || [], note: rec.note || '', starred: false, updatedAt: rec.updatedAt || '' });
      });
      Object.keys(rm.whole || {}).sort((a, b) => +a - +b).forEach(pk => {
        const rec = rm.whole[pk]; const p = +pk; const orig = parasOf(k, m)[p]; if (orig === undefined) return;
        rows.push({ schema: SCHEMA, type: 'whole', topic: t, genre: g, model: m, paraIdx: p, sentIdx: null, blockKey: null, original: orig, edited: rec.edited || '', rating: rec.rating || null, ratingLabel: rec.rating ? RATINGS[rec.rating] : '', tags: rec.tags || [], note: rec.note || '', starred: false, updatedAt: rec.updatedAt || '' });
      });
    });
  });
  if (!rows.length) { toast('还没有任何评分或修改'); return; }
  download(rows.map(r => JSON.stringify(r)).join('\n') + '\n', '评分复盘_' + DATA.date.replace(/-/g, '') + '_' + VERSION_TAG + '.jsonl', 'application/x-ndjson');
  toast('已导出 ' + rows.length + ' 条 JSONL');
}
function exportReviewMd(){
  const out = ['# 评分复盘 · ' + DATA.date + ' · 工作台 ' + VERSION_TAG, ''];
  let any = 0;
  if (review.stars.length) {
    out.push('## ★ 星标选定（' + review.stars.length + '）', '');
    review.stars.forEach(s => { const a = s.split('|'); out.push('- ' + a[0] + ' ' + DATA.topics[a[0]].short + ' · ' + DATA.genres[a[1]] + ' · ' + MID[a[2]].name); });
    out.push(''); any++;
  }
  DATA.keys.forEach(k => {
    const t = DATA.topics[k.split('|')[0]], g = DATA.genres[k.split('|')[1]];
    MKEYS.forEach(m => {
      const rm = rmOf(k, m); if (!rm) return;
      const bks = Object.keys(rm.block || {}), pks = Object.keys(rm.para || {}).sort((a, b) => +a - +b), wks = Object.keys(rm.whole || {}).sort((a, b) => +a - +b), sks = Object.keys(rm.sentence || {}).sort(bySentKey);
      if (!bks.length && !pks.length && !wks.length && !sks.length) return;
      out.push('## ' + t.label + ' · ' + g + ' · ' + MID[m].name, '');
      bks.forEach(bk => {
        const rec = rm.block[bk]; const orig = blockOrigOf(k, m, bk) || '';
        out.push('- [' + (BLOCK_LABEL[bk.split(':')[0]] || '块') + ' · block.' + bk + '] ' + (rec.rating ? RATINGS[rec.rating] + '（' + rec.rating + '）' : '未打分') + (rec.note ? ' ｜ 评语：' + rec.note : '') + ' ｜ 原文：' + (orig.length > 60 ? orig.slice(0, 60) + '…' : orig));
        any++;
      });
      if (bks.length) out.push('');
      pks.forEach(pk => { const rec = rm.para[pk]; out.push('- 段' + (+pk + 1) + (rec.rating ? ' ｜ 段评：' + RATINGS[rec.rating] + '（' + rec.rating + '）' : '') + (rec.note ? ' ｜ 评语：' + rec.note : '')); any++; });
      if (pks.length) out.push('');
      wks.forEach(pk => {
        const rec = rm.whole[pk];
        out.push('### 段' + (+pk + 1) + ' · 整段改写 ｜ ' + (rec.rating ? RATINGS[rec.rating] + '（' + rec.rating + '）' : '未评级'));
        out.push('- 原段：' + (parasOf(k, m)[+pk] || ''));
        if (rec.edited && rec.edited.trim()) out.push('- 改后段：' + rec.edited);
        if (rec.note) out.push('- 评语：' + rec.note);
        out.push(''); any++;
      });
      sks.forEach(sk => {
        const rec = rm.sentence[sk]; const a = sk.split('-').map(Number);
        const orig = (sentsOf(k, m)[a[0]] || [])[a[1]]; if (orig === undefined) return;
        any++;
        out.push('### 段' + (a[0] + 1) + ' · 句' + (a[1] + 1) + ' ｜ ' + (rec.rating ? RATINGS[rec.rating] + '（' + rec.rating + '）' : '未评级') + (rec.starred ? ' ｜ ★重点摘录' : ''));
        out.push('- 原句：' + orig);
        if (rec.edited && rec.edited.trim() && rec.edited.trim() !== orig) out.push('- 改后：' + rec.edited);
        if (rec.tags && rec.tags.length) out.push('- 标签：' + rec.tags.join('、'));
        if (rec.note) out.push('- 评语：' + rec.note);
        out.push('');
      });
      out.push('');
    });
  });
  if (!any) { toast('还没有任何评分或修改'); return; }
  download(out.join('\n'), '评分复盘_' + DATA.date.replace(/-/g, '') + '_' + VERSION_TAG + '.md', 'text/markdown;charset=utf-8');
  toast('已导出复盘 Markdown');
}
function importText(text){
  const trimmed = String(text || '').trim();
  if (trimmed.startsWith('{')) {
    try {
      const obj = JSON.parse(trimmed);
      if (obj && obj.cards) { const ok = setReviewObj(obj); if (ok) toast('已导入评审 JSON'); else toast('JSON 结构不符'); return ok; }
    } catch(e) {}
  }
  return importJsonlText(trimmed);
}
function importJsonlText(text){
  let ok = 0, bad = 0;
  text.split(/\r?\n/).forEach(line => {
    line = line.trim(); if (!line) return;
    let o; try { o = JSON.parse(line); } catch(e) { bad++; return; }
    if (!o || !o.topic || !o.genre || !o.model) { bad++; return; }
    const k = o.topic + '|' + o.genre;
    if (!DATA.cards[k] || MKEYS.indexOf(o.model) < 0) { bad++; return; }
    const rm = rmodel(k, o.model);
    const base = { rating: o.rating || 0, edited: o.edited || '', tags: o.tags || [], note: o.note || '', starred: !!o.starred, updatedAt: o.updatedAt || iso8() };
    if (o.type === 'block' && o.blockKey) { const r = Object.assign({}, base); delete r.edited; delete r.starred; rm.block[o.blockKey] = r; }
    else if (o.type === 'block' || o.type === 'para') { const r = Object.assign({}, base); delete r.edited; delete r.starred; rm.para[String(o.paraIdx)] = r; }
    else if (o.type === 'whole') { const r = Object.assign({}, base); delete r.starred; rm.whole[String(o.paraIdx)] = r; }
    else { rm.sentence[o.paraIdx + '-' + o.sentIdx] = base; }
    ok++;
  });
  persistReview(); render();
  toast('导入 ' + ok + ' 条' + (bad ? '，跳过 ' + bad + ' 条' : ''));
}
function clearReview(){
  if (!confirm('清空全部评分与修改？（星标、列顺序、候选句不受影响）')) return;
  review.cards = {};
  persistReview(); render();
  toast('已清空评分与修改');
}
