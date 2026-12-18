#!/usr/bin/env python3
"""
Usage:  python apply_patch.py portfolio.html
Makes a backup (portfolio.html.bak) and then:
  1. replaces the "SY" loader with the Thor vs Doomsday loader
  2. adds visitor device / IP / network info on the hero monitor
"""
import re, sys, shutil, pathlib

path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "portfolio.html")
html = path.read_text(encoding="utf-8")
shutil.copyfile(path, str(path) + ".bak")

LOADER_JS = r'''/* =====================================================================
   Intro loader: THOR vs DOOMSDAY (GSAP timeline + canvas, all drawn in code)
   Thor stands left, Doomsday right. The fight runs in real time (1x speed):
   Thor's hammer hits Doomsday, Doomsday hits back, and the loading
   percentage drains Doomsday's health bar. When the site is really ready
   (fonts + page load) Thor lands the final strike, Doomsday breaks apart,
   "LOADING COMPLETE" shows and the site opens with a flash.
   If the site is slow, the fight just keeps going; it never reveals early.
   ===================================================================== */
(function () {
  'use strict';
  var root = document.documentElement;
  var L = document.getElementById('loader');
  if (!L) { root.classList.remove('is-loading'); return; }
  var g = window.gsap;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function $(id) { return document.getElementById(id); }
  function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  /* ---------- real readiness ---------- */
  var FACES = ['300 1em Inter', '400 1em Inter', '500 1em Inter', '500 1em Manrope', '600 1em Manrope', '700 1em Manrope', '800 1em Manrope'];
  var fontsReady = (document.fonts && document.fonts.load)
    ? Promise.race([Promise.all(FACES.map(function (f) { return document.fonts.load(f, 'SHUBHAMYADAV').catch(function () {}); })), sleep(4000)])
    : Promise.resolve();
  var pageLoaded = new Promise(function (res) {
    if (document.readyState === 'complete') res(); else window.addEventListener('load', function () { res(); }, { once: true });
  });
  var isReady = false;
  var ready = Promise.race([Promise.all([fontsReady, pageLoaded]), sleep(9000)]).then(function () { isReady = true; });

  var INERT = 'header.nav, .mobile-menu, main, footer, #shubhaiLauncher, #shubhaiPanel, #toTop';
  function setInert(on) { Array.prototype.forEach.call(document.querySelectorAll(INERT), function (el) { el.inert = on; }); }
  var ended = false;
  function end() {
    if (ended) return; ended = true;
    if (g) g.ticker.remove(draw);
    window.removeEventListener('resize', resize);
    document.removeEventListener('keydown', onKey);
    root.classList.remove('is-loading', 'ld-intro');
    setInert(false);
    if (g) g.set(['main', 'header.nav', 'footer'], { clearProps: 'all' });
    if (L.parentNode) L.parentNode.removeChild(L);
    try { window.dispatchEvent(new Event('loader:done')); } catch (e) {}
  }

  if (!g || reduce) {
    L.classList.add('ld-live'); setInert(true);
    ready.then(function () {
      root.classList.remove('is-loading'); setInert(false);
      if (g) g.to(L, { opacity: 0, duration: .35, onComplete: end });
      else { L.style.transition = 'opacity .35s'; L.style.opacity = '0'; setTimeout(end, 380); }
    });
    return;
  }

  L.classList.add('ld-live'); root.classList.add('ld-intro'); setInert(true);
  var ui = $('ldUi'), cv = $('ldCanvas'), ctx = cv.getContext('2d');
  var brand = $('ldBrand'), sub = $('ldSub'), st1 = $('ldSt1'), st2 = $('ldSt2'), meter = $('ldMeter');
  var numEl = $('ldNum'), barEl = $('ldBar'), liveEl = $('ldLive'), skipBtn = $('ldSkip');

  /* brand letters */
  var chars = [];
  (function () {
    var txt = brand.getAttribute('data-t');
    for (var i = 0; i < txt.length; i++) {
      var s = document.createElement('span');
      if (txt.charAt(i) === ' ') s.className = 'sp'; else { s.className = 'ch'; s.textContent = txt.charAt(i); chars.push(s); }
      brand.appendChild(s);
    }
  })();

  /* ---------- helpers ---------- */
  function cl(x, a, b) { return x < a ? a : x > b ? b : x; }
  function sstep(a, b, x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function rnd() { return Math.random(); }
  function setSt(el, t) { if (el && el.lastChild) el.lastChild.nodeValue = t; }

  /* ---------- state ---------- */
  var CYC = 1.6;                       /* one full exchange of blows, seconds (real time, 1x) */
  var S = { intro: 0, burst: 0, dark: 0, flash: 0, shake: 0, lag: 1 };
  var fin = { on: false, a: 0, charge: 0, slam: 0, dis: 0, kb: 0, u0: 0 };
  var P = { v: 0, fin: false };
  var fightT = 0, lastU = 0, curU = 0, time = 0, started = false, curSt = '', lastAnn = -1;
  var sparks = [], waves = [], embers = [], bld = [], strips = [], trail = [];
  var W = 0, H = 0, cx = 0, gy = 0, hy = 0, s = 1, barY = 130, xT0 = 0, xD0 = 0, xTf = 0, xDf = 0, lastXT = 0, lastXD = 0;
  var patt = null, gridGrad = null;
  for (var si = 0; si < 26; si++) strips.push({ x: rnd() * 2 - 1, a: rnd() });

  /* ---------- layout ---------- */
  function resize() {
    var dpr = Math.min(window.devicePixelRatio || 1, W && W < 700 ? 1.5 : 2);
    W = cv.clientWidth; H = cv.clientHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    cx = W / 2;
    barY = Math.max(124, H * .17);
    gy = H - Math.max(150, H * .22);
    s = cl(Math.min(W / (W < 700 ? 700 : 820), (gy - barY - 34) / 300), .4, 1.45);
    hy = gy - 46 * s;
    var G = 225 * s;
    xTf = cx - G / 2; xDf = cx + G / 2;
    xT0 = Math.min(W * .18, xTf - 60 * s);
    xD0 = Math.max(W * .82, xDf + 60 * s);
    embers = [];
    var n = W < 700 ? 40 : 70, i;
    for (i = 0; i < n; i++) embers.push({ x: rnd() * W, y: rnd() * H, v: 10 + rnd() * 30, z: .4 + rnd() * .6, ph: rnd() * 6.28 });
    bld = []; var bx = -20;
    while (bx < W + 20) { var bw = (26 + rnd() * 46) * s; bld.push({ x: bx, w: bw, h: (30 + rnd() * 120) * s }); bx += bw + rnd() * 6 * s; }
    var pc = document.createElement('canvas'); pc.width = 4; pc.height = 4;
    var pctx = pc.getContext('2d'); if (pctx) { pctx.fillStyle = 'rgba(130,200,255,.06)'; pctx.fillRect(0, 0, 4, 1); patt = ctx.createPattern(pc, 'repeat'); }
    gridGrad = ctx.createLinearGradient(0, 0, W, 0);
    gridGrad.addColorStop(0, 'rgb(90,170,255)'); gridGrad.addColorStop(.5, 'rgb(190,200,255)'); gridGrad.addColorStop(1, 'rgb(255,80,60)');
  }
  window.addEventListener('resize', resize);
  resize();

  /* ---------- drawing primitives ---------- */
  function chain(pts, w, edge, fill) {
    ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (var i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.strokeStyle = edge; ctx.lineWidth = w + 3; ctx.stroke();
    ctx.strokeStyle = fill; ctx.lineWidth = w; ctx.stroke();
  }
  function poly(pts, fill, edge, lw) {
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (var i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (edge) { ctx.strokeStyle = edge; ctx.lineWidth = lw || 1.5; ctx.stroke(); }
  }
  function circle(x, y, r, fill, edge, lw) {
    ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (edge) { ctx.strokeStyle = edge; ctx.lineWidth = lw || 1.5; ctx.stroke(); }
  }
  function bolt(x1, y1, x2, y2, jit, w, al, col) {
    var n = 9, i, pts = [[x1, y1]];
    for (i = 1; i < n; i++) { var t = i / n; pts.push([lerp(x1, x2, t) + (rnd() - .5) * jit, lerp(y1, y2, t) + (rnd() - .5) * jit * .35]); }
    pts.push([x2, y2]);
    function path() { ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (var k = 1; k < pts.length; k++) ctx.lineTo(pts[k][0], pts[k][1]); }
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.globalAlpha = al * .35; ctx.strokeStyle = col; ctx.lineWidth = w * 4; path(); ctx.stroke();
    ctx.globalAlpha = al; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = w; path(); ctx.stroke();
    ctx.restore();
  }

  /* ---------- THOR (faces right) ---------- */
  function drawThor(x, y, sc, p) {
    var E = p.hit > .15 ? '#ffffff' : '#6fd2ff', F = '#0b1322', st = p.stride;
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc); ctx.lineJoin = 'round';
    var hip = [0, -92], f1 = [-16 - st * 16, 0], f2 = [18 + st * 16, 0];
    chain([hip, [(hip[0] + f1[0]) / 2 + 6, -46], f1], 17, E, F);
    chain([hip, [(hip[0] + f2[0]) / 2 + 8, -46], f2], 17, E, F);
    ctx.fillStyle = '#c9a24a';
    ctx.beginPath(); ctx.ellipse(f1[0] + 5, -3, 12, 6, 0, 0, 6.2832); ctx.fill();
    ctx.beginPath(); ctx.ellipse(f2[0] + 5, -3, 12, 6, 0, 0, 6.2832); ctx.fill();
    ctx.translate(0, -92); ctx.rotate(p.lean);
    /* cape */
    var fl = Math.sin(time * 9) * 6, bk = p.back;
    ctx.fillStyle = 'rgba(210,55,70,.92)'; ctx.strokeStyle = '#ff9a9a'; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(-8, -70); ctx.quadraticCurveTo(-34 - bk * 26 + fl, -40, -50 - bk * 40 + fl * 1.5, 2 + fl * .5); ctx.lineTo(-12, -2); ctx.closePath(); ctx.fill(); ctx.stroke();
    /* back arm */
    var sw = Math.sin(time * 5) * 2 + st * 8;
    chain([[-24, -62], [-33, -42], [-36 + sw, -24]], 12, E, F);
    circle(-36 + sw, -22, 7, F, E, 1.6);
    /* torso */
    poly([[-21, 0], [21, 0], [33, -70], [-33, -70]], F, E, 2);
    ctx.fillStyle = '#c9a24a'; ctx.fillRect(-21, -6, 42, 5);
    ctx.shadowColor = '#6fd2ff'; ctx.shadowBlur = 8;
    poly([[3, -60], [-7, -38], [0, -38], [-4, -22], [9, -46], [1, -46], [6, -60]], '#6fd2ff', null);
    ctx.shadowBlur = 0;
    /* head, hair, helmet wing */
    ctx.strokeStyle = '#ffd36b'; ctx.lineWidth = 5; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(-4, -96); ctx.quadraticCurveTo(-24 + fl, -92, -28 + fl, -76); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-2, -88); ctx.quadraticCurveTo(-18 + fl, -84, -20 + fl, -68); ctx.stroke();
    circle(4, -86, 13, '#c99a74', E, 2);
    poly([[0, -96], [-4, -118], [12, -98]], '#dfe6ef', E, 1.2);
    ctx.shadowColor = '#9fe3ff'; ctx.shadowBlur = 8; ctx.fillStyle = '#ccf2ff'; ctx.fillRect(8, -89, 6, 2.6); ctx.shadowBlur = 0;
    /* front arm + Mjolnir */
    var ang = p.h - p.lean, sh = [26, -62], Lr = 62;
    var hd = [sh[0] + Math.cos(ang) * Lr, sh[1] + Math.sin(ang) * Lr];
    var el = [(sh[0] + hd[0]) / 2 - Math.sin(ang) * 9, (sh[1] + hd[1]) / 2 + Math.cos(ang) * 9];
    chain([sh, el, hd], 13, E, F);
    ctx.save(); ctx.translate(hd[0], hd[1]); ctx.rotate(ang);
    ctx.fillStyle = '#8f9db0'; ctx.fillRect(-12, -2.5, 62, 5);
    ctx.shadowColor = '#9fe3ff'; ctx.shadowBlur = 8 + p.glow * 26;
    ctx.fillStyle = '#4a5a72'; ctx.strokeStyle = p.glow > .1 ? '#ffffff' : '#bfe8ff'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.rect(46, -17, 32, 34); ctx.fill(); ctx.stroke();
    ctx.shadowBlur = 0; ctx.fillStyle = '#6fd2ff'; ctx.fillRect(58, -17, 4, 34);
    ctx.restore();
    var loc = [hd[0] + Math.cos(ang) * 62, hd[1] + Math.sin(ang) * 62], cL = Math.cos(p.lean), sL = Math.sin(p.lean);
    p.hx = x + (loc[0] * cL - loc[1] * sL) * sc; p.hy = y + (-92 + loc[0] * sL + loc[1] * cL) * sc;
    ctx.restore();
  }

  /* ---------- DOOMSDAY (drawn facing right, mirrored to face left) ---------- */
  function drawDoom(x, y, sc, p) {
    var E = p.hit > .15 ? '#ffffff' : '#ff4d3a', F = '#14161d', B = '#d9dde3', k = sc * 1.45, st = p.stride;
    ctx.save(); ctx.translate(x, y); ctx.scale(-k, k); ctx.lineJoin = 'round';
    var hip = [0, -80], f1 = [-20 - st * 14, 0], f2 = [22 + st * 14, 0];
    chain([hip, [(hip[0] + f1[0]) / 2 + 8, -42], f1], 26, E, F);
    chain([hip, [(hip[0] + f2[0]) / 2 + 10, -42], f2], 26, E, F);
    poly([[(hip[0] + f1[0]) / 2 + 10, -52], [(hip[0] + f1[0]) / 2 + 26, -42], [(hip[0] + f1[0]) / 2 + 10, -34]], B, null);
    poly([[(hip[0] + f2[0]) / 2 + 12, -52], [(hip[0] + f2[0]) / 2 + 28, -42], [(hip[0] + f2[0]) / 2 + 12, -34]], B, null);
    ctx.fillStyle = F; ctx.strokeStyle = E; ctx.lineWidth = 2;
    ctx.fillRect(f1[0] - 6, -8, 30, 8); ctx.strokeRect(f1[0] - 6, -8, 30, 8);
    ctx.fillRect(f2[0] - 6, -8, 30, 8); ctx.strokeRect(f2[0] - 6, -8, 30, 8);
    ctx.translate(0, -80); ctx.rotate(p.lean);
    /* back arm */
    var sw = Math.sin(time * 4) * 3 + st * 6;
    chain([[-42, -72], [-54, -44], [-52 + sw, -20]], 22, E, F);
    circle(-52 + sw, -18, 13, B, E, 2);
    /* torso */
    poly([[-28, 0], [28, 0], [50, -48], [42, -88], [-42, -88], [-50, -48]], F, E, 2.2);
    ctx.strokeStyle = '#8a2a22'; ctx.lineWidth = 2; ctx.beginPath();
    ctx.moveTo(-32, -60); ctx.lineTo(32, -60); ctx.moveTo(-24, -34); ctx.lineTo(24, -34); ctx.moveTo(0, -86); ctx.lineTo(0, -4); ctx.stroke();
    poly([[-50, -48], [-78, -58], [-48, -72]], B, null);
    poly([[-44, -86], [-66, -112], [-30, -92]], B, null);
    poly([[34, -90], [46, -122], [54, -84]], B, null);
    /* head */
    poly([[-6, -108], [-16, -134], [2, -110]], B, null);
    poly([[2, -110], [8, -140], [16, -108]], B, null);
    poly([[14, -108], [26, -128], [24, -102]], B, null);
    circle(8, -100, 13, '#9aa0a8', E, 2);
    ctx.shadowColor = '#ff2a1a'; ctx.shadowBlur = 10; ctx.fillStyle = '#ff3b2a'; ctx.fillRect(10, -104, 7, 3.4); ctx.shadowBlur = 0;
    ctx.fillStyle = '#2a2d35'; ctx.fillRect(9, -95, 10, 3);
    /* front arm */
    var ang = p.dAng - p.lean, sh = [44, -72], Lr = 84;
    var hd = [sh[0] + Math.cos(ang) * Lr, sh[1] + Math.sin(ang) * Lr];
    var el = [(sh[0] + hd[0]) / 2 - Math.sin(ang) * 12, (sh[1] + hd[1]) / 2 + Math.cos(ang) * 12];
    chain([sh, el, hd], 24, E, F);
    poly([[el[0] - 7, el[1] - 8], [el[0] + 2, el[1] - 36], [el[0] + 10, el[1] - 6]], B, null);
    circle(hd[0], hd[1], 15, B, E, 2);
    ctx.restore();
  }
  function drawDoomFx(x, y, sc, p, dis) {
    if (dis <= .001) { drawDoom(x, y, sc, p); return; }
    var top = y - 300 * sc, hgt = 312 * sc, n = strips.length, sh = hgt / n, i;
    for (i = 0; i < n; i++) {
      ctx.save(); ctx.beginPath(); ctx.rect(0, top + i * sh, W, sh + .8); ctx.clip();
      ctx.globalAlpha = Math.max(0, 1 - Math.pow(dis, 1.4) * (.75 + strips[i].a * .5));
      ctx.translate((strips[i].x * .6 + .4) * dis * 120 * sc + dis * dis * 90 * sc, 0);
      drawDoom(x, y, sc, p);
      ctx.restore();
    }
  }

  /* ---------- pose of one exchange of blows (u = 0..1) ---------- */
  function pulse(u, a, b) { return u < a ? 0 : 1 - cl((u - a) / (b - a), 0, 1); }
  function poseAt(u) {
    var q = {}, h, d, t;
    q.c = sstep(0, .34, u) * (1 - sstep(.8, 1, u));
    if (u < .2) h = lerp(-.7, -2.6, sstep(0, .2, u));
    else if (u < .38) { t = (u - .2) / .18; h = lerp(-2.6, .35, t * t); }
    else if (u < .5) h = .35;
    else if (u < .7) h = lerp(.35, -.7, sstep(.5, .7, u));
    else h = -.7;
    q.h = h;
    q.tl = .14 * sstep(.2, .38, u) * (1 - sstep(.5, .7, u)) - .14 * pulse(u, .72, .9);
    if (u < .38) d = -.9;
    else if (u < .55) d = lerp(-.9, -1.2, sstep(.38, .5, u));
    else if (u < .7) d = lerp(-1.2, -2.5, sstep(.55, .7, u));
    else if (u < .76) { t = (u - .7) / .06; d = lerp(-2.5, .3, t * t); }
    else if (u < .88) d = .3;
    else d = lerp(.3, -.9, sstep(.88, 1, u));
    q.da = d;
    q.dl = -.16 * pulse(u, .38, .55) + .15 * sstep(.7, .76, u) * (1 - sstep(.8, .95, u));
    q.kD = sstep(.38, .46, u) * (1 - sstep(.5, .62, u)) * 34;
    q.kT = sstep(.72, .78, u) * (1 - sstep(.8, .95, u)) * 34;
    q.hitD = pulse(u, .38, .5); q.hitT = pulse(u, .72, .84);
    return q;
  }

  /* ---------- effects ---------- */
  function impact(x, yy, col, big) {
    var n = big ? 90 : 34, i;
    for (i = 0; i < n; i++) {
      var a = rnd() * 6.283, sp = (80 + rnd() * 320) * (big ? 1.6 : 1) * s;
      sparks.push({ x: x, y: yy, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 80 * s, l: 1, d: .8 + rnd() * .9, c: (big && i % 2) ? '#ffffff' : col, sz: 1 + rnd() * 2, g: 1 });
    }
    waves.push({ x: x, y: gy, r: 10 * s, m: (big ? 520 : 240) * s, a: 1, col: col });
    S.shake = Math.max(S.shake, big ? 18 : 9); S.flash = big ? 1 : .5;
  }
  function hitPoint() { return [(lastXT + lastXD) / 2, gy - 125 * s]; }

  function slantPath(x0, w, y, h) { var sl = 8; ctx.beginPath(); ctx.moveTo(x0 + sl, y); ctx.lineTo(x0 + w, y); ctx.lineTo(x0 + w - sl, y + h); ctx.lineTo(x0, y + h); ctx.closePath(); }
  function hbar(x0, w, y, h, frac, lag, right, c1, c2) {
    ctx.fillStyle = 'rgba(8,14,26,.85)'; slantPath(x0, w, y, h); ctx.fill();
    if (lag > frac) { var lw = w * lag; ctx.fillStyle = 'rgba(255,255,255,.55)'; slantPath(right ? x0 + w - lw : x0, lw, y, h); ctx.fill(); }
    var fw = Math.max(0, w * frac);
    if (fw > 1) {
      var gr = ctx.createLinearGradient(x0, 0, x0 + w, 0); gr.addColorStop(0, c1); gr.addColorStop(1, c2);
      ctx.fillStyle = gr; slantPath(right ? x0 + w - fw : x0, fw, y, h); ctx.fill();
    }
    ctx.strokeStyle = 'rgba(180,220,255,.55)'; ctx.lineWidth = 1; slantPath(x0, w, y, h); ctx.stroke();
  }
  function drawHUD(dt) {
    var bw = Math.min(W * .38, 360), m = Math.max(20, W * .05), hh = 10, y = barY;
    S.lag += ((1 - P.v) - S.lag) * Math.min(1, dt * 3);
    ctx.font = '700 11px Manrope,Inter,sans-serif'; ctx.textBaseline = 'bottom';
    if ('letterSpacing' in ctx) ctx.letterSpacing = '3px';
    ctx.fillStyle = '#9fe3ff'; ctx.textAlign = 'left'; ctx.fillText('THOR', m, y - 6);
    ctx.fillStyle = '#ff8a7a'; ctx.textAlign = 'right'; ctx.fillText('DOOMSDAY', W - m, y - 6);
    if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
    hbar(m, bw, y, hh, 1 - .18 * P.v, 0, false, '#3d7bff', '#8fe6ff');
    hbar(W - m - bw, bw, y, hh, Math.max(0, 1 - P.v), Math.max(0, S.lag), true, '#ff7a3a', '#ff2a2a');
    ctx.font = '800 13px Manrope,Inter,sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(255,255,255,.85)'; ctx.fillText('VS', cx, y + hh / 2);
  }
  function drawBurst() {
    var b = S.burst; if (b <= .001) return;
    var big = Math.max(W, H), al = b < .3 ? b / .3 : 1 - (b - .3) / .7;
    ctx.globalCompositeOperation = 'lighter';
    var rr = Math.max(8, b * big * 1.25), gr = ctx.createRadialGradient(cx, gy - 120 * s, 0, cx, gy - 120 * s, rr);
    gr.addColorStop(0, 'rgba(255,255,255,' + al + ')'); gr.addColorStop(.22, 'rgba(170,230,255,' + (al * .85) + ')'); gr.addColorStop(.6, 'rgba(50,140,255,' + (al * .35) + ')'); gr.addColorStop(1, 'rgba(10,60,200,0)');
    ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = 'source-over';
  }

  /* ---------- main frame ---------- */
  function draw(tm, dms) {
    var dt = Math.min(.05, (dms || 16) / 1000), i, q, u = 0;
    time = tm;
    if (!fin.on) {
      if (S.intro > .85) fightT += dt;
      u = (fightT % CYC) / CYC; curU = u;
    } else u = fin.u0;
    q = poseAt(u);
    if (!fin.on && S.intro > .85) {
      if (lastU < .38 && u >= .38) { var hp = hitPoint(); impact(hp[0], hp[1], '#9fe3ff', false); }
      if (lastU < .72 && u >= .72) { var hq = hitPoint(); impact(hq[0], hq[1], '#ff6a4a', false); }
    }
    lastU = u;
    var c = q.c, kT = q.kT, kD = q.kD, h = q.h, tl = q.tl, da = q.da, dl = q.dl, hitT = q.hitT, hitD = q.hitD, glow = 0, dis = 0;
    if (fin.on) {
      c = lerp(q.c, 1, fin.a); h = lerp(lerp(q.h, -1.62, fin.a), .6, fin.slam);
      tl = lerp(q.tl, 0, fin.a) + fin.slam * .16 - fin.charge * .05;
      da = lerp(q.da, -.9, fin.a); dl = lerp(q.dl, 0, fin.a) - .2 * fin.kb;
      kD = lerp(q.kD, 0, fin.a) + 46 * fin.kb; kT = lerp(q.kT, 0, fin.a);
      hitT = lerp(q.hitT, 0, fin.a); hitD = fin.slam > .97 ? (1 - fin.dis) * (Math.sin(tm * 45) > 0 ? 1 : .35) : 0;
      glow = fin.charge * (1 - fin.slam * .5); dis = fin.dis;
    }
    var xT = lerp(lerp(-150 * s, xT0, S.intro), xTf, c) - kT * s;
    var xD = lerp(lerp(W + 150 * s, xD0, S.intro), xDf, c) + kD * s;
    lastXT = xT; lastXD = xD;
    var mv = (1 - S.intro) + 4 * c * (1 - c), stride = Math.sin(tm * 15) * mv * .9;

    /* shake + background */
    S.shake *= Math.max(0, 1 - dt * 6);
    ctx.save();
    if (S.shake > .2) ctx.translate((rnd() - .5) * S.shake, (rnd() - .5) * S.shake);
    ctx.fillStyle = '#02040a'; ctx.fillRect(-30, -30, W + 60, H + 60);
    var gl = ctx.createRadialGradient(W * .2, gy - 60 * s, 10, W * .2, gy - 60 * s, W * .55);
    gl.addColorStop(0, 'rgba(40,120,255,.24)'); gl.addColorStop(1, 'rgba(40,120,255,0)'); ctx.fillStyle = gl; ctx.fillRect(0, 0, W, H);
    var gr2 = ctx.createRadialGradient(W * .8, gy - 60 * s, 10, W * .8, gy - 60 * s, W * .55);
    gr2.addColorStop(0, 'rgba(255,50,30,.26)'); gr2.addColorStop(1, 'rgba(255,50,30,0)'); ctx.fillStyle = gr2; ctx.fillRect(0, 0, W, H);
    /* ruined skyline */
    for (i = 0; i < bld.length; i++) {
      var b = bld[i]; ctx.fillStyle = '#060910'; ctx.fillRect(b.x, hy - b.h, b.w, b.h + 2);
      ctx.fillStyle = b.x > cx ? 'rgba(255,80,60,.16)' : 'rgba(90,170,255,.14)'; ctx.fillRect(b.x, hy - b.h, b.w, 1.2);
    }
    /* perspective grid floor */
    ctx.fillStyle = '#04070d'; ctx.fillRect(0, hy, W, H - hy);
    ctx.strokeStyle = gridGrad; ctx.lineWidth = 1;
    for (i = 0; i < 14; i++) {
      var z = (i + (tm * .6) % 1) / 14, yy = hy + (H - hy) * z * z;
      ctx.globalAlpha = .05 + z * .3; ctx.beginPath(); ctx.moveTo(0, yy); ctx.lineTo(W, yy); ctx.stroke();
    }
    for (i = -12; i <= 12; i++) {
      ctx.globalAlpha = .16; ctx.beginPath(); ctx.moveTo(cx + i * 26 * s, hy); ctx.lineTo(cx + i * W * .15, H); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    /* embers */
    ctx.globalCompositeOperation = 'lighter';
    for (i = 0; i < embers.length; i++) {
      var e = embers[i]; e.y -= e.v * dt; e.x += Math.sin(tm * 1.3 + e.ph) * 6 * dt; if (e.y < -4) { e.y = H + 4; e.x = rnd() * W; }
      ctx.fillStyle = e.x > cx ? 'rgba(255,130,80,' + (.5 * e.z) + ')' : 'rgba(130,200,255,' + (.5 * e.z) + ')';
      ctx.fillRect(e.x, e.y, 1.2 + e.z * 1.6, 1.2 + e.z * 1.6);
    }
    /* ground glows */
    var ge = ctx.createRadialGradient(xT, gy, 4, xT, gy, 110 * s); ge.addColorStop(0, 'rgba(90,180,255,.35)'); ge.addColorStop(1, 'rgba(90,180,255,0)');
    ctx.fillStyle = ge; ctx.fillRect(xT - 120 * s, gy - 30 * s, 240 * s, 60 * s);
    var gd = ctx.createRadialGradient(xD, gy, 4, xD, gy, 150 * s); gd.addColorStop(0, 'rgba(255,70,50,.38)'); gd.addColorStop(1, 'rgba(255,70,50,0)');
    ctx.fillStyle = gd; ctx.fillRect(xD - 160 * s, gy - 40 * s, 320 * s, 80 * s);
    ctx.globalCompositeOperation = 'source-over';

    /* fighters */
    var tp = { lean: tl, stride: stride, back: mv, h: h, glow: glow, hit: hitT, hx: 0, hy: 0 };
    drawThor(xT, gy, s, tp);
    drawDoomFx(xD, gy, s, { lean: dl, stride: -stride * .8, dAng: da, hit: hitD }, dis);

    /* hammer swing trail */
    trail.push([tp.hx, tp.hy]); if (trail.length > 7) trail.shift();
    if (!fin.on || fin.slam < 1) {
      ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round';
      for (i = 1; i < trail.length; i++) {
        var dx = trail[i][0] - trail[i - 1][0], dy = trail[i][1] - trail[i - 1][1], sp = Math.sqrt(dx * dx + dy * dy);
        if (sp < 6 * s) continue;
        ctx.strokeStyle = 'rgba(160,225,255,' + (i / trail.length * .8) + ')'; ctx.lineWidth = 5 * s * (i / trail.length);
        ctx.beginPath(); ctx.moveTo(trail[i - 1][0], trail[i - 1][1]); ctx.lineTo(trail[i][0], trail[i][1]); ctx.stroke();
      }
      ctx.restore();
    }
    /* hammer lightning during the charge */
    if (glow > .05) {
      var rg = ctx.createRadialGradient(tp.hx, tp.hy, 2, tp.hx, tp.hy, 70 * s * glow);
      ctx.save(); ctx.globalCompositeOperation = 'lighter';
      rg.addColorStop(0, 'rgba(255,255,255,' + (.8 * glow) + ')'); rg.addColorStop(.4, 'rgba(120,200,255,' + (.4 * glow) + ')'); rg.addColorStop(1, 'rgba(60,140,255,0)');
      ctx.fillStyle = rg; ctx.fillRect(tp.hx - 80 * s, tp.hy - 80 * s, 160 * s, 160 * s); ctx.restore();
      if (fin.slam < .5) {
        for (i = 0; i < 2; i++) bolt(tp.hx + (rnd() - .5) * 220 * s, -10, tp.hx, tp.hy, 70 * s, 2.2 * s, glow, '#7fd0ff');
        bolt(tp.hx, tp.hy, tp.hx + (rnd() - .5) * 90 * s, tp.hy + (rnd() - .5) * 90 * s, 30 * s, 1.4 * s, glow, '#9fe3ff');
      }
    }
    if (fin.on && fin.slam >= 1 && fin.dis < .8) {
      bolt(xD + (rnd() - .5) * 120 * s, -10, xD + (rnd() - .5) * 40 * s, gy - 60 * s - rnd() * 200 * s, 80 * s, 2.6 * s, 1 - fin.dis, '#9fe3ff');
      if (fin.dis > 0) for (i = 0; i < 4; i++) sparks.push({ x: xD + (rnd() - .5) * 90 * s, y: gy - rnd() * 300 * s, vx: (rnd() - .3) * 160 * s, vy: -30 - rnd() * 140 * s, l: 1, d: 1 + rnd(), c: '#ff7a55', sz: 1.5 + rnd() * 2, g: 0 });
    }
    /* sparks + ground shockwaves */
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    for (i = sparks.length - 1; i >= 0; i--) {
      var p = sparks[i]; p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 700 * s * dt * p.g; p.l -= dt / p.d;
      if (p.l <= 0) { sparks.splice(i, 1); continue; }
      ctx.globalAlpha = p.l; ctx.fillStyle = p.c; ctx.fillRect(p.x, p.y, p.sz * 1.4, p.sz * 1.4);
    }
    for (i = waves.length - 1; i >= 0; i--) {
      var w = waves[i]; w.r += (w.m - w.r) * dt * 5; w.a -= dt * 1.6;
      if (w.a <= 0) { waves.splice(i, 1); continue; }
      ctx.globalAlpha = w.a; ctx.strokeStyle = w.col; ctx.lineWidth = 3 * s;
      ctx.beginPath(); ctx.ellipse(w.x, w.y, w.r, w.r * .18, 0, 0, 6.2832); ctx.stroke();
    }
    ctx.restore();
    ctx.restore();

    /* overlays */
    if (S.dark > .01) { ctx.fillStyle = 'rgba(0,0,10,' + (.38 * S.dark) + ')'; ctx.fillRect(0, 0, W, H); }
    if (S.flash > .01) { ctx.fillStyle = 'rgba(200,230,255,' + (S.flash * .22) + ')'; ctx.fillRect(0, 0, W, H); S.flash = Math.max(0, S.flash - dt * 3); }
    if (patt) { ctx.fillStyle = patt; ctx.fillRect(0, 0, W, H); }
    drawHUD(dt);
    drawBurst();
  }
  g.ticker.add(draw);

  /* ---------- progress ---------- */
  function stageText(pc) { return pc < 10 ? 'DOOMSDAY DETECTED' : pc < 40 ? 'MJOLNIR CHARGING' : pc < 75 ? 'ENGAGING DOOMSDAY' : 'DOOMSDAY WEAKENING'; }
  function render() {
    var v = P.v, pc = v >= .9995 ? 100 : Math.floor(v * 100);
    numEl.textContent = pc < 10 ? '00' + pc : pc < 100 ? '0' + pc : '100';
    barEl.style.transform = 'scaleX(' + v.toFixed(4) + ')';
    if (!fin.on) { var tx = stageText(pc); if (tx !== curSt) { curSt = tx; setSt(st1, tx); } }
    if (started && pc % 25 === 0 && pc !== lastAnn) { lastAnn = pc; liveEl.textContent = 'Loading portfolio ' + pc + ' percent'; }
  }
  function revealSite() {
    root.classList.remove('is-loading'); setInert(false);
    g.fromTo('main', { scale: 1.1, opacity: 0, transformOrigin: '50% 35vh' }, { scale: 1, opacity: 1, duration: .8, ease: 'power3.out', overwrite: 'auto' });
    g.fromTo(['header.nav', 'footer'], { opacity: 0 }, { opacity: 1, duration: .6, ease: 'power2.out', overwrite: 'auto' });
  }

  /* ---------- timeline ---------- */
  var fl = null;
  function finale() {
    if (ended) return;
    fin.u0 = curU; fin.on = true;
    setSt(st1, 'FINAL STRIKE');
    fl = g.timeline({ onComplete: end });
    fl.to(fin, { a: 1, duration: .35, ease: 'power2.out' }, 0)
      .to(fin, { charge: 1, duration: .6, ease: 'power2.inOut' }, .2)
      .to(S, { dark: 1, duration: .5 }, .2)
      .to(fin, { slam: 1, duration: .2, ease: 'power3.in' }, .85)
      .call(function () { var hp = hitPoint(); impact(hp[0], hp[1], '#9fe3ff', true); }, null, 1.05)
      .call(function () { setSt(st1, 'DOOMSDAY DEFEATED'); setSt(st2, 'LOADING COMPLETE'); liveEl.textContent = 'Loading complete'; }, null, 1.08)
      .to(fin, { kb: 1, duration: .25, ease: 'power2.out' }, 1.05)
      .to(fin, { dis: 1, duration: .7, ease: 'power1.in' }, 1.1)
      .to(S, { dark: 0, duration: .4 }, 1.1)
      .addLabel('burst', 1.75)
      .to([st1, st2, meter, brand, sub, skipBtn], { opacity: 0, duration: .25, ease: 'power2.in' }, 'burst')
      .to(S, { burst: 1, duration: .8, ease: 'power2.out' }, 'burst')
      .to(ui, { scale: 1.35, duration: .6, ease: 'power3.in' }, 'burst+=.15')
      .to(L, { opacity: 0, duration: .45, ease: 'power2.inOut' }, 'burst+=.35')
      .call(revealSite, null, 'burst+=.2');
  }
  function gate() {
    master.pause();
    ready.then(function () {
      if (ended) return;
      P.fin = true;
      g.to(P, { v: 1, duration: .4, ease: 'power2.out', onUpdate: render, onComplete: finale });
    });
  }

  g.set(chars, { opacity: 0, y: 10, filter: 'blur(8px)' });
  g.set([sub, st1, st2, meter, skipBtn], { opacity: 0 });
  render();
  var master = g.timeline();
  master
    .to(S, { intro: 1, duration: .9, ease: 'power2.out' }, 0)
    .to(chars, { opacity: 1, y: 0, filter: 'blur(0px)', duration: .55, stagger: .035, ease: 'power3.out', clearProps: 'filter' }, .15)
    .to(sub, { opacity: 1, duration: .6, ease: 'power2.out' }, .55)
    .to([st1, st2, meter, skipBtn], { opacity: 1, duration: .4 }, .7)
    .call(function () { started = true; }, null, .7)
    .to(P, { v: .92, duration: 2.3, ease: 'power1.inOut', onUpdate: render }, .7)
    .call(gate, null, 3.0);

  function fastEnd() {
    if (ended) return;
    master.kill(); if (fl) fl.kill();
    root.classList.remove('is-loading'); setInert(false);
    g.fromTo('main', { scale: 1.04, opacity: 0 }, { scale: 1, opacity: 1, duration: .5, ease: 'power2.out', overwrite: 'auto' });
    g.to(L, { opacity: 0, duration: .45, onComplete: end });
  }
  function skip() { ready.then(fastEnd); }
  function onKey(e) { if (e.key === 'Escape') skip(); }
  document.addEventListener('keydown', onKey);
  skipBtn.addEventListener('click', skip);
  setTimeout(function () { if (!ended) { master.kill(); if (fl) fl.kill(); end(); } }, 14000);
})();
'''

