/* 今日の1回・結果を画像で保存（キュッポ工房のゲームに それぞれ 同じものを 入れる。ゲームの中だけで 完結：
 * ポータルやキットに たよらない・外部への通信なし。アプリにしても そのまま動く）
 *  KyuDaily.jstDate(ms?)        日本時間の日付 'YYYY-MM-DD'（端末の時刻帯に よらない）
 *  KyuDaily.hash(str)           文字列 → 32bit の数（FNV-1a。どの端末でも同じ）
 *  KyuDaily.rng(seed)           決まった並びの乱数（mulberry32。0〜1）
 *  KyuDaily.slot(key)           今日の1回の記録（localStorage[key] = {date, started, done, score, ...}）
 *      .today() 今日の記録か null ／ .start(extra) 始めた印（これで今日の1回は使ったことになる）／ .finish(obj) 結果
 *  KyuDaily.card(o)             結果の画像（canvas 720x960）。o = {game, mode, date, score, unit, lines[], lineMax, stars, starMax, rank:[大,小], newBest, theme, art(g,W,H)}
 *  KyuDaily.save(canvas, name, title, text)  共有できれば navigator.share（画像）、できなければ ダウンロード
 *  KyuDaily.drawMark(g, x, y, size)          キュッポのしるし（線だけで描く。画像ファイル不要） */
