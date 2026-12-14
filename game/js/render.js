/* NEON DASH - canvas renderer and particle effects. */
(function (root) {
  'use strict';

  var ROOF = 6.4;

  function rr(ctx, x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    if (ctx.roundRect) { ctx.roundRect(x, y, w, h, r); return; }
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + w - r, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r);
    ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r);
    ctx.lineTo(x, y + r);
    ctx.quadraticCurveTo(x, y, x + r, y);
    ctx.closePath();
  }

  function hash(n) {
    var x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return x - Math.floor(x);
  }

  /* -------------------------------------------------------------- effects */

  function FX() {
    this.parts = [];
    this.rings = [];
    this.shake = 0;
    this.flash = 0;
    this.flashColor = '255,255,255';
    this.texts = [];
  }

  FX.prototype.p = function (o) {
    if (this.parts.length > 700) this.parts.shift();
    this.parts.push({
      x: o.x, y: o.y,
      vx: o.vx || 0, vy: o.vy || 0,
      g: o.g == null ? 0 : o.g,
      drag: o.drag == null ? 0.96 : o.drag,
      life: o.life || 0.5, max: o.life || 0.5,
      size: o.size || 0.1,
      color: o.color || '255,255,255',
      add: o.add !== false,
      spin: o.spin || 0,
      rot: 0
    });
  };

  FX.prototype.burst = function (x, y, n, opt) {
    opt = opt || {};
    for (var i = 0; i < n; i++) {
      var a = Math.random() * Math.PI * 2;
      var sp = (opt.speed || 4) * (0.35 + Math.random() * 0.9);
      this.p({
        x: x, y: y,
        vx: Math.cos(a) * sp + (opt.vx || 0),
        vy: Math.sin(a) * sp + (opt.vy || 0),
        g: opt.g == null ? -6 : opt.g,
        life: (opt.life || 0.6) * (0.6 + Math.random() * 0.8),
        size: (opt.size || 0.12) * (0.6 + Math.random() * 0.9),
        color: opt.color || '255,255,255',
        drag: opt.drag == null ? 0.96 : opt.drag
      });
    }
  };

  FX.prototype.dust = function (x, y, dir, color) {
    for (var i = 0; i < 5; i++) {
      this.p({
        x: x + (Math.random() - 0.5) * 0.6,
        y: y + 0.05,
        vx: -2 - Math.random() * 2.5,
        vy: (0.6 + Math.random() * 1.8) * (dir || 1),
        g: -9,
        life: 0.32 + Math.random() * 0.25,
        size: 0.06 + Math.random() * 0.08,
        color: color,
        drag: 0.9
      });
    }
  };

  FX.prototype.ring = function (x, y, color, size, life) {
    this.rings.push({ x: x, y: y, color: color, size: size || 1.4, life: life || 0.4, max: life || 0.4 });
  };

  FX.prototype.text = function (x, y, str, color) {
    this.texts.push({ x: x, y: y, s: str, color: color, life: 0.9, max: 0.9 });
  };

  FX.prototype.update = function (dt) {
    var i;
    for (i = this.parts.length - 1; i >= 0; i--) {
      var p = this.parts[i];
      p.life -= dt;
      if (p.life <= 0) { this.parts.splice(i, 1); continue; }
      p.vy += p.g * dt;
      p.vx *= Math.pow(p.drag, dt * 60);
      p.vy *= Math.pow(p.drag, dt * 60);
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.rot += p.spin * dt;
    }
    for (i = this.rings.length - 1; i >= 0; i--) {
      var r = this.rings[i];
      r.life -= dt;
      if (r.life <= 0) this.rings.splice(i, 1);
    }
    for (i = this.texts.length - 1; i >= 0; i--) {
      var t = this.texts[i];
      t.life -= dt;
      if (t.life <= 0) this.texts.splice(i, 1);
    }
    this.shake *= Math.pow(0.0025, dt);
    if (this.shake < 0.001) this.shake = 0;
    this.flash *= Math.pow(0.008, dt);
    if (this.flash < 0.01) this.flash = 0;
  };

  FX.prototype.clear = function () {
    this.parts.length = 0;
    this.rings.length = 0;
    this.texts.length = 0;
    this.shake = 0;
    this.flash = 0;
  };

  /* ------------------------------------------------------------- renderer */

  function Renderer(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.w = 0; this.h = 0; this.dpr = 1;
    this.scale = 80;
    this.camX = 0;
    this.groundY = 0;
    this.level = null;
    this.theme = null;
    this.fx = new FX();
    this.stars = [];
    for (var i = 0; i < 190; i++) {
      this.stars.push({
        x: Math.random(), y: Math.random(),
        r: 0.6 + Math.random() * 1.7,
        p: Math.random() * Math.PI * 2,
        s: 0.4 + Math.random()
      });
    }
    this.glowCache = {};
    this.skyGrad = null;
    this.resize();
  }

  Renderer.prototype.resize = function () {
    var rect = this.canvas.getBoundingClientRect();
    var w = Math.max(320, rect.width || window.innerWidth);
    var h = Math.max(240, rect.height || window.innerHeight);
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (w === this.w && h === this.h && dpr === this.dpr) return;
    this.w = w; this.h = h; this.dpr = dpr;
    this.canvas.width = Math.floor(w * dpr);
    this.canvas.height = Math.floor(h * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.skyGrad = null;
  };

  Renderer.prototype.setLevel = function (level) {
    if (this.level === level) return;
    this.level = level;
    this.theme = level ? level.theme : null;
    this.skyGrad = null;
  };

  Renderer.prototype.glowSprite = function (color) {
    var key = color.replace(/\s/g, '');
    if (this.glowCache[key]) return this.glowCache[key];
    var c = document.createElement('canvas');
    c.width = c.height = 128;
    var g = c.getContext('2d');
    var grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    grad.addColorStop(0, 'rgba(' + color + ',0.85)');
    grad.addColorStop(0.35, 'rgba(' + color + ',0.28)');
    grad.addColorStop(1, 'rgba(' + color + ',0)');
    g.fillStyle = grad;
    g.fillRect(0, 0, 128, 128);
    this.glowCache[key] = c;
    return c;
  };

  Renderer.prototype.glow = function (x, y, radius, color, alpha) {
    var s = this.glowSprite(color);
    var ctx = this.ctx;
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = alpha == null ? 0.8 : alpha;
    ctx.drawImage(s, x - radius, y - radius, radius * 2, radius * 2);
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
  };

  Renderer.prototype.camera = function (sim, focus) {
    var sp = sim ? sim.speed : this.level.baseSpeed;
    var zoom = Math.min(1.02, Math.pow(this.level.baseSpeed / Math.max(6, sp), 0.34));
    var portrait = this.w / this.h < 1.15;
    this.scale = Math.min(this.h / (portrait ? 9.4 : 11.2), this.w / (portrait ? 9 : 17)) * zoom;
    var viewW = this.w / this.scale;
    this.camX = sim.x - viewW * (focus == null ? 0.28 : focus);
    this.groundY = this.h * (portrait ? 0.88 : 0.84);
    this.sx = function (x) { return (x - this.camX) * this.scale; }.bind(this);
    this.sy = function (y) { return this.groundY - y * this.scale; }.bind(this);
  };

  Renderer.prototype.begin = function (time, beat) {
    var ctx = this.ctx, t = this.theme || FALLBACK;
    if (!this.skyGrad) {
      var g = ctx.createLinearGradient(0, 0, 0, this.h);
      g.addColorStop(0, t.sky0);
      g.addColorStop(0.55, t.sky1);
      g.addColorStop(1, t.sky2);
      this.skyGrad = g;
    }
    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    ctx.globalCompositeOperation = 'source-over';
    ctx.globalAlpha = 1;
    ctx.fillStyle = this.skyGrad;
    ctx.fillRect(0, 0, this.w, this.h);
    this.drawSky(time, beat);
  };

  var FALLBACK = {
    sky0: '#04030f', sky1: '#1b0b3f', sky2: '#3a1160',
    accent: '#2fe8ff', accent2: '#ff3dcf', warm: '#ffd166',
    ground: '#08061a', grid: '#2fe8ff', player: '#8dfbff',
    ridge: '#120a2e', ridge2: '#1d1043'
  };

  Renderer.prototype.drawSky = function (time, beat) {
    var ctx = this.ctx, w = this.w, h = this.h, t = this.theme || FALLBACK;
    var horizon = this.sy(0);
    var camPx = this.camX * this.scale;

    // stars
    ctx.save();
    for (var i = 0; i < this.stars.length; i++) {
      var s = this.stars[i];
      var sx = ((s.x * w - camPx * 0.02) % w + w) % w;
      var sy = s.y * horizon * 0.82;
      var tw = 0.45 + 0.55 * Math.sin(time * 1.6 * s.s + s.p);
      ctx.globalAlpha = 0.25 + tw * 0.55;
      ctx.fillStyle = '#dff6ff';
      ctx.fillRect(sx, sy, s.r, s.r);
    }
    ctx.restore();

    // sun
    var sunX = w * 0.74 - camPx * 0.012;
    var sunY = this.sy(3.1);
    var sunR = this.scale * 2.3;
    var pulse = 1 + beat * 0.012;
    var sg = ctx.createLinearGradient(0, sunY - sunR, 0, sunY + sunR);
    sg.addColorStop(0, '#ffe08a');
    sg.addColorStop(0.45, '#ff9a3c');
    sg.addColorStop(1, '#ff2d70');
    ctx.save();
    ctx.globalAlpha = 0.16;
    this.glow(sunX, sunY, sunR * 2.1, '255,120,60', 0.5);
    ctx.globalAlpha = 0.92;
    ctx.fillStyle = sg;
    ctx.beginPath();
    ctx.arc(sunX, sunY, sunR * pulse, 0, Math.PI * 2);
    ctx.fill();
    // synthwave cut bars
    ctx.fillStyle = this.theme ? this.theme.sky1 : '#1b0b3f';
    for (var b = 0; b < 7; b++) {
      var yy = sunY + sunR * (0.12 + b * 0.13);
      var bh = sunR * (0.02 + b * 0.012);
      ctx.fillRect(sunX - sunR - 2, yy, sunR * 2 + 4, bh);
    }
    ctx.restore();

    // far ridge
    this.ridge(0.14, horizon, t.ridge, t.accent, 0.35, 0.9);
    // towers
    this.city(0.3, horizon, t.ridge2, t.accent2);
    // near ridge
    this.ridge(0.46, horizon, t.ground, t.accent, 0.22, 0.55);

    // haze above the horizon
    var hz = ctx.createLinearGradient(0, horizon - this.scale * 1.6, 0, horizon);
    hz.addColorStop(0, 'rgba(0,0,0,0)');
    hz.addColorStop(1, 'rgba(' + hexRgb(t.accent) + ',0.16)');
    ctx.fillStyle = hz;
    ctx.fillRect(0, horizon - this.scale * 1.6, w, this.scale * 1.6);
  };

  Renderer.prototype.ridge = function (parallax, horizon, fill, edge, alpha, amp) {
    var ctx = this.ctx, w = this.w;
    var ox = this.camX * parallax;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(0, horizon + 1);
    for (var sx = 0; sx <= w + 24; sx += 24) {
      var wx = (sx / this.scale) + ox;
      var hgt = (Math.sin(wx * 0.11) * 0.55 + Math.sin(wx * 0.27 + 1.7) * 0.3 +
        Math.sin(wx * 0.053 + 4.1) * 0.45) * 1.55 * amp;
      var y = horizon - (0.55 + Math.max(0, hgt + 0.6)) * this.scale * 0.55;
      ctx.lineTo(sx, y);
    }
    ctx.lineTo(w, horizon + 1);
    ctx.closePath();
    ctx.globalAlpha = 0.85;
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.globalAlpha = alpha;
    ctx.strokeStyle = edge;
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.restore();
  };

  Renderer.prototype.city = function (parallax, horizon, fill, accent) {
    var ctx = this.ctx, w = this.w;
    var ox = this.camX * parallax;
    var unit = 3.4;
    var first = Math.floor((ox - 10) / unit);
    var last = Math.ceil((ox + w / this.scale + 10) / unit);
    ctx.save();
    for (var i = first; i <= last; i++) {
      var seed = hash(i * 1.7);
      var bw = unit * (0.35 + hash(i * 2.3) * 0.45) * this.scale;
      var bh = (0.5 + seed * 2.2) * this.scale * 0.7;
      var x = (i * unit - ox) * this.scale;
      var y = horizon - bh;
      ctx.fillStyle = fill;
      ctx.fillRect(x, y, bw, bh + 2);
      ctx.globalAlpha = 0.5;
      ctx.strokeStyle = accent;
      ctx.lineWidth = 1;
      ctx.strokeRect(x + 0.5, y + 0.5, bw - 1, bh);
      ctx.globalAlpha = 1;
      // windows
      var rows = Math.floor(bh / (this.scale * 0.22));
      var cols = Math.max(1, Math.floor(bw / (this.scale * 0.24)));
      for (var r = 0; r < rows; r++) {
        for (var c = 0; c < cols; c++) {
          if (hash(i * 31 + r * 7 + c * 13) > 0.72) {
            ctx.globalAlpha = 0.22 + hash(i + r + c) * 0.35;
            ctx.fillStyle = accent;
            ctx.fillRect(x + 3 + c * this.scale * 0.24, y + 4 + r * this.scale * 0.22,
              this.scale * 0.09, this.scale * 0.07);
          }
        }
      }
      ctx.globalAlpha = 1;
    }
    ctx.restore();
  };

  Renderer.prototype.drawGround = function (time, beat) {
    var ctx = this.ctx, w = this.w, h = this.h, t = this.theme || FALLBACK;
    var gy = this.sy(0);
    var grad = ctx.createLinearGradient(0, gy - 4, 0, h);
    grad.addColorStop(0, 'rgba(' + hexRgb(t.accent) + ',0.22)');
    grad.addColorStop(0.09, t.ground);
    grad.addColorStop(1, '#020207');
    ctx.fillStyle = grad;
    ctx.fillRect(0, gy, w, h - gy);

    ctx.save();
    ctx.beginPath();
    ctx.rect(0, gy, w, h - gy);
    ctx.clip();

    // vertical grid
    var unit = 2;
    var first = Math.floor(this.camX / unit);
    var last = Math.ceil((this.camX + w / this.scale) / unit);
    ctx.strokeStyle = t.grid;
    for (var i = first; i <= last; i++) {
      var x = (i * unit - this.camX) * this.scale;
      var a = 0.09 + 0.2 * Math.abs(Math.sin(i * 0.7));
      ctx.globalAlpha = a;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, gy);
      ctx.lineTo(x + (this.w * 0.5 - x) * 0.55, h);
      ctx.stroke();
    }
    // horizontal grid
    for (var k = 1; k <= 7; k++) {
      var yy = gy + Math.pow(k / 7, 1.7) * (h - gy);
      ctx.globalAlpha = 0.18 - k * 0.017;
      ctx.beginPath();
      ctx.moveTo(0, yy);
      ctx.lineTo(w, yy);
      ctx.stroke();
    }
    ctx.restore();

    // horizon line bloom
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = 0.10 + beat * 0.05;
    ctx.strokeStyle = t.accent;
    ctx.lineWidth = 12;
    ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(w, gy); ctx.stroke();
    ctx.globalAlpha = 0.9;
    ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(w, gy); ctx.stroke();
    ctx.restore();

    // roof line
    var ry = this.sy(ROOF);
    if (ry > 0) {
      ctx.save();
      ctx.globalAlpha = 0.18;
      ctx.strokeStyle = t.accent2;
      ctx.lineWidth = 1;
      ctx.setLineDash([10, 14]);
      ctx.beginPath(); ctx.moveTo(0, ry); ctx.lineTo(w, ry); ctx.stroke();
      ctx.restore();
    }
  };

  Renderer.prototype.drawRoof = function (time, pulse) {
    var ctx = this.ctx, w = this.w, t = this.theme;
    var ry = this.sy(ROOF);
    if (ry < -20 || ry > this.h + 20) return;
    var s = this.scale;
    var g = ctx.createLinearGradient(0, ry - s * 1.7, 0, ry);
    g.addColorStop(0, 'rgba(2,2,8,0)');
    g.addColorStop(1, 'rgba(2,2,8,0.58)');
    ctx.fillStyle = g;
    ctx.fillRect(0, ry - s * 1.7, w, s * 1.7);
    ctx.save();
    ctx.strokeStyle = t.accent;
    ctx.globalAlpha = 0.14;
    ctx.lineWidth = 1;
    var unit = 2;
    var first = Math.floor(this.camX / unit);
    var last = Math.ceil((this.camX + w / this.scale) / unit);
    for (var i = first; i <= last; i++) {
      var x = (i * unit - this.camX) * this.scale;
      ctx.beginPath();
      ctx.moveTo(x, ry);
      ctx.lineTo(x, ry - s * 0.55);
      ctx.stroke();
    }
    ctx.restore();
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = 0.12 + pulse * 0.06;
    ctx.strokeStyle = t.accent;
    ctx.lineWidth = 9;
    ctx.beginPath(); ctx.moveTo(0, ry); ctx.lineTo(w, ry); ctx.stroke();
    ctx.globalAlpha = 0.8;
    ctx.lineWidth = 1.3;
    ctx.beginPath(); ctx.moveTo(0, ry); ctx.lineTo(w, ry); ctx.stroke();
    ctx.restore();
  };

  Renderer.prototype.drawObjects = function (time, pulse) {
    var ctx = this.ctx;
    var level = this.level;
    if (!level) return;
    var t = this.theme;
    var viewW = this.w / this.scale;
    var x0 = this.camX - 3;
    var x1 = this.camX + viewW + 3;
    var scale = this.scale;

    var list = level.objects;
    var i, o;

    // portals first (behind everything)
    for (i = 0; i < list.length; i++) {
      o = list[i];
      if (o.x < x0 || o.x > x1) continue;
      if (o.type === 'portal') this.drawPortal(o, time, pulse);
      else if (o.type === 'speed') this.drawSpeedGate(o, time, pulse);
    }
    // finisher
    this.drawFinish();

    for (i = 0; i < list.length; i++) {
      o = list[i];
      if (o.x < x0 || o.x > x1) continue;
      if (o.type === 'block') this.drawBlock(o);
      else if (o.type === 'lava') this.drawLava(o, time);
    }
    for (i = 0; i < list.length; i++) {
      o = list[i];
      if (o.x < x0 || o.x > x1) continue;
      if (o.type === 'spike') this.drawSpike(o, t);
      else if (o.type === 'saw') this.drawSaw(o, time);
      else if (o.type === 'pad') this.drawPad(o, time, pulse);
      else if (o.type === 'orb') this.drawOrb(o, time, pulse);
      else if (o.type === 'coin') this.drawCoin(o, time);
    }
  };

  Renderer.prototype.drawSpike = function (o, t) {
    var ctx = this.ctx;
    var x = this.sx(o.x), s = this.scale;
    var up = o.dir !== -1;
    // up: base on the floor, tip above. down: base on the roof, tip below.
    var baseY = up ? this.sy(o.y) : this.sy(o.y + 1);
    var tipY = up ? this.sy(o.y + 1) : this.sy(o.y);
    var color = t.accent2;
    this.glow(x + s * 0.5, (baseY + tipY) / 2, s * 1.1, hexRgb(color), 0.55);
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(x + 1, baseY);
    ctx.lineTo(x + s / 2, tipY);
    ctx.lineTo(x + s - 1, baseY);
    ctx.closePath();
    var grad = ctx.createLinearGradient(x, baseY, x, tipY);
    grad.addColorStop(0, 'rgba(' + hexRgb(color) + ',0.72)');
    grad.addColorStop(0.55, 'rgba(' + hexRgb(color) + ',0.86)');
    grad.addColorStop(1, 'rgba(255,255,255,0.98)');
    ctx.fillStyle = 'rgba(10,3,20,0.92)';
    ctx.fill();
    ctx.fillStyle = grad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(255,255,255,0.92)';
    ctx.lineWidth = 1.4;
    ctx.stroke();
    ctx.strokeStyle = 'rgba(' + hexRgb(color) + ',0.5)';
    ctx.lineWidth = 5;
    ctx.stroke();
    // inner edge
    ctx.beginPath();
    ctx.moveTo(x + s * 0.5, tipY + (up ? 3 : -3));
    ctx.lineTo(x + s * 0.5, up ? baseY - 2 : baseY + 2);
    ctx.strokeStyle = 'rgba(255,255,255,0.28)';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
  };

  Renderer.prototype.drawBlock = function (o) {
    var ctx = this.ctx, t = this.theme;
    var x = this.sx(o.x), y = this.sy(o.y + o.h);
    var w = o.w * this.scale, h = o.h * this.scale;
    var color = t.accent;
    ctx.save();
    var grad = ctx.createLinearGradient(x, y, x, y + h);
    grad.addColorStop(0, 'rgba(' + hexRgb(color) + ',0.30)');
    grad.addColorStop(0.12, 'rgba(' + hexRgb(color) + ',0.10)');
    grad.addColorStop(1, 'rgba(' + hexRgb(color) + ',0.04)');
    rr(ctx, x, y, w, h, Math.min(7, h * 0.16));
    ctx.fillStyle = 'rgba(5,4,15,0.96)';
    ctx.fill();
    ctx.fillStyle = grad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(' + hexRgb(color) + ',0.95)';
    ctx.lineWidth = 2;
    ctx.stroke();
    // top rim
    ctx.beginPath();
    ctx.moveTo(x + 3, y + 1.5);
    ctx.lineTo(x + w - 3, y + 1.5);
    ctx.strokeStyle = 'rgba(255,255,255,0.8)';
    ctx.lineWidth = 1.2;
    ctx.stroke();
    // circuit dots
    var step = this.scale * 0.62;
    ctx.fillStyle = 'rgba(' + hexRgb(color) + ',0.5)';
    for (var gx = x + step * 0.5; gx < x + w - 4; gx += step) {
      for (var gy2 = y + step * 0.6; gy2 < y + h - 4; gy2 += step) {
        ctx.globalAlpha = 0.5;
        ctx.fillRect(gx, gy2, 2, 2);
      }
    }
    ctx.restore();
  };

  Renderer.prototype.drawLava = function (o, time) {
    var ctx = this.ctx;
    var x = this.sx(o.x), gy = this.sy(0.3);
    var w = o.w * this.scale;
    var s = this.scale;
    ctx.save();
    this.glow(x + w / 2, gy - s * 0.2, Math.max(w * 0.7, s), '255,110,30', 0.6);
    ctx.beginPath();
    ctx.moveTo(x, gy + s);
    for (var i = 0; i <= 12; i++) {
      var px = x + (w * i) / 12;
      var py = gy + Math.sin(time * 4 + i * 0.9) * s * 0.06;
      ctx.lineTo(px, py);
    }
    ctx.lineTo(x + w, gy + s);
    ctx.closePath();
    var grad = ctx.createLinearGradient(0, gy - s * 0.2, 0, gy + s);
    grad.addColorStop(0, '#ffd166');
    grad.addColorStop(0.25, '#ff8a2a');
    grad.addColorStop(1, 'rgba(120,10,20,0.9)');
    ctx.fillStyle = grad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(255,230,170,0.9)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (var j = 0; j <= 12; j++) {
      var qx = x + (w * j) / 12;
      var qy = gy + Math.sin(time * 4 + j * 0.9) * s * 0.06;
      if (j === 0) ctx.moveTo(qx, qy); else ctx.lineTo(qx, qy);
    }
    ctx.stroke();
    ctx.restore();
  };

  Renderer.prototype.drawSaw = function (o, time) {
    var ctx = this.ctx, t = this.theme;
    var cx = this.sx(o.x + o.w / 2);
    var cy = this.sy(o.y + o.h / 2);
    var r = o.w / 2 * this.scale;
    var rot = time * 5 * (o.spin || 1);
    ctx.save();
    this.glow(cx, cy, r * 1.7, hexRgb(t.accent2), 0.5);
    ctx.translate(cx, cy);
    ctx.rotate(rot);
    ctx.beginPath();
    var teeth = 12;
    for (var i = 0; i < teeth; i++) {
      var a0 = (i / teeth) * Math.PI * 2;
      var a1 = ((i + 0.5) / teeth) * Math.PI * 2;
      var a2 = ((i + 1) / teeth) * Math.PI * 2;
      ctx.lineTo(Math.cos(a0) * r, Math.sin(a0) * r);
      ctx.lineTo(Math.cos(a1) * r * 0.78, Math.sin(a1) * r * 0.78);
      ctx.lineTo(Math.cos(a2) * r * 0.92, Math.sin(a2) * r * 0.92);
    }
    ctx.closePath();
    ctx.fillStyle = 'rgba(' + hexRgb(t.accent2) + ',0.24)';
    ctx.fill();
    ctx.strokeStyle = 'rgba(255,255,255,0.85)';
    ctx.lineWidth = 1.6;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.28, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(' + hexRgb(t.accent) + ',0.9)';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();
  };

  Renderer.prototype.drawPad = function (o, time, pulse) {
    var ctx = this.ctx;
    var x = this.sx(o.x), y = this.sy(o.y);
    var w = this.scale;
    ctx.save();
    this.glow(x + w / 2, y - (o.dir < 0 ? -0 : 0), w * 0.8, '255,220,90', 0.7);
    ctx.fillStyle = 'rgba(255,225,120,0.95)';
    rr(ctx, x + w * 0.08, y - 5, w * 0.84, 6, 3);
    ctx.fill();
    ctx.strokeStyle = '#fff6c9';
    ctx.lineWidth = 2;
    for (var i = 0; i < 2; i++) {
      var off = i * 7 + (pulse * 2);
      ctx.beginPath();
      var yy = y - 10 - off * (o.dir < 0 ? -1 : 1);
      ctx.moveTo(x + w * 0.24, yy + 4);
      ctx.lineTo(x + w * 0.5, yy);
      ctx.lineTo(x + w * 0.76, yy + 4);
      ctx.stroke();
    }
    ctx.restore();
  };

  Renderer.prototype.drawOrb = function (o, time, pulse) {
    var ctx = this.ctx;
    var cx = this.sx(o.x + 0.5), cy = this.sy(o.y + 0.5);
    var r = this.scale * 0.34;
    var pr = 1 + Math.sin(time * 4) * 0.06 + pulse * 0.1;
    ctx.save();
    this.glow(cx, cy, r * 3, '255,230,120', 0.55);
    ctx.strokeStyle = 'rgba(255,240,170,0.95)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(cx, cy, r * pr, 0, Math.PI * 2);
    ctx.stroke();
    ctx.globalAlpha = 0.35;
    ctx.fillStyle = '#ffe066';
    ctx.beginPath();
    ctx.arc(cx, cy, r * 0.7, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.beginPath();
    ctx.arc(cx, cy, r * 0.22, 0, Math.PI * 2);
    ctx.fillStyle = '#fffbe6';
    ctx.fill();
    // orbit sparks
    for (var i = 0; i < 3; i++) {
      var a = time * 2 + (i / 3) * Math.PI * 2;
      ctx.globalAlpha = 0.7;
      ctx.beginPath();
      ctx.arc(cx + Math.cos(a) * r * 1.35, cy + Math.sin(a) * r * 1.35, 1.8, 0, Math.PI * 2);
      ctx.fillStyle = '#ffe066';
      ctx.fill();
    }
    ctx.restore();
  };

  Renderer.prototype.drawCoin = function (o, time) {
    var ctx = this.ctx;
    var cx = this.sx(o.x + 0.5), cy = this.sy(o.y + 0.45);
    var r = this.scale * 0.32;
    var flip = Math.abs(Math.cos(time * 2.2 + o.x * 0.1));
    ctx.save();
    this.glow(cx, cy, r * 2.6, '255,205,80', 0.7);
    ctx.translate(cx, cy);
    ctx.rotate(Math.sin(time * 1.4) * 0.15);
    ctx.scale(Math.max(0.18, flip), 1);
    ctx.beginPath();
    ctx.arc(0, 0, r, 0, Math.PI * 2);
    var g = ctx.createLinearGradient(-r, -r, r, r);
    g.addColorStop(0, '#fff3b0');
    g.addColorStop(0.5, '#ffcc33');
    g.addColorStop(1, '#ff9a1f');
    ctx.fillStyle = g;
    ctx.fill();
    ctx.strokeStyle = '#fff8d0';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.55, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(120,60,0,0.5)';
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.restore();
  };

  Renderer.prototype.drawPortal = function (o, time, pulse) {
    var ctx = this.ctx;
    var x = this.sx(o.x + o.w / 2);
    var top = this.sy(ROOF), bot = this.sy(0);
    var w = Math.max(14, this.scale * 0.9);
    var col, icon;
    if (o.kind === 'gravity') {
      col = o.value < 0 ? '88,210,255' : '255,214,80';
      icon = o.value < 0 ? 'UP' : 'DOWN';
    } else if (o.kind === 'mode') {
      if (o.value === 'ship') { col = '255,90,200'; icon = 'SHIP'; }
      else if (o.value === 'ball') { col = '255,150,60'; icon = 'BALL'; }
      else { col = '120,255,170'; icon = 'CUBE'; }
    } else {
      col = '255,140,60'; icon = 'FAST';
    }
    ctx.save();
    this.glow(x, (top + bot) / 2, (bot - top) * 0.55, col, 0.18 + pulse * 0.05);
    var g = ctx.createLinearGradient(x - w, 0, x + w, 0);
    g.addColorStop(0, 'rgba(' + col + ',0)');
    g.addColorStop(0.5, 'rgba(' + col + ',0.22)');
    g.addColorStop(1, 'rgba(' + col + ',0)');
    ctx.fillStyle = g;
    ctx.fillRect(x - w, top, w * 2, bot - top);
    ctx.strokeStyle = 'rgba(' + col + ',0.95)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x, top); ctx.lineTo(x, bot);
    ctx.stroke();
    ctx.globalAlpha = 0.9;
    for (var i = 0; i < 6; i++) {
      var p = ((time * 0.35 + i / 6) % 1);
      var yy = bot - p * (bot - top);
      ctx.beginPath();
      ctx.arc(x + Math.sin(p * 9 + i) * w * 0.5, yy, 2, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(' + col + ',0.9)';
      ctx.fill();
    }
    ctx.globalAlpha = 1;
    ctx.font = '700 10px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillStyle = 'rgba(' + col + ',0.9)';
    ctx.fillText(icon, x, top + 14);
    ctx.restore();
  };

  Renderer.prototype.drawSpeedGate = function (o, time, pulse) {
    var ctx = this.ctx;
    var x = this.sx(o.x + o.w / 2);
    var top = this.sy(ROOF), bot = this.sy(0);
    ctx.save();
    ctx.strokeStyle = 'rgba(255,160,70,0.9)';
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 8]);
    ctx.lineDashOffset = -time * 40;
    ctx.beginPath();
    ctx.moveTo(x, top); ctx.lineTo(x, bot);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = 'rgba(255,190,110,0.9)';
    ctx.font = '700 10px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('>>', x, bot - 8);
    ctx.restore();
  };

  Renderer.prototype.drawFinish = function () {
    var ctx = this.ctx;
    var level = this.level;
    if (!level) return;
    var x = this.sx(level.finishX);
    if (x < -80 || x > this.w + 200) return;
    var top = this.sy(ROOF), bot = this.sy(0);
    var t = this.theme;
    ctx.save();
    ctx.strokeStyle = 'rgba(255,255,255,0.9)';
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, bot); ctx.stroke();
    ctx.strokeStyle = 'rgba(' + hexRgb(t.accent) + ',0.5)';
    ctx.lineWidth = 14;
    ctx.globalAlpha = 0.5;
    ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, bot); ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.fillStyle = 'rgba(255,255,255,0.85)';
    ctx.font = '800 12px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('FINISH', x + 52, this.sy(ROOF) + 22);
    // checkered band
    var s = this.scale;
    var bw = s * 0.5;
    for (var i = 0; i < 24; i++) {
      ctx.fillStyle = i % 2 ? 'rgba(255,255,255,0.22)' : 'rgba(255,255,255,0.05)';
      ctx.fillRect(x - s * 6 + i * bw, this.sy(0.12), bw, s * 0.12);
    }
    ctx.restore();
  };

  /* ------------------------------------------------------------- entities */

  Renderer.prototype.drawTrail = function (sim) {
    var t = this.theme;
    if (!sim || sim.dead) return;
    var ctx = this.ctx;
    var cx = this.sx(sim.x + 0.5), cy = this.sy(sim.y + 0.4);
    var col = hexRgb(t.player);
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    for (var i = 0; i < 5; i++) {
      var k = i / 5;
      ctx.globalAlpha = 0.10 - k * 0.018;
      ctx.fillStyle = 'rgba(' + col + ',1)';
      var w = this.scale * (0.5 - k * 0.08);
      ctx.beginPath();
      ctx.arc(cx - k * this.scale * 0.9, cy, w * 0.5, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  };

  Renderer.prototype.drawPlayer = function (sim, time) {
    if (!sim) return;
    var ctx = this.ctx, t = this.theme;
    var s = this.scale;
    var cx = this.sx(sim.x + 0.5);
    var cy = this.sy(sim.y + 0.39);
    if (sim.dead) return;
    var col = hexRgb(t.player);
    var acc = hexRgb(t.accent);

    ctx.save();
    this.glow(cx, cy, s * 1.2, col, 0.36);
    ctx.translate(cx, cy);

    if (sim.mode === 'ship') {
      var ang = Math.atan2(-sim.vy, Math.max(4, sim.speed));
      ang = Math.max(-0.55, Math.min(0.55, ang));
      ctx.rotate(ang);
      var bw = s * 1.05, bh = s * 0.62;
      // flame
      ctx.globalCompositeOperation = 'lighter';
      var fl = 0.7 + Math.random() * 0.5;
      ctx.beginPath();
      ctx.moveTo(-bw * 0.5, 0);
      ctx.lineTo(-bw * 0.5 - s * 0.55 * fl, -bh * 0.18);
      ctx.lineTo(-bw * 0.5 - s * 0.55 * fl, bh * 0.18);
      ctx.closePath();
      ctx.fillStyle = 'rgba(255,170,80,0.85)';
      ctx.fill();
      ctx.globalCompositeOperation = 'source-over';
      // body
      ctx.beginPath();
      ctx.moveTo(bw * 0.55, 0);
      ctx.lineTo(-bw * 0.42, -bh * 0.6);
      ctx.lineTo(-bw * 0.2, 0);
      ctx.lineTo(-bw * 0.42, bh * 0.6);
      ctx.closePath();
      var g = ctx.createLinearGradient(-bw * 0.4, 0, bw * 0.5, 0);
      g.addColorStop(0, 'rgba(' + acc + ',0.9)');
      g.addColorStop(1, '#ffffff');
      ctx.fillStyle = g;
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(bw * 0.02, 0, s * 0.09, 0, Math.PI * 2);
      ctx.fillStyle = '#0a0a18';
      ctx.fill();
    } else if (sim.mode === 'ball') {
      var r = s * 0.44;
      ctx.rotate(sim.x * 2.2);
      var bg = ctx.createRadialGradient(-r * 0.3, -r * 0.3, r * 0.08, 0, 0, r);
      bg.addColorStop(0, 'rgba(255,255,255,0.98)');
      bg.addColorStop(0.45, 'rgba(' + col + ',0.95)');
      bg.addColorStop(1, 'rgba(' + acc + ',0.65)');
      ctx.beginPath();
      ctx.arc(0, 0, r, 0, Math.PI * 2);
      ctx.fillStyle = bg;
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 2.4;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(0, 0, r * 0.58, -0.3, Math.PI * 1.2);
      ctx.strokeStyle = 'rgba(6,6,18,0.8)';
      ctx.lineWidth = r * 0.27;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(0, 0, r * 0.19, 0, Math.PI * 2);
      ctx.fillStyle = '#fff';
      ctx.fill();
    } else {
      // cube
      var sz = s * 0.9;
      var tilt = 0;
      if (!sim.onGround) tilt = Math.max(-0.16, Math.min(0.16, -sim.vy * 0.006));
      ctx.rotate(tilt);
      rr(ctx, -sz / 2, -sz / 2, sz, sz, sz * 0.2);
      var cg = ctx.createLinearGradient(-sz / 2, -sz / 2, sz / 2, sz / 2);
      cg.addColorStop(0, '#ffffff');
      cg.addColorStop(0.45, 'rgba(' + col + ',1)');
      cg.addColorStop(1, 'rgba(' + acc + ',1)');
      ctx.fillStyle = cg;
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 2;
      ctx.stroke();
      // face plate
      rr(ctx, -sz * 0.31, -sz * 0.31, sz * 0.62, sz * 0.62, sz * 0.11);
      ctx.fillStyle = 'rgba(6,8,24,0.82)';
      ctx.fill();
      ctx.fillStyle = '#ffffff';
      var es = sz * 0.085;
      ctx.fillRect(-sz * 0.18, -sz * 0.1, es, es * 1.5);
      ctx.fillRect(sz * 0.18 - es, -sz * 0.1, es, es * 1.5);
      // mouth
      ctx.strokeStyle = 'rgba(255,255,255,0.85)';
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.arc(0, sz * 0.09, sz * 0.08, 0.15, Math.PI - 0.15);
      ctx.stroke();
    }
    ctx.restore();
  };

  Renderer.prototype.drawFX = function (fx, behind) {
    var ctx = this.ctx;
    var self = this;
    ctx.save();
    if (behind) ctx.globalCompositeOperation = 'source-over';
    else ctx.globalCompositeOperation = 'lighter';
    for (var i = 0; i < fx.parts.length; i++) {
      var p = fx.parts[i];
      if (behind && p.add) continue;
      if (!behind && !p.add) continue;
      var a = Math.max(0, p.life / p.max);
      var sx = this.sx(p.x), sy = this.sy(p.y);
      if (sx < -40 || sx > this.w + 40) continue;
      ctx.globalAlpha = p.add ? a : a * 0.7;
      ctx.fillStyle = 'rgba(' + p.color + ',1)';
      var sz = p.size * this.scale * (0.4 + a * 0.8);
      ctx.beginPath();
      ctx.arc(sx, sy, Math.max(1, sz * 0.5), 0, Math.PI * 2);
      ctx.fill();
    }
    for (var j = 0; j < fx.rings.length; j++) {
      var r = fx.rings[j];
      var k = 1 - r.life / r.max;
      ctx.globalAlpha = (1 - k) * 0.85;
      ctx.strokeStyle = 'rgba(' + r.color + ',1)';
      ctx.lineWidth = 3 * (1 - k) + 0.5;
      ctx.beginPath();
      ctx.arc(this.sx(r.x), this.sy(r.y), r.size * this.scale * (0.18 + k * 0.9), 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
    if (!behind) {
      ctx.save();
      ctx.textAlign = 'center';
      for (var q = 0; q < fx.texts.length; q++) {
        var tx = fx.texts[q];
        var life = tx.life / tx.max;
        ctx.globalAlpha = Math.min(1, life * 2);
        ctx.fillStyle = 'rgba(' + tx.color + ',1)';
        ctx.font = '800 ' + Math.round(this.scale * 0.3) + 'px system-ui, sans-serif';
        ctx.fillText(tx.s, this.sx(tx.x), this.sy(tx.y) - (1 - life) * this.scale * 0.6);
      }
      ctx.restore();
    }
  };

  Renderer.prototype.post = function (fx, beat) {
    var ctx = this.ctx, w = this.w, h = this.h;
    // vignette
    var g = ctx.createRadialGradient(w / 2, h * 0.5, Math.min(w, h) * 0.35, w / 2, h * 0.55, Math.max(w, h) * 0.78);
    g.addColorStop(0, 'rgba(0,0,0,0)');
    g.addColorStop(1, 'rgba(0,0,0,0.62)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    if (fx.flash > 0.01) {
      ctx.fillStyle = 'rgba(' + fx.flashColor + ',' + Math.min(0.85, fx.flash) + ')';
      ctx.fillRect(0, 0, w, h);
    }
  };

  Renderer.prototype.shakeOffset = function (fx) {
    if (!fx.shake) return [0, 0];
    var a = fx.shake * fx.shake * 22;
    return [(Math.random() - 0.5) * a, (Math.random() - 0.5) * a];
  };

  function hexRgb(hex) {
    if (hex.indexOf('rgb') === 0) return hex.slice(4, -1);
    var h = hex.replace('#', '');
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    return parseInt(h.slice(0, 2), 16) + ',' + parseInt(h.slice(2, 4), 16) + ',' + parseInt(h.slice(4, 6), 16);
  }

  /* Small level silhouette for the menu cards. */
  function drawThumb(canvas, levelDef, opts) {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var w = canvas.clientWidth || 300;
    var h = canvas.clientHeight || 100;
    canvas.width = Math.floor(w * dpr);
    canvas.height = Math.floor(h * dpr);
    var ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var t = levelDef.theme;
    var grad = ctx.createLinearGradient(0, 0, 0, h);
    grad.addColorStop(0, t.sky0);
    grad.addColorStop(1, t.sky1);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);
    var L = root.GDEngine.buildLevel(levelDef);
    var sx = w / L.finishX;
    var base = h * 0.84;
    var sy = (h * 0.6) / ROOF;
    ctx.strokeStyle = 'rgba(' + hexRgb(t.accent) + ',0.18)';
    ctx.lineWidth = 1;
    for (var gx = 0; gx < w; gx += 18) { ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, h); ctx.stroke(); }
    ctx.strokeStyle = 'rgba(' + hexRgb(t.accent) + ',0.55)';
    ctx.beginPath(); ctx.moveTo(0, base); ctx.lineTo(w, base); ctx.stroke();
    for (var i = 0; i < L.objects.length; i++) {
      var o = L.objects[i];
      var x = o.x * sx;
      if (o.type === 'spike') {
        ctx.fillStyle = 'rgba(' + hexRgb(t.accent2) + ',0.9)';
        var hh = 0.75 * sy;
        if (o.dir === 1) {
          ctx.beginPath(); ctx.moveTo(x, base); ctx.lineTo(x + sx * 0.5, base - hh); ctx.lineTo(x + sx, base); ctx.fill();
        } else {
          var ry = base - ROOF * sy;
          ctx.beginPath(); ctx.moveTo(x, ry); ctx.lineTo(x + sx * 0.5, ry + hh); ctx.lineTo(x + sx, ry); ctx.fill();
        }
      } else if (o.type === 'block') {
        ctx.fillStyle = 'rgba(' + hexRgb(t.accent) + ',0.42)';
        ctx.fillRect(x, base - (o.y + o.h) * sy, Math.max(1.5, o.w * sx), o.h * sy);
      } else if (o.type === 'portal') {
        ctx.strokeStyle = o.kind === 'gravity' ? '#6fe8ff' : '#ff6fd6';
        ctx.lineWidth = 1.4;
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, base); ctx.stroke();
      } else if (o.type === 'coin') {
        ctx.fillStyle = '#ffd166';
        ctx.beginPath(); ctx.arc(x, base - (o.y + 0.4) * sy, 2, 0, Math.PI * 2); ctx.fill();
      } else if (o.type === 'lava') {
        ctx.fillStyle = '#ff8a2a';
        ctx.fillRect(x, base - 3, Math.max(2, o.w * sx), 3);
      }
    }
    ctx.fillStyle = 'rgba(255,255,255,0.9)';
    ctx.font = '800 10px system-ui, sans-serif';
    ctx.fillText(String((opts && opts.pct) || 0) + '%', w - 34, 18);
  }

  var RendererNS = {
    Renderer: Renderer,
    FX: FX,
    drawThumb: drawThumb,
    hexRgb: hexRgb
  };

  root.NERender = RendererNS;
})(typeof window !== 'undefined' ? window : this);
