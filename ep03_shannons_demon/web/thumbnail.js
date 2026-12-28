/* thumbnail.js - EP03 封面（1280x720）。严格对齐 EP01 视觉模板：
 *   深底 + 顶部 3~4 个大词（黄色强调数字）+ 蓝字副标 + 绿/灰对比线 + 右下角 240x120 绝对留空。
 * 数字全部来自 data/metrics.json。
 */
(function () {
  'use strict';
  var K = window.KIT, COL = K.COL;
  var txt = K.txt, rich = K.rich, chip = K.chip, line = K.line, dot = K.dot;
  var mapper = K.mapper, series = K.series, moneyFull = K.moneyFull;

  function draw() {
    var D = K.data(), S = D.main.series;
    // 顶部主标题：3 个大词 + 黄色 0%
    rich([{s: 'BOTH RETURN ', color: COL.white, size: 118, weight: 800},
      {s: '0%', color: COL.yellow, size: 118, weight: 800}], 60, 152, {maxW: 1160});
    line(60, 190, 1220, 190, {color: COL.yellow, width: 8});
    txt('40 ROUNDS  ·  $10K START  ·  50/50', 60, 256, {size: 44, weight: 700, color: COL.blue,
      maxW: 1160});

    // 曲线主体
    var m = mapper(60, 310, 620, 660, 0, 40, 0, 150000, false);
    line(m.x0, m.y1, m.x1, m.y1, {color: COL.axis, width: 2});
    line(m.x0, m.y0, m.x0, m.y1, {color: COL.axis, width: 2});
    series(m, S.solo_a, {color: COL.gray, width: 5, alpha: 0.95});
    series(m, S.solo_cash, {color: COL.dim, width: 5, dash: [12, 9]});
    var hd = series(m, S.rebal, {color: COL.green, width: 10, glow: 'rgba(47,230,123,0.6)', blur: 24});
    if (hd) dot(hd.x, hd.y, 12, COL.green, {halo: 'rgba(47,230,123,0.55)', haloK: 4});
    chip('50/50', m.mx(11), m.my(105000), {size: 30, fg: COL.green, border: 'rgba(47,230,123,0.6)',
      align: 'center'});
    chip('A', m.mx(12), m.my(20000) - 40, {size: 26, fg: COL.gray, border: 'rgba(139,149,165,0.55)',
      align: 'center'});
    chip('CASH', m.mx(37), m.my(10000) + 42, {size: 26, fg: COL.gray, border: 'rgba(139,149,165,0.55)',
      align: 'center'});

    // 右侧超大结果数字（y < 600，右下角 240x120 留空）
    chip('50/50 REBALANCED', 660, 330, {size: 28, fg: COL.green, border: 'rgba(47,230,123,0.55)'});
    txt(moneyFull(D.main.rebal_end), 660, 460, {size: 132, weight: 800, color: COL.green, maxW: 600,
      shadow: 'rgba(47,230,123,0.35)', blur: 26});
    rich([{s: 'vs ', color: COL.gray, size: 52, weight: 700},
      {s: moneyFull(D.main.solo_a_end), color: COL.red, size: 96, weight: 800}], 660, 560, {maxW: 600});
    txt('ASSET A ALONE  ·  CASH ALONE', 660, 594, {size: 24, weight: 700, color: COL.gray, ls: 1});

    txt('Educational simulation — not financial advice', 60, 700, {size: 20, weight: 400,
      color: 'rgba(139,149,165,0.85)'});
  }

  fetch('../data/metrics.json', {cache: 'no-store'}).then(function (r) { return r.json(); })
    .then(function (data) {
      K.boot({scenes: {1: function () { draw(); }}, width: 1280, height: 720, data: data,
        timeline: {total: 1, scenes: [{id: 1, start: 0, end: 1, cues: {}}]}, footer: false});
    }).catch(function (e) {
      document.body.innerHTML = '<pre style="color:#ff5a5f;font:20px monospace;padding:40px">DATA LOAD ERROR: ' + e + '</pre>';
      window.__ready = true;
      window.__dataError = String(e);
    });
})();
