/* Draws the activity hills. One range of hills per year, January on the left.
   The height at any point is how many commits landed around that date, so the area of a
   hill is its share of the commits, and every light inside is one of them. */
(function () {
  var el = document.getElementById('chart'), src = document.getElementById('activity-data');
  if (!el || !src) return;
  var data = JSON.parse(src.textContent), out = document.getElementById('readout'), unit = document.getElementById('unit');
  var MONTHS = 'January February March April May June July August September October November December'.split(' ');
  var DAY = 864e5, NS = 'http://www.w3.org/2000/svg';
  var commits = data.commits.map(function (c) {
    var p = c.date.split('-').map(Number), start = Date.UTC(p[0], 0, 1);
    return { c: c, y: p[0], m: p[1] - 1, f: ((Date.UTC(p[0], p[1] - 1, p[2]) - start) / DAY + .5) / ((Date.UTC(p[0] + 1, 0, 1) - start) / DAY) };
  }).reverse(); // oldest first
  var y0 = commits[0].y, y1 = Math.max(commits[commits.length - 1].y, +data.generated.slice(0, 4));
  var lights = [], picked = -1, mark;

  function longDate(d) { var p = d.split('-'); return MONTHS[p[1] - 1] + ' ' + +p[2] + ', ' + p[0]; }
  function name(r) { return r.split('/')[1]; }
  function n1(n) { return Math.round(n * 10) / 10; }

  function draw() {
    var W = el.clientWidth, box = document.querySelector('.act-head').getBoundingClientRect();
    var L = box.left, R = box.right, small = W < 700, span = R - L;
    var sigma = Math.max(span / 365 * 8.5, 15), step = 2, N = Math.ceil(W / step) + 1, i, k;
    var years = [], maxD = 0;
    for (var y = y0; y <= y1; y++) {
      var list = commits.filter(function (c) { return c.y === y; }), d = new Float64Array(N);
      list.forEach(function (c) { c.x = L + c.f * span; for (i = 0; i < N; i++) { var u = (i * step - c.x) / sigma; if (u * u < 25) d[i] += Math.exp(-u * u / 2) / (sigma * 2.5066); } });
      for (i = 0; i < N; i++) maxD = Math.max(maxD, d[i]);
      years.push({ y: y, list: list, d: d });
    }
    // Pixels of hill per commit. If there are too many to tell apart, one light stands for several.
    var area = Math.min((small ? 150 : 200) / maxD, 420), per = Math.max(1, Math.ceil(46 / area));
    var pitch = Math.sqrt(area * per), s = Math.min(8, Math.max(4, pitch * .5));
    if (unit) unit.textContent = per === 1 ? 'one commit' : per + ' commits';

    years.forEach(function (Y) {
      Y.h = function (x) { var j = Math.max(0, Math.min(N - 1, Math.round(x / step))); return Y.d[j] * area; };
      // Spread the lights evenly under the curve, in date order from left to right.
      var total = 0, cum = [], a = 0; for (i = 0; i < N; i++) { total += Y.d[i]; cum[i] = total; }
      Y.pts = [];
      for (k = 0; k < Y.list.length; k += per) {
        var t = (k + Math.min(per, Y.list.length - k) / 2) / Y.list.length * total; while (a < N - 1 && cum[a] < t) a++;
        Y.pts.push({ x0: Y.list[k].x, x: Math.max(Y.list[k].x - 24, Math.min(Y.list[k].x + 24, a * step)), y: ((k / per + 1) * .618034 % 1) * Y.h(a * step), c: Y.list[k].c });
      }
      var lo = s / 2 + 1.5, reach = Math.max(span / 365 * 7, 14), gap = Math.min(pitch * .9, s * 2.1);
      for (var it = 0; it < 160; it++) {
        for (i = 0; i < Y.pts.length; i++) for (k = i + 1; k < Y.pts.length; k++) {
          var p = Y.pts[i], q = Y.pts[k], dx = q.x - p.x; if (dx > gap || dx < -gap) continue;
          var dy = q.y - p.y, r = Math.sqrt(dx * dx + dy * dy) || .01; if (r >= gap) continue;
          var f = (gap - r) / r * .25; if (r < .1) { dx = .1; } p.x -= dx * f; q.x += dx * f; p.y -= dy * f; q.y += dy * f;
        }
        Y.pts.forEach(function (p, i) { var far = reach * (.7 + .3 * (i * .618034 % 1)); p.x = Math.max(L + s / 2, p.x0 - far, Math.min(R - s / 2, p.x0 + far, p.x)); p.y = Math.max(lo, Math.min(Math.max(lo, Y.h(p.x) - s / 2 - 3), p.y)); });
      }
      // What to write on the ground under this year's hills.
      var words = Y.list.length ? Y.list.length + (Y.list.length === 1 ? ' commit' : ' commits') : 'nothing public';
      Y.notes = [{ x: L, w: 46 + words.length * 7.6, a: 'start', year: Y.y, t: words }];
      var byM = {}; Y.list.forEach(function (c) { (byM[c.m] = byM[c.m] || []).push(c); });
      Object.keys(byM).sort(function (a, b) { return byM[b].length - byM[a].length; }).slice(0, 2).forEach(function (m) {
        var g = byM[m]; if (g.length < 5) return;
        var rep = {}; g.forEach(function (c) { rep[c.c.repo] = (rep[c.c.repo] || 0) + 1; });
        var top = Object.keys(rep).sort(function (a, b) { return rep[b] - rep[a]; })[0];
        var t = g.length + ' in ' + MONTHS[m]; if (!small && rep[top] * 2 > g.length) t += rep[top] === g.length ? ', all in ' + name(top) : ', ' + rep[top] + ' of them in ' + name(top);
        var w = t.length * 7.7, c = g.reduce(function (s, c) { return s + c.x; }, 0) / g.length, x = Math.max(L, Math.min(R - w, c - w / 2));
        if (Y.notes.every(function (o) { return x > o.x + o.w + 18 || x + w + 18 < o.x; })) Y.notes.push({ x: x, w: w, t: t });
      });
    });

    // Stack the years back to front, far enough apart that no hill hides a light or a label behind it.
    var sway = function (x) { return Math.sin(x / W * 5.2 + .6) * (small ? 3 : 6); };
    years[years.length - 1].b = 0;
    for (i = years.length - 2; i >= 0; i--) {
      var B = years[i], b = years[i + 1].b - (small ? 40 : 46);
      for (k = i + 1; k < years.length; k++) {
        var F = years[k];
        B.pts.forEach(function (p) { for (var x = p.x - 10; x <= p.x + 10; x += 5) b = Math.min(b, F.b - F.h(x) - 10); });
        B.notes.forEach(function (o) {
          for (var x = o.x - 6; x <= o.x + o.w + 6; x += 5) b = Math.min(b, F.b - F.h(x) - 36);
          if (k === years.length - 1) { var z = F.pts[F.pts.length - 1]; if (z && z.x > o.x - 16 && z.x < o.x + o.w + 16) b = Math.min(b, F.b - z.y - s - 58); } // room for the bell
        });
      }
      B.b = b;
    }
    var top0 = 0; years.forEach(function (Y) { for (i = 0; i < N; i++) top0 = Math.min(top0, Y.b - Y.d[i] * area); });
    var shift = -top0 + (small ? 40 : 56), H = shift + 74, last = years.length - 1;
    var g = '', cx = L + span * .74, rr = small ? 34 : 58, dy = years[0].b + shift;
    g += '<circle class="halo" cx="' + cx + '" cy="' + (dy - rr * .7) + '" r="' + rr * 1.3 + '"/><circle class="disc" cx="' + cx + '" cy="' + (dy - rr * .7) + '" r="' + rr + '"/>';
    lights = [];
    years.forEach(function (Y, i) {
      var base = Y.b + shift, line = '', x;
      for (k = 0; k < N; k++) { x = k * step; line += (k ? 'L' : 'M') + x + ' ' + n1(base + sway(x) - 3 - Y.d[k] * area); }
      var mix = last ? Math.round(i / last * 100) : 100;
      var tone = 'color-mix(in oklab,var(--land-near) ' + mix + '%,var(--land-far))', hi = 0; for (k = 0; k < N; k++) hi = Math.max(hi, Y.d[k] * area);
      if (i < last) g += '<linearGradient id="land' + i + '" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="' + n1(base - Math.max(hi, 40)) + '" y2="' + n1(base + 14) + '"><stop offset="0" style="stop-color:color-mix(in oklab,' + tone + ' 80%,var(--sky-2))"/><stop offset="1" style="stop-color:' + tone + '"/></linearGradient>';
      g += '<path style="fill:' + (i < last ? 'url(#land' + i + ')' : tone) + '" d="' + line + 'V' + H + 'H0Z"/>';
      if (i < last) g += '<path class="crest" d="' + line + '"/>';
      var d = '';
      Y.pts.forEach(function (p) {
        var px = p.x, py = base + sway(p.x) - p.y; lights.push({ x: px, y: py, c: p.c });
        d += 'M' + n1(px - s / 2) + ' ' + n1(py - s * .42) + 'h' + n1(s) + 'v' + n1(s * .66) + 'h-' + n1(s) + 'zM' + n1(px - s * .28) + ' ' + n1(py + s * .36) + 'h' + n1(s * .56) + 'v' + n1(s * .16) + 'h-' + n1(s * .56) + 'z';
      });
      g += '<path class="lt" d="' + d + '"/>';
      Y.notes.forEach(function (o) {
        var ty = n1(base + sway(o.x + o.w / 2) + 22);
        g += '<text class="on-land" x="' + n1(o.x) + '" y="' + ty + '">' + (o.year ? '<tspan class="b">' + o.year + '</tspan><tspan dx="9">' + o.t + '</tspan>' : o.t) + '</text>';
      });
    });
    MONTHS.forEach(function (m, i) {
      var x = n1(L + span * (i + .5) / 12); g += '<text class="on-land" text-anchor="middle" opacity=".82" x="' + x + '" y="' + (H - 10) + '">' + (small ? m[0] : m.slice(0, 3)) + '</text>';
    });
    g += '<g class="mark"><circle class="ring" r="' + (s * .95 + 2) + '"/><g transform="translate(-9 ' + n1(-s - 27) + ') scale(.56)"><path class="bl-loop" d="M10 13a6.500 6.500 0 1 1 12 0l-3 .5a3.600 3.600 0 1 0-6 0Z"/><circle class="bl-body" cx="16" cy="25" r="13.500"/><path class="bl-lo" d="M2.800 27.500a13.500 13.500 0 0 0 26.400 0c-7 3.500-19 3.500-26.400 0Z"/><path class="bl-slot" d="M14.500 29h3l.4 5.500a2.200 2.200 0 1 1-3.800 0Z"/></g></g>';
    var old = el.querySelector('svg'), svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + Math.round(H)); svg.setAttribute('height', Math.round(H)); svg.setAttribute('aria-hidden', 'true');
    svg.innerHTML = g; if (old) old.remove(); el.appendChild(svg); mark = svg.querySelector('.mark');
    place(picked < 0 || picked >= lights.length ? lights.length - 1 : picked);
  }

  function place(i) { var l = lights[i]; mark.style.transform = 'translate(' + n1(l.x) + 'px,' + n1(l.y) + 'px)'; }
  function pick(i) {
    if (i === picked) return; picked = i; place(i);
    var c = lights[i].c, a = document.createElement('a'), p = document.createElement('span');
    a.href = 'https://github.com/' + c.repo + '/commit/' + c.sha; a.textContent = c.message;
    p.className = 'soft'; p.textContent = name(c.repo) + ', ' + longDate(c.date);
    out.textContent = ''; out.append(a, document.createElement('br'), p);
  }
  function near(e) {
    var b = el.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top, best = -1, bd = 34 * 34;
    lights.forEach(function (l, i) { var d = (l.x - x) * (l.x - x) + (l.y - y) * (l.y - y); if (d < bd) { bd = d; best = i; } });
    if (best >= 0) pick(best);
  }
  // A click holds the light, so the mouse can cross the others on its way down to the link.
  var held = false;
  el.addEventListener('pointermove', function (e) { if (!held) near(e); });
  el.addEventListener('pointerdown', function (e) { near(e); held = true; });
  el.addEventListener('pointerleave', function () { held = false; });
  el.addEventListener('keydown', function (e) {
    var at = picked < 0 ? lights.length - 1 : picked, to = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: lights.length - 1 }[e.key];
    if (to === undefined) return; e.preventDefault(); pick(Math.max(0, Math.min(lights.length - 1, to)));
  });
  var lastW = 0, wait;
  function fit() { if (el.clientWidth !== lastW) { lastW = el.clientWidth; draw(); } }
  fit(); addEventListener('resize', function () { clearTimeout(wait); wait = setTimeout(fit, 120); });
})();
