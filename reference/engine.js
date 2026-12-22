/* 霜岭雪道巡检志 · 引擎（纯函数：模型 / 文案 / 五视图几何 / 静态层 / 海报 / CSV）
 * 只读 window.FROST_RIDGE_DATA 的原始读数、元数据与规则；所有派生值实时计算。
 * 与 tests/oracle.py 为双实现：任何口径/小数/并列/阈值改动必须两边同步。
 */
(function () {
  'use strict';

  var DATA = window.FROST_RIDGE_DATA;
  if (!DATA) { throw new Error('缺少 FROST_RIDGE_DATA（reference/data.js 未加载）'); }
  var META = DATA.meta, RULES = DATA.rules;
  var TRAILS = DATA.trails, SEGS = DATA.segments, RAW_ROWS = DATA.readings;
  var VIEWS = META.views.map(function (v) { return v.id; });
  var VIEW_BY_ID = {};
  META.views.forEach(function (v) { VIEW_BY_ID[v.id] = v; });
  var TRAIL_IDS = TRAILS.map(function (t) { return t.id; });
  var SEG_IDS = SEGS.map(function (s) { return s.id; });
  var TRAIL_BY_ID = {}, SEG_BY_ID = {}, TRAIL_INDEX = {}, SEG_INDEX = {};
  TRAILS.forEach(function (t, i) { TRAIL_BY_ID[t.id] = t; TRAIL_INDEX[t.id] = i; });
  SEGS.forEach(function (s, i) { SEG_BY_ID[s.id] = s; SEG_INDEX[s.id] = i; });

  var FONT_TITLE = "'STZhongsong','STSong','Songti SC','Noto Serif SC',serif";
  var FONT_BODY = "'Microsoft YaHei UI','Microsoft YaHei','PingFang SC','Noto Sans SC','Segoe UI',sans-serif";
  var FONT_NUM = "'Bahnschrift','DIN Alternate','Cascadia Mono','Consolas',ui-monospace,monospace";

  var C = {
    bg: '#F2F6FA', bgDeep: '#E8F0F6', paper: '#FFFFFF', paperSoft: '#F8FBFD', chartBg: '#FBFDFE',
    ink: '#12283C', inkSoft: '#33475B', muted: '#5C7286', faint: '#8FA3B5',
    rule: '#D5E1EB', ruleSoft: '#E6EEF5',
    accent: '#1D5C8C', accentDeep: '#164A73', accentSoft: '#E6F0F8',
    safe: '#2E8B6E', watch: '#D99A2B', high: '#D9534F',
    select: '#E07A3F', focus: '#1D5C8C', white: '#FFFFFF', topBar: '#143B5C',
    trail: { t1: '#2B5F8E', t2: '#3C7FB0', t3: '#5B6FA8', t4: '#7C5E9E', t5: '#8E5A86', t6: '#2E7E86', t7: '#5E7A99', t8: '#8A6A4F' },
    verdict: { '可开放': '#2E8B6E', '整改后可开放': '#B7791F', '暂缓开放': '#C0392B' }
  };
  var RISK_NAME = { safe: '安全', watch: '注意', high: '高风险' };
  var RISK_COLOR = { safe: C.safe, watch: C.watch, high: C.high };
  var RISK_SEV = { safe: 0, watch: 1, high: 2 };

  var DUR = { view: 600, trail: 420, seg: 260, mark: 280 };
  var PLAY_MS = 1400, PLAY_REDUCED_MS = 1200, SPEEDS = [0.5, 1, 2];
  var STORE_KEY = 'frost-ridge-trail-survey-2026';

  // ---------------------------------------------------------------- 数值/格式
  function halfUp(num, den) { return Math.floor((2 * num + den) / (2 * den)); }
  function f1(tenths) { return (tenths / 10).toFixed(1); }
  function f2(n) { return (Math.round(n * 100) / 100).toFixed(2); }
  function clamp(n, lo, hi) { return Math.max(lo, Math.min(hi, n)); }
  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function safeInt(v, lo, hi, dft) {
    var n = Number(v);
    if (!isFinite(n)) { return dft; }
    n = Math.round(n);
    if (n < lo || n > hi) { return dft; }
    return n;
  }

  // ---------------------------------------------------------------- 规则/派生
  function windName(deg) {
    var idx = Math.floor(((deg + RULES.wind_name_offset) % 360) / RULES.wind_name_step) % 8;
    return RULES.wind_names[idx];
  }
  function riskOf(x) {
    var h = RULES.risk.high, w = RULES.risk.watch;
    if (x.wind >= h.wind_min || x.vis <= h.vis_max || x.snow < h.snow_below || x.hard >= h.hardness_min ||
        (x.slope >= h.steep_slope_min && x.snow < h.steep_snow_below)) { return 'high'; }
    if (x.wind >= w.wind_min || x.vis <= w.vis_max || x.snow < w.snow_below || x.hard >= w.hardness_min ||
        x.hard <= w.hardness_max || x.slope >= w.slope_min) { return 'watch'; }
    return 'safe';
  }
  function needGroom(x) {
    var g = RULES.groom;
    return x.hard >= g.hardness_min || x.snow < g.snow_below;
  }
  function difficultyOf(maxSlope) {
    var d = RULES.difficulty;
    if (maxSlope < d.intermediate_at) { return '初级'; }
    if (maxSlope < d.advanced_at) { return '中级'; }
    if (maxSlope < d.expert_at) { return '高级'; }
    return '专家';
  }
  function verdictOf(high, watch, groom, meanSnowTenths) {
    var v = RULES.verdict;
    if (high >= 1) { return '暂缓开放'; }
    if (watch <= v.max_watch && groom <= v.max_groom && meanSnowTenths >= v.min_mean_snow_tenths) { return '可开放'; }
    return '整改后可开放';
  }

  var RAW = {}, RISK = {}, GROOM = {}, WIND_NAME = {};
  RAW_ROWS.forEach(function (r) {
    var x = {
      trail: r.trail, seg: r.segment, elev: r.elev_m, slope: r.slope_tenths,
      snow: r.snow_cm, hard: r.hardness, wind: r.wind_tenths, dir: r.wind_dir_deg, vis: r.vis_tenths
    };
    var k = r.trail + '-' + r.segment;
    RAW[k] = x;
    RISK[k] = riskOf(x);
    GROOM[k] = needGroom(x);
    WIND_NAME[k] = windName(x.dir);
  });

  // 雪道级
  var TRAIL = {};
  TRAIL_IDS.forEach(function (tid) {
    var xs = SEG_IDS.map(function (sid) { return RAW[tid + '-' + sid]; });
    var keys = SEG_IDS.map(function (sid) { return tid + '-' + sid; });
    var high = 0, watch = 0, safe = 0, groom = 0;
    keys.forEach(function (k) {
      if (RISK[k] === 'high') { high += 1; } else if (RISK[k] === 'watch') { watch += 1; } else { safe += 1; }
      if (GROOM[k]) { groom += 1; }
    });
    var snowSum = 0, hardSum = 0, slopeSum = 0, windSum = 0;
    xs.forEach(function (x) { snowSum += x.snow; hardSum += x.hard; slopeSum += x.slope; windSum += x.wind; });
    function firstSeg(pred) {
      for (var i = 0; i < SEG_IDS.length; i += 1) { if (pred(xs[i])) { return SEG_IDS[i]; } }
      return SEG_IDS[0];
    }
    function extreme(fn) {
      var best = xs[0];
      for (var i = 1; i < xs.length; i += 1) { if (fn(xs[i], best)) { best = xs[i]; } }
      return best;
    }
    var maxSlopeX = extreme(function (a, b) { return a.slope > b.slope; });
    var maxWindX = extreme(function (a, b) { return a.wind > b.wind; });
    var minSnowX = extreme(function (a, b) { return a.snow < b.snow; });
    var maxSnowX = extreme(function (a, b) { return a.snow > b.snow; });
    var minWindX = extreme(function (a, b) { return a.wind < b.wind; });
    var maxSev = -1, watchSeg = SEG_IDS[0];
    keys.forEach(function (k, i) {
      var s = RISK_SEV[RISK[k]];
      if (s > maxSev) { maxSev = s; watchSeg = SEG_IDS[i]; }
    });
    var meanSnow = halfUp(snowSum * 10, 12);
    var meanHard = halfUp(hardSum * 10, 12);
    var meanSlope = halfUp(slopeSum, 12);
    var meanWind = halfUp(windSum, 12);
    var safety = halfUp(safe * 1000, 12);
    TRAIL[tid] = {
      id: tid, high: high, watch: watch, safe: safe, groom: groom,
      safetyTenths: safety, meanSnowTenths: meanSnow, meanHardTenths: meanHard,
      meanSlopeTenths: meanSlope, meanWindTenths: meanWind,
      maxSlopeTenths: maxSlopeX.slope, maxSlopeSeg: maxSlopeX.seg,
      maxWindTenths: maxWindX.wind, maxWindSeg: maxWindX.seg,
      minSnowCm: minSnowX.snow, minSnowSeg: minSnowX.seg,
      maxSnowCm: maxSnowX.snow, maxSnowSeg: maxSnowX.seg,
      minWindTenths: minWindX.wind, minWindSeg: minWindX.seg,
      n20: xs.filter(function (x) { return x.snow < 20; }).length,
      n30: xs.filter(function (x) { return x.snow < 30; }).length,
      n90: xs.filter(function (x) { return x.wind >= 90; }).length,
      n120: xs.filter(function (x) { return x.wind >= 120; }).length,
      watchSeg: watchSeg,
      verdict: verdictOf(high, watch, groom, meanSnow),
      difficulty: difficultyOf(maxSlopeX.slope),
      drop: TRAIL_BY_ID[tid].top_m - TRAIL_BY_ID[tid].bottom_m
    };
  });
  TRAIL_IDS.forEach(function (tid) {
    var s = TRAIL[tid].safetyTenths, r = 1;
    TRAIL_IDS.forEach(function (u) { if (TRAIL[u].safetyTenths > s) { r += 1; } });
    TRAIL[tid].rank = r;
  });

  // 桩段级
  var SEG = {};
  SEG_IDS.forEach(function (sid) {
    var xs = TRAIL_IDS.map(function (tid) { return RAW[tid + '-' + sid]; });
    var keys = TRAIL_IDS.map(function (tid) { return tid + '-' + sid; });
    var high = 0, watch = 0, safe = 0, groom = 0;
    keys.forEach(function (k) {
      if (RISK[k] === 'high') { high += 1; } else if (RISK[k] === 'watch') { watch += 1; } else { safe += 1; }
      if (GROOM[k]) { groom += 1; }
    });
    var elevSum = 0, slopeSum = 0, snowSum = 0, windSum = 0;
    xs.forEach(function (x) { elevSum += x.elev; slopeSum += x.slope; snowSum += x.snow; windSum += x.wind; });
    var steepest = TRAIL_IDS[0], shallowest = TRAIL_IDS[0];
    TRAIL_IDS.forEach(function (tid) {
      var x = RAW[tid + '-' + sid];
      if (x.slope > RAW[steepest + '-' + sid].slope) { steepest = tid; }
      if (x.snow < RAW[shallowest + '-' + sid].snow) { shallowest = tid; }
    });
    SEG[sid] = {
      id: sid,
      meanElevTenths: halfUp(elevSum * 10, 8), meanSlopeTenths: halfUp(slopeSum, 8),
      meanSnowTenths: halfUp(snowSum * 10, 8), meanWindTenths: halfUp(windSum, 8),
      high: high, watch: watch, safe: safe, groom: groom,
      steepest: steepest, steepestSlopeTenths: RAW[steepest + '-' + sid].slope,
      shallowest: shallowest, shallowestSnowCm: RAW[shallowest + '-' + sid].snow
    };
  });

  // 全局
  var ALL_KEYS = [];
  TRAIL_IDS.forEach(function (tid) { SEG_IDS.forEach(function (sid) { ALL_KEYS.push(tid + '-' + sid); }); });
  var G = { high: 0, watch: 0, safe: 0, groom: 0, snowSum: 0, open: 0, rectify: 0, hold: 0 };
  ALL_KEYS.forEach(function (k) {
    if (RISK[k] === 'high') { G.high += 1; } else if (RISK[k] === 'watch') { G.watch += 1; } else { G.safe += 1; }
    if (GROOM[k]) { G.groom += 1; }
    G.snowSum += RAW[k].snow;
  });
  TRAIL_IDS.forEach(function (tid) {
    if (TRAIL[tid].verdict === '可开放') { G.open += 1; }
    else if (TRAIL[tid].verdict === '整改后可开放') { G.rectify += 1; } else { G.hold += 1; }
  });
  G.meanSnowTenths = halfUp(G.snowSum * 10, 96);
  G.highRateTenths = halfUp(G.high * 1000, 96);
  G.safeRateTenths = halfUp(G.safe * 1000, 96);
  G.groomRateTenths = halfUp(G.groom * 1000, 96);
  G.highTrails = TRAIL_IDS.filter(function (t) { return TRAIL[t].high >= 1; });
  G.shallowestKey = ALL_KEYS.reduce(function (best, k) { return RAW[k].snow < RAW[best].snow ? k : best; }, ALL_KEYS[0]);
  G.windiestKey = ALL_KEYS.reduce(function (best, k) { return RAW[k].wind > RAW[best].wind ? k : best; }, ALL_KEYS[0]);
  G.steepestKey = ALL_KEYS.reduce(function (best, k) { return RAW[k].slope > RAW[best].slope ? k : best; }, ALL_KEYS[0]);

  // ---------------------------------------------------------------- 文案
  function viewName(v) { return VIEW_BY_ID[v].name; }
  function chartTitle(view, tid) { return viewName(view) + ' · ' + TRAIL_BY_ID[tid].name; }
  function eyebrow(view) { return '视图 ' + VIEW_BY_ID[view].index + ' / 5'; }
  function subtitle(view) { return VIEW_BY_ID[view].subtitle; }
  function hint(view) { return VIEW_BY_ID[view].hint; }
  function segLabel(sid) { return SEG_BY_ID[sid].label; }
  function segRange(sid) { return SEG_BY_ID[sid].range; }
  function segName(sid) { return segLabel(sid) + ' · ' + segRange(sid); }
  function segChip(tid, sid, selected) {
    var k = SEG_INDEX[sid] + 1;
    return selected ? ('已选桩段 · 第 ' + k + ' 段') : (TRAIL_BY_ID[tid].name + ' 关注段 · 第 ' + k + ' 段');
  }
  function segDef(sid) {
    return '桩段 ' + segLabel(sid) + ' 覆盖 ' + segRange(sid) + '；八条雪道同段横向比较海拔、坡度、雪深与风速。';
  }
  function live(view, tid, seg) {
    var t = TRAIL[tid];
    var s = '当前：' + viewName(view) + ' · ' + TRAIL_BY_ID[tid].name + '（' + t.difficulty + '，安全率 ' +
      f1(t.safetyTenths) + '%，' + t.verdict + '）';
    if (seg) { s += ' · 已选桩段：' + segName(seg); }
    return s;
  }
  function chartDesc(view, tid, seg) {
    return '视图：' + viewName(view) + '；' + live(view, tid, seg) + '。' + hint(view);
  }
  function kpis() {
    var sh = G.shallowestKey.split('-'), wi = G.windiestKey.split('-');
    return {
      open: [G.open + ' / 8', '整改 ' + G.rectify + ' · 暂缓 ' + G.hold],
      high: [G.high + ' / 96', '占比 ' + f1(G.highRateTenths) + '% · 涉及 ' + G.highTrails.length + ' 条雪道'],
      safe: [G.safe + ' / 96', '占比 ' + f1(G.safeRateTenths) + '%'],
      groom: [G.groom + ' / 96', '占比 ' + f1(G.groomRateTenths) + '%'],
      snow: [f1(G.meanSnowTenths) + ' cm', '最浅 ' + TRAIL_BY_ID[sh[0]].name + ' ' + segLabel(sh[1]) + ' · ' + RAW[sh[0] + '-' + sh[1]].snow + ' cm'],
      wind: [f1(RAW[wi[0] + '-' + wi[1]].wind) + ' m/s', TRAIL_BY_ID[wi[0]].name + ' ' + segLabel(wi[1]) + ' · ' + WIND_NAME[wi[0] + '-' + wi[1]] + '风']
    };
  }
  function trailChip(tid) { return '当前雪道 · 安全率第 ' + TRAIL[tid].rank; }
  function trailTag(tid) { return TRAIL[tid].difficulty + ' · ' + TRAIL_BY_ID[tid].aspect + '坡'; }
  function trailRows(tid) {
    var t = TRAIL[tid];
    return [
      ['verdict', '综合判定', t.verdict],
      ['safety', '安全率', f1(t.safetyTenths) + '%'],
      ['rank', '安全率排名', '第 ' + t.rank + ' / 8'],
      ['risk', '风险段', '高风险 ' + t.high + ' · 注意 ' + t.watch + ' · 安全 ' + t.safe],
      ['groom', '需压雪', t.groom + ' / 12 段'],
      ['meanSnow', '平均雪深', f1(t.meanSnowTenths) + ' cm'],
      ['meanHardness', '平均硬度', f1(t.meanHardTenths)],
      ['maxSlope', '最大坡度', f1(t.maxSlopeTenths) + '°（' + segLabel(t.maxSlopeSeg) + '）'],
      ['maxWind', '最大风速', f1(t.maxWindTenths) + ' m/s（' + segLabel(t.maxWindSeg) + '）'],
      ['drop', '落差', t.drop + ' m'],
      ['difficulty', '难度', t.difficulty],
      ['ranger', '巡检员', TRAIL_BY_ID[tid].ranger]
    ];
  }
  function segRows(sid) {
    var s = SEG[sid];
    return [
      ['elev', '平均海拔', f1(s.meanElevTenths) + ' m'],
      ['slope', '平均坡度', f1(s.meanSlopeTenths) + '°'],
      ['snow', '平均雪深', f1(s.meanSnowTenths) + ' cm'],
      ['wind', '平均风速', f1(s.meanWindTenths) + ' m/s'],
      ['risk', '风险分布', '高风险 ' + s.high + ' · 注意 ' + s.watch + ' · 安全 ' + s.safe],
      ['groom', '需压雪', s.groom + ' / 8'],
      ['steepest', '最陡雪道', TRAIL_BY_ID[s.steepest].name + ' ' + f1(s.steepestSlopeTenths) + '°'],
      ['shallowest', '最浅雪道', TRAIL_BY_ID[s.shallowest].name + ' ' + s.shallowestSnowCm + ' cm']
    ];
  }
  function insight(view, tid) {
    var tr = TRAIL_BY_ID[tid], t = TRAIL[tid];
    if (view === 'trail') {
      return tr.name + '（' + t.difficulty + '）判定「' + t.verdict + '」：安全率 ' + f1(t.safetyTenths) + '%，高风险 ' +
        t.high + ' 段、注意 ' + t.watch + ' 段、需压雪 ' + t.groom + ' 段；最陡 ' + f1(t.maxSlopeTenths) + '°（' +
        segLabel(t.maxSlopeSeg) + '），最大风速 ' + f1(t.maxWindTenths) + ' m/s（' + segLabel(t.maxWindSeg) + '）。全场可开放 ' +
        G.open + '/8，高风险 ' + G.high + '/96。';
    }
    if (view === 'profile') {
      return tr.name + '纵剖面：起点 ' + tr.top_m + ' m → 终点 ' + tr.bottom_m + ' m，落差 ' + t.drop + ' m；平均坡度 ' +
        f1(t.meanSlopeTenths) + '°、最大坡度 ' + f1(t.maxSlopeTenths) + '°（' + segLabel(t.maxSlopeSeg) + '）；平均雪深 ' +
        f1(t.meanSnowTenths) + ' cm，平均硬度 ' + f1(t.meanHardTenths) + '。';
    }
    if (view === 'pulse') {
      return tr.name + '雪深柱阵：平均雪深 ' + f1(t.meanSnowTenths) + ' cm，最浅 ' + t.minSnowCm + ' cm（' + segLabel(t.minSnowSeg) +
        '）、最深 ' + t.maxSnowCm + ' cm（' + segLabel(t.maxSnowSeg) + '）；低于 20 cm 的桩段 ' + t.n20 + ' 段、低于 30 cm 的 ' +
        t.n30 + ' 段；需压雪 ' + t.groom + ' 段。';
    }
    if (view === 'vane') {
      var wn = WIND_NAME[tid + '-' + t.maxWindSeg];
      return tr.name + '风矢场：平均风速 ' + f1(t.meanWindTenths) + ' m/s、最大风速 ' + f1(t.maxWindTenths) + ' m/s（' +
        segLabel(t.maxWindSeg) + '，' + wn + '风）；≥ 9.0 m/s 的桩段 ' + t.n90 + ' 段、≥ 12.0 m/s 的 ' + t.n120 +
        ' 段；最弱 ' + f1(t.minWindTenths) + ' m/s（' + segLabel(t.minWindSeg) + '）。';
    }
    if (view === 'ledger') {
      return tr.name + '巡检台账：安全率 ' + f1(t.safetyTenths) + '%（安全 ' + t.safe + '/12），判定「' + t.verdict + '」；高风险 ' +
        t.high + ' 段、注意 ' + t.watch + ' 段、需压雪 ' + t.groom + ' 段；平均雪深 ' + f1(t.meanSnowTenths) + ' cm。';
    }
    throw new Error('未知视图 ' + view);
  }
  function focusNote(tid) {
    var t = TRAIL[tid], sid = t.watchSeg, x = RAW[tid + '-' + sid];
    return TRAIL_BY_ID[tid].name + ' · 关注段 ' + segLabel(sid) + '（' + RISK_NAME[RISK[tid + '-' + sid]] + '）：坡度 ' +
      f1(x.slope) + '° · 雪深 ' + x.snow + ' cm · 风速 ' + f1(x.wind) + ' m/s';
  }
  function tooltip(tid, sid) {
    var tr = TRAIL_BY_ID[tid], x = RAW[tid + '-' + sid], k = tid + '-' + sid;
    return {
      title: tr.name + ' · ' + segLabel(sid) + ' · ' + segRange(sid),
      l1: '海拔 ' + x.elev + ' m · 坡度 ' + f1(x.slope) + '° · 雪深 ' + x.snow + ' cm',
      l2: '硬度 ' + x.hard + ' · 风速 ' + f1(x.wind) + ' m/s（' + WIND_NAME[k] + '风） · 能见度 ' + f1(x.vis) + ' km',
      l3: '风险：' + RISK_NAME[RISK[k]] + ' · 需压雪：' + (GROOM[k] ? '是' : '否')
    };
  }
  function tableHeaders() {
    return ['雪道', '桩段', '里程', '海拔(m)', '坡度(°)', '雪深(cm)', '雪面硬度', '风速(m/s)', '风向(°)', '能见度(km)', '风险等级', '需压雪'];
  }
  function csvHeaders() {
    var h = tableHeaders();
    h[2] = '里程(m)';
    return h;
  }
  function tableRows() {
    var out = [];
    TRAIL_IDS.forEach(function (tid) {
      SEG_IDS.forEach(function (sid) {
        var x = RAW[tid + '-' + sid], k = tid + '-' + sid;
        out.push([TRAIL_BY_ID[tid].name, segLabel(sid), segRange(sid), String(x.elev), f1(x.slope),
          String(x.snow), String(x.hard), f1(x.wind), String(x.dir), f1(x.vis), RISK_NAME[RISK[k]], GROOM[k] ? '是' : '否']);
      });
    });
    return out;
  }
  function csvText() {
    var rows = [csvHeaders()].concat(tableRows());
    var lines = rows.map(function (row) {
      return row.map(function (c) { return '"' + String(c).replace(/"/g, '""') + '"'; }).join(',');
    });
    return '\ufeff' + lines.join('\r\n') + '\r\n';
  }

  // ---------------------------------------------------------------- 画框与几何
  function frame(view, W, H) {
    var cp = W < 700;
    if (view === 'trail') {
      var pL = cp ? 16 : 40, pR = cp ? 16 : 32, pT = cp ? 44 : 56, pB = cp ? 36 : 34;
      var pw = W - pL - pR, ph = H - pT - pB;
      return { compact: cp, padL: pL, padR: pR, padT: pT, padB: pB, plotW: pw, plotH: ph, bandW: pw / 8, sway: cp ? 5.5 : 13 };
    }
    if (view === 'profile') {
      var l2 = cp ? 84 : 114, r2 = cp ? 14 : 22, t2 = cp ? 34 : 46, b2 = cp ? 40 : 46;
      return { compact: cp, padL: l2, padR: r2, padT: t2, padB: b2, plotW: W - l2 - r2, plotH: H - t2 - b2, yMin: 1350, yMax: 1900 };
    }
    if (view === 'pulse') {
      var l3 = cp ? 68 : 98, r3 = cp ? 48 : 60, t3 = cp ? 36 : 46, b3 = cp ? 34 : 40;
      var pw3 = W - l3 - r3, ph3 = H - t3 - b3;
      return { compact: cp, padL: l3, padR: r3, padT: t3, padB: b3, plotW: pw3, plotH: ph3, colW: pw3 / 12, rowH: ph3 / 8 };
    }
    if (view === 'vane') {
      var l4 = cp ? 68 : 96, r4 = cp ? 54 : 78, t4 = cp ? 44 : 54, b4 = cp ? 34 : 40;
      var pw4 = W - l4 - r4, ph4 = H - t4 - b4;
      return { compact: cp, padL: l4, padR: r4, padT: t4, padB: b4, plotW: pw4, plotH: ph4, colW: pw4 / 12, rowH: ph4 / 8,
        lenMin: cp ? 6 : 9, lenMax: cp ? 15 : 30, headHalf: cp ? 2.4 : 3.6, shaftHalf: cp ? 0.9 : 1.3, headLen: cp ? 4.5 : 7 };
    }
    if (view === 'ledger') {
      var l5 = cp ? 68 : 96, r5 = cp ? 88 : 122, t5 = cp ? 38 : 48, b5 = cp ? 32 : 38;
      var pw5 = W - l5 - r5, ph5 = H - t5 - b5;
      return { compact: cp, padL: l5, padR: r5, padT: t5, padB: b5, plotW: pw5, plotH: ph5, colW: pw5 / 12, rowH: ph5 / 8 };
    }
    throw new Error('未知视图 ' + view);
  }

  function trailXY(tid, k, W, H, f) {
    var fr = f || frame('trail', W, H);
    var i = TRAIL_INDEX[tid];
    var xc = fr.padL + (i + 0.5) * fr.bandW;
    var t = (k + 0.5) / 12;
    return { x: xc + fr.sway * Math.sin(t * 5.2 + i * 1.1), y: fr.padT + t * fr.plotH };
  }
  function profileXY(sid, elev, W, H, f) {
    var fr = f || frame('profile', W, H);
    var k = SEG_INDEX[sid];
    var x = fr.padL + (k + 0.5) * fr.plotW / 12;
    var y = fr.padT + (fr.yMax - elev) / (fr.yMax - fr.yMin) * fr.plotH;
    return { x: x, y: y };
  }
  function trailDotR(slopeTenths, compact) {
    var rMin = compact ? 2.2 : 3.0, rMax = compact ? 5.6 : 8.4;
    return rMin + (slopeTenths / 275) * (rMax - rMin);
  }
  function vaneArrow(windTenths, dirDeg, f) {
    var len = f.lenMin + Math.min(1, windTenths / 140) * (f.lenMax - f.lenMin);
    var rot = ((dirDeg + 180) % 360 + 360) % 360;
    return { len: len, rot: rot };
  }
  function ledgerSide(f) {
    if (f.compact) { return Math.min(10.5, f.colW * 0.72, f.rowH * 0.5); }
    return Math.min(20, f.colW * 0.42, f.rowH * 0.58);
  }

  function markerStyle(view, tid, sid, selTrail, selSeg) {
    var cur = tid === selTrail;
    if (selSeg) {
      if (sid === selSeg) { return { opacity: 1.0, stroke: C.select, sw: 2.2 }; }
      return { opacity: 0.30, stroke: C.white, sw: 0.8 };
    }
    var table = {
      trail: [1.0, 0.78, 1.6, 1.2], profile: [1.0, 0.68, 1.6, 1.1],
      pulse: [1.0, 0.62, 1.4, 1.0], vane: [1.0, 0.68, 1.2, 0.8], ledger: [1.0, 0.64, 1.6, 1.0]
    };
    var q = table[view];
    return { opacity: cur ? q[0] : q[1], stroke: C.white, sw: cur ? q[2] : q[3] };
  }

  // 96 枚标记 + 动态层（色带/选中带/竖向参考线/关注环/关注注记）
  function layout(view, state, W, H) {
    var tid = state.trail, selSeg = state.seg || '';
    var f = frame(view, W, H), cp = f.compact;
    var markers = [];
    TRAIL_IDS.forEach(function (t) {
      SEG_IDS.forEach(function (sid) {
        var x = RAW[t + '-' + sid], k = t + '-' + sid;
        var risk = RISK[k];
        var st = markerStyle(view, t, sid, tid, selSeg);
        var m = {
          key: k, trail: t, seg: sid, kind: 'dot', x: 0, y: 0, w: 0, h: 0, r: 0, cx: 0, cy: 0, rot: 0, len: 0,
          opacity: st.opacity, strokeWidth: st.sw, fill: RISK_COLOR[risk], stroke: st.stroke,
          selected: t === tid, segSelected: !!selSeg && sid === selSeg,
          risk: risk, visible: st.opacity > 0.01
        };
        if (view === 'trail') {
          var p = trailXY(t, SEG_INDEX[sid], W, H, f);
          var r = trailDotR(x.slope, cp);
          m.kind = 'dot'; m.cx = p.x; m.cy = p.y; m.r = r;
          m.x = p.x - r; m.y = p.y - r; m.w = 2 * r; m.h = 2 * r;
        } else if (view === 'profile') {
          var q = profileXY(sid, x.elev, W, H, f);
          var r2 = t === tid ? (cp ? 3.3 : 4.4) : (cp ? 2.1 : 2.8);
          m.kind = 'dot'; m.cx = q.x; m.cy = q.y; m.r = r2;
          m.x = q.x - r2; m.y = q.y - r2; m.w = 2 * r2; m.h = 2 * r2;
        } else if (view === 'pulse') {
          var i = TRAIL_INDEX[t], kk = SEG_INDEX[sid];
          var cyRow = f.padT + (i + 0.5) * f.rowH;
          var rowBase = cyRow + f.rowH * 0.40;
          var barW = cp ? Math.max(3, Math.min(7, f.colW * 0.42)) : Math.max(6, Math.min(13, f.colW * 0.38));
          var barH = (x.snow / 60) * (f.rowH * 0.78);
          m.kind = 'bar';
          m.x = f.padL + (kk + 0.5) * f.colW - barW / 2; m.y = rowBase - barH; m.w = barW; m.h = barH;
          m.r = Math.min(2.5, barW / 2); m.cx = m.x + m.w / 2; m.cy = m.y + m.h / 2;
        } else if (view === 'vane') {
          var i2 = TRAIL_INDEX[t], k2 = SEG_INDEX[sid];
          m.cx = f.padL + (k2 + 0.5) * f.colW; m.cy = f.padT + (i2 + 0.5) * f.rowH;
          var ar = vaneArrow(x.wind, x.dir, f);
          m.kind = 'arrow'; m.len = ar.len; m.rot = ar.rot;
          var half = ar.len / 2 + f.headHalf;
          m.x = m.cx - half; m.y = m.cy - half; m.w = 2 * half; m.h = 2 * half;
        } else if (view === 'ledger') {
          var i3 = TRAIL_INDEX[t], k3 = SEG_INDEX[sid];
          m.cx = f.padL + (k3 + 0.5) * f.colW; m.cy = f.padT + (i3 + 0.5) * f.rowH;
          var side = ledgerSide(f);
          m.kind = 'tile'; m.x = m.cx - side / 2; m.y = m.cy - side / 2; m.w = side; m.h = side; m.r = side * 0.28;
        }
        m.visible = m.opacity > 0.01 && m.w > 0.05 && m.h > 0.05;
        markers.push(m);
      });
    });

    // 当前雪道行底色带
    var band = { x: 0, y: 0, w: 0, h: 0, rx: 0, opacity: 0, visible: false };
    if (view === 'pulse' || view === 'vane' || view === 'ledger') {
      var ri = TRAIL_INDEX[tid];
      var cy = f.padT + (ri + 0.5) * f.rowH;
      band = { x: f.padL - 5, y: cy - f.rowH / 2 + 1, w: f.plotW + 10, h: f.rowH - 2, rx: 8, opacity: 0.08, visible: true };
    }
    // 选中桩段列高亮带（pulse/vane/ledger）
    var segBand = { x: 0, y: 0, w: 0, h: 0, rx: 0, opacity: 0, visible: false };
    if (selSeg && (view === 'pulse' || view === 'vane' || view === 'ledger')) {
      var sk = SEG_INDEX[selSeg];
      segBand = { x: f.padL + sk * f.colW + 2, y: f.padT, w: f.colW - 4, h: f.plotH, rx: 6, opacity: 0.08, visible: true };
    }
    // 选中桩段竖线（profile）
    var segRule = { x1: 0, y1: 0, x2: 0, y2: 0, opacity: 0, visible: false };
    if (selSeg && view === 'profile') {
      var pk = SEG_INDEX[selSeg];
      var px = f.padL + (pk + 0.5) * f.plotW / 12;
      segRule = { x1: px, y1: f.padT, x2: px, y2: f.padT + f.plotH, opacity: 1, visible: true };
    }
    // 关注环 + 关注注记（仅 trail）
    var ring = { cx: 0, cy: 0, r: 0, opacity: 0, visible: false };
    if (view === 'trail') {
      var wsid = TRAIL[tid].watchSeg;
      var wp = trailXY(tid, SEG_INDEX[wsid], W, H, f);
      var wr = trailDotR(RAW[tid + '-' + wsid].slope, cp);
      ring = { cx: wp.x, cy: wp.y, r: wr + (cp ? 6 : 9), opacity: 1, visible: true };
    }
    var note = { text: focusNote(tid), x: cp ? 10 : 14, y: H - (cp ? 8 : 10), opacity: view === 'trail' ? 1 : 0, visible: view === 'trail' };
    var statics = {};
    VIEWS.forEach(function (v) { statics[v] = v === view ? 1 : 0; });
    return { view: view, trail: tid, seg: selSeg, W: W, H: H, markers: markers, band: band, segBand: segBand, segRule: segRule, ring: ring, note: note, statics: statics };
  }

  // ---------------------------------------------------------------- 路径
  function circleD(cx, cy, r) {
    r = Math.max(0.01, r);
    return 'M ' + f2(cx - r) + ' ' + f2(cy) + ' A ' + f2(r) + ' ' + f2(r) + ' 0 1 0 ' + f2(cx + r) + ' ' + f2(cy) +
      ' A ' + f2(r) + ' ' + f2(r) + ' 0 1 0 ' + f2(cx - r) + ' ' + f2(cy) + ' Z';
  }
  function roundRectD(x, y, w, h, r) {
    w = Math.max(0.01, w); h = Math.max(0.01, h);
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    return 'M ' + f2(x + r) + ' ' + f2(y) +
      ' L ' + f2(x + w - r) + ' ' + f2(y) + ' Q ' + f2(x + w) + ' ' + f2(y) + ' ' + f2(x + w) + ' ' + f2(y + r) +
      ' L ' + f2(x + w) + ' ' + f2(y + h - r) + ' Q ' + f2(x + w) + ' ' + f2(y + h) + ' ' + f2(x + w - r) + ' ' + f2(y + h) +
      ' L ' + f2(x + r) + ' ' + f2(y + h) + ' Q ' + f2(x) + ' ' + f2(y + h) + ' ' + f2(x) + ' ' + f2(y + h - r) +
      ' L ' + f2(x) + ' ' + f2(y + r) + ' Q ' + f2(x) + ' ' + f2(y) + ' ' + f2(x + r) + ' ' + f2(y) + ' Z';
  }
  function arrowD(m, f) {
    var rad = m.rot * Math.PI / 180;
    var ux = Math.sin(rad), uy = -Math.cos(rad);
    var px = -uy, py = ux;
    var L = Math.max(0.01, m.len);
    var hl = Math.min(L * 0.42, f.headLen), hh = f.headHalf, sh = f.shaftHalf;
    var tx = m.cx - ux * L / 2, ty = m.cy - uy * L / 2;
    var tipx = m.cx + ux * L / 2, tipy = m.cy + uy * L / 2;
    var bx = tipx - ux * hl, by = tipy - uy * hl;
    var pts = [
      [tx + px * sh, ty + py * sh],
      [bx + px * sh, by + py * sh],
      [bx + px * hh, by + py * hh],
      [tipx, tipy],
      [bx - px * hh, by - py * hh],
      [bx - px * sh, by - py * sh],
      [tx - px * sh, ty - py * sh]
    ];
    return 'M ' + pts.map(function (p) { return f2(p[0]) + ' ' + f2(p[1]); }).join(' L ') + ' Z';
  }
  function shapePath(view, m, f) {
    if (view === 'trail' || view === 'profile') { return circleD(m.cx, m.cy, m.r); }
    if (view === 'pulse' || view === 'ledger') { return roundRectD(m.x, m.y, m.w, m.h, m.r); }
    if (view === 'vane') { return arrowD(m, f || frame('vane', 964, 420)); }
    return circleD(m.cx, m.cy, m.r);
  }

  // ---------------------------------------------------------------- 静态层描述
  function txt(text, attrs) {
    var a = { 'font-family': FONT_BODY, 'font-size': 10, fill: C.ink };
    Object.keys(attrs || {}).forEach(function (k) { a[k] = attrs[k]; });
    return { tag: 'text', attrs: a, text: text };
  }
  function numTxt(text, attrs) {
    var a = { 'font-family': FONT_NUM };
    Object.keys(attrs || {}).forEach(function (k) { a[k] = attrs[k]; });
    return txt(text, a);
  }
  function line(x1, y1, x2, y2, attrs) {
    var a = { x1: f2(x1), y1: f2(y1), x2: f2(x2), y2: f2(y2), stroke: C.rule, 'stroke-width': 1 };
    Object.keys(attrs || {}).forEach(function (k) { a[k] = attrs[k]; });
    return { tag: 'line', attrs: a };
  }
  function rect(x, y, w, h, attrs) {
    var a = { x: f2(x), y: f2(y), width: f2(w), height: f2(h) };
    Object.keys(attrs || {}).forEach(function (k) { a[k] = attrs[k]; });
    return { tag: 'rect', attrs: a };
  }
  function g(attrs, children) { return { tag: 'g', attrs: attrs || {}, children: children || [] }; }

  function staticDescriptors(view, state, W, H) {
    var tid = state.trail, f = frame(view, W, H), cp = f.compact;
    var out = [];
    function rowLabel(t, x, y, extra) {
      var a = { 'data-testid': 'row-label', 'data-trail': t, x: f2(x), y: f2(y), fill: t === tid ? C.focus : C.ink, 'font-size': cp ? 9 : 10.5, 'font-weight': t === tid ? 700 : 500 };
      Object.keys(extra || {}).forEach(function (k) { a[k] = extra[k]; });
      return txt(TRAIL_BY_ID[t].name, a);
    }
    function colLabels(y) {
      var arr = [];
      var cw = f.colW || (f.plotW / 12);
      SEG_IDS.forEach(function (sid, k) {
        arr.push(txt(segLabel(sid), {
          'data-testid': 'col-label', 'data-seg': sid,
          x: f2(f.padL + (k + 0.5) * cw), y: f2(y), 'text-anchor': 'middle',
          fill: C.muted, 'font-size': cp ? 8 : 9.5, 'font-family': FONT_NUM
        }));
      });
      return arr;
    }
    if (view === 'trail') {
      TRAIL_IDS.forEach(function (t, i) {
        var xc = f.padL + (i + 0.5) * f.bandW;
        var pts = [];
        for (var s = 0; s <= 24; s += 1) {
          var tt = s / 24;
          pts.push([xc + f.sway * Math.sin(tt * 5.2 + i * 1.1), f.padT + tt * f.plotH]);
        }
        var d = 'M ' + pts.map(function (p) { return f2(p[0]) + ' ' + f2(p[1]); }).join(' L ');
        var cur = t === tid;
        out.push({
          tag: 'path', attrs: {
            'data-testid': 'trail-path', 'data-trail': t, d: d, fill: 'none', stroke: C.trail[t],
            'stroke-width': cur ? (cp ? 4.6 : 5.2) : (cp ? 3.0 : 3.4), 'stroke-linecap': 'round',
            'stroke-linejoin': 'round', opacity: cur ? 1 : 0.62
          }
        });
      });
      TRAIL_IDS.forEach(function (t, i) {
        var xc = f.padL + (i + 0.5) * f.bandW;
        var cur = t === tid;
        out.push(txt(TRAIL_BY_ID[t].name + (cp ? '' : ' · ' + TRAIL[t].difficulty), {
          'data-testid': 'trail-label', 'data-trail': t, x: f2(xc), y: f2(f.padT - (cp ? 12 : 14)),
          'text-anchor': 'middle', fill: cur ? C.focus : C.ink, 'font-size': cp ? 9.5 : 11.5,
          'font-weight': cur ? 700 : 500
        }));
      });
      out.push(txt('山顶 1660–1900 m · 山脚 1370–1460 m', {
        'data-testid': 'map-note', x: cp ? 10 : 14, y: cp ? 14 : 18, fill: C.muted, 'font-size': cp ? 8.4 : 10
      }));
      out.push(g({ 'data-testid': 'compass' }, [
        txt('N', { x: f2(W - 18), y: cp ? 15 : 19, 'text-anchor': 'middle', fill: C.ink, 'font-size': cp ? 9 : 10.5, 'font-weight': 700, 'font-family': FONT_NUM }),
        line(W - 18, cp ? 19 : 23, W - 18, cp ? 30 : 36, { stroke: C.ink, 'stroke-width': 1.2 })
      ]));
    } else if (view === 'profile') {
      TRAIL_IDS.forEach(function (t) {
        var pts = SEG_IDS.map(function (sid) {
          var p = profileXY(sid, RAW[t + '-' + sid].elev, W, H, f);
          return [p.x, p.y];
        });
        var cur = t === tid;
        out.push({
          tag: 'path', attrs: {
            'data-testid': 'profile-area', 'data-trail': t,
            d: 'M ' + pts.map(function (p) { return f2(p[0]) + ' ' + f2(p[1]); }).join(' L ') + ' L ' + f2(f.padL + 11.5 * f.plotW / 12) + ' ' + f2(f.padT + f.plotH) + ' L ' + f2(f.padL + 0.5 * f.plotW / 12) + ' ' + f2(f.padT + f.plotH) + ' Z',
            fill: C.trail[t], 'fill-opacity': cur ? (cp ? 0.18 : 0.16) : (cp ? 0.05 : 0.04), stroke: 'none'
          }
        });
      });
      TRAIL_IDS.forEach(function (t) {
        var pts = SEG_IDS.map(function (sid) {
          var p = profileXY(sid, RAW[t + '-' + sid].elev, W, H, f);
          return [p.x, p.y];
        });
        var cur = t === tid;
        out.push({
          tag: 'path', attrs: {
            'data-testid': 'profile-line', 'data-trail': t,
            d: 'M ' + pts.map(function (p) { return f2(p[0]) + ' ' + f2(p[1]); }).join(' L '),
            fill: 'none', stroke: C.trail[t], 'stroke-width': cur ? (cp ? 2.2 : 2.8) : (cp ? 1.2 : 1.4),
            'stroke-linejoin': 'round', 'stroke-linecap': 'round', opacity: cur ? 1 : 0.45
          }
        });
      });
      [1900, 1800, 1700, 1600, 1500, 1400].forEach(function (v) {
        var y = f.padT + (f.yMax - v) / (f.yMax - f.yMin) * f.plotH;
        out.push(line(f.padL, y, f.padL + f.plotW, y, { stroke: C.ruleSoft, 'stroke-width': 1 }));
        out.push(numTxt(String(v), {
          'data-testid': 'elev-tick', x: f2(f.padL - 7), y: f2(y + 3.4), 'text-anchor': 'end', fill: C.muted, 'font-size': cp ? 8 : 9.5
        }));
      });
      TRAIL_IDS.forEach(function (t, i) {
        var y = f.padT + 10 + i * ((f.plotH - 20) / 7);
        out.push(rowLabel(t, cp ? 8 : 12, y));
      });
      out.push.apply(out, colLabels(f.padT + f.plotH + (cp ? 17 : 19)));
    } else if (view === 'pulse') {
      var rb = f.padT + f.plotH;
      TRAIL_IDS.forEach(function (t, i) {
        var cy = f.padT + (i + 0.5) * f.rowH;
        out.push(line(f.padL, cy + f.rowH * 0.40, f.padL + f.plotW, cy + f.rowH * 0.40, { stroke: C.ruleSoft, 'stroke-width': 1 }));
      });
      TRAIL_IDS.forEach(function (t, i) {
        var cy = f.padT + (i + 0.5) * f.rowH;
        out.push(rowLabel(t, cp ? 8 : 12, cy + 3.5));
        out.push(numTxt(f1(TRAIL[t].meanSnowTenths) + ' cm', {
          'data-testid': 'row-score', 'data-trail': t, x: f2(W - f.padR + (cp ? 6 : 8)), y: f2(cy + 3.5),
          fill: t === tid ? C.focus : C.muted, 'font-size': cp ? 8.6 : 10
        }));
      });
      out.push(txt('柱高 = 雪深（每行 0–60 cm）· 右侧 = 平均雪深', {
        'data-testid': 'pulse-note', x: cp ? 10 : 14, y: f.padT - 14, fill: C.muted, 'font-size': cp ? 8.2 : 10
      }));
      out.push.apply(out, colLabels(H - f.padB + (cp ? 14 : 16)));
    } else if (view === 'vane') {
      TRAIL_IDS.forEach(function (t, i) {
        var cy = f.padT + (i + 0.5) * f.rowH;
        out.push(rowLabel(t, cp ? 8 : 12, cy + 3.5));
        out.push(numTxt(f1(TRAIL[t].meanWindTenths) + ' m/s', {
          'data-testid': 'row-score', 'data-trail': t, x: f2(W - f.padR + (cp ? 5 : 8)), y: f2(cy + 3.5),
          fill: t === tid ? C.focus : C.muted, 'font-size': cp ? 8.4 : 10
        }));
      });
      out.push(txt('箭头指向风吹去的方向（风向 + 180°）· 箭长 ∝ 风速', {
        'data-testid': 'vane-note', x: cp ? 10 : 14, y: cp ? 18 : 24, fill: C.muted, 'font-size': cp ? 8 : 9.6
      }));
      out.push(g({ 'data-testid': 'compass' }, [
        txt('N', { x: f2(W - 16), y: cp ? 16 : 20, 'text-anchor': 'middle', fill: C.ink, 'font-size': cp ? 8.5 : 10, 'font-weight': 700, 'font-family': FONT_NUM }),
        line(W - 16, cp ? 20 : 24, W - 16, cp ? 32 : 38, { stroke: C.ink, 'stroke-width': 1.2 })
      ]));
      out.push.apply(out, colLabels(f.padT + f.plotH + (cp ? 14 : 16)));
    } else if (view === 'ledger') {
      TRAIL_IDS.forEach(function (t, i) {
        var cy = f.padT + (i + 0.5) * f.rowH;
        out.push(rowLabel(t, cp ? 8 : 12, cy + 3.5));
        out.push(numTxt(f1(TRAIL[t].safetyTenths) + '%', {
          'data-testid': 'row-score', 'data-trail': t, x: f2(W - f.padR + (cp ? 4 : 10)), y: f2(cy - 1),
          fill: t === tid ? C.focus : C.muted, 'font-size': cp ? 9.2 : 10.5
        }));
        out.push(txt(TRAIL[t].verdict, {
          'data-testid': 'row-verdict', 'data-trail': t, x: f2(W - f.padR + (cp ? 4 : 10)), y: f2(cy + (cp ? 10 : 11)),
          fill: C.verdict[TRAIL[t].verdict], 'font-size': cp ? 8 : 9.2
        }));
      });
      out.push(txt('每格一枚验讫标记 · 右侧为安全率与综合判定', {
        'data-testid': 'ledger-note', x: cp ? 10 : 14, y: f.padT - 14, fill: C.muted, 'font-size': cp ? 8.2 : 10
      }));
      out.push.apply(out, colLabels(H - f.padB + (cp ? 13 : 15)));
    }
    return out;
  }

  // ---------------------------------------------------------------- 导出海报
  var POSTER_W = 1200, POSTER_H = 840, POSTER_OY = 150, POSTER_CH = 600;

  function descToSVG(d) {
    if (typeof d === 'string') { return d; }
    var a = '';
    Object.keys(d.attrs || {}).forEach(function (k) {
      a += ' ' + k + '="' + esc(d.attrs[k]) + '"';
    });
    if (d.tag === 'g') {
      return '<g' + a + '>' + (d.children || []).map(descToSVG).join('') + '</g>';
    }
    var body = d.text !== undefined && d.text !== null ? esc(d.text) : '';
    return '<' + d.tag + a + '>' + body + '</' + d.tag + '>';
  }

  function posterMeta(view, tid, seg) {
    var t = TRAIL[tid], kp = kpis();
    var line1 = '当前：' + TRAIL_BY_ID[tid].name + ' · ' + t.verdict + ' · 安全率 ' + f1(t.safetyTenths) + '%';
    if (seg) { line1 += ' · 已选桩段：' + segLabel(seg); }
    var line2 = '可开放 ' + kp.open[0] + ' · 高风险 ' + kp.high[0] + ' · 安全 ' + kp.safe[0] + ' · 需压雪 ' + kp.groom[0] +
      ' · 平均雪深 ' + kp.snow[0] + ' · 最大风速 ' + kp.wind[0];
    return {
      title: '霜岭雪道巡检志 · ' + viewName(view) + ' · ' + TRAIL_BY_ID[tid].name,
      brand: '霜岭雪场 · FROST RIDGE',
      heading: '霜岭雪道巡检志',
      subtitle: '2026 开板前 96 段雪况与风险清查',
      view_line: '视图 ' + VIEW_BY_ID[view].index + ' / 5 · ' + viewName(view),
      line1: line1,
      line2: line2,
      trail_legend: TRAIL_IDS.map(function (x) { return TRAIL_BY_ID[x].name + ' ' + TRAIL[x].difficulty + ' ' + f1(TRAIL[x].safetyTenths) + '%'; }),
      source: '数据与品牌均为虚构，仅用于出题与评测 · 参考成品 MIT License · ClawHunt #12266',
      filename: 'frost-ridge-trail-survey-2026-' + view + '-' + tid + '.svg'
    };
  }

  function poster(state) {
    var view = state.view, tid = state.trail, seg = state.seg || '';
    var meta = posterMeta(view, tid, seg);
    var lay = layout(view, state, POSTER_W, POSTER_CH);
    var stat = staticDescriptors(view, state, POSTER_W, POSTER_CH);
    var f = frame(view, POSTER_W, POSTER_CH);
    var parts = [];
    function push(s) { parts.push(typeof s === 'string' ? s : descToSVG(s)); }
    // 背景与顶条
    push(rect(0, 0, POSTER_W, POSTER_H, { fill: C.bg }));
    push(rect(0, 0, POSTER_W, 10, { fill: C.topBar }));
    // 页眉
    push(txt(meta.brand, { x: 60, y: 46, fill: C.accent, 'font-size': 13, 'letter-spacing': 2, 'font-weight': 700 }));
    push(txt(meta.heading, { x: 60, y: 96, fill: C.ink, 'font-size': 40, 'font-family': FONT_TITLE, 'font-weight': 700, 'letter-spacing': 2 }));
    push(txt(meta.subtitle, { x: 60, y: 122, fill: C.muted, 'font-size': 14 }));
    push(txt(meta.view_line, { x: 1140, y: 46, 'text-anchor': 'end', fill: C.inkSoft, 'font-size': 13, 'font-weight': 700 }));
    push(txt(meta.line1, { x: 1140, y: 78, 'text-anchor': 'end', fill: C.ink, 'font-size': 13, 'font-weight': 700 }));
    push(txt(meta.line2, { x: 1140, y: 102, 'text-anchor': 'end', fill: C.muted, 'font-size': 11.5 }));
    // 图表区
    var chartParts = [];
    chartParts.push('<g data-testid="static-' + view + '">' + stat.map(descToSVG).join('') + '</g>');
    if (lay.band.visible) {
      chartParts.push('<rect data-testid="row-band" x="' + f2(lay.band.x) + '" y="' + f2(lay.band.y) + '" width="' + f2(lay.band.w) + '" height="' + f2(lay.band.h) + '" rx="' + f2(lay.band.rx) + '" fill="' + C.focus + '" opacity="' + lay.band.opacity + '" data-visible="true"/>');
    }
    if (lay.segBand.visible) {
      chartParts.push('<rect data-testid="seg-band" x="' + f2(lay.segBand.x) + '" y="' + f2(lay.segBand.y) + '" width="' + f2(lay.segBand.w) + '" height="' + f2(lay.segBand.h) + '" rx="' + f2(lay.segBand.rx) + '" fill="' + C.select + '" opacity="' + lay.segBand.opacity + '" data-visible="true"/>');
    }
    if (lay.segRule.visible) {
      chartParts.push('<line data-testid="seg-rule" x1="' + f2(lay.segRule.x1) + '" y1="' + f2(lay.segRule.y1) + '" x2="' + f2(lay.segRule.x2) + '" y2="' + f2(lay.segRule.y2) + '" stroke="' + C.select + '" stroke-width="1.6" stroke-dasharray="3 4" opacity="' + lay.segRule.opacity + '" data-visible="true"/>');
    }
    lay.markers.forEach(function (m) {
      var d = shapePath(view, m, f);
      chartParts.push('<path data-testid="export-mark" data-key="' + m.key + '" data-trail="' + m.trail + '" data-seg="' + m.seg + '" data-kind="' + m.kind +
        '" data-risk="' + m.risk + '" data-x="' + f2(m.x) + '" data-y="' + f2(m.y) + '" data-w="' + f2(m.w) + '" data-h="' + f2(m.h) +
        '" data-r="' + f2(m.r) + '" data-cx="' + f2(m.cx) + '" data-cy="' + f2(m.cy) + '" data-rot="' + f2(m.rot) + '" data-len="' + f2(m.len) +
        '" data-opacity="' + f2(m.opacity) + '" data-visible="' + (m.visible ? 'true' : 'false') + '" data-selected="' + (m.selected ? 'true' : 'false') +
        '" data-seg-selected="' + (m.segSelected ? 'true' : 'false') + '" d="' + d + '" fill="' + m.fill + '" stroke="' + m.stroke +
        '" stroke-width="' + f2(m.strokeWidth) + '" opacity="' + f2(m.opacity) + '"/>');
    });
    if (lay.ring.visible) {
      chartParts.push('<circle data-testid="focus-ring" cx="' + f2(lay.ring.cx) + '" cy="' + f2(lay.ring.cy) + '" r="' + f2(lay.ring.r) +
        '" fill="' + C.focus + '" fill-opacity="0.04" stroke="' + C.focus + '" stroke-width="1.6" stroke-dasharray="3 4" opacity="1" data-visible="true"/>');
    }
    if (lay.note.visible) {
      chartParts.push('<text data-testid="focus-note" x="' + f2(lay.note.x) + '" y="' + f2(lay.note.y) + '" fill="' + C.ink + '" font-size="11" font-family="' + esc(FONT_BODY) + '" opacity="1">' + esc(lay.note.text) + '</text>');
    }
    push('<g transform="translate(0,' + POSTER_OY + ')">' + chartParts.join('') + '</g>');
    // 页脚
    push(line(60, 756, 1140, 756, { stroke: C.rule, 'stroke-width': 1 }));
    [['安全', C.safe, 66], ['注意', C.watch, 176], ['高风险', C.high, 286]].forEach(function (r) {
      push('<circle cx="' + r[2] + '" cy="778" r="5.5" fill="' + r[1] + '"/>');
      push(txt(r[0], { x: r[2] + 12, y: 782, fill: C.ink, 'font-size': 11.5, 'font-weight': 700 }));
    });
    push(txt('颜色 = 风险等级；当前雪道 = 湖蓝；已选桩段 = 橙', { x: 384, y: 782, fill: C.muted, 'font-size': 11 }));
    TRAIL_IDS.forEach(function (t, i) {
      var x = 60 + i * 135;
      push(rect(x, 796, 9, 9, { fill: C.trail[t], rx: 2 }));
      push(txt(meta.trail_legend[i], { x: x + 14, y: 805, fill: C.ink, 'font-size': 11 }));
    });
    push(txt(meta.source + ' · frost-ridge-trail-survey-2026', { x: 60, y: 830, fill: C.muted, 'font-size': 10 }));
    var desc = '霜岭雪道巡检志 2026 开板前 96 段雪况与风险清查；视图：' + viewName(view) + '；当前雪道：' + TRAIL_BY_ID[tid].name +
      '；判定：' + TRAIL[tid].verdict + '；安全率：' + f1(TRAIL[tid].safetyTenths) + '%；96 枚标记；数据与品牌均为虚构。';
    return '<svg xmlns="http://www.w3.org/2000/svg" width="' + POSTER_W + '" height="' + POSTER_H + '" viewBox="0 0 ' + POSTER_W + ' ' + POSTER_H +
      '" role="img" aria-labelledby="poster-title poster-desc" data-kind="poster" data-view="' + view + '" data-trail="' + tid + '" data-seg="' + esc(seg) + '" font-family="' + esc(FONT_BODY) + '">' +
      '<title id="poster-title">' + esc(meta.title) + '</title><desc id="poster-desc">' + esc(desc) + '</desc>' + parts.join('') + '</svg>';
  }

  // ---------------------------------------------------------------- 暴露
  window.FrostEngine = {
    DATA: DATA, META: META, RULES: RULES, C: C, VIEWS: VIEWS, VIEW_BY_ID: VIEW_BY_ID,
    TRAIL_IDS: TRAIL_IDS, SEG_IDS: SEG_IDS, TRAILS: TRAILS, SEGS: SEGS,
    TRAIL_BY_ID: TRAIL_BY_ID, SEG_BY_ID: SEG_BY_ID,
    TRAIL: TRAIL, SEG: SEG, G: G, RAW: RAW, RISK: RISK, GROOM: GROOM, WIND_NAME: WIND_NAME,
    RISK_NAME: RISK_NAME, RISK_COLOR: RISK_COLOR,
    DUR: DUR, PLAY_MS: PLAY_MS, PLAY_REDUCED_MS: PLAY_REDUCED_MS, SPEEDS: SPEEDS, STORE_KEY: STORE_KEY,
    FONTS: { title: FONT_TITLE, body: FONT_BODY, num: FONT_NUM },
    f1: f1, f2: f2, halfUp: halfUp, windName: windName, riskOf: riskOf, needGroom: needGroom,
    difficultyOf: difficultyOf, verdictOf: verdictOf,
    chartTitle: chartTitle, eyebrow: eyebrow, subtitle: subtitle, hint: hint, live: live, chartDesc: chartDesc,
    kpis: kpis, trailChip: trailChip, trailTag: trailTag, trailRows: trailRows, segRows: segRows,
    segName: segName, segChip: segChip, segDef: segDef, insight: insight, focusNote: focusNote, tooltip: tooltip,
    tableHeaders: tableHeaders, tableRows: tableRows, csvText: csvText,
    frame: frame, layout: layout, staticDescriptors: staticDescriptors, shapePath: shapePath,
    poster: poster, posterMeta: posterMeta, descToSVG: descToSVG,
    POSTER: { W: POSTER_W, H: POSTER_H, OY: POSTER_OY, CH: POSTER_CH }
  };
})();
