/* kit.js - EP03 渲染工具箱（Canvas 2D，纯函数式；无 rAF / Date.now / Math.random）。
 *
 * 所有画面都由 window.__setTime(t) 驱动：t = 帧号 / fps。
 * 浏览器只负责「画」——所有数字来自 data/metrics.json（由 src/sim.py 断言过）。
 */
(function () {
  'use strict';

  var COL = {
    bg: '#0b1220', bg2: '#0e1729', panel: 'rgba(255,255,255,0.045)',
    grid: 'rgba(255,255,255,0.065)', axis: 'rgba(255,255,255,0.22)',
    green: '#2fe67b', red: '#ff5a5f', yellow: '#ffc83d', blue: '#4aa8ff',
    gray: '#8b95a5', dim: '#5b6676', white: '#f4f6fa'
  };
  var FONT_SANS = "'Liberation Sans','DejaVu Sans',sans-serif";
  var FONT_MONO = "'DejaVu Sans Mono','Liberation Mono',monospace";

  var canvas = null, ctx = null, W = 1920, H = 1080;
  var D = null, TL = [], T = 0, SCENES = {}, CUES = {}, curId = -1;
  var FOOTER_ON = true;

  /* ------------------------------------------------------------ 数学 / 缓动 */
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function prog(t, a, b) { return clamp((t - a) / (b - a), 0, 1); }
  function ease(t) { t = clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); }
  function easeIO(t) { t = clamp(t, 0, 1); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function back(t) { t = clamp(t, 0, 1); var c = 1.9; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); }
  function pulse(t, period, phase) { return 0.5 + 0.5 * Math.sin(2 * Math.PI * (t / period) + (phase || 0)); }

  /* ------------------------------------------------------------ 格式化 */
  function money(x) {
    var s = x < 0 ? '-' : '';
    x = Math.abs(x);
    if (x >= 1e6) return s + '$' + (x / 1e6).toFixed(2) + 'M';
    return s + '$' + Math.round(x).toLocaleString('en-US');
  }
  function moneyFull(x) { return (x < 0 ? '-' : '') + '$' + Math.round(Math.abs(x)).toLocaleString('en-US'); }
  function pct(x, d) { return (x * 100).toFixed(d === undefined ? 1 : d) + '%'; }
  function num(x, d) { return x.toLocaleString('en-US', {minimumFractionDigits: d || 0, maximumFractionDigits: d || 0}); }

  /* ------------------------------------------------------------ 基础绘制 */
  function setFont(size, weight, mono) {
    ctx.font = (weight || 700) + ' ' + size + 'px ' + (mono ? FONT_MONO : FONT_SANS);
  }
  function measure(s, size, weight, mono) {
    ctx.save(); setFont(size, weight, mono);
    var w = ctx.measureText(s).width; ctx.restore(); return w;
  }
  /** 画一行字；o.maxW 时自动缩小字号防裁切。返回宽度。 */
  function txt(s, x, y, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    if (a <= 0.002) return 0;
    var size = o.size || 32;
    ctx.save();
    setFont(size, o.weight, o.mono);
    if (o.maxW) {
      var guard = 0;
      while (ctx.measureText(s).width > o.maxW && size > 10 && guard++ < 80) {
        size -= 2; setFont(size, o.weight, o.mono);
      }
    }
    ctx.globalAlpha = clamp(a, 0, 1);
    ctx.textAlign = o.align || 'left';
    ctx.textBaseline = o.base || 'alphabetic';
    ctx.fillStyle = o.color || COL.white;
    if (o.shadow) { ctx.shadowColor = o.shadow; ctx.shadowBlur = o.blur || 24; }
    if (o.ls) { ctx.letterSpacing = o.ls + 'px'; }
    ctx.fillText(s, x, y);
    var w = ctx.measureText(s).width;
    ctx.restore();
    return w;
  }
  /** 一行多色文字：parts = [{s, color, size, weight, mono}]，返回总宽。 */
  function rich(parts, x, y, o) {
    o = o || {};
    var total = 0, i;
    for (i = 0; i < parts.length; i++) {
      var p = parts[i];
      total += measure(p.s, p.size || o.size || 32, p.weight || o.weight || 700, p.mono);
    }
    var k = 1;
    if (o.maxW && total > o.maxW) { k = o.maxW / total; }
    var cx = x;
    if (o.align === 'center') cx = x - total * k / 2;
    else if (o.align === 'right') cx = x - total * k;
    for (i = 0; i < parts.length; i++) {
      var q = parts[i];
      var sz = Math.round((q.size || o.size || 32) * k);
      cx += txt(q.s, cx, y, {size: sz, weight: q.weight || o.weight || 700, color: q.color || COL.white,
        mono: q.mono, alpha: o.alpha, shadow: o.shadow, blur: o.blur, base: o.base});
    }
    return total * k;
  }
  function rrect(x, y, w, h, r, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    if (a <= 0.002) return;
    ctx.save();
    ctx.globalAlpha = clamp(a, 0, 1);
    ctx.beginPath();
    var rr = Math.min(r, w / 2, h / 2);
    ctx.moveTo(x + rr, y);
    ctx.lineTo(x + w - rr, y); ctx.arcTo(x + w, y, x + w, y + rr, rr);
    ctx.lineTo(x + w, y + h - rr); ctx.arcTo(x + w, y + h, x + w - rr, y + h, rr);
    ctx.lineTo(x + rr, y + h); ctx.arcTo(x, y + h, x, y + h - rr, rr);
    ctx.lineTo(x, y + rr); ctx.arcTo(x, y, x + rr, y, rr);
    ctx.closePath();
    if (o.fill) { ctx.fillStyle = o.fill; ctx.fill(); }
    if (o.stroke) { ctx.strokeStyle = o.stroke; ctx.lineWidth = o.lw || 2; ctx.stroke(); }
    ctx.restore();
  }
  /** 胶囊标签；返回宽度。o.align: left|center|right（相对 x） */
  function chip(s, x, y, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    if (a <= 0.002) return 0;
    var size = o.size || 26, padX = o.padX === undefined ? 18 : o.padX, padY = o.padY === undefined ? 10 : o.padY;
    var w = measure(s, size, o.weight || 700, o.mono) + padX * 2;
    var h = size + padY * 2;
    var x0 = x;
    if (o.align === 'center') x0 = x - w / 2;
    else if (o.align === 'right') x0 = x - w;
    rrect(x0, y - h / 2, w, h, o.r === undefined ? h / 2 : o.r,
      {fill: o.bg || 'rgba(255,255,255,0.06)', stroke: o.border || null, lw: o.lw || 2, alpha: a});
    txt(s, x0 + w / 2, y + 1, {size: size, weight: o.weight || 700, color: o.fg || COL.white,
      align: 'center', base: 'middle', alpha: a, mono: o.mono});
    return w;
  }
  function line(x0, y0, x1, y1, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    if (a <= 0.002) return;
    ctx.save();
    ctx.globalAlpha = clamp(a, 0, 1);
    ctx.strokeStyle = o.color || COL.white;
    ctx.lineWidth = o.width || 2;
    if (o.dash) ctx.setLineDash(o.dash);
    if (o.glow) { ctx.shadowColor = o.glow; ctx.shadowBlur = o.blur || 18; }
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    ctx.restore();
  }
  function dot(x, y, r, color, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    if (a <= 0.002) return;
    ctx.save();
    ctx.globalAlpha = clamp(a, 0, 1);
    if (o.halo) {
      var g = ctx.createRadialGradient(x, y, 0, x, y, r * (o.haloK || 4));
      g.addColorStop(0, o.halo); g.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(x, y, r * (o.haloK || 4), 0, Math.PI * 2); ctx.fill();
    }
    ctx.fillStyle = color;
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
  function arrow(x0, y0, x1, y1, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    if (a <= 0.002) return;
    var col = o.color || COL.white, lw = o.width || 5;
    line(x0, y0, x1, y1, {color: col, width: lw, alpha: a, glow: o.glow});
    var ang = Math.atan2(y1 - y0, x1 - x0), hs = o.head || 18;
    ctx.save();
    ctx.globalAlpha = clamp(a, 0, 1);
    ctx.fillStyle = col;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x1 - hs * Math.cos(ang - 0.42), y1 - hs * Math.sin(ang - 0.42));
    ctx.lineTo(x1 - hs * Math.cos(ang + 0.42), y1 - hs * Math.sin(ang + 0.42));
    ctx.closePath(); ctx.fill();
    ctx.restore();
  }

  /* ------------------------------------------------------------ 图表 */
  function mapper(x0, y0, x1, y1, xmin, xmax, ymin, ymax, ylog) {
    var m = {x0: x0, y0: y0, x1: x1, y1: y1, xmin: xmin, xmax: xmax, ymin: ymin, ymax: ymax, ylog: !!ylog};
    m.mx = function (v) { return x0 + (v - xmin) / (xmax - xmin) * (x1 - x0); };
    if (m.ylog) {
      var lo = Math.log10(ymin), hi = Math.log10(ymax);
      m.my = function (v) { return y1 - (Math.log10(Math.max(v, ymin)) - lo) / (hi - lo) * (y1 - y0); };
    } else {
      m.my = function (v) { return y1 - (v - ymin) / (ymax - ymin) * (y1 - y0); };
    }
    return m;
  }
  /** 画坐标框：网格 + 刻度标签。o: {xticks:[[v,label]], yticks:[[v,label]], alpha} */
  function frame(m, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    if (a <= 0.002) return;
    ctx.save();
    ctx.globalAlpha = clamp(a, 0, 1);
    var i;
    if (o.yticks) {
      for (i = 0; i < o.yticks.length; i++) {
        var y = m.my(o.yticks[i][0]);
        line(m.x0, y, m.x1, y, {color: COL.grid, width: 1, alpha: a});
        txt(o.yticks[i][1], m.x0 - 16, y, {size: o.tickSize || 22, color: COL.gray, align: 'right',
          base: 'middle', mono: true, alpha: a});
      }
    }
    if (o.xticks) {
      for (i = 0; i < o.xticks.length; i++) {
        var x = m.mx(o.xticks[i][0]);
        line(x, m.y0, x, m.y1, {color: COL.grid, width: 1, alpha: a});
        txt(o.xticks[i][1], x, m.y1 + 34, {size: o.tickSize || 22, color: COL.gray, align: 'center',
          mono: true, alpha: a});
      }
    }
    line(m.x0, m.y1, m.x1, m.y1, {color: COL.axis, width: 2, alpha: a});
    line(m.x0, m.y0, m.x0, m.y1, {color: COL.axis, width: 2, alpha: a});
    if (o.xlabel) txt(o.xlabel, m.x1, m.y1 + 68, {size: 22, color: COL.dim, align: 'right', alpha: a});
    ctx.restore();
  }
  /** 折线；o.progress = 0..1 决定画到第几个点（可小数）。返回当前笔尖坐标。 */
  function series(m, data, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    var p = o.progress === undefined ? 1 : clamp(o.progress, 0, 1);
    var n = data.length;
    if (a <= 0.002 || p <= 0 || n < 2) return null;
    var upto = p * (n - 1);
    var full = Math.floor(upto), frac = upto - full;
    var xs = o.xs || null;
    ctx.save();
    ctx.globalAlpha = clamp(a, 0, 1);
    ctx.strokeStyle = o.color || COL.green;
    ctx.lineWidth = o.width || 4;
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    if (o.dash) ctx.setLineDash(o.dash);
    if (o.glow) { ctx.shadowColor = o.glow; ctx.shadowBlur = o.blur || 20; }
    ctx.beginPath();
    var i, px = null, py = null;
    for (i = 0; i <= full && i < n; i++) {
      var xv = xs ? xs[i] : i;
      var X = m.mx(xv), Y = m.my(data[i]);
      if (i === 0) ctx.moveTo(X, Y); else ctx.lineTo(X, Y);
      px = X; py = Y;
    }
    if (full < n - 1 && frac > 0) {
      var xa = xs ? xs[full] : full, xb = xs ? xs[full + 1] : full + 1;
      var vx = lerp(xa, xb, frac), vy = lerp(data[full], data[full + 1], frac);
      px = m.mx(vx); py = m.my(vy);
      ctx.lineTo(px, py);
    }
    ctx.stroke();
    ctx.restore();
    return {x: px, y: py, idx: upto};
  }
  /** 面积带（上下两条边界之间） */
  function band(m, lower, upper, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    var p = o.progress === undefined ? 1 : clamp(o.progress, 0, 1);
    if (a <= 0.002 || p <= 0) return;
    var n = lower.length, upto = p * (n - 1), full = Math.floor(upto);
    ctx.save();
    ctx.globalAlpha = clamp(a, 0, 1);
    ctx.fillStyle = o.color || COL.green;
    ctx.beginPath();
    var i;
    for (i = 0; i <= full; i++) { var X = m.mx(i); if (i === 0) ctx.moveTo(X, m.my(upper[i])); else ctx.lineTo(X, m.my(upper[i])); }
    for (i = full; i >= 0; i--) { ctx.lineTo(m.mx(i), m.my(lower[i])); }
    ctx.closePath(); ctx.fill();
    ctx.restore();
  }

  /* ------------------------------------------------------------ 背景 / 页脚 */
  function background() {
    ctx.fillStyle = COL.bg;
    ctx.fillRect(0, 0, W, H);
    var g = ctx.createRadialGradient(W * 0.5, H * 0.32, 60, W * 0.5, H * 0.32, W * 0.75);
    g.addColorStop(0, 'rgba(34,52,92,0.55)');
    g.addColorStop(1, 'rgba(11,18,32,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
    ctx.save();
    ctx.strokeStyle = 'rgba(255,255,255,0.045)';
    ctx.lineWidth = 1;
    var i;
    for (i = 0; i <= W; i += 80) { ctx.beginPath(); ctx.moveTo(i + 0.5, 0); ctx.lineTo(i + 0.5, H); ctx.stroke(); }
    for (i = 0; i <= H; i += 80) { ctx.beginPath(); ctx.moveTo(0, i + 0.5); ctx.lineTo(W, i + 0.5); ctx.stroke(); }
    ctx.restore();
  }
  function footer(total) {
    txt('MATH OF MONEY', 80, H - 42, {size: 22, weight: 700, color: 'rgba(244,246,250,0.42)', ls: 4});
    txt('Educational simulation — not financial advice', 80, H - 14,
      {size: 19, weight: 400, color: 'rgba(139,149,165,0.75)'});
    var p = clamp(T / (total || 1), 0, 1);
    ctx.fillStyle = 'rgba(255,255,255,0.08)';
    ctx.fillRect(0, H - 6, W, 6);
    ctx.fillStyle = COL.green;
    ctx.fillRect(0, H - 6, W * p, 6);
  }
  /** 场景小标题（内容型，不是「SCENE NN」页眉 —— 铁律十五） */
  function head(kicker, title, lt, o) {
    o = o || {};
    var a = o.alpha !== undefined ? o.alpha
      : prog(lt, o.t0 === undefined ? 0 : o.t0, (o.t0 === undefined ? 0 : o.t0) + 0.5);
    var y = o.y || 132;
    if (kicker) txt(kicker, 80, y - 58, {size: 26, weight: 700, color: o.kickerColor || COL.blue,
      ls: 3, alpha: a});
    rich(title, 80, y, {size: o.size || 72, weight: 800, alpha: a, maxW: o.maxW || 1760});
  }

  /* ------------------------------------------------------------ 时间轴 / 播放头 */
  function sceneAt(t) {
    for (var i = 0; i < TL.length; i++) {
      if (t >= TL[i].start && t < TL[i].end) return TL[i];
    }
    return TL[TL.length - 1];
  }
  function setTime(t) {
    T = t;
    var meta = sceneAt(t);
    CUES = {};
    var cues = meta.cues || {};
    for (var k in cues) { CUES[k] = (cues[k].t === undefined ? cues[k] : cues[k].t) - meta.start; }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    background();
    var sc = SCENES[meta.id];
    if (sc) sc(meta.start === undefined ? 0 : (t - meta.start), t, meta);
    if (FOOTER_ON) footer(meta.total || (TL.length ? TL[TL.length - 1].end : 1));
    curId = meta.id;
  }
  function cue(name, fallback) { return CUES[name] === undefined ? (fallback || 0) : CUES[name]; }

  function boot(opts) {
    W = opts.width || 1920; H = opts.height || 1080;
    FOOTER_ON = opts.footer !== false;
    canvas = document.getElementById('stage');
    canvas.width = W; canvas.height = H;
    ctx = canvas.getContext('2d');
    SCENES = opts.scenes;
    D = opts.data;
    TL = (opts.timeline.scenes || []).map(function (x) {
      return {id: x.id, title: x.title, start: x.start, end: x.end, cues: x.cues || {},
              total: opts.timeline.total};
    });
    window.__setTime = setTime;
    window.__sceneAt = function (t) { return sceneAt(t).id; };
    window.__total = opts.timeline.total;
    setTime(0);
    window.__ready = true;
  }
  function load(opts) {
    Promise.all([
      fetch(opts.dataUrl, {cache: 'no-store'}).then(function (r) { return r.json(); }),
      fetch(opts.timelineUrl, {cache: 'no-store'}).then(function (r) { return r.json(); })
    ]).then(function (both) {
      opts.data = both[0]; opts.timeline = both[1];
      boot(opts);
    }).catch(function (e) {
      document.body.innerHTML = '<pre style="color:#ff5a5f;font:20px monospace;padding:40px">DATA LOAD ERROR: ' + e + '</pre>';
      window.__ready = true;
      window.__dataError = String(e);
    });
  }

  window.KIT = {
    COL: COL, clamp: clamp, lerp: lerp, prog: prog, ease: ease, easeIO: easeIO, back: back, pulse: pulse,
    money: money, moneyFull: moneyFull, pct: pct, num: num,
    txt: txt, rich: rich, measure: measure, rrect: rrect, chip: chip, line: line, dot: dot, arrow: arrow,
    mapper: mapper, frame: frame, series: series, band: band,
    background: background, footer: footer, head: head,
    cue: cue, load: load, boot: boot,
    ctx: function () { return ctx; }, data: function () { return D; }, tl: function () { return TL; },
    now: function () { return T; }
  };
})();
