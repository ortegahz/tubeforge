/* engine.js - EP02 确定性渲染引擎
 *
 * 唯一的时钟是 window.__setTime(t)（秒）。没有 requestAnimationFrame、没有 Date.now()、
 * 没有 Math.random()：所有随机性都来自 data/sim_data.json（seed=42）或确定性 LCG。
 * 浏览器只做"画"，不做数学题——所有数字由 math_verify.py 算好并断言过。
 */
(function () {
  'use strict';

  var D = null;          // sim_data.json
  var ROOT = null;       // #scenes
  var SHAKE = null;      // 抖动包装层
  var FLASH = null;      // 红色闪屏
  var BORDER = null;     // 红色边框
  var PROG = null;       // 底部进度条
  var SC = {};           // scene id -> {root, update}
  var ARENA = null;      // S4/S5 共用的 Canvas 竞技场
  var T = 0;             // 当前时间
  var NOW = 0;           // 全局时钟（供 Canvas 里的微动效用，同样只由 t 驱动）

  /* ------------------------------------------------------------------ 基础工具 */
  function h(tag, attrs, kids) {
    var e = document.createElement(tag);
    apply(e, attrs, false);
    append(e, kids);
    return e;
  }
  function sv(tag, attrs, kids) {
    var e = document.createElementNS('http://www.w3.org/2000/svg', tag);
    apply(e, attrs, true);
    append(e, kids);
    return e;
  }
  function apply(e, attrs, isSvg) {
    if (!attrs) return;
    for (var k in attrs) {
      var v = attrs[k];
      if (v === null || v === undefined) continue;
      if (k === 'class') { e.setAttribute('class', v); }
      else if (k === 'text') { e.textContent = v; }
      else if (k === 'html') { e.innerHTML = v; }
      else if (k === 'style' && typeof v === 'object') {
        for (var p in v) {
          if (p.charAt(0) === '-') e.style.setProperty(p, v[p]);
          else e.style[p] = v[p];
        }
      }
      else if (k.charAt(0) === '-') { e.style.setProperty(k, v); }
      else { e.setAttribute(k, v); }
    }
  }
  function append(e, kids) {
    if (kids === null || kids === undefined) return;
    (Array.isArray(kids) ? kids : [kids]).forEach(function (c) {
      if (c === null || c === undefined) return;
      e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
    });
  }
  /* 场景心跳：t 驱动的确定性微动效（保证每 2~4 秒都有可见变化，且逐帧可复现） */
  function pulse(t, period, phase) {
    return 0.5 + 0.5 * Math.sin(2 * Math.PI * (t / period) + (phase || 0));
  }
  function lifeHalo(parent, x, y, w, hgt, color) {
    var el = h('div', {style: {
      position: 'absolute', left: x + 'px', top: y + 'px', width: w + 'px', height: hgt + 'px',
      'border-radius': '50%', 'pointer-events': 'none',
      background: 'radial-gradient(ellipse at center, ' + color + ' 0%, rgba(0,0,0,0) 70%)'
    }});
    parent.appendChild(el);
    return el;
  }
  function lifeRing(parent, x, y, w, hgt, color, radius) {
    var el = h('div', {style: {
      position: 'absolute', left: x + 'px', top: y + 'px', width: w + 'px', height: hgt + 'px',
      'border-radius': radius || '18px', 'border': '2px solid ' + color,
      'pointer-events': 'none', opacity: '0'
    }});
    parent.appendChild(el);
    return el;
  }
  function lifeSweep(parent, x, y, w, hgt, color) {
    var el = h('div', {style: {
      position: 'absolute', left: x + 'px', top: y + 'px', width: w + 'px', height: hgt + 'px',
      'pointer-events': 'none', overflow: 'hidden', 'border-radius': '8px'
    }});
    var bar = h('div', {style: {
      position: 'absolute', top: '0', left: '0', width: '140px', height: '100%',
      background: 'linear-gradient(90deg, rgba(255,255,255,0), ' + color + ', rgba(255,255,255,0))',
      opacity: '0.22', 'transform': 'translateX(-160px)'
    }});
    el.appendChild(bar);
    parent.appendChild(el);
    return bar;
  }
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function prog(t, a, b) { return clamp((t - a) / (b - a), 0, 1); }
  function ease(t) { t = clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); }
  function easeIO(t) { t = clamp(t, 0, 1); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function back(t) { t = clamp(t, 0, 1); var c = 1.9; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); }
  function money(x) {
    var s = x < 0 ? '-' : '';
    x = Math.abs(x);
    if (x >= 1e9) return s + '$' + (x / 1e9).toFixed(2) + 'B';
    if (x >= 1e6) return s + '$' + (x / 1e6).toFixed(2) + 'M';
    if (x >= 1e4) return s + '$' + Math.round(x).toLocaleString('en-US');
    if (x >= 100) return s + '$' + x.toFixed(0);
    return s + '$' + x.toFixed(2);
  }
  function pct(x, d) { return (x * 100).toFixed(d === undefined ? 1 : d) + '%'; }
  function fLabel(f) {
    var p = f * 100;
    return (Math.abs(p - Math.round(p)) < 0.01 ? String(Math.round(p)) : p.toFixed(1)) + '%';
  }
  function setText(node, txt) { if (node.__t !== txt) { node.textContent = txt; node.__t = txt; } }
  function setStyle(node, prop, val) { var k = prop + '|' + val; if (node.__s !== k) { node.__s = k; node.style[prop] = val; } }
  function setVar(node, name, val) { var k = name + '|' + val; if (node.__v !== k) { node.__v = k; node.style.setProperty(name, val); } }
  function setOpacity(node, v) { setStyle(node, 'opacity', String(Math.round(v * 1000) / 1000)); }
  function setTransform(node, v) { setStyle(node, 'transform', v); }
  function setDisplay(node, on) { setStyle(node, 'display', on ? 'block' : 'none'); }
  function layer(id) {
    var el = h('div', {class: 'layer', id: id});
    ROOT.appendChild(el);
    return el;
  }
  function abs(left, top, w, hgt) {
    return {position: 'absolute', left: left + 'px', top: top + 'px', width: w + 'px', height: hgt + 'px'};
  }
  function centered(left, top, w) {
    return {position: 'absolute', left: left + 'px', top: top + 'px', width: w + 'px', 'margin-left': (-w / 2) + 'px'};
  }
  /* 街机筹码塔（SVG） */
  function chipStack(x, y, chips, w, hgt, colors) {
    var g = sv('svg', {viewBox: '0 0 ' + w + ' ' + hgt, width: w, height: hgt});
    for (var i = 0; i < chips; i++) {
      var cy = hgt - 16 - i * 15;
      g.appendChild(sv('ellipse', {
        cx: w / 2, cy: cy, rx: w * 0.36, ry: 9,
        fill: colors[i % colors.length], stroke: 'rgba(255,255,255,0.35)', 'stroke-width': 1.5
      }));
    }
    g.setAttribute('style', 'position:absolute;left:' + x + 'px;top:' + y + 'px');
    return g;
  }
  /* CSS 3D 硬币 */
  function buildCoin(size) {
    size = size || 360;
    var wrap = h('div', {class: 'coin-wrap', style: {width: size + 'px', height: size + 'px'}});
    wrap.__size = size;
    var coin = h('div', {class: 'coin'});
    coin.appendChild(h('div', {class: 'coin-face front'}, [
      h('span', {class: 'up', text: '+50%'}), h('span', {class: 'down', text: '-40%'})
    ]));
    coin.appendChild(h('div', {class: 'coin-face back'}, [
      h('span', {class: 'up', text: '+50%'}), h('span', {class: 'down', text: '-40%'})
    ]));
    var rim = sv('svg', {class: 'coin-rim', viewBox: '0 0 100 100'});
    rim.appendChild(sv('circle', {cx: 50, cy: 50, r: 45, fill: 'none', stroke: '#c8b169', 'stroke-width': 5}));
    for (var i = 0; i < 28; i++) {
      var a = i * (Math.PI * 2 / 28);
      rim.appendChild(sv('line', {
        x1: 50 + 40 * Math.cos(a), y1: 50 + 40 * Math.sin(a),
        x2: 50 + 48 * Math.cos(a), y2: 50 + 48 * Math.sin(a),
        stroke: '#8a7434', 'stroke-width': 3
      }));
    }
    coin.appendChild(rim);
    var faces = coin.querySelectorAll('.coin-face');
    for (var fi = 0; fi < faces.length; fi++) {
      setStyle(faces[fi], 'fontSize', Math.round(size * 0.15) + 'px');
    }
    wrap.appendChild(coin);
    wrap.__coin = coin;
    return wrap;
  }

  /* ================================================================ S1 HOOK */
  function buildS1() {
    var root = layer('s1');
    root.appendChild(h('div', {class: 'kicker', style: abs(1160, 52, 700, 40), text: 'FAIR COIN  ·  50 / 50'}));

    var coin = buildCoin(340);
    coin.style.position = 'absolute';
    coin.style.left = '790px';
    coin.style.top = '150px';
    root.appendChild(coin);
    var spin = coin.__coin;

    /* 左右两面筹码 */
    root.appendChild(h('div', {class: 'card', style: abs(120, 250, 420, 260)}, [
      h('div', {class: 'kicker', text: 'HEADS  ·  50%'}),
      h('div', {class: 'big green', style: {marginTop: '18px'}, text: '+50%'}),
      h('div', {class: 'sub', style: {marginTop: '10px'}, text: 'WIN  ·  MULTIPLIER 1.5'})
    ]));
    root.appendChild(h('div', {class: 'card redcard', style: abs(1380, 250, 420, 260)}, [
      h('div', {class: 'kicker', text: 'TAILS  ·  50%'}),
      h('div', {class: 'big red', style: {marginTop: '18px'}, text: '-40%'}),
      h('div', {class: 'sub', style: {marginTop: '10px'}, text: 'LOSS  ·  MULTIPLIER 0.6'})
    ]));

    /* +5% EDGE 徽章 */
    var badge = h('div', {class: 'pill gold', style: {position: 'absolute', left: '760px', top: '505px', opacity: '0'}}, [
      h('span', {text: '+5.0%'}),
      h('span', {style: {fontSize: '30px', color: '#f1f7f5'}, text: 'AVERAGE EDGE'})
    ]);
    root.appendChild(badge);

    /* 资金计数器 */
    var bankroll = h('div', {class: 'big', style: {position: 'absolute', left: '0', top: '600px', width: '1920px', 'text-align': 'center'}});
    root.appendChild(bankroll);
    var flipCounter = h('div', {class: 'kicker', style: {position: 'absolute', left: '0', top: '700px', width: '1920px', 'text-align': 'center', opacity: '0'}});
    root.appendChild(flipCounter);
    var lastFlip = h('div', {class: 'mid', style: {position: 'absolute', left: '0', top: '750px', width: '1920px', 'text-align': 'center', opacity: '0'}});
    root.appendChild(lastFlip);

    var bustNote = h('div', {class: 'card redcard', style: {position: 'absolute', left: '960px', top: '810px', width: '1180px', 'margin-left': '-590px', opacity: '0', 'text-align': 'center'}}, [
      h('div', {class: 'h3 white', text: '50 HEADS  ·  50 TAILS  ·  AN EXACT SPLIT'}),
      h('div', {class: 'sub', style: {marginTop: '12px'}, text: 'Not bad luck. Not even a bad bet. A law of compounding.'})
    ]);
    root.appendChild(bustNote);
    var s1Halo = lifeHalo(root, 660, 560, 600, 220, 'rgba(255,51,85,0.30)');
    var s1Ring = lifeRing(root, 370, 810, 1180, 160, 'rgba(255,51,85,0.85)');

    var tower = chipStack(0, 0, 9, 190, 150, ['#c8b169', '#00ff9d', '#ff3355']);
    tower.style.left = '1670px';
    tower.style.top = '830px';
    root.appendChild(tower);

    SC[1] = {
      root: root,
      update: function (lt, t) {
        /* 硬币自转：0-24s 高速，24-28s 减速停住正对镜头 */
        var ang;
        if (lt < 24) { ang = lt * 540; }
        else if (lt < 28) { var u = (lt - 24) / 4; ang = 24 * 540 + 2160 * (u - u * u / 2); }
        else { ang = 24 * 540 + 1080; }
        setVar(spin, '--spin', (ang % 360).toFixed(2) + 'deg');

        /* 资金路径：交替 正/反，100 局后正好 $51.54 */
        var flips = 0, val = 10000, showVal = 10000, lastSide = 0;
        if (lt >= 16) {
          flips = Math.min(100, Math.floor(prog(lt, 16, 24) * 100));
          var hcount = 0, tcount = 0;
          for (var i = 0; i < flips; i++) { if (i % 2 === 0) hcount++; else tcount++; }
          val = 10000 * Math.pow(1.5, hcount) * Math.pow(0.6, tcount);
          showVal = val;
          lastSide = (flips - 1) % 2 === 0 ? 1 : -1;
        }
        var busted = lt >= 24;
        var shown = busted ? 51.54 : showVal;
        setText(bankroll, money(shown));
        setStyle(bankroll, 'color', busted ? '#ff3355' : '#f1f7f5');
        setStyle(bankroll, 'fontSize', busted ? '176px' : '132px');
        setOpacity(bankroll, 1);

        setText(flipCounter, 'FLIP ' + String(flips).padStart(3, '0') + ' / 100');
        setOpacity(flipCounter, lt >= 16 && lt < 24.4 ? 1 : 0);
        if (lt >= 16 && lt < 24.4) {
          setText(lastFlip, lastSide === 1 ? 'HEADS  +50%' : 'TAILS  -40%');
          setStyle(lastFlip, 'color', lastSide === 1 ? '#00ff9d' : '#ff3355');
          setOpacity(lastFlip, 1);
        } else { setOpacity(lastFlip, 0); }

        /* +5% EDGE 徽章 */
        var bp = prog(lt, 9.6, 10.6);
        setOpacity(badge, bp);
        if (bp > 0) {
          var s = lerp(1.7, 1.0, ease(bp));
          setTransform(badge, 'scale(' + s.toFixed(3) + ')');
          setStyle(badge, 'left', (760 - (1 - s) * 200) + 'px');
        }
        setOpacity(bustNote, prog(lt, 25.2, 26.2));
        var p1 = pulse(t, 3.1, 0.4);
        setOpacity(s1Halo, (0.25 + 0.35 * p1) * (busted ? 1 : 0));
        setTransform(s1Halo, 'translate(-50%,-50%) scale(' + (0.92 + 0.16 * p1).toFixed(3) + ')');
        setOpacity(s1Ring, 0.20 + 0.45 * p1);
        setTransform(tower, 'translateY(' + (Math.sin(NOW * 1.6) * 4).toFixed(1) + 'px)');
      }
    };
  }

  /* ================================================================ S2 ORDER */
  function buildS2() {
    var root = layer('s2');
    root.appendChild(h('div', {class: 'h1', style: abs(60, 104, 1800, 92), text: 'One win plus one loss never averages to +5%'}));

    function column(x, title, steps) {
      var kids = [h('div', {class: 'kicker', text: title})];
      steps.forEach(function (st, i) {
        kids.push(h('div', {class: 'row', style: {marginTop: '16px', gap: '18px'}}, [
          h('div', {class: 'tag ' + (st[1] < 0 ? 'red' : ''), style: {minWidth: '96px', 'text-align': 'center'}, text: st[0]}),
          h('div', {class: 'mid', style: {fontSize: '46px', color: st[1] < 0 ? '#ff3355' : '#00ff9d'}, text: st[2]})
        ]));
      });
      return h('div', {class: 'card', style: abs(x, 320, 640, 300)}, kids);
    }
    var colA = column(120, 'ORDER A  ·  HEADS FIRST', [['START', 0, '$10,000'], ['HEADS', 1, '$15,000'], ['TAILS', -1, '$9,000']]);
    var colB = column(1160, 'ORDER B  ·  TAILS FIRST', [['START', 0, '$10,000'], ['TAILS', -1, '$6,000'], ['HEADS', 1, '$9,000']]);
    root.appendChild(colA);
    root.appendChild(colB);
    var stepA = colA.querySelectorAll('.row');
    var stepB = colB.querySelectorAll('.row');

    var formula = h('div', {class: 'card goldcard', style: {position: 'absolute', left: '960px', top: '320px', width: '360px', 'margin-left': '-180px', opacity: '0', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', text: 'MULTIPLY, DON’T ADD'}),
      h('div', {class: 'mid', style: {fontSize: '58px', 'margin-top': '12px'}, text: '1.5 × 0.6 = 0.90'}),
      h('div', {class: 'h3 red', style: {marginTop: '8px'}, text: '-10% PER PAIR'})
    ]);
    root.appendChild(formula);

    /* 50 块多米诺骨牌 */
    var dom = h('div', {style: {position: 'absolute', left: '140px', top: '620px', width: '1640px', height: '300px', perspective: '900px'}});
    var tiles = [];
    for (var i = 0; i < 50; i++) {
      var tile = h('div', {style: {
        position: 'absolute', left: (i * 33) + 'px', top: (Math.floor(i / 17) * 96) + 'px',
        width: '26px', height: '80px', 'border-radius': '5px',
        background: 'linear-gradient(180deg,#20302c,#0d1614)', border: '1px solid rgba(0,255,157,0.22)'
      }});
      dom.appendChild(tile);
      tiles.push(tile);
    }
    root.appendChild(dom);
    var s2Sweep = lifeSweep(root, 140, 620, 1640, 300, 'rgba(0,255,157,0.9)');
    var s2Halo = lifeHalo(root, 660, 880, 600, 200, 'rgba(255,51,85,0.28)');

    var runVal = h('div', {class: 'big', style: {position: 'absolute', left: '0', top: '900px', width: '1920px', 'text-align': 'center', color: '#f1f7f5'}});
    root.appendChild(runVal);
    var runLab = h('div', {class: 'kicker', style: {position: 'absolute', left: '0', top: '858px', width: '1920px', 'text-align': 'center', opacity: '0'}});
    root.appendChild(runLab);

    SC[2] = {
      root: root,
      update: function (lt, t) {
        var showA = prog(lt, 4, 5.2), showB = prog(lt, 8, 9.2);
        for (var i = 0; i < stepA.length; i++) {
          setOpacity(stepA[i], showA);
          setOpacity(stepB[i], showB);
        }
        var fp = prog(lt, 13, 14);
        setOpacity(formula, fp);
        setTransform(formula, 'scale(' + lerp(0.86, 1, ease(fp)).toFixed(3) + ')');

        /* 多米诺：55s 起每 0.42s 倒一块 */
        var fallen = Math.floor(prog(lt, 24, 24 + 50 * 0.42) * 50);
        for (var k = 0; k < 50; k++) {
          var f = clamp(fallen - k, 0, 1);
          var rot = ease(f) * 84;
          setTransform(tiles[k], 'rotateX(' + rot.toFixed(1) + 'deg)');
          setStyle(tiles[k], 'borderColor', f > 0.5 ? 'rgba(255,51,85,0.5)' : 'rgba(0,255,157,0.22)');
        }
        var n = fallen;
        setText(runLab, 'PAIRS  ' + n + ' / 50   ·   $10,000 × 0.9^' + n);
        setOpacity(runLab, lt >= 24 ? 1 : 0);
        setText(runVal, money(10000 * Math.pow(0.9, n)));
        setStyle(runVal, 'color', n >= 40 ? '#ff3355' : '#f1f7f5');
        var p2 = pulse(t, 3.4, 1.1);
        var sweepX = ((NOW * 190) % 1900) - 200;
        setStyle(s2Sweep, 'transform', 'translateX(' + sweepX.toFixed(0) + 'px)');
        setOpacity(s2Sweep, 0.30 + 0.25 * p2);
        setOpacity(s2Halo, 0.18 + 0.22 * p2);
      }
    };
  }

  /* ================================================================ S3 VARIANCE TAX */
  function buildS3() {
    var root = layer('s3');
    root.appendChild(h('div', {class: 'h1', style: abs(60, 104, 1800, 92), text: 'Volatility tax: the fee nobody prints on the poster'}));

    var m = D.moments;
    var rows = [
      {k: 'ARITHMETIC AVERAGE PER FLIP', v: '+5.0%', c: 'green'},
      {k: 'VARIANCE TAX  (σ²/2,  σ = 45%)', v: '-10.1%', c: 'red'}
    ];
    var meterCard = h('div', {class: 'card', style: abs(120, 280, 840, 420)}, [
      h('div', {class: 'kicker', text: 'WHERE THE +5% GOES'})
    ]);
    var bars = [];
    rows.forEach(function (r, i) {
      var bar = h('div', {class: 'meter', style: {marginTop: '26px'}}, [h('i', {class: 'fill-' + (i === 0 ? 'g' : 'r')})]);
      meterCard.appendChild(h('div', {class: 'kv', style: {marginTop: i === 0 ? '26px' : '30px'}}, [
        h('div', {class: 'k', text: r.k}),
        h('div', {class: 'v ' + r.c, text: r.v})
      ]));
      meterCard.appendChild(bar);
      bars.push(bar.firstChild);
      meterCard.appendChild(h('div', {class: 'sub', style: {marginTop: '10px', 'font-size': '24px'},
        text: i === 0 ? 'What the coin pays you on paper' : 'What compounding takes back' }));
    });
    root.appendChild(meterCard);

    /* 仪表盘 */
    var gauge = sv('svg', {viewBox: '0 0 560 340', width: 560, height: 340, style: {position: 'absolute', left: '1120px', top: '300px'}});
    gauge.appendChild(sv('path', {d: 'M 60 280 A 220 220 0 0 1 500 280', fill: 'none', stroke: 'rgba(255,255,255,0.12)', 'stroke-width': 30, 'stroke-linecap': 'round'}));
    gauge.appendChild(sv('path', {d: 'M 60 280 A 220 220 0 0 1 180 76', fill: 'none', stroke: '#ff3355', 'stroke-width': 30, 'stroke-linecap': 'round', opacity: '0.75'}));
    gauge.appendChild(sv('line', {x1: 280, y1: 280, x2: 280, y2: 90, stroke: '#f1f7f5', 'stroke-width': 8, 'stroke-linecap': 'round'}));
    var needle = sv('line', {x1: 280, y1: 280, x2: 280, y2: 90, stroke: '#ffd166', 'stroke-width': 10, 'stroke-linecap': 'round'});
    gauge.appendChild(needle);
    gauge.appendChild(sv('circle', {cx: 280, cy: 280, r: 20, fill: '#0a1210', stroke: '#ffd166', 'stroke-width': 5}));
    root.appendChild(gauge);
    var s3Halo = lifeHalo(root, 1130, 300, 540, 360, 'rgba(255,51,85,0.26)');
    var s3Ring = lifeRing(root, 310, 852, 1300, 120, 'rgba(255,51,85,0.75)');
    var gLabel = h('div', {class: 'mid', style: {position: 'absolute', left: '1120px', top: '640px', width: '560px', 'text-align': 'center', opacity: '0'}});
    root.appendChild(gLabel);
    var gSub = h('div', {class: 'kicker', style: {position: 'absolute', left: '1120px', top: '700px', width: '560px', 'text-align': 'center', opacity: '0'}});
    root.appendChild(gSub);

    var formula = h('div', {class: 'pill', style: {position: 'absolute', left: '960px', top: '760px', width: '840px', 'margin-left': '-420px', opacity: '0', 'justify-content': 'center'}}, [
      h('span', {text: 'g ≈ μ − σ²/2'})
    ]);
    root.appendChild(formula);

    var verdict = h('div', {class: 'card redcard', style: {position: 'absolute', left: '960px', top: '852px', width: '1300px', 'margin-left': '-650px', opacity: '0', 'text-align': 'center'}}, [
      h('div', {class: 'h2 white', text: 'Volatility does not cancel out. It compounds against you.'})
    ]);
    root.appendChild(verdict);

    SC[3] = {
      root: root,
      update: function (lt, t) {
        var g1 = prog(lt, 4, 8), g2 = prog(lt, 10, 16);
        setStyle(bars[0], 'width', (100 * g1).toFixed(1) + '%');
        setStyle(bars[1], 'width', (100 * g2).toFixed(1) + '%');
        var p = prog(lt, 18, 27);
        var ang = lerp(90, -62, easeIO(p));
        var jitter = (1 - easeIO(p)) * 0 + Math.sin(NOW * 2.3) * 1.6;
        needle.setAttribute('transform', 'rotate(' + (ang + jitter).toFixed(2) + ' 280 280)');
        setOpacity(gLabel, prog(lt, 24, 26));
        setText(gLabel, '-5.13%');
        setStyle(gLabel, 'color', '#ff3355');
        setOpacity(gSub, prog(lt, 25, 27));
        setText(gSub, 'REAL GROWTH PER FLIP');
        setOpacity(formula, prog(lt, 8, 9.5));
        setOpacity(verdict, prog(lt, 33, 35));
        var p3 = pulse(t, 2.9, 2.0);
        setOpacity(s3Halo, 0.16 + 0.24 * p3);
        setOpacity(s3Ring, 0.18 + 0.40 * p3);
      }
    };
  }

  /* ================================================================ S4 / S5 竞技场 */
  var ARENA_W = 1560, ARENA_H = 560;
  function buildArena() {
    var root = layer('arena');
    var cv = h('canvas', {id: 'arenaCv', width: ARENA_W, height: ARENA_H});
    cv.style.position = 'absolute';
    cv.style.left = '180px';
    cv.style.top = '215px';
    root.appendChild(cv);
    ARENA = {root: root, cv: cv, ctx: cv.getContext('2d')};
    return ARENA;
  }
  function arenaY(v, zoom) {
    /* 对数纵轴：$10 -> $10M */
    var lv = Math.log10(Math.max(v, 10));
    var t = (lv - 1) / 6;                       /* 0..1 */
    var base = ARENA_H - 70;
    var span = ARENA_H - 150;
    return base - t * span * zoom;
  }
  function drawArena(flips, zoom, label, fullPaths) {
    var ctx = ARENA.ctx;
    ctx.clearRect(0, 0, ARENA_W, ARENA_H);
    var paths = D.players.paths;
    var left = 130, right = ARENA_W - 30, top = 40, bottom = ARENA_H - 70;
    /* 网格与刻度 */
    ctx.strokeStyle = 'rgba(255,255,255,0.07)';
    ctx.fillStyle = 'rgba(122,153,145,0.85)';
    ctx.font = '20px "DejaVu Sans Mono", monospace';
    ctx.textAlign = 'right';
    ctx.lineWidth = 1;
    var ticks = [10, 100, 1000, 10000, 100000, 1000000, 10000000];
    var tickStep = zoom < 0.9 ? 3 : 1;
    for (var i = 0; i < ticks.length; i++) {
      var y = arenaY(ticks[i], zoom);
      if (y < 10 || y > ARENA_H - 10) continue;
      ctx.beginPath();
      ctx.moveTo(left, y);
      ctx.lineTo(right, y);
      ctx.stroke();
      if (i % tickStep !== 0 && zoom < 0.9) { continue; }
      var lab = '$' + (ticks[i] >= 1e6 ? (ticks[i] / 1e6) + 'M'
        : (ticks[i] >= 1000 ? (ticks[i] / 1000) + 'K' : ticks[i]));
      ctx.fillText(lab, left - 14, y + 7);
    }
    ctx.textAlign = 'center';
    ctx.fillStyle = 'rgba(122,153,145,0.8)';
    for (var f = 0; f <= 100; f += 20) {
      var x = left + (f / 100) * (right - left);
      ctx.fillText(f + '', x, ARENA_H - 32);
    }
    ctx.fillText('FLIP', (left + right) / 2, ARENA_H - 8);

    /* 100 条路径 */
    for (var p = 0; p < paths.length; p++) {
      var path = paths[p];
      var last = Math.min(flips, path.length - 1);
      var v = path[last];
      var col;
      if (v >= 100000) col = 'rgba(255,209,102,0.95)';
      else if (v >= 10000) col = 'rgba(0,255,157,0.9)';
      else if (v >= 1000) col = 'rgba(255,51,85,0.85)';
      else col = 'rgba(255,51,85,0.35)';
      /* 整条轨迹（S5 拉远时显示） */
      if (fullPaths) {
        ctx.beginPath();
        for (var q = 0; q <= last; q++) {
          var qx = left + (q / 100) * (right - left);
          var qy = arenaY(path[q], zoom);
          if (q === 0) ctx.moveTo(qx, qy); else ctx.lineTo(qx, qy);
        }
        ctx.strokeStyle = col.replace(/0\.\d+\)$/, '0.16)');
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }
      /* 拖尾 */
      ctx.beginPath();
      for (var s = Math.max(0, last - 16); s <= last; s++) {
        var sx = left + (s / 100) * (right - left);
        var sy = arenaY(path[s], zoom);
        if (s === Math.max(0, last - 16)) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
      }
      ctx.strokeStyle = col.replace(/0\.\d+\)$/, '0.25)');
      ctx.lineWidth = 1.6;
      ctx.stroke();
      /* 当前点 */
      var px = left + (last / 100) * (right - left);
      var py = arenaY(v, zoom);
      ctx.beginPath();
      ctx.arc(px, py, v >= 100000 ? 6 : 4.2, 0, Math.PI * 2);
      ctx.fillStyle = col;
      ctx.fill();
      var hp = 0.5 + 0.5 * Math.sin(2 * Math.PI * (NOW / 2.8) + p * 0.21);
      ctx.beginPath();
      ctx.arc(px, py, (v >= 100000 ? 12 : 8) + 3 * hp, 0, Math.PI * 2);
      ctx.strokeStyle = v >= 100000
        ? 'rgba(255,209,102,' + (0.25 + 0.35 * hp).toFixed(3) + ')'
        : 'rgba(0,255,157,' + (0.10 + 0.16 * hp).toFixed(3) + ')';
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    if (label) {
      ctx.textAlign = 'left';
      ctx.font = '600 22px "DejaVu Sans Mono", monospace';
      ctx.fillStyle = 'rgba(122,153,145,0.9)';
      ctx.fillText(label, left, 24);
    }
    if (zoom < 0.9) {
      /* 集合平均线：镜头拉远后的“天花板” */
      ctx.strokeStyle = 'rgba(255,209,102,0.85)';
      ctx.lineWidth = 3;
      ctx.setLineDash([14, 10]);
      ctx.lineDashOffset = -(NOW * 34) % 24;
      ctx.beginPath();
      ctx.moveTo(left, 52);
      ctx.lineTo(right, 52);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.textAlign = 'right';
      ctx.font = '700 22px "DejaVu Sans Mono", monospace';
      ctx.fillStyle = 'rgba(255,209,102,0.95)';
      ctx.fillText('ENSEMBLE AVG  $1,315,013', right, 40);
    }
  }

  function buildS4() {
    var root = layer('s4');
    root.appendChild(h('div', {class: 'h2', style: abs(60, 96, 1150, 80), text: '100 players, all in'}));
    var flipTag = h('div', {class: 'pill', style: {position: 'absolute', left: '1300px', top: '92px', opacity: '0'}});
    root.appendChild(flipTag);

    var cards = h('div', {class: 'row', style: {position: 'absolute', left: '0', top: '790px', width: '1920px', 'justify-content': 'center', gap: '26px', opacity: '0'}});
    var cardData = [
      {t: 'EXACT MATH · BINOMIAL', v: '56+', s: 'HEADS NEEDED TO BREAK EVEN', c: ''},
      {t: 'EXACT MATH · BINOMIAL', v: '86.4%', s: 'OF ALL-IN PLAYERS LOSE MONEY', c: 'red'},
      {t: 'EXACT MATH · BINOMIAL', v: '75.8%', s: 'WIPE OUT MORE THAN 90%', c: 'red'}
    ];
    cardData.forEach(function (c) {
      cards.appendChild(h('div', {class: 'card ' + (c.c === 'red' ? 'redcard' : ''), style: {width: '520px', 'text-align': 'center', padding: '20px 26px'}}, [
        h('div', {class: 'kicker', style: {'font-size': '18px'}, text: c.t}),
        h('div', {class: 'big ' + (c.c === 'red' ? 'red' : 'green'), style: {marginTop: '10px', 'font-size': '108px'}, text: c.v}),
        h('div', {class: 'sub', style: {marginTop: '8px', 'font-size': '23px'}, text: c.s})
      ]));
    });
    root.appendChild(cards);
    var s4Rings = [];
    for (var ri = 0; ri < 3; ri++) {
      s4Rings.push(lifeRing(root, 430 + ri * 546, 790, 520, 190,
        ri === 0 ? 'rgba(0,255,157,0.7)' : 'rgba(255,51,85,0.7)'));
    }
    var simTag = h('div', {class: 'kicker', style: {position: 'absolute', left: '180px', top: '1000px', opacity: '0', color: '#7a9991'}, text: 'DOTS: 100-PLAYER RUN · SEED 42   ·   SCORE CARDS: EXACT BINOMIAL MATH'});
    root.appendChild(simTag);

    SC[4] = {
      root: root,
      update: function (lt, t) {
        var flips = Math.min(100, Math.floor(prog(lt, 2, 57) * 100));
        drawArena(flips, 1, '100-PLAYER RUN · SEED 42  ·  ALL-IN (f = 100%)', true);
        setOpacity(flipTag, prog(lt, 2, 3));
        setText(flipTag, 'FLIP ' + flips + ' / 100');
        setOpacity(cards, prog(lt, 58, 60.5));
        setOpacity(simTag, prog(lt, 60, 62));
        var p4 = pulse(t, 3.0, 0.8);
        for (var rj = 0; rj < s4Rings.length; rj++) {
          setOpacity(s4Rings[rj], (0.16 + 0.40 * pulse(t, 3.0, rj * 0.7)) * prog(lt, 58, 60.5));
        }
        setOpacity(s4Rings[0], 0.16 + 0.40 * p4);
      }
    };
  }

  function buildS5() {
    var root = layer('s5');
    root.appendChild(h('div', {class: 'h2', style: abs(60, 96, 1300, 80), text: 'Pull the camera up: the group average'}));

    var laser = h('div', {class: 'card goldcard', style: {position: 'absolute', left: '960px', top: '300px', width: '1080px', 'margin-left': '-540px', opacity: '0', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', text: 'ENSEMBLE AVERAGE AFTER 100 FLIPS'}),
      h('div', {class: 'big gold', style: {marginTop: '12px'}, text: money(D.ensemble.wealth)}),
      h('div', {class: 'sub', style: {marginTop: '10px'}, text: 'Only ~1.05% of players (62+ heads) ever match it'})
    ]);
    root.appendChild(laser);
    var s5Ring = lifeRing(root, 420, 300, 1080, 190, 'rgba(255,209,102,0.85)');

    var pair = h('div', {class: 'row', style: {position: 'absolute', left: '0', top: '826px', width: '1920px', 'justify-content': 'center', gap: '40px', opacity: '0'}});
    pair.appendChild(h('div', {class: 'card', style: {width: '620px', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', text: 'WHAT THE AVERAGE IS'}),
      h('div', {class: 'h2 white', style: {marginTop: '14px'}, text: '100 PARALLEL LIVES'}),
      h('div', {class: 'sub', style: {marginTop: '10px'}, text: 'A hundred universes averaged together'})
    ]));
    pair.appendChild(h('div', {class: 'card redcard', style: {width: '620px', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', text: 'WHAT YOU LIVE'}),
      h('div', {class: 'h2 white', style: {marginTop: '14px'}, text: '1 REAL LIFE (YOU)'}),
      h('div', {class: 'sub', style: {marginTop: '10px'}, text: 'One timeline. No averaging allowed'})
    ]));
    root.appendChild(pair);
    var stamp = h('div', {class: 'pill red', style: {position: 'absolute', left: '960px', top: '498px', width: '900px', 'margin-left': '-450px', opacity: '0', 'justify-content': 'center'}}, [
      h('span', {text: 'NON-ERGODIC'})
    ]);
    root.appendChild(stamp);

    SC[5] = {
      root: root,
      update: function (lt, t) {
        var zoom = lt < 20 ? lerp(1, 0.42, easeIO(prog(lt, 2, 14)))
                          : lerp(0.42, 0.33, easeIO(prog(lt, 20, 60)));
        drawArena(100, zoom, '100-PLAYER RUN · SEED 42  ·  ALL-IN (f = 100%)', true);
        setOpacity(laser, prog(lt, 12, 15));
        setOpacity(stamp, prog(lt, 34, 36));
        setOpacity(pair, prog(lt, 30, 33));
        var p5 = pulse(t, 3.3, 1.6);
        setOpacity(s5Ring, (0.18 + 0.45 * p5) * prog(lt, 12, 15));
        setTransform(stamp, 'scale(' + (1 + 0.012 * Math.sin(NOW * 3.0)).toFixed(4) + ')');
      }
    };
  }

  /* ================================================================ S6 凯利拨杆 */
  function kellyG(f) {
    return 0.5 * Math.log(1 + 0.5 * f) + 0.5 * Math.log(1 - 0.4 * f);
  }
  function buildS6() {
    var root = layer('s6');
    root.appendChild(h('div', {class: 'h2', style: abs(60, 96, 1500, 80), text: 'Same coin, same split. Only the bet size changes.'}));

    /* 拨杆 */
    var track = h('div', {class: 'meter', style: {position: 'absolute', left: '160px', top: '470px', width: '1000px', height: '40px'}});
    track.appendChild(h('i', {class: 'fill-g', style: {width: '0%', opacity: '0.45'}}));
    root.appendChild(track);
    var knob = h('div', {style: {
      position: 'absolute', left: '160px', top: '430px', width: '70px', height: '120px', 'border-radius': '12px',
      background: 'linear-gradient(180deg,#00ff9d,#059b66)', 'box-shadow': '0 0 40px rgba(0,255,157,0.45)'
    }});
    root.appendChild(knob);
    var stops = [
      {f: 1.0, w: '$51.54', c: '#ff3355', t: 'ALL-IN'},
      {f: 0.75, w: '$1,479', c: '#ff9a5b', t: 'OVERBET'},
      {f: 0.5, w: '$10,000', c: '#f1f7f5', t: 'DOUBLE KELLY'},
      {f: 0.25, w: '$18,610', c: '#00ff9d', t: 'FULL KELLY'}
    ];
    stops.forEach(function (s) {
      root.appendChild(h('div', {class: 'kicker', style: {
        position: 'absolute', left: (160 + s.f * 1000 - 40) + 'px', top: '530px', 'font-size': '20px'
      }, text: Math.round(s.f * 100) + '%'}));
    });
    var dialLabel = h('div', {class: 'h3', style: {position: 'absolute', left: '160px', top: '380px'}});
    root.appendChild(dialLabel);

    /* 结果卡 */
    var res = h('div', {class: 'card', style: {position: 'absolute', left: '1240px', top: '250px', width: '580px', height: '400px'}}, [
      h('div', {class: 'kicker', text: '100 FLIPS  ·  50W / 50L'}),
      h('div', {class: 'huge', style: {marginTop: '18px', 'font-size': '112px'}, text: '$10,000'}),
      h('div', {class: 'h3', style: {marginTop: '14px', 'font-size': '34px'}, text: 'BET SIZE 50%'}),
      h('div', {class: 'tag', style: {marginTop: '18px'}, text: 'BREAK EVEN'})
    ]);
    root.appendChild(res);
    var s6Halo = lifeHalo(root, 1240, 250, 580, 400, 'rgba(0,255,157,0.22)');
    var s6Ring = lifeRing(root, 1240, 250, 580, 400, 'rgba(0,255,157,0.7)');
    var resTag = res.children[3];

    /* 凯利抛物线 */
    var curve = sv('svg', {viewBox: '0 0 1000 300', width: 1000, height: 300, style: {position: 'absolute', left: '460px', top: '676px'}});
    var gpts = [];
    for (var i = 0; i <= 100; i++) {
      var f = i / 100;
      var x = 40 + f * 900;
      var y = 230 - (kellyG(f) / 0.0065) * 150;
      gpts.push([x, y]);
    }
    var dpath = 'M ' + gpts.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' L ');
    curve.appendChild(sv('path', {d: dpath, fill: 'none', stroke: '#00ff9d', 'stroke-width': 5}));
    curve.appendChild(sv('line', {x1: 40, y1: 230, x2: 940, y2: 230, stroke: 'rgba(255,255,255,0.25)', 'stroke-width': 2}));
    var peakX = 40 + 0.25 * 900;
    curve.appendChild(sv('line', {x1: peakX, y1: 40, x2: peakX, y2: 230, stroke: '#ffd166', 'stroke-width': 3, 'stroke-dasharray': '8 8'}));
    curve.appendChild(sv('circle', {cx: peakX, cy: 230 - (kellyG(0.25) / 0.0065) * 150, r: 12, fill: '#ffd166'}));
    var marker = sv('line', {x1: 40, y1: 230, x2: 40, y2: 60, stroke: '#f1f7f5', 'stroke-width': 4});
    curve.appendChild(marker);
    root.appendChild(curve);
    var curveLab = h('div', {class: 'kicker', style: {position: 'absolute', left: '460px', top: '996px', width: '1000px', 'text-align': 'center', color: '#ffd166'}, text: 'KELLY CURVE  ·  PEAK AT f* = 25%'});
    root.appendChild(curveLab);

    /* 彩带 */
    var conf = [];
    for (var c = 0; c < 48; c++) {
      var d = h('div', {style: {
        position: 'absolute', left: '0', top: '0', width: '14px', height: '22px', 'border-radius': '3px', opacity: '0'
      }});
      root.appendChild(d);
      conf.push(d);
    }

    SC[6] = {
      root: root,
      update: function (lt, t) {
        /* 拨杆：100% -> 75% -> 50% -> 25% */
        var seq = [[4, 10, 1.0], [12, 18, 0.75], [20, 26, 0.5], [28, 38, 0.25]];
        var f = 1.0;
        var cur = null;
        for (var i = 0; i < seq.length; i++) {
          var s = seq[i];
          if (lt >= s[0] && lt < s[1]) { f = lerp(seq[i - 1] ? seq[i - 1][2] : s[2], s[2], easeIO(prog(lt, s[0], s[0] + 2.2))); cur = s; }
        }
        if (lt >= 38) f = 0.25;
        if (lt < 4) f = 1.0;
        setStyle(knob, 'left', (160 + f * 1000 - 35) + 'px');
        var p6 = pulse(t, 3.2, 0.2);
        setOpacity(s6Halo, 0.14 + 0.20 * p6);
        setOpacity(s6Ring, 0.14 + 0.36 * p6);
        setStyle(knob, 'boxShadow', '0 0 ' + (30 + 26 * p6).toFixed(0) + 'px rgba(0,255,157,' + (0.30 + 0.30 * p6).toFixed(2) + ')');
        setStyle(track.firstChild, 'width', (f * 100).toFixed(1) + '%');

        var row = null;
        for (var k = 0; k < D.kelly_table.length; k++) {
          if (Math.abs(D.kelly_table[k].f - f) < 0.02) { row = D.kelly_table[k]; break; }
        }
        if (!row) {
          var best = 0, bd = 9;
          for (var k2 = 0; k2 < D.kelly_table.length; k2++) {
            var dd = Math.abs(D.kelly_table[k2].f - f);
            if (dd < bd) { bd = dd; best = k2; }
          }
          row = D.kelly_table[best];
        }
        setText(dialLabel, 'BET SIZE  ' + fLabel(f));
        setText(res.children[1], money(row.wealth_100_exact_split));
        setStyle(res.children[1], 'color', row.f >= 1 ? '#ff3355' : (row.f >= 0.5 ? '#f1f7f5' : '#00ff9d'));
        setText(res.children[2], 'BET SIZE ' + fLabel(row.f) + '  ·  WIN ×' + row.win_mult.toFixed(3) + '  LOSE ×' + row.loss_mult.toFixed(3));
        setText(resTag, row.f === 0.25 ? 'KELLY OPTIMUM' : (row.f === 0.5 ? 'BREAK EVEN' : 'DANGEROUS'));
        setStyle(resTag, 'color', row.f === 0.25 ? '#00ff9d' : (row.f === 0.5 ? '#7a9991' : '#ff3355'));
        setStyle(resTag, 'borderColor', row.f === 0.25 ? 'rgba(0,255,157,0.45)' : (row.f === 0.5 ? 'rgba(122,153,145,0.4)' : 'rgba(255,51,85,0.45)'));

        var mx = 40 + f * 900;
        marker.setAttribute('x1', mx.toFixed(1));
        marker.setAttribute('x2', mx.toFixed(1));

        /* 25% 停靠时的彩带 */
        var cp = prog(lt, 30, 32);
        for (var ci = 0; ci < conf.length; ci++) {
          var a = (ci / conf.length) * Math.PI * 2;
          var dx = Math.cos(a) * (120 + (ci % 7) * 26) * cp;
          var dy = -Math.abs(Math.sin(a)) * (150 + (ci % 5) * 40) * cp + 260 * cp;
          var cc = ci % 3 === 0 ? '#00ff9d' : (ci % 3 === 1 ? '#ffd166' : '#ff3355');
          setStyle(conf[ci], 'background', cc);
          setStyle(conf[ci], 'transform', 'translate(' + (760 + dx).toFixed(0) + 'px,' + (700 + dy).toFixed(0) + 'px) rotate(' + (a * 57).toFixed(0) + 'deg)');
          setOpacity(conf[ci], cp > 0 ? (1 - Math.max(0, (lt - 32) / 6)) : 0);
        }
      }
    };
  }

  /* ================================================================ S7 仓位赛跑 + 1000 局 */
  function buildS7() {
    var root = layer('s7');
    root.appendChild(h('div', {class: 'h2', style: abs(60, 96, 1600, 80), text: 'Four bet sizes, 100 flips, exact probabilities'}));

    var lanes = h('div', {style: {position: 'absolute', left: '160px', top: '200px', width: '1600px'}});
    var laneEls = [];
    D.kelly_table.filter(function (r) { return r.f !== 0.75; }).forEach(function (r, i) {
      var lane = h('div', {style: {marginTop: i === 0 ? '0' : '18px'}});
      lane.appendChild(h('div', {class: 'kv'}, [
        h('div', {class: 'k', style: {fontSize: '30px'}, text: 'BET ' + fLabel(r.f)}),
        h('div', {class: 'v', style: {color: '#ff3355', 'font-size': '34px'}, text: pct(r.p_lose_money_100, 1) + ' LOSE MONEY'})
      ]));
      var bar = h('div', {class: 'barrow', style: {marginTop: '12px'}}, [
        h('i', {class: 'fill-r'}),
        h('div', {class: 'lab', text: fLabel(r.f)})
      ]);
      lane.appendChild(bar);
      lanes.appendChild(lane);
      laneEls.push({row: r, fill: bar.firstChild});
    });
    root.appendChild(lanes);
    var exactTag = h('div', {class: 'kicker', style: {position: 'absolute', left: '160px', top: '684px'}, text: 'EXACT MATH  ·  BINOMIAL PROBABILITY OF LOSING MONEY AFTER 100 FLIPS'});
    root.appendChild(exactTag);

    /* Part B: 时间快进 */
    var skip = h('div', {class: 'pill gold', style: {position: 'absolute', left: '960px', top: '730px', width: '760px', 'margin-left': '-380px', 'justify-content': 'center'}}, [
      h('span', {text: '×10 TIME SKIP  ·  1,000 FLIPS'})
    ]);
    root.appendChild(skip);
    var results = h('div', {class: 'row', style: {position: 'absolute', left: '0', top: '826px', width: '1920px', 'justify-content': 'center', gap: '26px', opacity: '0'}});
    var resEls = [];
    D.kelly_table.filter(function (r) { return r.f !== 0.75; }).forEach(function (r) {
      var c = h('div', {class: 'card', style: {width: '390px', 'text-align': 'center'}}, [
        h('div', {class: 'kicker', text: 'BET ' + fLabel(r.f)}),
        h('div', {class: 'mid', style: {marginTop: '12px', 'font-size': '62px'}, text: '$10,000'}),
        h('div', {class: 'sub', style: {marginTop: '8px', 'font-size': '22px'}, text: 'EXACT 500 W / 500 L'})
      ]);
      results.appendChild(c);
      resEls.push({row: r, val: c.children[1]});
    });
    root.appendChild(results);
    var s7Rings = [];
    for (var sj = 0; sj < 4; sj++) {
      s7Rings.push(lifeRing(root, 138 + sj * 414, 826, 390, 150, 'rgba(0,255,157,0.55)'));
    }

    SC[7] = {
      root: root,
      update: function (lt, t) {
        var pa = prog(lt, 3, 20);
        for (var i = 0; i < laneEls.length; i++) {
          var target = laneEls[i].row.p_lose_money_100 * 100;
          setStyle(laneEls[i].fill, 'width', (target * pa).toFixed(1) + '%');
        }
        setOpacity(exactTag, prog(lt, 6, 8));
        var press = prog(lt, 27, 29);
        setStyle(skip, 'transform', 'scale(' + lerp(1, 0.92, press).toFixed(3) + ')');
        setStyle(skip, 'boxShadow', press > 0.5 ? '0 0 70px rgba(255,209,102,0.55)'
          : '0 0 ' + (30 + 26 * pulse(t, 3.5, 0.9)).toFixed(0) + 'px rgba(255,209,102,0.22)');
        setOpacity(results, prog(lt, 29, 31));
        var rp = prog(lt, 30, 38);
        for (var k = 0; k < resEls.length; k++) {
          var target = resEls[k].row.wealth_1000_exact_split;
          var val = lerp(10000, target, rp);
          setText(resEls[k].val, money(val));
          setStyle(resEls[k].val, 'color', target < 1 ? '#ff3355' : (target < 20000 ? '#f1f7f5' : '#00ff9d'));
          setOpacity(s7Rings[k], (0.12 + 0.38 * pulse(t, 3.0, k * 0.6)) * prog(lt, 29, 31));
        }
      }
    };
  }

  /* ================================================================ S8 半凯利 + 3% 误判 */
  function buildS8() {
    var root = layer('s8');
    root.appendChild(h('div', {class: 'h2', style: abs(60, 96, 1600, 80), text: 'Half-Kelly keeps most of the growth — and survives bad luck'}));

    var curve = sv('svg', {viewBox: '0 0 1000 320', width: 1000, height: 320, style: {position: 'absolute', left: '120px', top: '230px'}});
    curve.appendChild(sv('rect', {x: 40, y: 40, width: 225, height: 220, fill: 'rgba(0,255,157,0.07)'}));
    var pts = [], tpts = [];
    for (var i = 0; i <= 100; i++) {
      var f = i / 100;
      pts.push([40 + f * 900, 250 - (kellyG(f) / 0.0065) * 160]);
      var gt = 0.47 * Math.log(1 + 0.5 * f) + 0.53 * Math.log(1 - 0.4 * f);
      tpts.push([40 + f * 900, 250 - (gt / 0.0065) * 160]);
    }
    var pathMain = sv('path', {d: 'M ' + pts.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' L '), fill: 'none', stroke: '#00ff9d', 'stroke-width': 5});
    curve.appendChild(pathMain);
    var pathTrue = sv('path', {d: 'M ' + tpts.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' L '), fill: 'none', stroke: '#ffd166', 'stroke-width': 5, 'stroke-dasharray': '12 8', opacity: '0'});
    curve.appendChild(pathTrue);
    curve.appendChild(sv('rect', {x: 490, y: 252, width: 450, height: 16, fill: 'rgba(255,51,85,0.75)', opacity: '0'}));
    var danger = curve.lastChild;
    curve.appendChild(sv('line', {x1: 40, y1: 250, x2: 940, y2: 250, stroke: 'rgba(255,255,255,0.25)', 'stroke-width': 2}));
    var markerFull = sv('line', {x1: 265, y1: 250, x2: 265, y2: 60, stroke: '#f1f7f5', 'stroke-width': 4});
    curve.appendChild(markerFull);
    var markerTrue = sv('line', {x1: 143, y1: 250, x2: 143, y2: 60, stroke: '#ffd166', 'stroke-width': 4, opacity: '0'});
    curve.appendChild(markerTrue);
    root.appendChild(curve);

    var halfTag = h('div', {class: 'card', style: {position: 'absolute', left: '120px', top: '566px', width: '520px', opacity: '0'}}, [
      h('div', {class: 'kicker', text: 'HALF-KELLY  ·  12.5%'}),
      h('div', {class: 'h3 green', style: {marginTop: '12px'}, text: '75.1% of the log growth'}),
      h('div', {class: 'sub', style: {marginTop: '8px', 'font-size': '24px'}, text: '$15,945 after 100 flips, smooth path'})
    ]);
    root.appendChild(halfTag);

    var alarm = h('div', {class: 'card goldcard', style: {position: 'absolute', left: '1160px', top: '230px', width: '680px', opacity: '0', 'border-color': 'rgba(255,209,102,0.7)'}}, [
      h('div', {class: 'kicker', style: {color: '#ffd166'}, text: 'REALITY CHECK'}),
      h('div', {class: 'mid', style: {marginTop: '14px', 'font-size': '52px', color: '#ffd166'}, text: 'TRUE WIN RATE = 47%'}),
      h('div', {class: 'sub', style: {marginTop: '10px'}, text: 'Still a +2.3% arithmetic edge — but the Kelly peak slams left to 11.5%.'})
    ]);
    root.appendChild(alarm);
    var s8Halo = lifeHalo(root, 1160, 230, 680, 240, 'rgba(255,209,102,0.28)');
    var s8Rings = [];
    s8Rings.push(lifeRing(root, 470, 758, 620, 210, 'rgba(255,51,85,0.8)'));
    s8Rings.push(lifeRing(root, 980, 758, 620, 210, 'rgba(0,255,157,0.7)'));
    s8Rings.push(lifeRing(root, 1160, 230, 680, 240, 'rgba(255,209,102,0.85)'));

    var pair = h('div', {class: 'row', style: {position: 'absolute', left: '0', top: '758px', width: '1920px', 'justify-content': 'center', gap: '40px', opacity: '0'}});
    pair.appendChild(h('div', {class: 'card redcard', style: {width: '620px', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', text: '1,000 FLIPS  ·  470W / 530L'}),
      h('div', {class: 'big red', style: {marginTop: '12px', 'font-size': '112px'}, text: '$6,169'}),
      h('div', {class: 'sub', style: {marginTop: '10px', 'font-size': '26px'}, text: 'BET 25% (FULL KELLY)  ·  -38%'})
    ]));
    pair.appendChild(h('div', {class: 'card', style: {width: '620px', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', text: '1,000 FLIPS  ·  470W / 530L'}),
      h('div', {class: 'big green', style: {marginTop: '12px', 'font-size': '112px'}, text: '$36,992'}),
      h('div', {class: 'sub', style: {marginTop: '10px', 'font-size': '26px'}, text: 'BET 12.5% (HALF KELLY)  ·  +270%'})
    ]));
    root.appendChild(pair);
    var pairTag = h('div', {class: 'kicker', style: {position: 'absolute', left: '0', top: '1042px', width: '1920px', 'text-align': 'center', opacity: '0'}, text: 'EXACT MATH  ·  1,000 FLIPS AT THE TRUE 47% WIN RATE'});
    root.appendChild(pairTag);

    SC[8] = {
      root: root,
      update: function (lt, t) {
        setOpacity(halfTag, prog(lt, 3, 5));
        var alarmP = prog(lt, 15, 17);
        setOpacity(alarm, alarmP);
        if (alarmP > 0) {
          var sh = alarmP > 0.02 && alarmP < 0.98 ? (Math.sin(lt * 26) > 0 ? 6 : -6) : 0;
          setTransform(alarm, 'translateX(' + sh.toFixed(1) + 'px)');
        }
        setStyle(pathTrue, 'opacity', alarmP > 0.2 ? String(clamp((alarmP - 0.2) / 0.4, 0, 1)) : '0');
        setStyle(markerTrue, 'opacity', alarmP > 0.2 ? String(clamp((alarmP - 0.2) / 0.4, 0, 1)) : '0');
        setStyle(danger, 'opacity', alarmP > 0.4 ? String(clamp((alarmP - 0.4) / 0.4, 0, 1) * 0.9) : '0');
        setOpacity(pair, prog(lt, 25, 27));
        setOpacity(pairTag, prog(lt, 27, 29));
        var p8 = pulse(t, 1.9, 0.0);
        setOpacity(s8Halo, 0.12 + 0.30 * p8);
        setOpacity(s8Rings[2], (0.20 + 0.55 * p8) * alarmP);
        setOpacity(s8Rings[0], (0.14 + 0.42 * pulse(t, 3.1, 0.0)) * prog(lt, 25, 27));
        setOpacity(s8Rings[1], (0.14 + 0.42 * pulse(t, 3.1, 1.6)) * prog(lt, 25, 27));
        var mp = 40 + 0.25 * 900;
        markerFull.setAttribute('x1', mp.toFixed(1));
        markerFull.setAttribute('x2', mp.toFixed(1));
        var mt = 40 + 0.115 * 900;
        markerTrue.setAttribute('x1', mt.toFixed(1));
        markerTrue.setAttribute('x2', mt.toFixed(1));
      }
    };
  }

  /* ================================================================ S9 回本阶梯 */
  function buildS9() {
    var root = layer('s9');
    root.appendChild(h('div', {class: 'h2', style: abs(60, 96, 1600, 80), text: 'Losses do not climb back linearly'}));

    var stair = sv('svg', {viewBox: '0 0 1600 520', width: 1600, height: 520, style: {position: 'absolute', left: '160px', top: '220px'}});
    var ladder = D.recovery.ladder;
    var baseX = 60, baseY = 460, stepW = 280;
    var stepEls = [];
    for (var i = 0; i < ladder.length; i++) {
      var row = ladder[i];
      var gain = row.gain_needed;
      var hgt = 40 + (Math.log10(gain + 1) / Math.log10(1000)) * 320;
      var x = baseX + i * stepW;
      var rect = sv('rect', {
        x: x, y: baseY - hgt, width: stepW - 26, height: hgt, rx: 10,
        fill: 'rgba(255,51,85,0.16)', stroke: 'rgba(255,51,85,0.55)', 'stroke-width': 3, opacity: '0'
      });
      stair.appendChild(rect);
      var lossTxt = sv('text', {x: x + 16, y: baseY + 40, fill: '#7a9991', 'font-size': 30, 'font-family': '"DejaVu Sans Mono", monospace', opacity: '0'});
      lossTxt.textContent = '-' + Math.round(row.loss * 100) + '%';
      stair.appendChild(lossTxt);
      var gainTxt = sv('text', {x: x + 16, y: baseY - hgt - 18, fill: '#ffd166', 'font-size': 34, 'font-family': '"DejaVu Sans Mono", monospace', opacity: '0'});
      gainTxt.textContent = '+' + Math.round(gain * 100) + '%';
      stair.appendChild(gainTxt);
      stepEls.push({rect: rect, loss: lossTxt, gain: gainTxt});
    }
    stair.appendChild(sv('line', {x1: 40, y1: baseY, x2: 1560, y2: baseY, stroke: 'rgba(255,255,255,0.25)', 'stroke-width': 3}));
    root.appendChild(stair);
    var s9Sweep = lifeSweep(root, 160, 220, 1600, 520, 'rgba(255,209,102,0.95)');
    var s9Ring = lifeRing(root, 210, 812, 1500, 120, 'rgba(255,51,85,0.8)');
    var stairLab = h('div', {class: 'kicker', style: {position: 'absolute', left: '160px', top: '756px', width: '1600px', 'text-align': 'center'}, text: 'GAIN REQUIRED TO GET BACK TO FLAT'});
    root.appendChild(stairLab);

    var burst = h('div', {class: 'card redcard', style: {position: 'absolute', left: '960px', top: '812px', width: '1500px', 'margin-left': '-750px', opacity: '0', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', text: 'OUR ALL-IN COIN PLAYER  ·  50 HEADS  ·  50 TAILS'}),
      h('div', {class: 'h2 white', style: {marginTop: '14px'}, text: '$51.54  (-99.48%)  →  NEEDS +19,303%  (194×)'})
    ]);
    root.appendChild(burst);
    var burstTag = h('div', {class: 'sub', style: {position: 'absolute', left: '0', top: '990px', width: '1920px', 'text-align': 'center', opacity: '0'}, text: 'That is the gap no one warns you about.'});
    root.appendChild(burstTag);

    SC[9] = {
      root: root,
      update: function (lt, t) {
        for (var i = 0; i < stepEls.length; i++) {
          var p = prog(lt, 3 + i * 2.6, 4.6 + i * 2.6);
          setStyle(stepEls[i].rect, 'opacity', String(p * 0.95));
          setStyle(stepEls[i].loss, 'opacity', String(p));
          setStyle(stepEls[i].gain, 'opacity', String(p));
        }
        setOpacity(stairLab, prog(lt, 2, 3));
        var p9 = pulse(t, 3.0, 0.3);
        var sweepY = ((NOW * 210) % 1900) - 200;
        setStyle(s9Sweep, 'transform', 'translateX(' + sweepY.toFixed(0) + 'px)');
        setOpacity(s9Sweep, 0.22 + 0.22 * p9);
        setOpacity(s9Ring, (0.16 + 0.42 * pulse(t, 2.7, 1.2)) * prog(lt, 19, 21));
        var bp = prog(lt, 19, 21);
        setOpacity(burst, bp);
        setOpacity(burstTag, prog(lt, 21, 23));
        if (bp > 0) setTransform(burst, 'scale(' + lerp(0.94, 1, ease(bp)).toFixed(3) + ')');
      }
    };
  }

  /* ================================================================ S10 ETF 压力测试 */
  function buildS10() {
    var root = layer('s10');
    root.appendChild(h('div', {class: 'h2', style: abs(60, 96, 1600, 80), text: 'Index vs. 3x daily leveraged ETF'}));

    function stressCard(x, title, sub, accent) {
      var card = h('div', {class: 'card', style: {position: 'absolute', left: x + 'px', top: '250px', width: '760px', height: '520px'}});
      card.appendChild(h('div', {class: 'kicker', text: title}));
      card.appendChild(h('div', {class: 'sub', style: {marginTop: '10px', 'font-size': '24px'}, text: sub}));
      return card;
    }
    var c1 = stressCard(140, '1×  INDEX', 'Buy and hold the market', '');
    var c2 = stressCard(1020, '3×  DAILY LEVERAGED ETF', 'Resets daily — path matters', '');
    root.appendChild(c1);
    root.appendChild(c2);
    var s10Rings = [];
    s10Rings.push(lifeRing(root, 140, 250, 760, 520, 'rgba(0,255,157,0.55)'));
    s10Rings.push(lifeRing(root, 1020, 250, 760, 520, 'rgba(255,51,85,0.7)'));
    s10Rings.push(lifeRing(root, 470, 296, 700, 240, 'rgba(255,51,85,0.7)'));
    s10Rings.push(lifeRing(root, 980, 296, 700, 240, 'rgba(255,51,85,0.7)'));

    var v1a = h('div', {class: 'big green', style: {'text-align': 'center', 'margin-top': '30px'}, text: '$10,000'});
    var l1a = h('div', {class: 'h3', style: {'text-align': 'center', 'margin-top': '8px'}, text: 'START'});
    var v1b = h('div', {class: 'big red', style: {'text-align': 'center', 'margin-top': '30px', opacity: '0'}, text: '$9,600'});
    var l1b = h('div', {class: 'h3', style: {'text-align': 'center', 'margin-top': '8px', opacity: '0'}, text: '-4.0%'});
    var v2a = h('div', {class: 'big green', style: {'text-align': 'center', 'margin-top': '30px'}, text: '$10,000'});
    var l2a = h('div', {class: 'h3', style: {'text-align': 'center', 'margin-top': '8px'}, text: 'START'});
    var v2b = h('div', {class: 'big red', style: {'text-align': 'center', 'margin-top': '30px', opacity: '0'}, text: '$6,400'});
    var l2b = h('div', {class: 'h3', style: {'text-align': 'center', 'margin-top': '8px', opacity: '0'}, text: '-36.0%'});
    c1.appendChild(v1a); c1.appendChild(l1a); c1.appendChild(v1b); c1.appendChild(l1b);
    c2.appendChild(v2a); c2.appendChild(l2a); c2.appendChild(v2b); c2.appendChild(l2b);

    var badge = h('div', {class: 'pill red', style: {position: 'absolute', left: '960px', top: '330px', width: '560px', 'margin-left': '-280px', opacity: '0', 'justify-content': 'center'}}, [
      h('span', {text: '9× WORSE LOSS'})
    ]);
    root.appendChild(badge);

    var phase2 = h('div', {style: {position: 'absolute', left: '140px', top: '250px', width: '1640px', opacity: '0'}});
    var p2head = h('div', {class: 'h3', style: {'text-align': 'center'}, text: '100-DAY SIDEWAYS STORM  ·  50 DAYS +10%  ·  50 DAYS -10%'});
    phase2.appendChild(p2head);
    var p2row = h('div', {class: 'row', style: {marginTop: '40px', 'justify-content': 'center', gap: '60px'}});
    var b1 = h('div', {class: 'card', style: {width: '700px', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', text: '1×  INDEX'}),
      h('div', {class: 'big green', style: {marginTop: '14px'}, text: '$6,050'}),
      h('div', {class: 'sub', style: {marginTop: '10px'}, text: '-39.5%'})
    ]);
    var b2 = h('div', {class: 'card redcard', style: {width: '700px', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', text: '3×  DAILY LEVERAGED ETF'}),
      h('div', {class: 'big red', style: {marginTop: '14px'}, text: '$89.55'}),
      h('div', {class: 'sub', style: {marginTop: '10px'}, text: '-99.1%'})
    ]);
    p2row.appendChild(b1); p2row.appendChild(b2);
    phase2.appendChild(p2row);
    root.appendChild(phase2);

    var tags = h('div', {class: 'row', style: {position: 'absolute', left: '0', top: '860px', width: '1920px', 'justify-content': 'center', gap: '26px', opacity: '0'}});
    ['MARGIN DEBT', 'ALL-IN STOCKS', 'VOLATILITY DRAG'].forEach(function (t) {
      tags.appendChild(h('div', {class: 'tag red', text: t}));
    });
    root.appendChild(tags);
    var hypo = h('div', {class: 'kicker', style: {position: 'absolute', left: '0', top: '960px', width: '1920px', 'text-align': 'center', opacity: '0'}, text: 'HYPOTHETICAL STRESS TEST  ·  NOT A FORECAST  ·  EXACT MATH'});
    root.appendChild(hypo);

    SC[10] = {
      root: root,
      update: function (lt, t) {
        var p1 = prog(lt, 4, 10);
        setOpacity(v1b, p1); setOpacity(l1b, p1);
        setOpacity(v2b, p1); setOpacity(l2b, p1);
        setOpacity(v1a, 1 - p1 * 0.9); setOpacity(l1a, 1 - p1 * 0.9);
        setOpacity(v2a, 1 - p1 * 0.9); setOpacity(l2a, 1 - p1 * 0.9);
        setOpacity(badge, prog(lt, 12, 14) * (1 - prog(lt, 20, 23)));
        var p2 = prog(lt, 23, 26);
        setOpacity(phase2, p2);
        setOpacity(c1, 1 - p2); setOpacity(c2, 1 - p2);
        setOpacity(tags, prog(lt, 30, 32));
        setOpacity(hypo, prog(lt, 31, 33));
        for (var sk = 0; sk < s10Rings.length; sk++) {
          setOpacity(s10Rings[sk], 0.12 + 0.34 * pulse(t, 3.2, sk * 0.5));
        }
      }
    };
  }

  /* ================================================================ S11 结语 */
  function buildS11() {
    var root = layer('s11');

    var coin = buildCoin(240);
    coin.style.position = 'absolute';
    coin.style.left = '140px';
    coin.style.top = '300px';
    setVar(coin.__coin, '--spin', '0deg');
    root.appendChild(coin);
    var dial = h('div', {class: 'card', style: {position: 'absolute', left: '110px', top: '590px', width: '300px', 'text-align': 'center'}}, [
      h('div', {class: 'kicker', style: {'font-size': '22px'}, text: 'DIAL LOCKED'}),
      h('div', {class: 'big green', style: {marginTop: '10px'}, text: '25%'})
    ]);
    root.appendChild(dial);

    var q = h('div', {style: {position: 'absolute', left: '480px', top: '280px', width: '900px'}});
    q.appendChild(h('div', {class: 'h2 white', text: 'Skip the average. Ask two questions:'}));
    q.appendChild(h('div', {class: 'card', style: {marginTop: '34px'}}, [
      h('div', {class: 'h3 green', text: '1.  HOW BIG IS THE BET?'}),
      h('div', {class: 'h3 green', style: {marginTop: '18px'}, text: '2.  WHAT HAPPENS TO ONE REAL TIMELINE?'}),
      h('div', {class: 'sub', style: {marginTop: '20px'}, text: 'Not the average of a hundred lives — the one you get.'})
    ]));
    root.appendChild(q);

    var teaser = h('div', {class: 'card goldcard', style: {position: 'absolute', left: '1440px', top: '300px', width: '400px'}}, [
      h('div', {class: 'kicker', style: {color: '#ffd166'}, text: 'NEXT EPISODE'}),
      h('div', {class: 'h3 white', style: {marginTop: '18px'}, text: '100% INVESTED vs. 20% CASH BUFFER'}),
      h('div', {class: 'sub', style: {marginTop: '16px'}, text: 'Who survives a crash?'})
    ]);
    root.appendChild(teaser);
    var s11Ring = lifeRing(root, 1440, 300, 400, 290, 'rgba(255,209,102,0.85)');
    var s11Halo = lifeHalo(root, 110, 300, 300, 300, 'rgba(0,255,157,0.22)');
    var end = h('div', {class: 'kicker', style: {position: 'absolute', left: '1440px', top: '640px', width: '400px', 'text-align': 'center'}, text: 'SEE YOU AT THE NEXT FLIP'});
    root.appendChild(end);

    SC[11] = {
      root: root,
      update: function (lt, t) {
        var p = prog(lt, 1, 2.5);
        setOpacity(q, p);
        setOpacity(teaser, prog(lt, 8, 10));
        setOpacity(end, prog(lt, 12, 14));
        setOpacity(dial, prog(lt, 4, 6));
        var p11 = pulse(t, 3.1, 2.2);
        setOpacity(s11Ring, 0.18 + 0.45 * p11);
        setOpacity(s11Halo, 0.12 + 0.22 * p11);
        setVar(coin.__coin, '--spin', (Math.sin(NOW * 0.9) * 7).toFixed(2) + 'deg');
      }
    };
  }

  /* ================================================================ 播放头 */
  /* 时间轴唯一真值 = audio/timeline.json（由 scripts/build_voiceover.py 生成）。
     start/end = 实际排期；authored_dur = 该幕动画的设计时长（画面里写死的秒数）。
     幕内动画按「设计进度」播放：lt = 局部进度 x authored_dur，
     所以重排时间轴（按旁白长度重新分配每幕时长）不会打乱画面节奏。 */
  var TIMELINE = [];
  var currentScene = -1;

  function applyFX(t) {
    /* S1 破产瞬间的屏震 + 红闪 */
    var shx = 0, shy = 0, flash = 0, border = 0;
    if (t >= 24 && t < 26.5) {
      var u = (t - 24) / 2.5;
      var amp = 22 * Math.pow(1 - u, 2);
      shx = Math.sin(t * 97) * amp;
      shy = Math.cos(t * 83) * amp * 0.6;
      flash = 0.75 * Math.pow(1 - u, 2.2);
      border = 0.9 * Math.pow(1 - u, 3);
    }
    setTransform(SHAKE, 'translate(' + shx.toFixed(2) + 'px,' + shy.toFixed(2) + 'px)');
    setOpacity(FLASH, flash);
    setOpacity(BORDER, border);
  }

  function setTime(t) {
    t = clamp(t, 0,  550);
    T = t;
    NOW = t;
    var id = 1;
    for (var i = 0; i < TIMELINE.length; i++) {
      if (t >= TIMELINE[i].start && t < TIMELINE[i].end) { id = TIMELINE[i].id; break; }
      if (t >= 550) id = 11;
    }
    if (id !== currentScene) {
      currentScene = id;
      for (var k = 1; k <= 11; k++) {
        if (SC[k]) setDisplay(SC[k].root, k === id);
      }
      setDisplay(ARENA.root, id === 4 || id === 5);
    }
    var meta = null;
    for (var j = 0; j < TIMELINE.length; j++) {
      if (TIMELINE[j].id === id) meta = TIMELINE[j];
    }
    var win = meta.end - meta.start;
    var local = clamp(t - meta.start, 0, win);
    var lt = win > 0 ? local / win * meta.authored_dur : 0;   /* 设计时间（秒） */
    if (SC[id]) SC[id].update(lt, t);
    /* S1 的屏震/红闪按 S1 的设计时间触发（原来写的是全局 24~26.5 s） */
    var s1 = TIMELINE[0];
    var s1win = s1.end - s1.start;
    applyFX(s1win > 0 ? clamp((t - s1.start) / s1win, 0, 1) * s1.authored_dur : 0);
    setStyle(PROG, 'width', ((t / 550) * 100).toFixed(3) + '%');
  }

  function boot(data, timeline) {
    D = data;
    TIMELINE = (timeline && timeline.scenes ? timeline.scenes : []).map(function (x) {
      return {id: x.id, start: x.start, end: x.end, authored_dur: x.authored_dur};
    });
    if (TIMELINE.length !== 11) {
      throw new Error('audio/timeline.json 场景数异常: ' + TIMELINE.length);
    }
    ROOT = document.getElementById('scenes');
    SHAKE = document.getElementById('shake');
    FLASH = document.getElementById('flash');
    BORDER = document.getElementById('bustBorder');
    PROG = document.getElementById('prog');
    buildArena();
    buildS1(); buildS2(); buildS3(); buildS4(); buildS5();
    buildS6(); buildS7(); buildS8(); buildS9(); buildS10(); buildS11();
    window.__setTime = setTime;
    window.__sceneAt = function (t) {
      for (var i = 0; i < TIMELINE.length; i++) {
        if (t >= TIMELINE[i].start && t < TIMELINE[i].end) return TIMELINE[i].id;
      }
      return 11;
    };
    setTime(0);
    window.__ready = true;
  }

  window.__bootEngine = boot;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { loadData(); });
  } else {
    loadData();
  }
  function loadData() {
    Promise.all([
      fetch('../data/sim_data.json', {cache: 'no-store'}).then(function (r) { return r.json(); }),
      fetch('../audio/timeline.json', {cache: 'no-store'}).then(function (r) { return r.json(); })
    ])
      .then(function (both) { boot(both[0], both[1]); })
      .catch(function (e) {
        document.body.innerHTML = '<pre style="color:#ff3355;font:20px monospace;padding:40px">DATA LOAD ERROR: ' + e + '</pre>';
        window.__ready = true;
        window.__dataError = String(e);
      });
  }
})();
