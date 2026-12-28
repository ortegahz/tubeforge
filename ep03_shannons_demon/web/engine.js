/* engine.js - EP03 长视频 8 幕（1920x1080）。数字全部来自 data/metrics.json。 */
(function () {
  'use strict';
  var K = window.KIT, COL = K.COL;
  var txt = K.txt, rich = K.rich, chip = K.chip, line = K.line, dot = K.dot, arrow = K.arrow;
  var rrect = K.rrect, mapper = K.mapper, frame = K.frame, series = K.series, band = K.band;
  var prog = K.prog, ease = K.ease, easeIO = K.easeIO, back = K.back, pulse = K.pulse, lerp = K.lerp;
  var money = K.money, moneyFull = K.moneyFull, pct = K.pct, num = K.num, cue = K.cue;
  var SCENES = {};

  function glint(m, data, T, o) {
    o = o || {};
    var per = o.period || 6, n = data.length;
    var u = ((T / per) % 1 + 1) % 1;
    var idx = u * (n - 1), i = Math.floor(idx), f = idx - i;
    if (i >= n - 1) { i = n - 2; f = 1; }
    var v = lerp(data[i], data[i + 1], f);
    var x = m.mx(lerp(o.xs ? o.xs[i] : i, o.xs ? o.xs[i + 1] : i + 1, f));
    dot(x, m.my(v), o.r || 6, o.color || COL.white, {alpha: (o.alpha || 0.85) * Math.sin(Math.PI * u),
      halo: o.halo || 'rgba(255,255,255,0.35)', haloK: 3});
  }
  function bigMoney(v, x, y, o) {
    o = o || {};
    return txt(moneyFull(v), x, y, {size: o.size || 140, weight: 800, color: o.color || COL.green,
      maxW: o.maxW || 600, shadow: o.shadow || 'rgba(47,230,123,0.32)', blur: 28, alpha: o.alpha});
  }
  function statRow(label, value, x, y, o) {
    o = o || {};
    var a = o.alpha === undefined ? 1 : o.alpha;
    txt(label, x, y, {size: 26, weight: 700, color: o.labelColor || COL.gray, ls: 2, alpha: a});
    txt(value, x, y + 58, {size: o.size || 56, weight: 800, color: o.color || COL.white, mono: true,
      maxW: o.maxW || 560, alpha: a});
  }

  /* ============================================================ S1 冷开场 */
  SCENES[1] = function (lt, T) {
    var D = K.data(), S = D.main.series;
    K.head(null, [{s: 'BOTH RETURN ', color: COL.white}, {s: '0%', color: COL.yellow}], lt,
      {size: 84, y: 150, t0: -1});   // 第 1 帧就有标题（无片头 / 无淡入）
    var m = mapper(120, 260, 1150, 900, 0, 40, 0, 150000, false);
    frame(m, {xticks: [[0, '0'], [10, '10'], [20, '20'], [30, '30'], [40, '40']],
      yticks: [[0, '$0'], [50000, '$50K'], [100000, '$100K'], [150000, '$150K']],
      xlabel: 'ROUNDS'});
    // 第 1 帧就已经画出 12% 的曲线，1.3 s 画完；计数器 1.6 s 数到 $105,451
    var p = 0.12 + 0.88 * ease(prog(lt, 0, 1.3));
    var cSame = cue('open_same', 6), cSplit = cue('open_split', 13), cBoom = cue('open_boom', 17),
      cTag = cue('open_tag', 20), cWarn = cue('open_warn', 22);
    var dimFlat = lt > cSplit ? 0.55 : 0.95;
    series(m, S.solo_a, {color: COL.gray, width: 5, progress: p, alpha: dimFlat});
    series(m, S.solo_cash, {color: COL.dim, width: 5, progress: p, alpha: dimFlat, dash: [12, 9]});
    var hd = series(m, S.rebal, {color: COL.green, width: 9, progress: p,
      glow: 'rgba(47,230,123,0.55)', blur: 26});
    if (hd) {
      dot(hd.x, hd.y, 11 + 3 * pulse(T, 1.6), COL.green, {halo: 'rgba(47,230,123,0.5)', haloK: 4});
    }
    glint(m, S.rebal, T, {period: 5.5, r: 6});
    // 图例（内容型标签，不是场景页眉）
    chip('ASSET A · 0% RETURN', 150, 310, {size: 24, fg: COL.gray, border: 'rgba(139,149,165,0.5)',
      alpha: prog(lt, cSame - 0.2, cSame + 0.5)});
    chip('CASH · 0% RETURN', 150, 362, {size: 24, fg: COL.gray, border: 'rgba(91,102,118,0.7)',
      alpha: prog(lt, cSame + 0.3, cSame + 1.0)});
    chip('50/50 · REBALANCED EVERY ROUND', 150, 414, {size: 24, fg: COL.green,
      border: 'rgba(47,230,123,0.6)', alpha: prog(lt, cSplit - 0.2, cSplit + 0.5)});
    // 右侧大数字：第 1 帧就在跑
    var v = lerp(D.main.start, D.main.rebal_end, ease(prog(lt, 0, 1.6)));
    var bump = 1 + 0.05 * prog(lt, cBoom, cBoom + 0.25) * (1 - prog(lt, cBoom + 0.25, cBoom + 1.2))
      + 0.012 * pulse(T, 2.4);
    chip('50/50 REBALANCED', 1260, 290, {size: 28, fg: COL.green, border: 'rgba(47,230,123,0.55)',
      alpha: prog(lt, 0, 0.4)});
    bigMoney(v, 1260, 470, {size: Math.round(146 * bump), maxW: 600});
    var ua = prog(lt, cBoom, cBoom + 0.6);
    line(1260, 500, 1260 + 560 * ease(ua), 500, {color: COL.yellow, width: 6, alpha: ua});
    rich([{s: 'vs ', color: COL.gray, size: 54, weight: 700},
      {s: moneyFull(D.main.solo_a_end), color: COL.red, size: 104, weight: 800}], 1260, 620,
      {alpha: prog(lt, 0.5, 1.1), maxW: 600});
    txt('ASSET A ALONE · CASH ALONE', 1260, 672, {size: 24, color: COL.gray, ls: 2,
      alpha: prog(lt, 0.6, 1.4)});
    txt('NO PREDICTIONS · SAME ASSET · SAME ODDS', 1260, 770, {size: 30, weight: 700, color: COL.blue,
      alpha: prog(lt, cTag, cTag + 0.6), maxW: 600});
    txt('PURE MATH', 1260, 838, {size: 52, weight: 800, color: COL.yellow,
      alpha: prog(lt, cTag + 0.5, cTag + 1.1)});
    chip('THE CATCH: TRENDING MARKETS', 1260, 918, {size: 26, fg: COL.red,
      border: 'rgba(255,90,95,0.6)', alpha: prog(lt, cWarn, cWarn + 0.5)});
  };

  /* ============================================================ S2 对照实验 */
  SCENES[2] = function (lt, T) {
    var D = K.data(), S = D.main.series;
    K.head('THE CONTROL TEST', [{s: 'REBALANCING ', color: COL.white}, {s: 'OFF', color: COL.red}],
      lt, {size: 76, y: 150, kickerColor: COL.blue});
    var m = mapper(120, 260, 1150, 900, 0, 40, 0, 22000, false);
    frame(m, {xticks: [[0, '0'], [10, '10'], [20, '20'], [30, '30'], [40, '40']],
      yticks: [[0, '$0'], [5000, '$5K'], [10000, '$10K'], [15000, '$15K'], [20000, '$20K']],
      xlabel: 'ROUNDS'});
    var cSetup = cue('setup', 0), cCash = cue('setup_cash', 8), cRun = cue('a_run', 18),
      cWalk = cue('price_walk', 26), cEnd = cue('a_end', 30), cCashLine = cue('cash_line', 38),
      cQ = cue('question', 43);
    var p = 0;
    if (lt >= cRun) {
      if (lt < cWalk) p = (4 / 40) * ease(prog(lt, cRun, cWalk - 0.3));
      else p = (4 / 40) + (36 / 40) * easeIO(prog(lt, cWalk, cEnd - 0.6));
    }
    var hd = series(m, S.solo_a, {color: COL.blue, width: 7, progress: p,
      glow: 'rgba(74,168,255,0.45)', blur: 20});
    if (hd && p > 0) dot(hd.x, hd.y, 10 + 3 * pulse(T, 1.5), COL.blue, {halo: 'rgba(74,168,255,0.5)', haloK: 4});
    // 价格标注 $2 / $1
    var pw = prog(lt, cWalk, cWalk + 0.8);
    if (pw > 0) {
      var labs = [[1, 20000, '$2.00', -26], [2, 10000, '$1.00', 46]];
      for (var i = 0; i < labs.length; i++) {
        txt(labs[i][2], m.mx(labs[i][0]) + 8, m.my(labs[i][1]) + labs[i][3],
          {size: 26, weight: 800, color: COL.white, align: 'left', mono: true, alpha: pw});
      }
      chip('THEN IT REPEATS', m.mx(20), m.my(20000) - 60, {size: 22, fg: COL.gray,
        border: 'rgba(139,149,165,0.45)', align: 'center', alpha: pw});
    }
    var pc = prog(lt, cCashLine, cCashLine + 1.2);
    series(m, S.solo_cash, {color: COL.gray, width: 6, progress: pc, dash: [12, 9]});
    chip('CASH · NEVER MOVES', m.mx(20), m.my(10000) + 58, {size: 24, fg: COL.gray,
      border: 'rgba(139,149,165,0.5)', align: 'center', alpha: pc});
    if (p >= 1) {
      chip('ASSET A · BACK TO $10,000', m.mx(40), m.my(20000) - 44, {size: 24, fg: COL.blue,
        border: 'rgba(74,168,255,0.55)', align: 'right', alpha: prog(lt, cEnd, cEnd + 0.6)});
    }
    glint(m, S.solo_a, T, {period: 6, r: 5, color: COL.white, alpha: p > 0.98 ? 0.8 : 0});
    // 右侧卡片
    var a1 = prog(lt, cSetup, cSetup + 0.6);
    rrect(1260, 250, 580, 190, 18, {fill: COL.panel, stroke: 'rgba(74,168,255,0.35)', alpha: a1});
    txt('ASSET A', 1290, 310, {size: 34, weight: 800, color: COL.blue, alpha: a1});
    txt('×2.0  or  ×0.5  every round', 1290, 362, {size: 30, weight: 700, color: COL.white, alpha: a1,
      maxW: 520});
    txt('50 / 50 odds · no drift', 1290, 408, {size: 26, color: COL.gray, alpha: a1});
    var a2 = prog(lt, cCash, cCash + 0.6);
    rrect(1260, 470, 580, 130, 18, {fill: COL.panel, stroke: 'rgba(139,149,165,0.3)', alpha: a2});
    txt('CASH', 1290, 528, {size: 34, weight: 800, color: COL.gray, alpha: a2});
    txt('0% every round', 1290, 576, {size: 30, weight: 700, color: COL.white, alpha: a2});
    // 实时读数
    var idx = Math.round(p * 40);
    var ra = prog(lt, cRun, cRun + 0.5);
    txt('ROUND ' + idx + ' / 40', 1260, 690, {size: 26, weight: 700, color: COL.gray, ls: 2, alpha: ra});
    var cur = S.solo_a[Math.min(40, idx)];
    txt(moneyFull(cur), 1260, 780, {size: 96, weight: 800, color: COL.white, mono: true, maxW: 580,
      alpha: ra});
    var ae = prog(lt, cEnd, cEnd + 0.6);
    chip('PRICE BACK AT $1.00 · ACCOUNT $10,000', 1260, 840, {size: 24, fg: COL.blue,
      border: 'rgba(74,168,255,0.5)', alpha: ae});
    var aq = prog(lt, cQ, cQ + 0.6);
    txt('TWO ASSETS · 0% EACH', 1260, 916, {size: 28, weight: 700, color: COL.gray, alpha: aq});
    txt('WHERE DOES THE MONEY COME FROM?', 1260, 972, {size: 40, weight: 800, color: COL.yellow,
      alpha: aq, maxW: 580});
  };

  /* ============================================================ S3 前四轮慢放 */
  SCENES[3] = function (lt, T) {
    var D = K.data(), det = D.main.rounds_detail, ser = D.main.series;
    K.head('THE FIRST FOUR ROUNDS', [{s: 'REBALANCING ', color: COL.white}, {s: 'ON', color: COL.green}],
      lt, {size: 76, y: 150, kickerColor: COL.green});
    var starts = [cue('r1_up', 6), cue('r2_down', 20), cue('r3', 32), cue('r4', 37)];
    var tradeAt = [cue('r1_sell', 13), cue('r2_buy', 27), cue('r3', 32) + 1.9, cue('r4', 37) + 1.9];
    var cTotal = cue('r4_total', 41), cPat = cue('pattern', 44), cRev = cue('reverse', 52),
      cMech = cue('mech', 57), cFF = cue('ff', 60), cFinal = cue('final', 68);
    var st = {a: ser.rebal_a[0], cash: ser.rebal_cash[0], price: 1, round: 0, trade: 0, tradeP: 0,
      dir: 0, moveP: 0, tradeAge: -1};
    var prevA = ser.rebal_a[0], prevCash = ser.rebal_cash[0], prevPrice = 1;
    for (var i = 0; i < 4; i++) {
      if (lt < starts[i]) break;
      var d = det[i];
      var pm = easeIO(prog(lt, starts[i] + 0.2, starts[i] + 1.5));
      var pt = easeIO(prog(lt, tradeAt[i], tradeAt[i] + 1.2));
      var aNow = lerp(prevA, d.a_before_trade, pm);
      var aAfter = lerp(aNow, d.a_after, pt);
      var cashNow = lerp(prevCash, d.cash, pt);
      st = {a: aAfter, cash: cashNow, total: aAfter + cashNow, price: lerp(prevPrice, d.price, pm),
        round: i + 1, trade: d.trade, tradeP: pt, dir: d.trade > 0 ? 1 : -1, moveP: pm,
        tradeAge: lt - tradeAt[i]};
      prevA = d.a_after; prevCash = d.cash; prevPrice = d.price;
    }
    var total = st.a + st.cash;
    var aPct = total > 0 ? st.a / total : 0;

    // 左：价格 + 轮次
    rrect(80, 220, 840, 110, 18, {fill: COL.panel, stroke: 'rgba(255,255,255,0.10)'});
    txt('ASSET A PRICE', 110, 262, {size: 24, weight: 700, color: COL.gray, ls: 2});
    txt('$' + st.price.toFixed(2), 110, 312, {size: 46, weight: 800, color: st.price >= 1.5 ? COL.green : COL.red,
      mono: true});
    chip('ROUND ' + Math.max(1, st.round) + ' / 40', 890, 275, {size: 28, fg: COL.white,
      border: 'rgba(255,255,255,0.25)', align: 'right'});

    // 两条 sleeve 柱
    var SCALE = 620 / 11500, x0 = 110, yA = 400, yC = 570, bh = 84;
    txt('ASSET A', x0, yA - 16, {size: 26, weight: 700, color: COL.blue, ls: 2});
    txt(moneyFull(st.a) + '   ' + pct(aPct, 0), x0 + 620, yA - 16, {size: 28, weight: 800, color: COL.white,
      align: 'right', mono: true});
    rrect(x0, yA, 620, bh, 12, {fill: 'rgba(255,255,255,0.05)'});
    rrect(x0, yA, Math.max(6, st.a * SCALE), bh, 12, {fill: COL.blue, alpha: 0.9});
    txt('CASH', x0, yC - 16, {size: 26, weight: 700, color: COL.gray, ls: 2});
    txt(moneyFull(st.cash) + '   ' + pct(1 - aPct, 0), x0 + 620, yC - 16, {size: 28, weight: 800,
      color: COL.white, align: 'right', mono: true});
    rrect(x0, yC, 620, bh, 12, {fill: 'rgba(255,255,255,0.05)'});
    rrect(x0, yC, Math.max(6, st.cash * SCALE), bh, 12, {fill: COL.gray, alpha: 0.75});
    // 50/50 目标线
    line(x0 + 310, yA - 8, x0 + 310, yC + bh + 8, {color: COL.yellow, width: 3, dash: [10, 8], alpha: 0.75});
    txt('TARGET 50 / 50', x0 + 310, yC + bh + 40, {size: 22, weight: 700, color: COL.yellow, align: 'center'});

    // 交易箭头
    if (st.tradeAge > 0 && st.tradeAge < 2.4) {
      var ta = prog(st.tradeAge, 0, 0.2) * (1 - prog(st.tradeAge, 1.7, 2.4));
      var sell = st.dir < 0;
      var ay0 = sell ? yA + bh + 6 : yC - 6, ay1 = sell ? yC - 6 : yA + bh + 6;
      var ax = x0 + 120;
      arrow(ax, ay0, ax, lerp(ay0, ay1, Math.min(1, st.tradeP)),
        {color: sell ? COL.red : COL.green, width: 8, alpha: ta, head: 24});
      chip((sell ? 'SELL ' : 'BUY ') + moneyFull(Math.abs(st.trade)), ax + 30, (ay0 + ay1) / 2,
        {size: 30, fg: sell ? COL.red : COL.green, border: sell ? 'rgba(255,90,95,0.6)' : 'rgba(47,230,123,0.6)',
          alpha: ta});
    }

    // 账户总额
    var tl2 = prog(lt, 0.2, 1.0);
    txt('ACCOUNT TOTAL', x0, 760, {size: 26, weight: 700, color: COL.gray, ls: 2, alpha: tl2});
    var hot = prog(lt, cTotal, cTotal + 0.4);
    txt(moneyFull(total), x0, 860, {size: 110 + 14 * hot * (1 - prog(lt, cTotal + 0.4, cTotal + 1.4)), weight: 800,
      color: hot > 0 ? COL.yellow : COL.white, mono: true, maxW: 760, alpha: tl2});
    var gain = total / D.main.start - 1;
    txt((gain >= 0 ? '+' : '') + pct(gain, 1) + ' vs $10,000 start', x0, 912,
      {size: 28, weight: 700, color: gain >= 0 ? COL.green : COL.red, alpha: tl2});

    // 右：交易日志（前四轮）→ 快进图
    var fadeOut = 1 - prog(lt, cFF - 0.3, cFF + 0.3);
    var rows = [['R1', 'UP', det[0].trade], ['R2', 'DOWN', det[1].trade],
      ['R3', 'UP', det[2].trade], ['R4', 'DOWN', det[3].trade]];
    for (var r = 0; r < 4; r++) {
      var rr = prog(lt, tradeAt[r] + 0.9, tradeAt[r] + 1.5) * fadeOut;
      var yy = 270 + r * 78;
      rrect(980, yy - 44, 860, 62, 12, {fill: COL.panel, alpha: rr});
      txt(rows[r][0], 1004, yy, {size: 30, weight: 800, color: COL.gray, mono: true, alpha: rr});
      txt(rows[r][1], 1090, yy, {size: 28, weight: 700, color: rows[r][1] === 'UP' ? COL.green : COL.red,
        alpha: rr});
      txt((rows[r][2] < 0 ? 'SELL ' : 'BUY ') + moneyFull(Math.abs(rows[r][2])), 1800, yy,
        {size: 32, weight: 800, color: rows[r][2] < 0 ? COL.red : COL.green, align: 'right', mono: true,
          alpha: rr});
    }
    var pa = prog(lt, cPat, cPat + 0.6) * fadeOut;
    chip('SELL AFTER WINS', 980, 620, {size: 28, fg: COL.red, border: 'rgba(255,90,95,0.55)', alpha: pa});
    chip('BUY AFTER LOSSES', 1290, 620, {size: 28, fg: COL.green, border: 'rgba(47,230,123,0.55)', alpha: pa});
    chip('PRICE BACK AT $1.00 · ACCOUNT ' + (gain >= 0 ? '+' : '') + pct(gain, 1), 980, 690,
      {size: 26, fg: COL.yellow, border: 'rgba(255,200,61,0.5)', alpha: pa});
    chip('REVERSE ORDER → SAME ' + moneyFull(D.main.rebal_end_down_first), 980, 760,
      {size: 26, fg: COL.blue, border: 'rgba(74,168,255,0.5)', alpha: prog(lt, cRev, cRev + 0.6) * fadeOut});
    chip('NO PREDICTION · MECHANICAL RULE', 980, 830, {size: 26, fg: COL.white,
      border: 'rgba(255,255,255,0.25)', alpha: prog(lt, cMech, cMech + 0.6) * fadeOut});

    // 快进图
    var fi = prog(lt, cFF, cFF + 0.6);
    if (fi > 0) {
      var m2 = mapper(1040, 300, 1800, 760, 0, 40, 0, 150000, false);
      frame(m2, {xticks: [[0, '0'], [10, '10'], [20, '20'], [30, '30'], [40, '40']],
        yticks: [[0, '$0'], [50000, '$50K'], [100000, '$100K'], [150000, '$150K']], xlabel: 'ROUNDS',
        alpha: fi});
      var pf = easeIO(prog(lt, cFF + 0.4, cFinal - 0.2));
      var hd2 = series(m2, ser.rebal, {color: COL.green, width: 8, progress: pf,
        glow: 'rgba(47,230,123,0.5)', blur: 22, alpha: fi});
      if (hd2 && pf > 0) dot(hd2.x, hd2.y, 10 + 3 * pulse(T, 1.5), COL.green,
        {halo: 'rgba(47,230,123,0.5)', haloK: 4});
      glint(m2, ser.rebal, T, {period: 5, r: 5, alpha: pf >= 1 ? 0.8 : 0});
      var ridx = Math.round(pf * 40);
      txt('ROUND ' + ridx + ' / 40', 1040, 280, {size: 26, weight: 700, color: COL.gray, ls: 2, alpha: fi});
      var fin = prog(lt, cFinal, cFinal + 0.5);
      var vv = lerp(ser.rebal[ridx], D.main.rebal_end, ease(fin));
      txt(moneyFull(vv), 1040, 900, {size: Math.round(lerp(72, 124, ease(fin))), weight: 800, color: COL.green,
        mono: true, maxW: 760, shadow: 'rgba(47,230,123,0.35)', blur: 26, alpha: fi});
      txt('50/50 REBALANCED · 40 ROUNDS', 1040, 946, {size: 26, weight: 700, color: COL.gray, ls: 2,
        alpha: fi});
    }
  };

  /* ============================================================ S4 权重曲线 */
  SCENES[4] = function (lt, T) {
    var D = K.data(), sw = D.sweep;
    K.head('THE ALLOCATION CURVE', [{s: 'HOW MUCH IN ', color: COL.white}, {s: 'ASSET A', color: COL.yellow},
      {s: '?', color: COL.white}], lt, {size: 76, y: 150, kickerColor: COL.blue});
    var m = mapper(140, 270, 1150, 900, 0, 100, 0, 115000, false);
    frame(m, {xticks: [[0, '0%'], [25, '25%'], [50, '50%'], [75, '75%'], [100, '100%']],
      yticks: [[0, '$0'], [25000, '$25K'], [50000, '$50K'], [75000, '$75K'], [100000, '$100K']],
      xlabel: 'WEIGHT IN ASSET A'});
    var cw = [cue('w0', 6), cue('w25', 9), cue('w50', 13), cue('w75', 17), cue('w100', 21)];
    var cHill = cue('hill', 24), cPeak = cue('peak', 28), cTen = cue('tenx', 32), cSym = cue('sym', 35),
      cArith = cue('arith', 40), cEdge = cue('edges', 45);
    var xs = sw.w.map(function (w) { return w * 100; });
    var pc = ease(prog(lt, cHill, cHill + 2.6));
    // 两端阴影（失效区）
    var pe = prog(lt, cEdge, cEdge + 0.8);
    if (pe > 0) {
      rrect(m.mx(0), m.y0, m.mx(12) - m.mx(0), m.y1 - m.y0, 0, {fill: 'rgba(255,90,95,0.10)', alpha: pe});
      rrect(m.mx(88), m.y0, m.mx(100) - m.mx(88), m.y1 - m.y0, 0, {fill: 'rgba(255,90,95,0.10)', alpha: pe});
      // 两条红字下移到失效区中部（y0+150）：原 y0+40 会与「×10.5 IN 40 ROUNDS」胶囊重叠
      // （2026-12-28 审核发现：t=195.1~198.7s 两段文字互相遮挡）。
      txt('NOTHING TO HARVEST', m.mx(6), m.y0 + 150, {size: 22, weight: 700, color: COL.red, align: 'center',
        alpha: pe, maxW: 180});
      txt('SWINGS EAT YOU', m.mx(94), m.y0 + 150, {size: 22, weight: 700, color: COL.red, align: 'center',
        alpha: pe, maxW: 180});
    }
    series(m, sw.end, {color: COL.green, width: 7, progress: pc, xs: xs, glow: 'rgba(47,230,123,0.45)', blur: 20});
    var pts = [[0, sw.end[0]], [25, sw.end[25]], [50, sw.end[50]], [75, sw.end[75]], [100, sw.end[100]]];
    for (var i = 0; i < 5; i++) {
      var a = prog(lt, cw[i], cw[i] + 0.4);
      if (a <= 0) continue;
      var X = m.mx(pts[i][0]), Y = m.my(pts[i][1]);
      dot(X, Y, 11 + 3 * pulse(T, 1.8, i), i === 2 ? COL.yellow : COL.white,
        {alpha: a, halo: i === 2 ? 'rgba(255,200,61,0.45)' : 'rgba(255,255,255,0.25)', haloK: 3.5});
      if (i === 0) {
        txt(moneyFull(pts[i][1]), X - 10, Y - 40, {size: 28, weight: 800, color: COL.white,
          align: 'right', mono: true, alpha: a});
      } else if (i === 4) {
        txt(moneyFull(pts[i][1]), X + 10, Y - 40, {size: 28, weight: 800, color: COL.white,
          align: 'left', mono: true, alpha: a});
      } else {
        txt(moneyFull(pts[i][1]), X, Y - (i === 2 ? 34 : 30), {size: 28, weight: 800,
          color: i === 2 ? COL.yellow : COL.white, align: 'center', mono: true, alpha: a});
      }
    }
    // 峰值线 + ×10.5
    var pk = prog(lt, cPeak, cPeak + 0.6);
    line(m.mx(50), m.y0, m.mx(50), m.y1, {color: COL.yellow, width: 3, dash: [10, 8], alpha: 0.8 * pk});
    chip('PEAK · 50%', m.mx(50), m.y0 - 60, {size: 26, fg: COL.yellow, border: 'rgba(255,200,61,0.55)',
      align: 'center', alpha: pk});
    var tx = prog(lt, cTen, cTen + 0.5);
    chip('×' + (sw.end[50] / D.main.start).toFixed(1) + ' IN 40 ROUNDS', m.mx(50) + 200, m.my(sw.end[50]) - 10,
      {size: 26, fg: COL.green, border: 'rgba(47,230,123,0.55)', alpha: tx});
    // 对称线
    var sy = prog(lt, cSym, cSym + 0.7);
    if (sy > 0) {
      var y25 = m.my(sw.end[25]);
      line(m.mx(25), y25, m.mx(25) + (m.mx(75) - m.mx(25)) * ease(sy), y25,
        {color: COL.blue, width: 3, dash: [8, 8], alpha: 0.9});
      chip('25% = 75% → ' + moneyFull(sw.end[25]), m.mx(50), y25 + 44, {size: 24, fg: COL.blue,
        border: 'rgba(74,168,255,0.5)', align: 'center', alpha: sy});
    }
    // 扫描权重（连续运动）
    if (pc >= 1) {
      var u = 0.5 - 0.5 * Math.cos(T * 0.55);
      var wi = Math.round(u * 100);
      var wx = m.mx(wi), wy = m.my(sw.end[wi]);
      dot(wx, wy, 7, COL.white, {halo: 'rgba(255,255,255,0.4)', haloK: 3});
      line(wx, wy, wx, m.y1, {color: 'rgba(255,255,255,0.18)', width: 2});
      txt('w = ' + wi + '% → ' + moneyFull(sw.end[wi]), wx, m.y1 + 92,
        {size: 24, weight: 700, color: COL.gray, align: 'center', mono: true});
    }
    // 右侧：公式
    var ar = prog(lt, cArith, cArith + 0.6);
    rrect(1260, 280, 580, 260, 18, {fill: COL.panel, stroke: 'rgba(255,255,255,0.10)', alpha: ar});
    txt('THE ARITHMETIC', 1290, 336, {size: 26, weight: 700, color: COL.gray, ls: 2, alpha: ar});
    txt('$10,000 × 1.125^20', 1290, 410, {size: 46, weight: 800, color: COL.white, mono: true, alpha: ar,
      maxW: 520});
    txt('= ' + moneyFull(D.main.rebal_end), 1290, 490, {size: 58, weight: 800, color: COL.green, mono: true,
      alpha: ar, maxW: 520});
    var ed = prog(lt, cEdge, cEdge + 0.6);
    rrect(1260, 580, 580, 180, 18, {fill: COL.panel, stroke: 'rgba(255,90,95,0.3)', alpha: ed});
    txt('BOTH SLEEVES MUST WORK', 1290, 636, {size: 26, weight: 700, color: COL.red, ls: 2, alpha: ed});
    txt('0% A → nothing to harvest', 1290, 690, {size: 28, weight: 700, color: COL.white, alpha: ed});
    txt('100% A → the swings eat you', 1290, 736, {size: 28, weight: 700, color: COL.white, alpha: ed});
    var tb = prog(lt, cw[0], cw[0] + 0.5);
    txt('50% IS THE BALANCE POINT', 1260, 840, {size: 34, weight: 800, color: COL.yellow,
      alpha: prog(lt, cPeak, cPeak + 0.8), maxW: 580});
    txt('symmetric around the middle', 1260, 884, {size: 26, color: COL.gray,
      alpha: prog(lt, cSym, cSym + 0.8)});
    void tb;
  };

  /* ============================================================ S5 为什么有效 */
  SCENES[5] = function (lt, T) {
    var D = K.data();
    var cPair = cue('pair', 0), cUp = cue('up', 4), cDown = cue('down', 11), cMult = cue('mult', 18),
      cPer = cue('perpair', 24), cGeo = cue('geo', 28), cTwenty = cue('twentypairs', 33),
      cCash = cue('cashfrom', 37), cEp2 = cue('ep2', 47), cName = cue('name', 52);
    var named = prog(lt, cName, cName + 0.5);
    K.head('WHY IT WORKS', [{s: 'ONE PAIR OF ROUNDS', color: COL.white}], lt,
      {size: 76, y: 150, kickerColor: COL.blue, alpha: prog(lt, 0, 0.5) * (1 - named)});
    K.head('WHY IT WORKS', [{s: 'VOLATILITY ', color: COL.white}, {s: 'HARVESTING', color: COL.yellow}],
      lt, {size: 76, y: 150, kickerColor: COL.blue, alpha: named});
    // 两张卡
    var a1 = prog(lt, cUp, cUp + 0.5);
    rrect(80, 230, 840, 250, 18, {fill: COL.panel, stroke: 'rgba(47,230,123,0.35)', alpha: a1});
    txt('UP ROUND', 110, 290, {size: 30, weight: 800, color: COL.green, ls: 2, alpha: a1});
    txt('ASSET A ×2.0', 110, 340, {size: 34, weight: 700, color: COL.white, mono: true, alpha: a1});
    var g1 = ease(prog(lt, cUp + 0.4, cUp + 1.8));
    rrect(110, 380, 700, 56, 10, {fill: 'rgba(255,255,255,0.05)', alpha: a1});
    rrect(110, 380, 700 * lerp(0.667, 1.0, g1), 56, 10, {fill: COL.green, alpha: 0.85 * a1});
    txt('ACCOUNT ×1.5', 110, 462, {size: 28, weight: 700, color: COL.white, mono: true, alpha: a1});
    txt('+50%', 810, 462, {size: 40, weight: 800, color: COL.green, align: 'right', mono: true,
      alpha: a1 * prog(lt, cUp + 1.0, cUp + 1.6)});
    var a2 = prog(lt, cDown, cDown + 0.5);
    rrect(980, 230, 860, 250, 18, {fill: COL.panel, stroke: 'rgba(255,90,95,0.35)', alpha: a2});
    txt('DOWN ROUND', 1010, 290, {size: 30, weight: 800, color: COL.red, ls: 2, alpha: a2});
    txt('ASSET A ×0.5', 1010, 340, {size: 34, weight: 700, color: COL.white, mono: true, alpha: a2});
    var g2 = ease(prog(lt, cDown + 0.4, cDown + 1.8));
    rrect(1010, 380, 700, 56, 10, {fill: 'rgba(255,255,255,0.05)', alpha: a2});
    rrect(1010, 380, 700 * lerp(1.0, 0.75, g2), 56, 10, {fill: COL.red, alpha: 0.8 * a2});
    txt('ACCOUNT ×0.75', 1010, 462, {size: 28, weight: 700, color: COL.white, mono: true, alpha: a2});
    txt('−25%', 1810, 462, {size: 40, weight: 800, color: COL.red, align: 'right', mono: true,
      alpha: a2 * prog(lt, cDown + 1.0, cDown + 1.6)});
    // 等式
    var eq = prog(lt, cMult, cMult + 0.6);
    rich([{s: '1.5', color: COL.green, size: 120, weight: 800, mono: true},
      {s: ' × ', color: COL.gray, size: 90, weight: 700},
      {s: '0.75', color: COL.red, size: 120, weight: 800, mono: true},
      {s: ' = ', color: COL.gray, size: 90, weight: 700},
      {s: '1.125', color: COL.yellow, size: 132, weight: 800, mono: true}], 960, 640,
      {align: 'center', alpha: eq});
    var cp = prog(lt, cPer, cPer + 0.5);
    chip('+12.5% EVERY PAIR', 300, 720, {size: 30, fg: COL.yellow, border: 'rgba(255,200,61,0.55)',
      align: 'center', alpha: cp});
    chip('≈ +' + D.main.per_round_geo_growth_pct.toFixed(2) + '% PER ROUND', 960, 720,
      {size: 30, fg: COL.green, border: 'rgba(47,230,123,0.55)', align: 'center',
        alpha: prog(lt, cGeo, cGeo + 0.5)});
    chip('20 PAIRS → ×' + (D.main.rebal_end / D.main.start).toFixed(1), 1560, 720,
      {size: 30, fg: COL.blue, border: 'rgba(74,168,255,0.55)', align: 'center',
        alpha: prog(lt, cTwenty, cTwenty + 0.5)});
    // 现金来自赢的那一轮
    var cf = prog(lt, cCash, cCash + 0.6);
    rrect(80, 790, 1760, 120, 18, {fill: COL.panel, stroke: 'rgba(255,255,255,0.10)', alpha: cf});
    txt('WHERE DOES THE CASH COME FROM?', 110, 846, {size: 26, weight: 700, color: COL.gray, ls: 2, alpha: cf});
    txt('FROM THE WINS — SKIM THE TOP, THEN BUY THE DIP CHEAPER', 110, 892, {size: 32, weight: 800,
      color: COL.white, alpha: cf, maxW: 1200});
    var u = ((T / 2.4) % 1 + 1) % 1;
    arrow(1400, 850, 1400 + 340 * u, 850, {color: COL.yellow, width: 6, alpha: cf * (1 - u * 0.6), head: 20});
    txt('SKIM', 1400, 826, {size: 22, weight: 700, color: COL.yellow, alpha: cf});
    txt('BUY', 1740, 826, {size: 22, weight: 700, color: COL.green, align: 'right', alpha: cf});
    // EP02 / EP03 对照
    var e2 = prog(lt, cEp2, cEp2 + 0.6);
    chip('EP02 · VOLATILITY DRAG ATE THE EDGE', 480, 968, {size: 26, fg: COL.red,
      border: 'rgba(255,90,95,0.55)', align: 'center', alpha: e2});
    chip('EP03 · THE SAME VOLATILITY PAYS YOU', 1300, 968, {size: 26, fg: COL.green,
      border: 'rgba(47,230,123,0.55)', align: 'center', alpha: prog(lt, cEp2 + 1.2, cEp2 + 1.8)});
    arrow(800, 968, 940, 968, {color: COL.gray, width: 5, alpha: prog(lt, cEp2 + 0.8, cEp2 + 1.4), head: 18});
    void cPair;
  };

  /* ============================================================ S6 蒙特卡洛 */
  SCENES[6] = function (lt, T) {
    var D = K.data(), mc = D.mc;
    K.head('MONTE CARLO · 1,000 PATHS', [{s: 'IS IT ', color: COL.white}, {s: 'CHERRY-PICKED?', color: COL.yellow}],
      lt, {size: 76, y: 150, kickerColor: COL.blue});
    var m = mapper(140, 270, 1150, 900, 0, 40, 100, 10000000, true);
    frame(m, {xticks: [[0, '0'], [10, '10'], [20, '20'], [30, '30'], [40, '40']],
      yticks: [[100, '$100'], [1000, '$1K'], [10000, '$10K'], [100000, '$100K'], [1000000, '$1M'],
        [10000000, '$10M']], xlabel: 'ROUNDS (LOG SCALE)'});
    var cRun = cue('mc_run', 5), cSame = cue('sameodds', 10), cSpread = cue('spread', 14),
      cMed = cue('median', 16), cWin = cue('winrate', 24), cLose = cue('loserate', 28),
      cTail = cue('tail', 36), cWorst = cue('worst', 41), cNot = cue('notaccident', 45);
    var pr = easeIO(prog(lt, cRun, cSpread + 1.0));
    band(m, mc.bands_solo_a.p10, mc.bands_solo_a.p90, {color: 'rgba(139,149,165,0.14)', progress: pr});
    band(m, mc.bands_rebal.p10, mc.bands_rebal.p90, {color: 'rgba(47,230,123,0.16)', progress: pr});
    band(m, mc.bands_rebal.p25, mc.bands_rebal.p75, {color: 'rgba(47,230,123,0.24)', progress: pr});
    for (var i = 0; i < mc.sample_paths_rebal.length; i++) {
      series(m, mc.sample_paths_rebal[i], {color: COL.green, width: 2, alpha: 0.22, progress: pr});
    }
    series(m, mc.bands_solo_a.p50, {color: COL.gray, width: 5, progress: pr, dash: [12, 9]});
    var hd = series(m, mc.bands_rebal.p50, {color: COL.green, width: 7, progress: pr,
      glow: 'rgba(47,230,123,0.5)', blur: 20});
    if (hd && pr > 0) dot(hd.x, hd.y, 10 + 3 * pulse(T, 1.6), COL.green, {halo: 'rgba(47,230,123,0.5)', haloK: 4});
    glint(m, mc.bands_rebal.p50, T, {period: 6, r: 5, alpha: pr >= 1 ? 0.8 : 0});
    // 图例（避免与带状图重叠）
    var lg = prog(lt, cMed, cMed + 0.6);
    line(170, 300, 250, 300, {color: COL.green, width: 7, alpha: lg});
    txt('50/50 MEDIAN', 268, 310, {size: 24, weight: 700, color: COL.green, alpha: lg});
    line(170, 344, 250, 344, {color: COL.gray, width: 5, dash: [12, 9], alpha: lg});
    txt('ALL-IN MEDIAN', 268, 354, {size: 24, weight: 700, color: COL.gray, alpha: lg});
    // 右侧统计
    var a0 = prog(lt, cRun, cRun + 0.6);
    txt('1,000 PATHS × 40 FLIPS', 1260, 300, {size: 34, weight: 800, color: COL.white, alpha: a0});
    chip('SAME COIN · SAME ODDS · DIFFERENT ORDER', 1260, 350, {size: 22, fg: COL.blue,
      border: 'rgba(74,168,255,0.5)', alpha: prog(lt, cSame, cSame + 0.5)});
    var am = prog(lt, cMed, cMed + 0.6);
    statRow('50/50 MEDIAN', moneyFull(mc.rebal.p50), 1260, 430, {color: COL.green, alpha: am});
    statRow('ALL-IN MEDIAN', moneyFull(mc.solo_a.p50), 1260, 540, {color: COL.gray, alpha: am});
    var aw = prog(lt, cWin, cWin + 0.5);
    var wv = mc.rebal_beats_solo_a_rate * 100 * ease(prog(lt, cWin, cWin + 1.4));
    txt(wv.toFixed(1) + '%', 1260, 740, {size: 110, weight: 800, color: COL.yellow, mono: true, alpha: aw});
    txt('OF PATHS: 50/50 BEATS ALL-IN', 1260, 786, {size: 26, weight: 700, color: COL.gray, ls: 2, alpha: aw});
    var al = prog(lt, cLose, cLose + 0.5);
    var la = mc.solo_a_below_start_rate * 100, lr = mc.rebal_below_start_rate * 100;
    txt('ALL-IN LOSES MONEY', 1260, 852, {size: 24, weight: 700, color: COL.gray, ls: 2, alpha: al});
    rrect(1260, 866, 520, 22, 6, {fill: 'rgba(255,255,255,0.06)', alpha: al});
    rrect(1260, 866, 520 * la / 100 * ease(prog(lt, cLose, cLose + 1.2)), 22, 6, {fill: COL.red, alpha: al});
    txt(la.toFixed(1) + '%', 1800, 884, {size: 26, weight: 800, color: COL.red, align: 'right', mono: true, alpha: al});
    txt('50/50 LOSES MONEY', 1260, 926, {size: 24, weight: 700, color: COL.gray, ls: 2, alpha: al});
    rrect(1260, 940, 520, 22, 6, {fill: 'rgba(255,255,255,0.06)', alpha: al});
    rrect(1260, 940, 520 * lr / 100 * ease(prog(lt, cLose + 1.2, cLose + 2.4)), 22, 6, {fill: COL.green, alpha: al});
    txt(lr.toFixed(1) + '%', 1800, 958, {size: 26, weight: 800, color: COL.green, align: 'right', mono: true, alpha: al});
    var at = prog(lt, cTail, cTail + 0.5);
    chip('TOP 10% > ' + money(mc.rebal.p90), 1260, 1004, {size: 22, fg: COL.green,
      border: 'rgba(47,230,123,0.5)', alpha: at});
    chip('BOTTOM 10% ≈ ' + money(mc.rebal.p10), 1560, 1004, {size: 22, fg: COL.red,
      border: 'rgba(255,90,95,0.5)', alpha: prog(lt, cWorst, cWorst + 0.5)});
    void cNot;
  };

  /* ============================================================ S7 现实检验 */
  SCENES[7] = function (lt, T) {
    var D = K.data(), R = D.reality;
    K.head('REALITY CHECK', [{s: 'WHEN DOES IT ', color: COL.white}, {s: 'STOP', color: COL.red},
      {s: ' WORKING?', color: COL.white}], lt, {size: 72, y: 150, kickerColor: COL.red});
    var cA = cue('real_intro', 0), cB = cue('fee_intro', 24), cC = cue('tax', 46), cD = cue('catch', 56),
      cE = cue('freq', 76);
    var cuts = [cA, cB, cC, cD, cE, 1e9];
    var names = ['CALMER ASSET', 'FEES', 'TAXES', 'TRENDING MARKET', 'FREQUENCY'];
    var active = 0;
    for (var i = 0; i < 5; i++) { if (lt >= cuts[i]) active = i; }
    // 左栏
    for (var j = 0; j < 5; j++) {
      var on = j === active;
      var yy = 270 + j * 96;
      rrect(80, yy - 34, 340, 68, 14, {fill: on ? 'rgba(47,230,123,0.14)' : COL.panel,
        stroke: on ? 'rgba(47,230,123,0.6)' : 'rgba(255,255,255,0.08)'});
      txt((j + 1) + '', 110, yy + 12, {size: 30, weight: 800, color: on ? COL.green : COL.dim, mono: true});
      txt(names[j], 160, yy + 10, {size: 26, weight: 700, color: on ? COL.white : COL.gray, maxW: 240});
    }
    function panelAlpha(idx) {
      if (idx !== active) return 0;
      return Math.min(prog(lt, cuts[idx], cuts[idx] + 0.5), 1 - prog(lt, cuts[idx + 1] - 0.3, cuts[idx + 1]));
    }
    var pa = panelAlpha(0), pb = panelAlpha(1), pc = panelAlpha(2), pd = panelAlpha(3), pe = panelAlpha(4);

    // ---- A: 更平静的资产
    if (pa > 0) {
      var ra = R.real_asset;
      var m = mapper(520, 300, 1300, 840, 0, 40, 8000, 13000, false);
      frame(m, {xticks: [[0, '0'], [10, '10'], [20, '20'], [30, '30'], [40, '40']],
        yticks: [[8000, '$8K'], [10000, '$10K'], [12000, '$12K']], xlabel: 'ROUNDS', alpha: pa});
      var pp = easeIO(prog(lt, cue('real_asset', 3), cue('real_rebal', 12) + 2));
      series(m, ra.series_solo_a, {color: COL.gray, width: 6, progress: pp, alpha: pa});
      series(m, ra.series_rebal, {color: COL.green, width: 7, progress: pp, alpha: pa,
        glow: 'rgba(47,230,123,0.45)', blur: 18});
      glint(m, ra.series_rebal, T, {period: 5, r: 5, alpha: pa * (pp >= 1 ? 0.8 : 0)});
      chip('UP +20%  ·  DOWN ' + ra.down_pct.toFixed(2) + '%', 520, 260, {size: 26, fg: COL.blue,
        border: 'rgba(74,168,255,0.5)', alpha: pa * prog(lt, cue('real_asset', 3), cue('real_asset', 3) + 0.5)});
      var a1 = pa * prog(lt, cue('real_allin', 9), cue('real_allin', 9) + 0.5);
      statRow('ALL IN', moneyFull(ra.solo_a_end) + '  (' + (ra.solo_a_return_pct >= 0 ? '+' : '') +
        ra.solo_a_return_pct.toFixed(1) + '%)', 1360, 380, {color: COL.gray, alpha: a1, maxW: 460, size: 48});
      var a2 = pa * prog(lt, cue('real_rebal', 12), cue('real_rebal', 12) + 0.5);
      statRow('50/50 REBALANCED', moneyFull(ra.rebal_end) + '  (+' + ra.rebal_return_pct.toFixed(1) + '%)',
        1360, 520, {color: COL.green, alpha: a2, maxW: 460, size: 48});
      txt('A ZERO-GROWTH ASSET', 1360, 690, {size: 26, weight: 700, color: COL.gray, ls: 2, alpha: a2});
      txt('THAT STILL PAYS', 1360, 740, {size: 40, weight: 800, color: COL.yellow, alpha: a2, maxW: 460});
    }
    // ---- B: 手续费
    if (pb > 0) {
      var rows = R.fee_sweep_real;
      var cues = [cue('fee_intro', 24), cue('fee_low', 28), cue('fee_half', 32), cue('fee_mid', 36),
        cue('fee_mid', 36) + 1.2, cue('fee_high', 40)];
      var m2 = mapper(560, 320, 1300, 840, 0, 6, 11000, 12000, false);
      frame(m2, {xticks: [], yticks: [[11000, '$11.0K'], [11500, '$11.5K'], [12000, '$12.0K']], alpha: pb});
      for (var k = 0; k < rows.length; k++) {
        var g = ease(prog(lt, cues[k], cues[k] + 0.7)) * pb;
        var bx = m2.mx(k + 0.5) - 52, by = m2.my(rows[k].rebal_end), bh = m2.y1 - by;
        rrect(bx, by, 104, bh, 8, {fill: k === 0 ? COL.green : COL.blue, alpha: 0.85 * g});
        txt(rows[k].fee_pct.toFixed(rows[k].fee_pct < 0.05 ? 1 : 1) + '%', bx + 52, m2.y1 + 38,
          {size: 24, weight: 700, color: COL.gray, align: 'center', mono: true, alpha: g});
        txt(moneyFull(rows[k].rebal_end), bx + 52, by - 16, {size: 24, weight: 800, color: COL.white,
          align: 'center', mono: true, alpha: g});
      }
      var be = pb * prog(lt, cue('breakeven', 43), cue('breakeven', 43) + 0.6);
      chip('BREAK-EVEN FEE ≈ ' + R.break_even_fee_pct_real.toFixed(2) + '%', 1360, 400,
        {size: 30, fg: COL.yellow, border: 'rgba(255,200,61,0.55)', alpha: be});
      txt('NO REAL BROKER CHARGES THAT', 1360, 470, {size: 26, weight: 700, color: COL.gray, ls: 2, alpha: be});
      txt('50/50 STILL AHEAD', 1360, 560, {size: 36, weight: 800, color: COL.green, alpha: be, maxW: 460});
      txt('EVEN AT A 3% FEE', 1360, 612, {size: 28, weight: 700, color: COL.white, alpha: be});
    }
    // ---- C: 税
    if (pc > 0) {
      var noTax = R.real_asset.rebal_end, taxEnd = R.tax_15pct_real_end;
      var m3 = mapper(560, 320, 1300, 840, 0, 2, 10000, 12500, false);
      frame(m3, {xticks: [], yticks: [[10000, '$10K'], [11000, '$11K'], [12000, '$12K']], alpha: pc});
      var g1 = ease(prog(lt, cC + 0.3, cC + 1.5)) * pc;
      rrect(m3.mx(0.5) - 110, m3.my(noTax), 220, m3.y1 - m3.my(noTax), 10, {fill: COL.green, alpha: 0.85 * g1});
      txt('NO TAX', m3.mx(0.5), m3.y1 + 40, {size: 26, weight: 700, color: COL.gray, align: 'center', alpha: g1});
      txt(moneyFull(noTax), m3.mx(0.5), m3.my(noTax) - 18, {size: 30, weight: 800, color: COL.white,
        align: 'center', mono: true, alpha: g1});
      var g2b = ease(prog(lt, cC + 1.6, cC + 2.8)) * pc;
      rrect(m3.mx(1.5) - 110, m3.my(taxEnd), 220, m3.y1 - m3.my(taxEnd), 10, {fill: COL.blue, alpha: 0.85 * g2b});
      txt('15% TAX ON GAINS', m3.mx(1.5), m3.y1 + 40, {size: 26, weight: 700, color: COL.gray,
        align: 'center', alpha: g2b});
      txt(moneyFull(taxEnd), m3.mx(1.5), m3.my(taxEnd) - 18, {size: 30, weight: 800, color: COL.white,
        align: 'center', mono: true, alpha: g2b});
      var tp = pc * prog(lt, cC + 2.6, cC + 3.2);
      chip('STILL +' + ((taxEnd / D.main.start - 1) * 100).toFixed(1) + '%', 1360, 420,
        {size: 34, fg: COL.green, border: 'rgba(47,230,123,0.55)', alpha: tp});
      txt('TAXES BITE HARDER', 1360, 500, {size: 28, weight: 700, color: COL.gray, ls: 2, alpha: tp});
      txt('THAN FEES — BUT NOT ENOUGH', 1360, 548, {size: 28, weight: 700, color: COL.white, alpha: tp,
        maxW: 460});
    }
    // ---- D: 趋势市
    if (pd > 0) {
      var tr = R.trending;
      var m4 = mapper(520, 300, 1300, 840, 0, 40, 0, 150000, false);
      frame(m4, {xticks: [[0, '0'], [10, '10'], [20, '20'], [30, '30'], [40, '40']],
        yticks: [[0, '$0'], [50000, '$50K'], [100000, '$100K'], [150000, '$150K']], xlabel: 'ROUNDS',
        alpha: pd});
      var pt = easeIO(prog(lt, cue('trend', 58), cue('trend_num', 68) + 2));
      series(m4, tr.series_solo_a, {color: COL.blue, width: 7, progress: pt, alpha: pd,
        glow: 'rgba(74,168,255,0.4)', blur: 18});
      series(m4, tr.series_rebal, {color: COL.green, width: 7, progress: pt, alpha: pd});
      glint(m4, tr.series_solo_a, T, {period: 5, r: 5, alpha: pd * (pt >= 1 ? 0.8 : 0), color: COL.white});
      chip('UP +25%  ·  DOWN −10%', 520, 260, {size: 26, fg: COL.blue, border: 'rgba(74,168,255,0.5)',
        alpha: pd * prog(lt, cue('trend', 58), cue('trend', 58) + 0.5)});
      var d1 = pd * prog(lt, cue('trend_num', 68), cue('trend_num', 68) + 0.5);
      statRow('ALL IN', moneyFull(tr.solo_a_end), 1360, 380, {color: COL.blue, alpha: d1, maxW: 460, size: 50});
      statRow('50/50 REBALANCED', moneyFull(tr.rebal_end), 1360, 500, {color: COL.green, alpha: d1, maxW: 460, size: 50});
      var d2 = pd * prog(lt, cue('trend_num', 68) + 2.5, cue('trend_num', 68) + 3.1);
      chip('LAG ' + tr.lag_pct.toFixed(1) + '%', 1360, 700, {size: 40, fg: COL.red,
        border: 'rgba(255,90,95,0.6)', alpha: d2});
      txt('THE CASH SLEEVE DRAGS YOU', 1360, 780, {size: 28, weight: 700, color: COL.white, alpha: d2,
        maxW: 460});
    }
    // ---- E: 调仓频率
    if (pe > 0) {
      var f = R.rebalance_frequency;
      var items = [['EVERY ROUND', f.every_1.p50, cue('freq', 76)], ['EVERY 4 ROUNDS', f.every_4.p50, cue('freq4', 80)],
        ['EVERY 10 ROUNDS', f.every_10.p50, cue('freq10', 84)], ['NEVER', f.never.p50, cue('freq0', 88)]];
      var maxv = f.every_1.p50;
      for (var q = 0; q < items.length; q++) {
        var ga = ease(prog(lt, items[q][2], items[q][2] + 0.8)) * pe;
        var yq = 330 + q * 130;
        txt(items[q][0], 520, yq, {size: 28, weight: 700, color: COL.gray, ls: 2, alpha: ga});
        rrect(520, yq + 18, 560, 46, 10, {fill: 'rgba(255,255,255,0.05)', alpha: ga});
        rrect(520, yq + 18, Math.max(8, 560 * items[q][1] / maxv * ga), 46, 10,
          {fill: q === 0 ? COL.green : (q === 3 ? COL.red : COL.blue), alpha: 0.85 * ga});
        txt(moneyFull(items[q][1]), 1100, yq + 54, {size: 34, weight: 800, color: COL.white, mono: true,
          alpha: ga});
      }
      txt('MEDIAN ACROSS 1,000 RANDOM PATHS', 520, 880, {size: 24, weight: 700, color: COL.dim, ls: 2, alpha: pe});
      var ge = pe * prog(lt, cue('freq0', 88) + 0.8, cue('freq0', 88) + 1.4);
      chip('REBALANCING IS NOT FREE MONEY', 1400, 420, {size: 24, fg: COL.yellow,
        border: 'rgba(255,200,61,0.55)', alpha: ge});
      txt('FREQUENCY MATTERS', 1400, 500, {size: 34, weight: 800, color: COL.white, alpha: ge, maxW: 420});
      txt('BUT EVEN "EVERY 10 ROUNDS" BEATS NEVER', 1400, 548, {size: 24, weight: 700, color: COL.gray,
        alpha: ge, maxW: 460});
    }
  };

  /* ============================================================ S8 三条规则 + CTA */
  SCENES[8] = function (lt, T) {
    K.head('TAKEAWAYS', [{s: 'THREE ', color: COL.white}, {s: 'RULES', color: COL.yellow}], lt,
      {size: 76, y: 150, kickerColor: COL.green});
    var c1 = cue('rule1', 3), c2 = cue('rule2', 8), c3 = cue('rule3', 13), cTh = cue('threshold', 21),
      cCta = cue('cta', 25), cWarn = cue('warn', 33), cTeaser = cue('teaser', 38), cSub = cue('sub', 48);
    var cards = [[c1, '1', 'SWING HARD, DON\'T TREND', 'volatility is the fuel — a trend is the leak'],
      [c2, '2', 'KEEP IT CHEAP', 'fees and taxes are the only things that can kill it'],
      [c3, '3', 'DON\'T OVER-TRADE', 'in this model every round is ideal; in real life, schedule or threshold']];
    for (var i = 0; i < 3; i++) {
      var a = prog(lt, cards[i][0], cards[i][0] + 0.6);
      var y = 250 + i * 176, dx = (1 - ease(a)) * -60;
      rrect(80 + dx, y, 1020, 150, 18, {fill: COL.panel, stroke: 'rgba(255,255,255,0.10)', alpha: a});
      rrect(110 + dx, y + 30, 90, 90, 16, {fill: 'rgba(255,200,61,0.14)', stroke: 'rgba(255,200,61,0.5)', alpha: a});
      txt(cards[i][1], 155 + dx, y + 96, {size: 56, weight: 800, color: COL.yellow, align: 'center', mono: true,
        alpha: a});
      txt(cards[i][2], 230 + dx, y + 66, {size: 40, weight: 800, color: COL.white, alpha: a, maxW: 840});
      txt(cards[i][3], 230 + dx, y + 112, {size: 26, weight: 400, color: COL.gray, alpha: a, maxW: 840});
    }
    var th = prog(lt, cTh, cTh + 0.6);
    chip('THRESHOLD = TRADE WHEN ONE SLEEVE DRIFTS TOO FAR', 230, 786, {size: 24, fg: COL.blue,
      border: 'rgba(74,168,255,0.5)', alpha: th});
    // 右：互动问题
    var q = prog(lt, cCta, cCta + 0.6);
    rrect(1160, 250, 680, 330, 20, {fill: 'rgba(47,230,123,0.08)', stroke: 'rgba(47,230,123,0.5)', alpha: q});
    txt('WHICH ONE DO YOU USE?', 1200, 320, {size: 38, weight: 800, color: COL.white, alpha: q, maxW: 600});
    chip('CALENDAR REBALANCING', 1200, 390, {size: 28, fg: COL.green, border: 'rgba(47,230,123,0.55)',
      alpha: q * prog(lt, cCta + 0.8, cCta + 1.4)});
    chip('THRESHOLD REBALANCING', 1200, 456, {size: 28, fg: COL.blue, border: 'rgba(74,168,255,0.55)',
      alpha: q * prog(lt, cCta + 1.6, cCta + 2.2)});
    txt('TELL ME IN THE COMMENTS', 1200, 530, {size: 30, weight: 800, color: COL.yellow,
      alpha: q * prog(lt, cCta + 2.4, cCta + 3.0)});
    var u = ((T / 1.8) % 1 + 1) % 1;
    arrow(1640, 520, 1640 + 120 * u, 520, {color: COL.yellow, width: 6, alpha: q * (1 - u), head: 18});
    // 警告
    var w = prog(lt, cWarn, cWarn + 0.6);
    rrect(1160, 610, 680, 110, 18, {fill: 'rgba(255,90,95,0.08)', stroke: 'rgba(255,90,95,0.45)', alpha: w});
    txt('TOY MODEL', 1200, 660, {size: 28, weight: 800, color: COL.red, ls: 2, alpha: w});
    txt('REAL MARKETS TREND · REAL COSTS BITE', 1200, 700, {size: 26, weight: 700, color: COL.white,
      alpha: w, maxW: 600});
    // 下期预告
    var t2 = prog(lt, cTeaser, cTeaser + 0.6);
    rrect(1160, 750, 680, 150, 18, {fill: COL.panel, stroke: 'rgba(74,168,255,0.4)', alpha: t2});
    txt('NEXT EPISODE', 1200, 800, {size: 26, weight: 700, color: COL.blue, ls: 2, alpha: t2});
    txt('THE +50% / −40% COIN, FIXED', 1200, 846, {size: 32, weight: 800, color: COL.white, alpha: t2,
      maxW: 600});
    txt('WITH ONE NUMBER: KELLY 25%', 1200, 884, {size: 28, weight: 700, color: COL.yellow, alpha: t2,
      maxW: 600});
    // 订阅
    var sb = prog(lt, cSub, cSub + 0.5);
    var sc = 1 + 0.06 * pulse(T, 1.4);
    rrect(1160, 930, 680 * 1, 70, 35, {fill: COL.red, alpha: sb * 0.92});
    txt('SUBSCRIBE', 1500, 978, {size: Math.round(40 * sc), weight: 800, color: COL.white, align: 'center',
      alpha: sb});
  };

  K.load({
    scenes: SCENES,
    width: 1920, height: 1080,
    dataUrl: '../data/metrics.json',
    timelineUrl: '../audio/timeline.json'
  });
})();
