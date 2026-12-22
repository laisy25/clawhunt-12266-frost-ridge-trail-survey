/* 霜岭雪道巡检志 · 交互层（五视图切换 / 96 枚标记补间 / 播放 / 键盘 / 深链 / 导出 / 响应式）
 * 只操作 DOM；模型、文案、几何全部来自 engine.js（window.FrostEngine）。
 */
(function () {
  'use strict';
  var E = window.FrostEngine;
  var SVGNS = 'http://www.w3.org/2000/svg';
  var body = document.body;
  var $ = function (sel) { return document.querySelector(sel); };
  var $$ = function (sel) { return Array.prototype.slice.call(document.querySelectorAll(sel)); };

  var dom = {};
  var state = { view: 'trail', trail: 't1', seg: '' };
  var W = 900, H = 400;
  var markEls = {};
  var staticGroups = {};
  var live = null;       // 当前已渲染的数值帧
  var anim = null;       // {from, to, view, frame, t0, dur, raf}
  var play = { on: false, timer: 0, speed: 1 };
  var toastTimer = 0;
  var resizeRaf = 0;
  var mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;

  function reduced() { return !!(mq && mq.matches); }
  function nowMs() { return (window.performance && window.performance.now) ? window.performance.now() : Date.now(); }
  function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }

  // ---------------------------------------------------------------- DOM 助手
  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    setAttrs(n, attrs);
    if (text !== undefined && text !== null) { n.textContent = String(text); }
    return n;
  }
  function svgEl(tag, attrs) {
    var n = document.createElementNS(SVGNS, tag);
    setAttrs(n, attrs);
    return n;
  }
  function setAttrs(n, attrs) {
    if (!attrs) { return; }
    Object.keys(attrs).forEach(function (k) {
      if (attrs[k] === null || attrs[k] === undefined) { return; }
      n.setAttribute(k, String(attrs[k]));
    });
  }
  function clearNode(n) { while (n.firstChild) { n.removeChild(n.firstChild); } }
  function buildNode(d) {
    if (typeof d === 'string') { return document.createTextNode(d); }
    if (d.tag === 'g') {
      var g = svgEl('g', d.attrs);
      (d.children || []).forEach(function (c) { g.appendChild(buildNode(c)); });
      return g;
    }
    var node = svgEl(d.tag, d.attrs);
    if (d.text !== undefined && d.text !== null) { node.textContent = String(d.text); }
    return node;
  }

  // ---------------------------------------------------------------- 控件构建
  function buildControls() {
    E.VIEWS.forEach(function (v, i) {
      var b = el('button', {
        type: 'button', 'class': 'view-tab', role: 'tab', 'data-testid': 'view-tab', 'data-view': v,
        'data-index': '0' + (i + 1), 'aria-selected': 'false', 'aria-controls': 'chart', tabindex: '-1'
      }, E.VIEW_BY_ID[v].name);
      b.addEventListener('click', function () { setView(v); });
      dom.tabs.appendChild(b);
    });
    dom.tabs.addEventListener('keydown', onTabKey);

    E.TRAIL_IDS.forEach(function (t) {
      var b = el('button', {
        type: 'button', 'class': 'trail-btn', role: 'radio', 'data-testid': 'trail-btn', 'data-trail': t,
        'aria-checked': 'false', tabindex: '-1'
      });
      b.appendChild(el('span', { 'class': 'tr-dot', 'aria-hidden': 'true' }));
      b.appendChild(document.createTextNode(E.TRAIL_BY_ID[t].name));
      b.addEventListener('click', function () { setTrail(t); });
      dom.trailGroup.appendChild(b);
    });
    dom.trailGroup.addEventListener('keydown', onTrailGroupKey);

    E.SEG_IDS.forEach(function (sid) {
      var b = el('button', {
        type: 'button', 'class': 'legend-item', 'data-testid': 'legend-item', 'data-seg': sid, 'aria-pressed': 'false',
        title: '桩段 ' + E.SEG_BY_ID[sid].label + '：' + E.SEG_BY_ID[sid].range
      });
      b.appendChild(el('span', { 'class': 'lg-name' }, E.SEG_BY_ID[sid].label));
      b.appendChild(document.createTextNode(' '));
      b.appendChild(el('span', { 'class': 'lg-mean' }, E.SEG_BY_ID[sid].range));
      b.addEventListener('click', function () { onLegendClick(sid); });
      dom.legend.appendChild(b);
    });
  }

  function buildKpis() {
    var kp = E.kpis();
    Object.keys(kp).forEach(function (k) {
      var v = $('[data-testid="kpi-' + k + '"]');
      var s = $('[data-testid="kpi-' + k + '-sub"]');
      if (v) { v.textContent = kp[k][0]; }
      if (s) { s.textContent = kp[k][1]; }
    });
  }

  function buildTable() {
    var tbl = el('table', { 'data-testid': 'data-table' });
    var cap = el('caption', null, '霜岭雪场 2026 开板前巡检数据表（96 行 × 12 列）');
    tbl.appendChild(cap);
    var thead = el('thead');
    var tr = el('tr');
    E.tableHeaders().forEach(function (h) {
      tr.appendChild(el('th', { scope: 'col' }, h));
    });
    thead.appendChild(tr);
    tbl.appendChild(thead);
    var tbody = el('tbody');
    E.tableRows().forEach(function (row, i) {
      var key = E.TRAIL_IDS[Math.floor(i / 12)] + '-' + E.SEG_IDS[i % 12];
      var r = el('tr', { 'data-key': key });
      row.forEach(function (c, j) {
        var td = el('td', null, c);
        if (j === 10) {
          td.className = c === '高风险' ? 'risk-high' : (c === '注意' ? 'risk-watch' : 'risk-safe');
        }
        r.appendChild(td);
      });
      tbody.appendChild(r);
    });
    tbl.appendChild(tbody);
    clearNode(dom.tableWrap);
    dom.tableWrap.appendChild(tbl);
  }

  // ---------------------------------------------------------------- 静态层 / 标记 / 动态层
  function buildStaticGroups() {
    clearNode(dom.staticLayers);
    staticGroups = {};
    E.VIEWS.forEach(function (v) {
      var g = svgEl('g', { 'data-testid': 'static-' + v, opacity: '0' });
      staticGroups[v] = g;
      dom.staticLayers.appendChild(g);
    });
  }
  function renderStaticGroup(view, st) {
    var g = staticGroups[view];
    if (!g) { return; }
    clearNode(g);
    E.staticDescriptors(view, st || state, W, H).forEach(function (d) { g.appendChild(buildNode(d)); });
  }

  function buildMarks() {
    clearNode(dom.markLayer);
    markEls = {};
    E.TRAIL_IDS.forEach(function (t) {
      E.SEG_IDS.forEach(function (sid) {
        var key = t + '-' + sid;
        var p = svgEl('path', { 'data-testid': 'mark', 'data-key': key, 'data-trail': t, 'data-seg': sid });
        p.addEventListener('mouseenter', function () { showTooltip(t, sid, p); });
        p.addEventListener('mouseleave', hideTooltip);
        p.addEventListener('click', function () { onMarkClick(t, sid); });
        dom.markLayer.appendChild(p);
        markEls[key] = p;
      });
    });
  }

  function buildDynamic() {
    clearNode(dom.bandLayer);
    clearNode(dom.segLayer);
    clearNode(dom.ringLayer);
    clearNode(dom.labelLayer);
    dom.band = svgEl('rect', { 'data-testid': 'row-band', fill: E.C.focus, opacity: '0', 'data-visible': 'false' });
    dom.segBand = svgEl('rect', { 'data-testid': 'seg-band', fill: E.C.select, opacity: '0', 'data-visible': 'false' });
    dom.segRule = svgEl('line', {
      'data-testid': 'seg-rule', stroke: E.C.select, 'stroke-width': '1.6', 'stroke-dasharray': '3 4',
      opacity: '0', 'data-visible': 'false'
    });
    dom.ring = svgEl('circle', {
      'data-testid': 'focus-ring', fill: E.C.focus, 'fill-opacity': '0.04', stroke: E.C.focus,
      'stroke-width': '1.6', 'stroke-dasharray': '3 4', opacity: '0', 'data-visible': 'false'
    });
    dom.note = svgEl('text', { 'data-testid': 'focus-note', fill: E.C.ink, opacity: '0', 'data-visible': 'false' });
    dom.bandLayer.appendChild(dom.band);
    dom.segLayer.appendChild(dom.segBand);
    dom.segLayer.appendChild(dom.segRule);
    dom.ringLayer.appendChild(dom.ring);
    dom.labelLayer.appendChild(dom.note);
  }

  function buildLayers() {
    buildStaticGroups();
    E.VIEWS.forEach(function (v) { renderStaticGroup(v, state); });
    buildMarks();
    buildDynamic();
  }

  // ---------------------------------------------------------------- 帧的表示 / 插值 / 应用
  function frameOf(lay) {
    var f = lay.frame || E.frame(lay.view, W, H);
    return {
      view: lay.view, trail: lay.trail, seg: lay.seg,
      markers: lay.markers, band: lay.band, segBand: lay.segBand, segRule: lay.segRule,
      ring: lay.ring, note: lay.note, statics: lay.statics, compact: f.compact, frame: f
    };
  }
  function cloneMarker(m) {
    return {
      key: m.key, trail: m.trail, seg: m.seg, kind: m.kind, risk: m.risk,
      x: m.x, y: m.y, w: m.w, h: m.h, r: m.r, cx: m.cx, cy: m.cy, rot: m.rot, len: m.len,
      opacity: m.opacity, strokeWidth: m.strokeWidth, fill: m.fill, stroke: m.stroke,
      selected: m.selected, segSelected: m.segSelected, visible: m.visible
    };
  }
  function snap(fr, view) {
    var byKey = {};
    var ms = fr.markers.map(function (m) { var c = cloneMarker(m); byKey[c.key] = c; return c; });
    return {
      view: view, markers: ms, byKey: byKey,
      band: { x: fr.band.x, y: fr.band.y, w: fr.band.w, h: fr.band.h, rx: fr.band.rx, opacity: fr.band.opacity, visible: fr.band.visible },
      segBand: { x: fr.segBand.x, y: fr.segBand.y, w: fr.segBand.w, h: fr.segBand.h, rx: fr.segBand.rx, opacity: fr.segBand.opacity, visible: fr.segBand.visible },
      segRule: { x1: fr.segRule.x1, y1: fr.segRule.y1, x2: fr.segRule.x2, y2: fr.segRule.y2, opacity: fr.segRule.opacity, visible: fr.segRule.visible },
      ring: { cx: fr.ring.cx, cy: fr.ring.cy, r: fr.ring.r, opacity: fr.ring.opacity, visible: fr.ring.visible },
      note: { text: fr.note.text, x: fr.note.x, y: fr.note.y, opacity: fr.note.opacity, visible: fr.note.visible },
      statics: { trail: fr.statics.trail, profile: fr.statics.profile, pulse: fr.statics.pulse, vane: fr.statics.vane, ledger: fr.statics.ledger }
    };
  }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function interp(from, to, t) {
    var ms = to.markers.map(function (tm) {
      var fm = from.byKey[tm.key];
      var m = {
        key: tm.key, trail: tm.trail, seg: tm.seg, kind: tm.kind, risk: tm.risk,
        fill: tm.fill, stroke: tm.stroke, selected: tm.selected, segSelected: tm.segSelected,
        opacity: lerp(fm.opacity, tm.opacity, t),
        strokeWidth: lerp(fm.strokeWidth, tm.strokeWidth, t)
      };
      ['x', 'y', 'w', 'h', 'r', 'cx', 'cy', 'rot', 'len'].forEach(function (k) { m[k] = lerp(fm[k], tm[k], t); });
      m.visible = m.opacity > 0.01 && m.w > 0.05 && m.h > 0.05;
      return m;
    });
    function lp(a, b, keys) { var o = {}; keys.forEach(function (k) { o[k] = lerp(a[k], b[k], t); }); return o; }
    var band = lp(from.band, to.band, ['x', 'y', 'w', 'h', 'rx', 'opacity']);
    band.visible = band.opacity > 0.01;
    var segBand = lp(from.segBand, to.segBand, ['x', 'y', 'w', 'h', 'rx', 'opacity']);
    segBand.visible = segBand.opacity > 0.01;
    var segRule = lp(from.segRule, to.segRule, ['x1', 'y1', 'x2', 'y2', 'opacity']);
    segRule.visible = segRule.opacity > 0.01;
    var ring = lp(from.ring, to.ring, ['cx', 'cy', 'r', 'opacity']);
    ring.visible = ring.opacity > 0.01;
    var note = { text: to.note.text, x: lerp(from.note.x, to.note.x, t), y: lerp(from.note.y, to.note.y, t), opacity: lerp(from.note.opacity, to.note.opacity, t) };
    note.visible = note.opacity > 0.01;
    var statics = {};
    E.VIEWS.forEach(function (v) { statics[v] = lerp(from.statics[v], to.statics[v], t); });
    return {
      markers: ms, band: band, segBand: segBand, segRule: segRule, ring: ring, note: note, statics: statics
    };
  }
  function applyFrame(fr, view, frameF, compact) {
    var f = frameF;
    fr.markers.forEach(function (m) {
      var n = markEls[m.key];
      if (!n) { return; }
      n.setAttribute('d', E.shapePath(view, m, f));
      n.setAttribute('data-x', E.f2(m.x));
      n.setAttribute('data-y', E.f2(m.y));
      n.setAttribute('data-w', E.f2(m.w));
      n.setAttribute('data-h', E.f2(m.h));
      n.setAttribute('data-r', E.f2(m.r));
      n.setAttribute('data-cx', E.f2(m.cx));
      n.setAttribute('data-cy', E.f2(m.cy));
      n.setAttribute('data-rot', E.f2(m.rot));
      n.setAttribute('data-len', E.f2(m.len));
      n.setAttribute('data-opacity', E.f2(m.opacity));
      n.setAttribute('data-visible', m.visible ? 'true' : 'false');
      n.setAttribute('data-selected', m.selected ? 'true' : 'false');
      n.setAttribute('data-seg-selected', m.segSelected ? 'true' : 'false');
      n.setAttribute('fill', m.fill);
      n.setAttribute('stroke', m.stroke);
      n.setAttribute('stroke-width', E.f2(m.strokeWidth));
      n.setAttribute('opacity', E.f2(m.opacity));
    });
    E.VIEWS.forEach(function (v) {
      if (staticGroups[v]) { staticGroups[v].setAttribute('opacity', E.f2(fr.statics[v])); }
    });
    var b = fr.band;
    setAttrs(dom.band, {
      x: E.f2(b.x), y: E.f2(b.y), width: E.f2(b.w), height: E.f2(b.h), rx: E.f2(b.rx),
      opacity: E.f2(b.opacity), 'data-visible': b.visible ? 'true' : 'false'
    });
    var sb = fr.segBand;
    setAttrs(dom.segBand, {
      x: E.f2(sb.x), y: E.f2(sb.y), width: E.f2(sb.w), height: E.f2(sb.h), rx: E.f2(sb.rx),
      opacity: E.f2(sb.opacity), 'data-visible': sb.visible ? 'true' : 'false'
    });
    var sr = fr.segRule;
    setAttrs(dom.segRule, {
      x1: E.f2(sr.x1), y1: E.f2(sr.y1), x2: E.f2(sr.x2), y2: E.f2(sr.y2),
      opacity: E.f2(sr.opacity), 'data-visible': sr.visible ? 'true' : 'false'
    });
    var rg = fr.ring;
    setAttrs(dom.ring, {
      cx: E.f2(rg.cx), cy: E.f2(rg.cy), r: E.f2(rg.r),
      opacity: E.f2(rg.opacity), 'data-visible': rg.visible ? 'true' : 'false'
    });
    var nt = fr.note;
    setAttrs(dom.note, {
      x: E.f2(nt.x), y: E.f2(nt.y), opacity: E.f2(nt.opacity),
      'data-visible': nt.visible ? 'true' : 'false',
      'font-size': compact ? '9.2' : '11', 'font-family': E.FONTS.body
    });
    if (dom.note.textContent !== nt.text) { dom.note.textContent = nt.text; }
  }

  // ---------------------------------------------------------------- 过渡
  function finishAnim() {
    if (!anim) { return; }
    var a = anim;
    anim = null;
    if (a.raf) { cancelAnimationFrame(a.raf); }
    applyFrame(a.to, a.view, a.frame, a.frame.compact);
    live = snap(a.to, a.view);
    body.dataset.animating = 'false';
    body.dataset.animT = '1';
  }
  function stepAnim() {
    if (!anim) { return; }
    var elapsed = nowMs() - anim.t0;
    var raw = elapsed / anim.dur;
    if (raw >= 1) { finishAnim(); return; }
    var t = easeOutCubic(raw);
    var fr = interp(anim.from, anim.to, t);
    applyFrame(fr, anim.view, anim.frame, anim.frame.compact);
    body.dataset.animT = String(t);
    live = snap(fr, anim.view);
    anim.raf = requestAnimationFrame(stepAnim);
  }
  function startAnim(nextState, kind) {
    if (anim) {
      if (anim.raf) { cancelAnimationFrame(anim.raf); }
      anim = null;
    }
    var lay = E.layout(nextState.view, nextState, W, H);
    var toFr = frameOf(lay);
    var dur = E.DUR[kind] || 0;
    if (reduced() || !dur || !live) {
      applyFrame(toFr, nextState.view, toFr.frame, toFr.frame.compact);
      live = snap(toFr, nextState.view);
      body.dataset.animating = 'false';
      body.dataset.animT = '1';
      return;
    }
    var from = live;
    var t0 = nowMs();
    anim = { from: from, to: toFr, view: nextState.view, frame: toFr.frame, t0: t0, dur: dur, raf: 0 };
    body.dataset.animating = 'true';
    body.dataset.animT = '0';
    anim.raf = requestAnimationFrame(stepAnim);
  }

  // ---------------------------------------------------------------- 状态
  function normalize(s) {
    return {
      view: E.VIEWS.indexOf(s.view) >= 0 ? s.view : 'trail',
      trail: E.TRAIL_IDS.indexOf(s.trail) >= 0 ? s.trail : 't1',
      seg: (s.seg && E.SEG_IDS.indexOf(s.seg) >= 0) ? s.seg : ''
    };
  }
  function diffKind(prev, next) {
    if (prev.view !== next.view) { return 'view'; }
    if (prev.trail !== next.trail) { return 'trail'; }
    if ((prev.seg || '') !== (next.seg || '')) { return 'seg'; }
    return null;
  }
  function applyImmediate() {
    if (anim) { if (anim.raf) { cancelAnimationFrame(anim.raf); } anim = null; }
    var lay = E.layout(state.view, state, W, H);
    var fr = frameOf(lay);
    applyFrame(fr, state.view, fr.frame, fr.frame.compact);
    live = snap(fr, state.view);
    body.dataset.animating = 'false';
    body.dataset.animT = '1';
  }
  function setState(next, opts) {
    opts = opts || {};
    var n = normalize(next);
    var prev = { view: state.view, trail: state.trail, seg: state.seg };
    if (n.view === prev.view && n.trail === prev.trail && n.seg === prev.seg) {
      if (opts.writeHash !== false) { writeHash(); }
      return;
    }
    state = n;
    body.dataset.view = n.view;
    body.dataset.trail = n.trail;
    body.dataset.seg = n.seg;
    renderStaticGroup(n.view, n);
    updateTexts();
    if (opts.writeHash !== false) { writeHash(); }
    var kind = opts.kind || diffKind(prev, n);
    startAnim(n, kind);
    if (play.on && opts.resetPlay !== false) { resetPlayClock(); }
  }

  // ---------------------------------------------------------------- 文案 / 面板
  function fillRows(container, rows) {
    clearNode(container);
    rows.forEach(function (r) {
      var d = el('div', { 'class': 'row', 'data-key': r[0] });
      d.appendChild(el('span', { 'class': 'row-label' }, r[1]));
      d.appendChild(el('span', { 'class': 'row-value' }, r[2]));
      container.appendChild(d);
    });
  }
  function updateTexts() {
    var v = state.view, tid = state.trail, seg = state.seg;
    dom.title.textContent = E.chartTitle(v, tid);
    dom.eyebrow.textContent = E.eyebrow(v);
    dom.subtitle.textContent = E.subtitle(v);
    dom.hint.textContent = E.hint(v);
    dom.insight.textContent = E.insight(v, tid);
    dom.live.textContent = E.live(v, tid, seg);
    dom.chartDesc.textContent = E.chartDesc(v, tid, seg);

    dom.trailName.textContent = E.TRAIL_BY_ID[tid].name;
    dom.trailChip.textContent = E.trailChip(tid);
    dom.trailTag.textContent = E.trailTag(tid);
    dom.trailBlurb.textContent = E.TRAIL_BY_ID[tid].note;
    fillRows(dom.trailRows, E.trailRows(tid));

    var eff = seg || E.TRAIL[tid].watchSeg;
    dom.segName.textContent = E.segName(eff);
    dom.segChip.textContent = E.segChip(tid, eff, !!seg);
    dom.segDef.textContent = E.segDef(eff);
    fillRows(dom.segRows, E.segRows(eff));
    dom.clearSeg.hidden = !seg;

    $$('[data-testid="view-tab"]').forEach(function (b) {
      var on = b.getAttribute('data-view') === v;
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      b.setAttribute('tabindex', on ? '0' : '-1');
    });
    $$('[data-testid="trail-btn"]').forEach(function (b) {
      var on = b.getAttribute('data-trail') === tid;
      b.setAttribute('aria-checked', on ? 'true' : 'false');
      b.setAttribute('tabindex', on ? '0' : '-1');
    });
    $$('[data-testid="legend-item"]').forEach(function (b) {
      b.setAttribute('aria-pressed', (b.getAttribute('data-seg') === seg) ? 'true' : 'false');
    });
  }

  // ---------------------------------------------------------------- 动作
  function setView(v) { setState({ view: v, trail: state.trail, seg: state.seg }, { kind: 'view' }); }
  function setTrail(t) { setState({ view: state.view, trail: t, seg: state.seg }, { kind: 'trail' }); }
  function clearSeg() {
    hideTooltip();
    if (state.seg) { setState({ view: state.view, trail: state.trail, seg: '' }, { kind: 'seg' }); }
  }
  function onLegendClick(sid) {
    var next = state.seg === sid ? '' : sid;
    setState({ view: state.view, trail: state.trail, seg: next }, { kind: 'seg' });
  }
  function onMarkClick(t, sid) {
    var nextSeg, nextTrail;
    if (state.trail === t && state.seg === sid) {
      nextTrail = t; nextSeg = '';
    } else if (state.seg === sid) {
      nextTrail = t; nextSeg = sid;
    } else {
      nextTrail = t; nextSeg = sid;
    }
    setState({ view: state.view, trail: nextTrail, seg: nextSeg }, { kind: 'mark' });
  }
  function stepTrail(delta) {
    var i = E.TRAIL_IDS.indexOf(state.trail);
    var n = E.TRAIL_IDS.length;
    setTrail(E.TRAIL_IDS[(i + delta + n) % n]);
  }

  // ---------------------------------------------------------------- 键盘
  function onTabKey(e) {
    var keys = ['ArrowLeft', 'ArrowRight', 'Home', 'End'];
    if (keys.indexOf(e.key) < 0) { return; }
    e.preventDefault();
    var i = E.VIEWS.indexOf(state.view), n = E.VIEWS.length;
    var j = e.key === 'Home' ? 0 : (e.key === 'End' ? n - 1 : (i + (e.key === 'ArrowRight' ? 1 : -1) + n) % n);
    var v = E.VIEWS[j];
    setView(v);
    var btn = dom.tabs.querySelector('[data-view="' + v + '"]');
    if (btn) { btn.focus(); }
  }
  function onTrailGroupKey(e) {
    var keys = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'];
    if (keys.indexOf(e.key) < 0) { return; }
    e.preventDefault();
    var i = E.TRAIL_IDS.indexOf(state.trail), n = E.TRAIL_IDS.length;
    var j;
    if (e.key === 'Home') { j = 0; }
    else if (e.key === 'End') { j = n - 1; }
    else { j = (i + ((e.key === 'ArrowRight' || e.key === 'ArrowDown') ? 1 : -1) + n) % n; }
    var t = E.TRAIL_IDS[j];
    setTrail(t);
    var btn = dom.trailGroup.querySelector('[data-trail="' + t + '"]');
    if (btn) { btn.focus(); }
  }
  function onChartKey(e) {
    var tag = (e.target && e.target.tagName) || '';
    if (/^(BUTTON|SELECT|INPUT|TEXTAREA|A)$/.test(tag)) { return; }
    var k = e.key;
    if (k >= '1' && k <= '5') { e.preventDefault(); setView(E.VIEWS[Number(k) - 1]); return; }
    if (k === 'ArrowLeft' || k === 'ArrowRight') { e.preventDefault(); stepTrail(k === 'ArrowRight' ? 1 : -1); return; }
    if (k === 'Home' || k === 'End') { e.preventDefault(); setTrail(k === 'Home' ? E.TRAIL_IDS[0] : E.TRAIL_IDS[E.TRAIL_IDS.length - 1]); return; }
    if (k === ' ' || k === 'Spacebar' || k === 'p' || k === 'P') { e.preventDefault(); togglePlay(); return; }
    if (k === 'Escape') { e.preventDefault(); clearSeg(); return; }
  }
  function onDocKey(e) {
    if (e.key === 'Escape') { hideTooltip(); if (state.seg) { clearSeg(); } }
  }

  // ---------------------------------------------------------------- 播放
  function stepMs() { return reduced() ? E.PLAY_REDUCED_MS : (E.PLAY_MS / play.speed); }
  function clearPlayTimer() { if (play.timer) { clearTimeout(play.timer); play.timer = 0; } }
  function scheduleNext(ms) {
    clearPlayTimer();
    if (!play.on) { return; }
    play.timer = setTimeout(onPlayTick, ms);
  }
  function onPlayTick() {
    play.timer = 0;
    if (!play.on) { return; }
    var i = E.TRAIL_IDS.indexOf(state.trail);
    var next = E.TRAIL_IDS[(i + 1) % E.TRAIL_IDS.length];
    setState({ view: state.view, trail: next, seg: state.seg }, { kind: reduced() ? null : 'trail', resetPlay: false });
    scheduleNext(stepMs());
  }
  function resetPlayClock() { if (play.on) { scheduleNext(stepMs()); } }
  function syncPlayUI() {
    body.dataset.playing = play.on ? 'true' : 'false';
    if (dom.playBtn) {
      dom.playBtn.textContent = play.on ? '⏸ 暂停' : '▶ 巡完全程';
      dom.playBtn.setAttribute('aria-pressed', play.on ? 'true' : 'false');
    }
  }
  function togglePlay() {
    if (play.on) {
      play.on = false;
      clearPlayTimer();
      syncPlayUI();
    } else {
      play.on = true;
      syncPlayUI();
      scheduleNext(stepMs());
    }
  }
  function onSpeed() {
    play.speed = Number(dom.speed.value) || 1;
    if (play.on) { scheduleNext(stepMs()); }
  }

  // ---------------------------------------------------------------- 提示 / 提示条
  function hideTooltip() { if (dom.tooltip) { dom.tooltip.hidden = true; } }
  function showTooltip(tid, sid, markEl) {
    var data = E.tooltip(tid, sid);
    dom.ttTitle.textContent = data.title;
    dom.ttL1.textContent = data.l1;
    dom.ttL2.textContent = data.l2;
    dom.ttL3.textContent = data.l3;
    dom.tooltip.hidden = false;
    var mr = markEl.getBoundingClientRect();
    var tr = dom.tooltip.getBoundingClientRect();
    var vw = window.innerWidth, vh = window.innerHeight;
    var x = mr.right + 12;
    if (x + tr.width > vw - 8) { x = mr.left - tr.width - 12; }
    x = Math.max(8, Math.min(x, vw - tr.width - 8));
    var y = mr.top + mr.height / 2 - tr.height / 2;
    y = Math.max(8, Math.min(y, vh - tr.height - 8));
    dom.tooltip.style.left = Math.round(x) + 'px';
    dom.tooltip.style.top = Math.round(y) + 'px';
  }
  function showToast(msg) {
    dom.toast.textContent = msg;
    dom.toast.hidden = false;
    if (toastTimer) { clearTimeout(toastTimer); }
    toastTimer = setTimeout(function () { dom.toast.hidden = true; toastTimer = 0; }, 2200);
  }

  // ---------------------------------------------------------------- 复制 / 导出
  function copyLink() {
    var url = location.href;
    var ok = function () {
      dom.linkStatus.textContent = '链接已复制';
      showToast('链接已复制');
    };
    var fail = function () {
      dom.linkStatus.textContent = '复制失败：请手动复制地址栏链接';
      showToast('复制失败：请手动复制地址栏链接');
    };
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        navigator.clipboard.writeText(url).then(ok, fail);
      } else {
        fail();
      }
    } catch (e) {
      fail();
    }
  }
  function download(name, text, mime) {
    var blob = new Blob([text], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = name;
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () {
      if (a.parentNode) { a.parentNode.removeChild(a); }
      URL.revokeObjectURL(url);
    }, 500);
  }
  function exportSvg() {
    var meta = E.posterMeta(state.view, state.trail, state.seg);
    download(meta.filename, E.poster(state), 'image/svg+xml;charset=utf-8');
    dom.exportStatus.textContent = '已导出 SVG：' + meta.filename;
    showToast('已导出 SVG：' + meta.filename);
  }
  function exportCsv() {
    var name = 'frost-ridge-trail-survey-2026-readings.csv';
    download(name, E.csvText(), 'text/csv;charset=utf-8');
    dom.exportStatus.textContent = '已导出 CSV：' + name;
    showToast('已导出 CSV：' + name);
  }

  // ---------------------------------------------------------------- 数据表
  function toggleTable() {
    var wrap = dom.tableWrap;
    wrap.hidden = !wrap.hidden;
    var open = !wrap.hidden;
    dom.tableToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    dom.tableToggle.textContent = open ? '收起数据表' : '展开数据表（96 行 × 12 列）';
  }

  // ---------------------------------------------------------------- 深链
  function parseHash() {
    var raw = location.hash || '';
    if (raw.charAt(0) === '#') { raw = raw.slice(1); }
    var map = {};
    raw.split('&').forEach(function (pair) {
      if (!pair) { return; }
      var i = pair.indexOf('=');
      if (i < 0) { return; }
      var k = pair.slice(0, i), v = pair.slice(i + 1);
      try { v = decodeURIComponent(v); } catch (e) { /* 保留原值 */ }
      map[k] = v;
    });
    return {
      view: E.VIEWS.indexOf(map.view) >= 0 ? map.view : null,
      trail: E.TRAIL_IDS.indexOf(map.trail) >= 0 ? map.trail : null,
      seg: E.SEG_IDS.indexOf(map.seg) >= 0 ? map.seg : null
    };
  }
  function hashState() {
    var p = parseHash();
    return { view: p.view || 'trail', trail: p.trail || 't1', seg: p.seg || '' };
  }
  function canonicalHash() {
    return '#view=' + state.view + '&trail=' + state.trail + (state.seg ? '&seg=' + state.seg : '');
  }
  function writeHash() {
    var h = canonicalHash();
    if (location.hash !== h) {
      try { history.replaceState(null, '', h); } catch (e) { location.hash = h; }
    }
  }
  function onHashChange() {
    var n = hashState();
    if (n.view === state.view && n.trail === state.trail && n.seg === state.seg) {
      writeHash();
      return;
    }
    var kind = diffKind(state, n);
    setState(n, { kind: kind });
  }

  // ---------------------------------------------------------------- 尺寸
  function onResize() {
    if (resizeRaf) { cancelAnimationFrame(resizeRaf); }
    resizeRaf = requestAnimationFrame(function () {
      resizeRaf = 0;
      var w = Math.max(260, Math.round(dom.chartWrap.clientWidth));
      var h = 400;
      if (w !== W || h !== H) { rebuild(); }
    });
  }
  function measure() {
    W = Math.max(260, Math.round(dom.chartWrap.clientWidth));
    H = 400;
    dom.svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    dom.svg.setAttribute('width', String(W));
    dom.svg.setAttribute('height', String(H));
  }
  function rebuild() {
    if (anim) { if (anim.raf) { cancelAnimationFrame(anim.raf); } anim = null; }
    body.dataset.animating = 'false';
    body.dataset.animT = '1';
    measure();
    buildLayers();
    applyImmediate();
    updateTexts();
  }

  // ---------------------------------------------------------------- 初始化
  function bindEvents() {
    dom.playBtn.addEventListener('click', togglePlay);
    dom.speed.addEventListener('change', onSpeed);
    dom.clearSeg.addEventListener('click', clearSeg);
    dom.copyBtn.addEventListener('click', copyLink);
    dom.exportSvgBtn.addEventListener('click', exportSvg);
    dom.exportCsvBtn.addEventListener('click', exportCsv);
    dom.tableToggle.addEventListener('click', toggleTable);
    dom.chartWrap.addEventListener('keydown', onChartKey);
    document.addEventListener('keydown', onDocKey);
    window.addEventListener('hashchange', onHashChange);
    window.addEventListener('resize', onResize);
  }

  function init() {
    dom.chartWrap = $('[data-testid="chart-wrap"]');
    dom.svg = $('#chart');
    dom.staticLayers = $('#static-layers');
    dom.bandLayer = $('#band-layer');
    dom.segLayer = $('#seg-layer');
    dom.markLayer = $('#mark-layer');
    dom.ringLayer = $('#ring-layer');
    dom.labelLayer = $('#label-layer');
    dom.tabs = $('[data-testid="view-tabs"]');
    dom.trailGroup = $('[data-testid="trail-group"]');
    dom.legend = $('[data-testid="legend"]');
    dom.title = $('[data-testid="chart-title"]');
    dom.eyebrow = $('[data-testid="view-eyebrow"]');
    dom.subtitle = $('[data-testid="view-subtitle"]');
    dom.hint = $('[data-testid="view-hint"]');
    dom.insight = $('[data-testid="insight"]');
    dom.live = $('[data-testid="live-status"]');
    dom.chartDesc = $('#chart-desc');
    dom.trailName = $('[data-testid="trail-name"]');
    dom.trailChip = $('[data-testid="trail-chip"]');
    dom.trailTag = $('[data-testid="trail-tag"]');
    dom.trailBlurb = $('[data-testid="trail-blurb"]');
    dom.trailRows = $('[data-testid="trail-rows"]');
    dom.segName = $('[data-testid="seg-name"]');
    dom.segChip = $('[data-testid="seg-chip"]');
    dom.segDef = $('[data-testid="seg-def"]');
    dom.segRows = $('[data-testid="seg-rows"]');
    dom.clearSeg = $('[data-testid="clear-seg"]');
    dom.copyBtn = $('[data-testid="copy-link"]');
    dom.exportSvgBtn = $('[data-testid="export-svg"]');
    dom.exportCsvBtn = $('[data-testid="export-csv"]');
    dom.linkStatus = $('[data-testid="link-status"]');
    dom.exportStatus = $('[data-testid="export-status"]');
    dom.tooltip = $('[data-testid="tooltip"]');
    dom.ttTitle = dom.tooltip.querySelector('.tt-title');
    dom.ttL1 = dom.tooltip.querySelector('.tt-l1');
    dom.ttL2 = dom.tooltip.querySelector('.tt-l2');
    dom.ttL3 = dom.tooltip.querySelector('.tt-l3');
    dom.toast = $('[data-testid="toast"]');
    dom.tableToggle = $('[data-testid="table-toggle"]');
    dom.tableWrap = $('[data-testid="data-table-wrap"]');
    dom.playBtn = $('[data-testid="play-toggle"]');
    dom.speed = $('[data-testid="speed-select"]');

    state = hashState();
    body.dataset.view = state.view;
    body.dataset.trail = state.trail;
    body.dataset.seg = state.seg;

    buildControls();
    buildKpis();
    buildTable();
    measure();
    buildLayers();
    applyImmediate();
    updateTexts();
    syncPlayUI();
    writeHash();
    bindEvents();
    body.dataset.ready = 'true';
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