(function () {
  'use strict';
  var K = {};
  K.jstDate = function (now) {
    var d = new Date((now == null ? Date.now() : now) + 9 * 3600e3);
    return d.toISOString().slice(0, 10);
  };
  K.hash = function (s) {
    var h = 2166136261 >>> 0;
    s = String(s);
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
    return h >>> 0;
  };
  K.rng = function (seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  };
  K.slot = function (key) {
    function read() { try { var v = JSON.parse(localStorage.getItem(key) || 'null'); return v && typeof v === 'object' ? v : null; } catch (e) { return null; } }
    function write(v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) {} }
    return {
      today: function () { var r = read(); return r && r.date === K.jstDate() ? r : null; },
      start: function (extra) { var r = { date: K.jstDate(), started: true, done: false, score: 0 }; for (var k in extra || {}) r[k] = extra[k]; write(r); return r; },
      finish: function (obj) {
        var r = read() || {};
        if (r.date !== K.jstDate()) r = { date: K.jstDate(), started: true };
        if (r.done) return r; // 1日1回：記録は 最初の1回だけ
        r.done = true; for (var k in obj || {}) r[k] = obj[k]; write(r); return r;
      }
    };
  };

  /* ---------- キュッポのしるし（kyuppo.svg と同じ形を Path2D で） ---------- */
  K.drawMark = function (g, x, y, size) {
    if (typeof Path2D === 'undefined') return;
    g.save(); g.translate(x, y); g.scale(size / 120, size / 120);
    g.lineJoin = 'round'; g.lineCap = 'round';
    function P(d, fill, stroke, lw) { var p = new Path2D(d); if (fill) { g.fillStyle = fill; g.fill(p); } if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw || 3.2; g.stroke(p); } }
    function E(cx, cy, rx, ry, fill, stroke, lw, rot) { g.beginPath(); g.ellipse(cx, cy, rx, ry, rot || 0, 0, Math.PI * 2); if (fill) { g.fillStyle = fill; g.fill(); } if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw || 3.2; g.stroke(); } }
    var br = '#5a3e2b';
    P('M22 52 L18 12 L50 30Z', '#F2BE1E', br); P('M98 52 L102 12 L70 30Z', '#F2BE1E', br);
    P('M26 42 L24 21 L42 31Z', '#FFE9A6'); P('M94 42 L96 21 L78 31Z', '#FFE9A6');
    E(60, 66, 44, 44, '#F2BE1E', br); E(60, 74, 36, 31, '#FFFBF2', br); E(60, 31, 8, 8, '#fff', br);
    g.fillStyle = '#3a2a1e'; g.font = '900 11px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillText('1', 60, 35);
    g.globalAlpha = 0.5; E(33, 42, 8, 4.5, '#fff', null, 0, -38 * Math.PI / 180); g.globalAlpha = 0.55; E(60, 96, 30, 8, '#e9e2d4'); g.globalAlpha = 1;
    E(47, 73, 6.2, 7, '#2b1d14'); E(73, 73, 6.2, 7, '#2b1d14');
    E(49.2, 70.4, 2.7, 2.7, '#fff'); E(75.2, 70.4, 2.7, 2.7, '#fff'); E(45.3, 76.2, 1.1, 1.1, '#fff'); E(71.3, 76.2, 1.1, 1.1, '#fff');
    P('M58.2 81 L61.8 81 L60 83Z', '#F28BA0');
    P('M55 84 Q57.5 87 60 84 Q62.5 87 65 84', null, '#3a2a1e', 2.2);
    E(36, 82, 6.5, 4, '#F7A9B5'); E(84, 82, 6.5, 4, '#F7A9B5');
    P('M16 76 L31 78 M16 84 L31 83 M104 76 L89 78 M104 84 L89 83', null, br, 1.8);
    g.restore();
  };

  /* ---------- 結果の画像 ---------- */
  var JP = '"Hiragino Sans","Hiragino Maru Gothic ProN","Noto Sans JP","Noto Sans CJK JP","Yu Gothic",sans-serif';
  var NUM = '"DIN Alternate","Bahnschrift","Roboto Condensed","Helvetica Neue",Arial,sans-serif';
  function rr(g, x, y, w, h, r) { g.beginPath(); if (g.roundRect) g.roundRect(x, y, w, h, r); else g.rect(x, y, w, h); }
  function fitText(g, text, maxW, size, weight, family) {
    var s = size;
    do { g.font = weight + ' ' + s + 'px ' + family; if (g.measureText(text).width <= maxW) break; s -= 2; } while (s > 12);
  }
  K.card = function (o) {
    var th = Object.assign({ bg: '#FFF8E8', line: '#F1E4C6', ink: '#2B2118', sub: '#6B5A48', accent: '#F2BE1E', panel: '#FFFFFF' }, o.theme || {});
    var W = 720, H = 960, c = document.createElement('canvas');
    c.width = W; c.height = H;
    var g = c.getContext('2d');
    g.fillStyle = th.bg; g.fillRect(0, 0, W, H);
    g.strokeStyle = th.line; g.lineWidth = 3; g.beginPath();
    for (var yy = 0; yy < H; yy += 60) { g.moveTo(0, yy); g.lineTo(W, yy); }
    for (var xx = 0; xx < W; xx += 60) { g.moveTo(xx, 0); g.lineTo(xx, H); }
    g.stroke();
    if (o.art) { try { o.art(g, W, H); } catch (e) {} }
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.fillStyle = th.ink; fitText(g, o.game, W - 96, 64, 900, JP); g.fillText(o.game, 48, 118);
    g.fillStyle = th.sub; fitText(g, (o.mode ? o.mode + ' ' : '') + String(o.date || K.jstDate()).replace(/-/g, '/'), W - 96, 30, 700, JP);
    g.fillText((o.mode ? o.mode + ' ' : '') + String(o.date || K.jstDate()).replace(/-/g, '/'), 50, 172);
    var sc = String(o.score);
    g.fillStyle = th.ink; fitText(g, sc, W - 200, 170, 800, NUM); g.fillText(sc, 42, 350);
    var sw = g.measureText(sc).width;
    if (o.unit) { g.font = '800 40px ' + JP; g.fillText(o.unit, 52 + sw, 350); }
    var y = 430;
    if (o.starMax || o.rank) {
      g.fillStyle = th.panel; g.strokeStyle = th.ink; g.lineWidth = 4; rr(g, 48, y, 300, 96, 20); g.fill(); g.stroke();
      if (o.starMax) {
        g.font = '900 ' + (o.starMax > 3 ? 46 : 60) + 'px sans-serif';
        var on = '★★★★★'.slice(0, o.stars || 0), off = '★★★★★'.slice(0, o.starMax - (o.stars || 0));
        g.fillStyle = '#E8B400'; g.fillText(on, 70, y + 70);
        g.fillStyle = '#C8D3DA'; g.fillText(off, 70 + g.measureText(on).width, y + 70);
      } else {
        g.fillStyle = th.ink; g.font = '900 64px ' + NUM; g.fillText(String(o.rank[0]), 70, y + 71);
        if (o.rank[1]) { fitText(g, String(o.rank[1]), 190, 32, 800, JP); g.fillText(String(o.rank[1]), 140, y + 62); }
      }
      y += 122;
    }
    if (o.newBest) {
      g.fillStyle = '#F5C21B'; rr(g, 48, y, 300, 60, 30); g.fill();
      g.fillStyle = '#17151F'; g.font = '900 30px ' + JP; g.fillText('★ 自己ベスト更新', 74, y + 41);
      y += 86;
    }
    g.fillStyle = th.sub;
    (o.lines || []).slice(0, 5).forEach(function (ln, i) { fitText(g, String(ln), o.lineMax || W - 100, 28, 700, JP); g.fillText(String(ln), 50, y + 30 + i * 44); });
    // キュッポのしるし
    K.drawMark(g, 44, H - 170, 120);
    g.fillStyle = th.ink; g.font = '900 34px ' + JP; g.fillText('キュッポ工房', 176, H - 100);
    g.fillStyle = th.sub; g.font = '700 22px sans-serif'; g.fillText('KYUPPO WORKS', 178, H - 66);
    return c;
  };
  K.download = function (blob, name) {
    var a = document.createElement('a'), u = URL.createObjectURL(blob);
    a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(u); }, 4000);
  };
  K.save = function (c, name, title, text) {
    K.last = { canvas: c, name: name };
    return new Promise(function (res) {
      c.toBlob(function (blob) {
        if (!blob) { res('none'); return; }
        K.last.blob = blob;
        var file = null;
        try { file = new File([blob], name, { type: 'image/png' }); } catch (e) {}
        if (file && navigator.canShare && navigator.share && navigator.canShare({ files: [file] })) {
          navigator.share({ files: [file], title: title, text: text }).then(function () { res('share'); }, function (e) {
            if (e && e.name === 'AbortError') res('abort'); else { K.download(blob, name); res('download'); }
          });
        } else { K.download(blob, name); res('download'); }
      }, 'image/png');
    });
  };
  window.KyuDaily = K;
})();