INFO_JS = r'''/* =====================================================================
   Hero monitor: shows the visitor's own device, browser, IP and network.
   Everything is read in the visitor's browser and shown only to them.
   Browsers do not expose the computer name or the Wi-Fi name (SSID), so the
   monitor shows the closest real things: device type/model and connection type.
   The IP comes from a free lookup (api.ipify.org); if it is blocked or offline
   the monitor says "unavailable" instead of showing anything made up.
   ===================================================================== */
(function () {
  'use strict';
  function $(id) { return document.getElementById(id); }
  function put(id, text) { var e = $(id); if (e) e.textContent = String(text).slice(0, 22); }

  var ua = navigator.userAgent || '', ud = navigator.userAgentData || null;

  function deviceName(extra) {
    if (/iPhone/.test(ua)) return 'iPhone';
    if (/iPad/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) return 'iPad';
    if (/Android/.test(ua)) {
      if (extra && extra.model) return extra.model;
      var m = ua.match(/Android[^;]*;\s*([^)]+?)(?:\s+Build|\))/);
      if (m && m[1] && m[1] !== 'K') return m[1];
      return /Mobile/.test(ua) ? 'Android phone' : 'Android tablet';
    }
    if (/CrOS/.test(ua)) return 'Chromebook';
    if (/Windows/.test(ua)) {
      var major = extra && extra.platformVersion ? parseInt(extra.platformVersion, 10) : 0;
      return major >= 13 ? 'Windows 11 PC' : 'Windows PC';
    }
    if (/Macintosh|Mac OS X/.test(ua)) return 'Mac';
    if (/Linux|X11/.test(ua)) return 'Linux PC';
    return 'Unknown device';
  }

  function browserName() {
    var m;
    if ((m = ua.match(/Edg(?:e|A|iOS)?\/(\d+)/))) return 'Edge ' + m[1];
    if ((m = ua.match(/OPR\/(\d+)/))) return 'Opera ' + m[1];
    if ((m = ua.match(/SamsungBrowser\/(\d+)/))) return 'Samsung ' + m[1];
    if ((m = ua.match(/(?:Firefox|FxiOS)\/(\d+)/))) return 'Firefox ' + m[1];
    if ((m = ua.match(/(?:Chrome|CriOS)\/(\d+)/))) return 'Chrome ' + m[1];
    if ((m = ua.match(/Version\/(\d+).*Safari/))) return 'Safari ' + m[1];
    return 'Browser';
  }

  function networkText() {
    var c = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    if (!c) return navigator.onLine === false ? 'Offline' : 'Online';
    var t = c.type === 'wifi' ? 'Wi-Fi' : c.type === 'cellular' ? 'Cellular' : c.type === 'ethernet' ? 'Ethernet'
      : (c.effectiveType ? c.effectiveType.toUpperCase() : 'Online');
    if (c.downlink) t += ' ' + c.downlink + ' Mbps';
    if (navigator.onLine === false) t = 'Offline';
    return t;
  }
  function updateNet() { put('daiNet', networkText()); }

  function screenText() { return screen.width + 'x' + screen.height; }

  put('daiDev', deviceName(null));
  put('daiBrowser', browserName());
  put('daiIp', 'looking up...');
  put('daiNet', networkText());
  put('daiScreen', screenText());

  if (ud && ud.getHighEntropyValues) {
    ud.getHighEntropyValues(['model', 'platformVersion']).then(function (v) { put('daiDev', deviceName(v)); }).catch(function () {});
  }
  var conn = navigator.connection;
  if (conn && conn.addEventListener) conn.addEventListener('change', updateNet);
  window.addEventListener('online', updateNet);
  window.addEventListener('offline', updateNet);
  window.addEventListener('resize', function () { put('daiScreen', screenText()); });

  /* IP lookup with timeout, remembered for the session */
  var cached = null;
  try { cached = sessionStorage.getItem('sy_ip'); } catch (e) {}
  if (cached) { put('daiIp', cached); return; }
  function lookup(url) {
    var ctrl = window.AbortController ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, 5000);
    return fetch(url, ctrl ? { signal: ctrl.signal } : {}).then(function (r) { clearTimeout(timer); return r.json(); });
  }
  lookup('https://api.ipify.org?format=json')
    .catch(function () { return lookup('https://api64.ipify.org?format=json'); })
    .then(function (d) {
      var ip = d && d.ip ? d.ip : 'unavailable';
      put('daiIp', ip);
      try { if (d && d.ip) sessionStorage.setItem('sy_ip', d.ip); } catch (e) {}
    })
    .catch(function () { put('daiIp', 'unavailable'); });
})();
'''

