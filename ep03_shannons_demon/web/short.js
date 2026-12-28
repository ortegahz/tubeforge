/* short.js - EP03 竖屏引流 Short（1080x1920，独立排版，不是横屏裁剪）。
 * 安全区：顶部 ~250 px（标题区）、底部 ~360 px（文案区）、右侧 ~150 px（图标栏）不放关键信息。
 * 字幕 = audio/short_words.json 的真实 word boundary。
 */
(function () {
  'use strict';
  var K = window.KIT, COL = K.COL;
  var txt = K.txt, rich = K.rich, chip = K.chip, line = K.line, dot = K.dot, arrow = K.arrow;
  var rrect = K.rrect, mapper = K.mapper, frame = K.frame, series = K.series;
  var prog = K.prog, ease = K.ease, easeIO = K.easeIO, pulse = K.pulse, lerp = K.lerp;
  var moneyFull = K.moneyFull, pct = K.pct, cue = K.cue;
  var SCENES = {}, WORDS = null, CAPS = [];

  function timeAt(b, ci, fallback) {
    for (var i = 0; i < b.length; i++) { if (b[i].ci >= ci) return b[i].t; }
    return fallback;
  }
  function buildCaptions(words) {
    var out = [];
    words.scenes.forEach(function (sc) {
      var idx = [], re = /\S+/g, m;
      while ((m = re.exec(sc.text))) idx.push({w: m[0], ci: m.index});
      for (var i = 0; i < idx.length; i += 5) {
        var chunk = idx.slice(i, i + 5);
        var ci1 = (i + 5 < idx.length) ? idx[i + 5].ci : sc.text.length + 1;
        var t0 = timeAt(sc.boundaries, chunk[0].ci, 0);
        var t1 = timeAt(sc.boundaries, ci1, sc.audio_s);
        out.push({t0: sc.vo_at + t0, t1: sc.vo_at + t1,
          text: chunk.map(function (x) { return x.w; }).join(' ')});
      }
    });
    return out;
  }
  function drawCaption(T) {
    var c = null;
    for (var i = 0; i < CAPS.length; i++) {
      if (T >= CAPS[i].t0 - 0.05 && T < CAPS[i].t1) { c = CAPS[i]; break; }
    }
    if (!c) return;
    var words = c.text.split(' ');
    var total = c.text.length || 1;
    var u = prog(T, c.t0, c.t1);
    var acc = 0, active = 0;
    for (var k = 0; k < words.length; k++) {
      var mid = (acc + words[k].length / 2) / total;
      if (u >= mid) active = k;
      acc += words[k].length + 1;
    }
    var y = 1440, size = 66;
    var full = K.measure(c.text, size, 800, false);
    var scale = Math.min(1, 900 / Math.max(full, 1));
    size = Math.round(size * scale);
    var w = K.measure(c.text, size, 800, false);
    rrect(540 - w / 2 - 34, y - size * 0.78, w + 68, size * 1.56, 26,
      {fill: 'rgba(6,10,20,0.78)', stroke: 'rgba(255,255,255,0.10)'});
    var x = 540 - w / 2;
    for (var j = 0; j < words.length; j++) {
      var ww = txt(words[j], x, y, {size: size, weight: 800,
        color: j === active ? COL.yellow : COL.white});
      x += ww + K.measure(' ', size, 800, false);
    }
  }

  /* ------------------------------------------------------------ S1 两条 0% */
  SCENES[1] = function (lt, T) {
    var cSplit = cue('s_split', 3);
    K.head(null, [{s: 'BOTH RETURN ', color: COL.white}, {s: '0%', color: COL.yellow}], lt,
      {size: 92, y: 360, maxW: 960});
    var a1 = prog(lt, 0.1, 0.6);
    rrect(70, 480, 940, 220, 26, {fill: COL.panel, stroke: 'rgba(74,168,255,0.45)', alpha: a1});
    txt('ASSET A', 110, 560, {size: 52, weight: 800, color: COL.blue, alpha: a1});
    txt('×2.0  or  ×0.5  every round', 110, 630, {size: 36, weight: 700, color: COL.white, alpha: a1,
      maxW: 860});
    txt('0% RETURN', 970, 560, {size: 46, weight: 800, color: COL.gray, align: 'right', mono: true, alpha: a1});
    var a2 = prog(lt, 0.6, 1.1);
    rrect(70, 740, 940, 200, 26, {fill: COL.panel, stroke: 'rgba(139,149,165,0.35)', alpha: a2});
    txt('CASH', 110, 820, {size: 52, weight: 800, color: COL.gray, alpha: a2});
    txt('0% every round', 110, 886, {size: 36, weight: 700, color: COL.white, alpha: a2});
    txt('0% RETURN', 970, 820, {size: 46, weight: 800, color: COL.gray, align: 'right', mono: true, alpha: a2});
    var sp = prog(lt, cSplit, cSplit + 0.6);
    chip('SPLIT IT 50 / 50', 540, 1060, {size: 52, fg: COL.green, border: 'rgba(47,230,123,0.6)',
      align: 'center', alpha: sp});
    txt('AND REBALANCE AFTER EVERY MOVE', 540, 1180, {size: 36, weight: 700, color: COL.white,
      align: 'center', alpha: sp, maxW: 900});
    dot(540, 1290, 10 + 4 * pulse(T, 1.4), COL.green, {alpha: sp, halo: 'rgba(47,230,123,0.5)', haloK: 4});
  };

  /* ------------------------------------------------------------ S2 前两轮 */
  SCENES[2] = function (lt, T) {
    var D = K.data(), det = D.main.rounds_detail, ser = D.main.series;
    K.head(null, [{s: 'SELL HIGH, ', color: COL.white}, {s: 'BUY LOW', color: COL.yellow}], lt,
      {size: 88, y: 360, maxW: 960});
    var cR1 = cue('s_r1', 2), cR2 = cue('s_r2', 7), cPat = cue('s_pattern', 12);
    var st = {a: ser.rebal_a[0], cash: ser.rebal_cash[0], price: 1, round: 0, trade: 0, dir: 0, age: -1};
    var prevA = ser.rebal_a[0], prevCash = ser.rebal_cash[0], prevPrice = 1;
    var starts = [cR1, cR2], tradeAt = [cR1 + 1.6, cR2 + 1.6];
    for (var i = 0; i < 2; i++) {
      if (lt < starts[i]) break;
      var d = det[i];
      var pm = easeIO(prog(lt, starts[i] + 0.1, starts[i] + 1.2));
      var pt = easeIO(prog(lt, tradeAt[i], tradeAt[i] + 1.0));
      var aNow = lerp(prevA, d.a_before_trade, pm);
      var aAfter = lerp(aNow, d.a_after, pt);
      var cashNow = lerp(prevCash, d.cash, pt);
      st = {a: aAfter, cash: cashNow, price: lerp(prevPrice, d.price, pm), round: i + 1,
        trade: d.trade, dir: d.trade > 0 ? 1 : -1, age: lt - tradeAt[i]};
      prevA = d.a_after; prevCash = d.cash; prevPrice = d.price;
    }
    var total = st.a + st.cash;
    var SCALE = 820 / 11500, x0 = 90, yA = 560, yC = 780, bh = 100;
    chip('ROUND ' + Math.max(1, st.round) + ' / 40', 90, 480, {size: 40, fg: COL.white,
      border: 'rgba(255,255,255,0.25)'});
    txt('PRICE $' + st.price.toFixed(2), 930, 492, {size: 40, weight: 800,
      color: st.price >= 1.5 ? COL.green : COL.red, align: 'right', mono: true});
    txt('ASSET A', x0, yA - 18, {size: 34, weight: 700, color: COL.blue, ls: 2});
    txt(moneyFull(st.a), x0 + 820, yA - 18, {size: 38, weight: 800, color: COL.white, align: 'right',
      mono: true});
    rrect(x0, yA, 820, bh, 16, {fill: 'rgba(255,255,255,0.05)'});
    rrect(x0, yA, Math.max(8, st.a * SCALE), bh, 16, {fill: COL.blue, alpha: 0.9});
    txt('CASH', x0, yC - 18, {size: 34, weight: 700, color: COL.gray, ls: 2});
    txt(moneyFull(st.cash), x0 + 820, yC - 18, {size: 38, weight: 800, color: COL.white, align: 'right',
      mono: true});
    rrect(x0, yC, 820, bh, 16, {fill: 'rgba(255,255,255,0.05)'});
    rrect(x0, yC, Math.max(8, st.cash * SCALE), bh, 16, {fill: COL.gray, alpha: 0.75});
    if (st.age > 0 && st.age < 2.2) {
      var ta = prog(st.age, 0, 0.2) * (1 - prog(st.age, 1.5, 2.2));
      var sell = st.dir < 0;
      var ay0 = sell ? yA + bh + 8 : yC - 8, ay1 = sell ? yC - 8 : yA + bh + 8;
      arrow(260, ay0, 260, lerp(ay0, ay1, Math.min(1, st.age / 1.0)),
        {color: sell ? COL.red : COL.green, width: 10, alpha: ta, head: 30});
      chip((sell ? 'SELL ' : 'BUY ') + moneyFull(Math.abs(st.trade)), 310, (ay0 + ay1) / 2,
        {size: 44, fg: sell ? COL.red : COL.green,
          border: sell ? 'rgba(255,90,95,0.6)' : 'rgba(47,230,123,0.6)', alpha: ta});
    }
    txt('ACCOUNT', x0, 960, {size: 34, weight: 700, color: COL.gray, ls: 2});
    txt(moneyFull(total), x0, 1090, {size: 130, weight: 800, color: COL.white, mono: true, maxW: 900});
    var pa = prog(lt, cPat, cPat + 0.5);
    chip('SELL AFTER WINS · BUY AFTER LOSSES', 540, 1200, {size: 34, fg: COL.yellow,
      border: 'rgba(255,200,61,0.55)', align: 'center', alpha: pa});
    dot(540, 1290, 10 + 4 * pulse(T, 1.4), COL.yellow, {alpha: pa, halo: 'rgba(255,200,61,0.45)', haloK: 4});
  };

  /* ------------------------------------------------------------ S3 结局 */
  SCENES[3] = function (lt, T) {
    var D = K.data(), S = D.main.series;
    K.head(null, [{s: '40 ROUNDS LATER', color: COL.white}], lt, {size: 88, y: 360, maxW: 960});
    var cFF = cue('s_ff', 0.5), cBoom = cue('s_boom', 4), cName = cue('s_name', 8);
    var m = mapper(100, 520, 980, 1090, 0, 40, 0, 150000, false);
    frame(m, {xticks: [[0, '0'], [20, '20'], [40, '40']], yticks: [[0, '$0'], [50000, '$50K'], [100000, '$100K']]});
    var p = easeIO(prog(lt, cFF, cBoom - 0.2));
    series(m, S.solo_a, {color: COL.gray, width: 5, progress: p, alpha: 0.8});
    var hd = series(m, S.rebal, {color: COL.green, width: 10, progress: p,
      glow: 'rgba(47,230,123,0.55)', blur: 26});
    if (hd && p > 0) dot(hd.x, hd.y, 14 + 4 * pulse(T, 1.5), COL.green,
      {halo: 'rgba(47,230,123,0.5)', haloK: 4});
    txt('PRICE BACK AT $1.00', 100, 470, {size: 34, weight: 700, color: COL.gray, ls: 2});
    var boom = prog(lt, cBoom, cBoom + 0.5);
    var v = lerp(S.rebal[Math.round(p * 40)], D.main.rebal_end, ease(boom));
    txt(moneyFull(v), 540, 1300, {size: 140, weight: 800, color: COL.green, align: 'center', mono: true,
      maxW: 940, shadow: 'rgba(47,230,123,0.35)', blur: 28});
    var nm = prog(lt, cName, cName + 0.5);
    chip('VOLATILITY HARVESTING', 540, 1200, {size: 44, fg: COL.yellow,
      border: 'rgba(255,200,61,0.6)', align: 'center', alpha: nm});
  };

  /* ------------------------------------------------------------ S4 引流 */
  SCENES[4] = function (lt, T) {
    var cCta = cue('s_cta', 0.3), cLink = cue('s_link', 4);
    K.head(null, [{s: 'VOLATILITY ', color: COL.white}, {s: 'HARVESTING', color: COL.yellow}], lt,
      {size: 82, y: 360, maxW: 960});
    var a = prog(lt, cCta, cCta + 0.6);
    rrect(70, 480, 940, 330, 26, {fill: COL.panel, stroke: 'rgba(47,230,123,0.4)', alpha: a});
    txt('THE FULL BREAKDOWN', 110, 570, {size: 52, weight: 800, color: COL.white, alpha: a, maxW: 860});
    txt('+ THE FEES AND TAXES THAT CAN KILL IT', 110, 650, {size: 36, weight: 700, color: COL.green,
      alpha: a, maxW: 860});
    txt('+ WHEN IT STOPS WORKING', 110, 720, {size: 36, weight: 700, color: COL.red, alpha: a, maxW: 860});
    var b = prog(lt, cLink, cLink + 0.5);
    var u = ((T / 1.2) % 1 + 1) % 1;
    arrow(540, 900, 540 - 60 * u, 900 + 220 * u, {color: COL.yellow, width: 14, alpha: b * (1 - 0.5 * u), head: 40});
    chip('TAP THE LINK BELOW', 540, 1230, {size: 52, fg: COL.yellow, border: 'rgba(255,200,61,0.6)',
      align: 'center', alpha: b});
    txt('MATH OF MONEY', 540, 1330, {size: 30, weight: 700, color: 'rgba(244,246,250,0.45)', align: 'center',
      ls: 5, alpha: b});
  };

  function wrap(lt, T) {
    drawCaption(T);
  }
  Object.keys(SCENES).forEach(function (k) {
    var fn = SCENES[k];
    SCENES[k] = function (lt, T, meta) { fn(lt, T, meta); wrap(lt, T); };
  });

  Promise.all([
    fetch('../data/metrics.json', {cache: 'no-store'}).then(function (r) { return r.json(); }),
    fetch('../audio/short_timeline.json', {cache: 'no-store'}).then(function (r) { return r.json(); }),
    fetch('../audio/short_words.json', {cache: 'no-store'}).then(function (r) { return r.json(); })
  ]).then(function (res) {
    WORDS = res[2];
    CAPS = buildCaptions(WORDS);
    K.boot({scenes: SCENES, width: 1080, height: 1920, data: res[0], timeline: res[1], footer: false});
  }).catch(function (e) {
    document.body.innerHTML = '<pre style="color:#ff5a5f;font:20px monospace;padding:40px">DATA LOAD ERROR: ' + e + '</pre>';
    window.__ready = true;
    window.__dataError = String(e);
  });
})();
