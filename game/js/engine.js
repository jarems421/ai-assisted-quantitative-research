/* NEON DASH - core simulation.
 * Pure logic: no DOM, no rendering, no audio. Runs in the browser and in Node,
 * so the level verifier can replay the exact same physics headlessly.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.GDEngine = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var STEP = 1 / 120;

  var PHYS = {
    STEP: STEP,
    GRAVITY: 64,        // cube fall acceleration, units/s^2
    BALL_GRAVITY: 92,
    JUMP: 18.2,         // gives a 2.59 unit apex, 0.569 s air time
    PAD: 22.5,
    ORB: 17.4,
    SHIP_UP: 52,
    SHIP_DOWN: 40,
    SHIP_MAX: 13.5,
    ROOF: 6.4,          // arena height in units
    PW: 0.78,           // player hitbox width
    PH: 0.78,           // player hitbox height
    INSET: 0.11,
    BUFFER: 0.12,       // orb press buffer in seconds
    COOLDOWN: 0.18,     // pad/orb retrigger guard
    BUCKET: 6
  };

  var MODES = ['cube', 'ship', 'ball'];

  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }

  function aabb(ax, ay, aw, ah, bx, by, bw, bh) {
    return ax < bx + bw && ax + aw > bx && ay < by + bh && ay + ah > by;
  }

  function round(v) { return Math.round(v * 1000) / 1000; }

  /* Turn a hand-authored level (beats + type) into world units. */
  function buildLevel(def) {
    var bpm = def.bpm || 120;
    var spb = 60 / bpm;
    var speed = def.baseSpeed;
    var src = def.objects.map(function (o, i) {
      var c = {};
      for (var k in o) c[k] = o[k];
      c.order = i;
      return c;
    }).sort(function (a, b) { return (a.b - b.b) || (a.order - b.order); });

    var objects = [];
    var coins = [];
    var x = 0;
    var t = 0;
    var prevB = 0;

    for (var i = 0; i < src.length; i++) {
      var o = src[i];
      x += (o.b - prevB) * spb * speed;
      t += (o.b - prevB) * spb;
      prevB = o.b;

      var obj = {
        type: o.type,
        x: x,
        y: o.y || 0,
        b: o.b,
        id: objects.length,
        order: o.order
      };

      if (o.type === 'block') {
        obj.w = (o.len == null ? 1 : o.len) * spb * speed;
        obj.h = o.h == null ? 1 : o.h;
      } else if (o.type === 'lava') {
        obj.w = (o.len == null ? 1 : o.len) * spb * speed;
        obj.h = 1;
      } else if (o.type === 'spike') {
        obj.w = 1; obj.h = 1;
        obj.dir = o.dir === -1 ? -1 : 1;
      } else if (o.type === 'saw') {
        obj.w = o.size || 1.8; obj.h = o.size || 1.8;
        obj.r = (o.size || 1.8) * 0.46;
        obj.spin = o.spin == null ? 1 : o.spin;
      } else if (o.type === 'pad') {
        obj.w = 1; obj.h = 0.34;
        obj.dir = o.dir === -1 ? -1 : 1;
      } else if (o.type === 'orb') {
        obj.w = 1; obj.h = 1;
        obj.dir = o.dir === -1 ? -1 : 1;
      } else if (o.type === 'portal' || o.type === 'speed') {
        obj.w = 0.9;
        obj.h = PHYS.ROOF;
        obj.y = 0;
        if (o.type === 'portal') { obj.kind = o.kind; obj.value = o.value; }
        else { obj.value = o.value; }
      } else if (o.type === 'coin') {
        obj.w = 0.9; obj.h = 0.9;
        obj.y = o.y || 0;
        obj.idx = coins.length;
        coins.push(obj);
      }

      if (o.type === 'speed') {
        speed = o.value;
      }
      objects.push(obj);
    }

    var outro = def.outro == null ? 3 : def.outro;
    t += outro * spb;
    var finishX = (x || 0) + outro * spb * speed;
    if (def.finishX != null) finishX = def.finishX;

    var buckets = [];
    for (var j = 0; j < objects.length; j++) {
      var ob = objects[j];
      var b0 = Math.floor(ob.x / PHYS.BUCKET);
      var b1 = Math.floor((ob.x + ob.w) / PHYS.BUCKET);
      for (var k = b0; k <= b1; k++) {
        if (!buckets[k]) buckets[k] = [];
        buckets[k].push(ob.id);
      }
    }

    return {
      def: def,
      id: def.id,
      name: def.name,
      bpm: bpm,
      spb: spb,
      baseSpeed: def.baseSpeed,
      objects: objects,
      coins: coins,
      coinCount: coins.length,
      buckets: buckets,
      finishX: finishX,
      endTime: t,
      theme: def.theme
    };
  }

  /* One playthrough. Advance with fixed steps of 1/120 s. */
  function Sim(level) {
    this.level = level;
    this.ev = {
      jump: 0, land: 0, pad: 0, orb: 0, coin: 0,
      portal: 0, die: 0, win: 0, flip: 0
    };
    this.reset();
  }

  Sim.prototype.reset = function () {
    this.x = 0;
    this.y = 0;
    this.prevY = 0;
    this.vy = 0;
    this.g = 1;
    this.mode = 'cube';
    this.modeIdx = 0;
    this.speed = this.level.baseSpeed;
    this.time = 0;
    this.onGround = true;
    this.dead = false;
    this.won = false;
    this.deathX = 0;
    this.mask = 0;
    this.buf = 0;
    this.padCd = 0;
    this.orbCd = 0;
    this.prevHeld = false;
    this.progress = 0;
    this.lastCoin = null;
  };

  Sim.prototype.snapshot = function () {
    return {
      x: this.x, y: this.y, prevY: this.prevY, vy: this.vy, g: this.g,
      mode: this.mode, modeIdx: this.modeIdx, speed: this.speed, time: this.time,
      onGround: this.onGround, mask: this.mask, padCd: this.padCd,
      orbCd: this.orbCd, buf: this.buf, progress: this.progress
    };
  };

  Sim.prototype.restore = function (s) {
    for (var k in s) this[k] = s[k];
    this.dead = false;
    this.won = false;
    this.prevHeld = true;
    this.buf = 0;
  };

  /* Independent copy for solvers and rewind. Keeps every field in sync. */
  Sim.prototype.clone = function () {
    var c = Object.create(Sim.prototype);
    for (var k in this) {
      if (Object.prototype.hasOwnProperty.call(this, k) && k !== 'ev') c[k] = this[k];
    }
    c.ev = { jump: 0, land: 0, pad: 0, orb: 0, coin: 0, portal: 0, die: 0, win: 0, flip: 0 };
    c.dead = false;
    c.won = false;
    c.cause = null;
    return c;
  };

  Sim.prototype.die = function (cause) {
    if (this.dead || this.won) return;
    this.dead = true;
    this.deathX = this.x;
    this.cause = cause || 'hazard';
    this.ev.die++;
  };

  Sim.prototype.setMode = function (mode) {
    if (mode === this.mode) return;
    this.mode = mode;
    this.modeIdx = MODES.indexOf(mode);
    if (mode === 'ship') {
      this.g = 1;
      this.vy = clamp(this.vy, -6, 6);
      this.onGround = false;
    } else if (mode === 'cube') {
      this.g = 1;
    } else if (mode === 'ball') {
      this.g = 1;
    }
    this.ev.portal++;
  };

  Sim.prototype.playerBox = function () {
    return {
      x: this.x + PHYS.INSET,
      y: this.y,
      w: PHYS.PW,
      h: PHYS.PH
    };
  };

  Sim.prototype.hitsHazard = function (o) {
    var p = this.playerBox();
    if (o.type === 'spike') {
      var hw = 0.4, hh = 0.56;
      var hx = o.x + 0.5 - hw / 2;
      // Near the tip: a ceiling spike bites low, a floor spike bites high.
      var hy = o.dir === -1 ? (o.y + 0.06) : (o.y + 0.3);
      return aabb(p.x, p.y, p.w, p.h, hx, hy, hw, hh);
    }
    if (o.type === 'lava') {
      return aabb(p.x, p.y, p.w, p.h, o.x, -1, o.w, 0.34);
    }
    if (o.type === 'saw') {
      var cx = o.x + o.w / 2, cy = o.y + o.h / 2;
      var nx = clamp(cx, p.x, p.x + p.w);
      var ny = clamp(cy, p.y, p.y + p.h);
      var dx = cx - nx, dy = cy - ny;
      return (dx * dx + dy * dy) < o.r * o.r;
    }
    return false;
  };

  Sim.prototype.collide = function () {
    var level = this.level;
    var p = this.playerBox();
    var b0 = Math.floor(p.x / PHYS.BUCKET) - 1;
    var b1 = Math.floor((p.x + p.w) / PHYS.BUCKET) + 1;

    for (var b = b0; b <= b1; b++) {
      var list = level.buckets[b];
      if (!list) continue;
      for (var i = 0; i < list.length; i++) {
        var o = level.objects[list[i]];

        // --- gates always trigger on x overlap ---
        if (o.type === 'portal') {
          if (this.x + 1 > o.x && this.x < o.x + o.w) {
            if (o.kind === 'gravity') {
              var ng = o.value < 0 ? -1 : 1;
              if (this.mode !== 'ship' && ng !== this.g) {
                this.g = ng;
                this.vy = 0;
                this.onGround = false;
                this.ev.flip++;
              }
            } else if (o.kind === 'mode') {
              this.setMode(o.value);
            }
          }
          continue;
        }
        if (o.type === 'speed') {
          if (this.x + 1 > o.x && this.x < o.x + o.w) this.speed = o.value;
          continue;
        }
        if (o.type === 'coin') {
          if (!(this.mask & (1 << o.idx)) &&
              aabb(p.x, p.y, p.w, p.h, o.x + 0.05, o.y + 0.05, 0.8, 0.8)) {
            this.mask |= (1 << o.idx);
            this.lastCoin = { x: o.x + 0.45, y: o.y + 0.45 };
            this.ev.coin++;
          }
          continue;
        }

        var overlap = aabb(p.x, p.y, p.w, p.h, o.x, o.y, o.w, o.h);
        if (!overlap) continue;

        if (o.type === 'block') {
          if (this.mode === 'ship') { this.die('block'); return; }
          if (this.g === 1) {
            if (this.prevY >= o.y + o.h - 0.02 && this.vy <= 0.001) {
              this.y = o.y + o.h;
              this.vy = 0;
              this.onGround = true;
              this.ev.land++;
            } else { this.die('block'); return; }
          } else {
            if (this.prevY + PHYS.PH <= o.y + 0.02 && this.vy >= -0.001) {
              this.y = o.y - PHYS.PH;
              this.vy = 0;
              this.onGround = true;
              this.ev.land++;
            } else { this.die('block'); return; }
          }
          continue;
        }

        if (o.type === 'pad') {
          if (this.padCd <= 0 && aabb(p.x, p.y, p.w, p.h, o.x, o.y, o.w, o.h)) {
            this.vy = o.dir * PHYS.PAD;
            this.onGround = false;
            this.padCd = PHYS.COOLDOWN;
            this.ev.pad++;
          }
          continue;
        }

        if (o.type === 'orb') {
          if (this.orbCd <= 0 && this.buf > 0 &&
              aabb(p.x, p.y, p.w, p.h, o.x, o.y, o.w, o.h)) {
            this.vy = o.dir * PHYS.ORB;
            this.onGround = false;
            this.buf = 0;
            this.orbCd = PHYS.COOLDOWN;
            this.ev.orb++;
          }
          continue;
        }

        if (this.hitsHazard(o)) { this.die(o.type); return; }
      }
    }
  };

  Sim.prototype.step = function (held) {
    if (this.dead || this.won) return;
    var dt = STEP;

    this.time += dt;
    var pressed = held && !this.prevHeld;
    this.prevHeld = held;
    if (pressed) this.buf = PHYS.BUFFER;
    else this.buf = Math.max(0, this.buf - dt);
    this.padCd = Math.max(0, this.padCd - dt);
    this.orbCd = Math.max(0, this.orbCd - dt);

    // --- vertical control ---
    if (this.mode === 'cube') {
      if (this.onGround && held) {
        this.vy = this.g * PHYS.JUMP;
        this.onGround = false;
        this.ev.jump++;
      }
      this.vy -= this.g * PHYS.GRAVITY * dt;
    } else if (this.mode === 'ball') {
      if (pressed) {
        this.g = -this.g;
        this.ev.flip++;
        this.onGround = false;
      }
      this.vy -= this.g * PHYS.BALL_GRAVITY * dt;
    } else {
      this.vy += (held ? PHYS.SHIP_UP : -PHYS.SHIP_DOWN) * dt;
      this.vy = clamp(this.vy, -PHYS.SHIP_MAX, PHYS.SHIP_MAX);
    }

    // --- horizontal is always constant ---
    this.prevY = this.y;
    this.x += this.speed * dt;
    this.y += this.vy * dt;
    this.onGround = false;

    this.collide();
    if (this.dead) { this.progress = clamp(this.x / this.level.finishX, 0, 1); return; }

    // --- arena bounds ---
    var ROOF = PHYS.ROOF;
    if (this.y < 0) {
      this.y = 0;
      if (this.vy < 0) this.vy = 0;
      if (this.g === 1 || this.mode === 'ship') this.onGround = true;
    }
    if (this.y + PHYS.PH > ROOF) {
      this.y = ROOF - PHYS.PH;
      if (this.vy > 0) this.vy = 0;
      if (this.g === -1 || this.mode === 'ship') this.onGround = true;
    }

    this.progress = clamp(this.x / this.level.finishX, 0, 1);
    if (this.x >= this.level.finishX) {
      this.won = true;
      this.progress = 1;
      this.ev.win++;
    }
  };

  /* Run n fixed steps with the same held value. */
  Sim.prototype.run = function (n, held) {
    for (var i = 0; i < n && !this.dead && !this.won; i++) this.step(held);
  };

  Sim.prototype.coinsCollected = function () {
    var n = 0;
    for (var i = 0; i < this.level.coinCount; i++) if (this.mask & (1 << i)) n++;
    return n;
  };

  return {
    STEP: STEP,
    PHYS: PHYS,
    MODES: MODES,
    buildLevel: buildLevel,
    Sim: Sim,
    clamp: clamp
  };
});