MONITOR_SVG = '''<g id="daInfo" clip-path="url(#daScrClip)" font-family="ui-monospace,Menlo,Consolas,monospace">
      <rect x="128" y="200" width="194" height="117" fill="#040a15" fill-opacity=".88"/>
      <rect x="138" y="207" width="5" height="5" fill="#4d8cff"/>
      <text x="148" y="212" font-size="8.5" fill="#78d2ff" letter-spacing="1.2">VISITOR DETECTED</text>
      <rect x="136" y="219" width="178" height="1" fill="#5fd4ff" fill-opacity=".3"/>
      <g font-size="9.5">
        <text x="138" y="234" fill="#7f93b5">DEVICE</text><text id="daiDev" x="190" y="234" fill="#e8f4ff">...</text>
        <text x="138" y="251" fill="#7f93b5">BROWSER</text><text id="daiBrowser" x="190" y="251" fill="#e8f4ff">...</text>
        <text x="138" y="268" fill="#7f93b5">IP</text><text id="daiIp" x="190" y="268" fill="#9fe3ff">...</text>
        <text x="138" y="285" fill="#7f93b5">NETWORK</text><text id="daiNet" x="190" y="285" fill="#e8f4ff">...</text>
        <text x="138" y="302" fill="#7f93b5">SCREEN</text><text id="daiScreen" x="190" y="302" fill="#e8f4ff">...</text>
      </g>
    </g>
    '''

def must(ok, msg):
    print(("OK    " if ok else "MISSING ") + msg)
    return ok

# 1. loader script
pat = re.compile(r"<script>\s*/\* =+\s*\n\s*Intro loader: portfolio OS boot sequence.*?\}\)\(\);\s*</script>", re.S)
if "THOR vs DOOMSDAY" in html or "Intro loader: THOR vs DOOMSDAY" in html:
    print("loader already patched, skipping")
else:
    new, n = pat.subn(lambda m: "<script>\n" + LOADER_JS + "</script>", html, count=1)
    if must(n == 1, "loader script replaced"):
        html = new

# 2. loader text
for old, new_t in [
    ("DIGITAL CREATOR // AI &amp; ML ENTHUSIAST", "DOOMSDAY PROTOCOL // PORTFOLIO LOADING"),
    ("<i></i>INITIALIZING PORTFOLIO</div>", "<i></i>DOOMSDAY DETECTED</div>"),
    ("<i></i>CREATIVE SYSTEMS ONLINE</div>", "<i></i>THUNDER SYSTEMS ONLINE</div>"),
]:
    if old in html:
        html = html.replace(old, new_t, 1); must(True, "text: " + old[:30])
    else:
        must("DOOMSDAY" in html, "text already changed: " + old[:30])

# 3. monitor panel
glass = '<rect x="128" y="183" width="194" height="134" rx="5" fill="url(#daGlass)"/>'
if 'id="daInfo"' in html:
    print("monitor already patched, skipping")
elif must(glass in html, "monitor glass anchor found"):
    html = html.replace(glass, MONITOR_SVG + glass, 1)

# 4. info script
if "sy_ip" in html:
    print("info script already patched, skipping")
else:
    i = html.rfind("</body>")
    if must(i != -1, "</body> found"):
        html = html[:i] + "<script>\n" + INFO_JS + "</script>\n" + html[i:]

path.write_text(html, encoding="utf-8")
print("done. open the page and hard refresh (Ctrl+Shift+R).")
