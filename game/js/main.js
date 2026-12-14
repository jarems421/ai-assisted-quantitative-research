/* NEON DASH - game shell: state, input, HUD, menus, persistence. */
(function () {
  'use strict';

  var E = window.GDEngine;
  var R = window.NERender;
  var A = window.NEAudio;
  var LEVELS = (window.NEON_LEVELS && window.NEON_LEVELS.LEVELS) || [];
  var DEMOS = window.NEON_DEMOS || {};
  var STEP = E.STEP;
  var DEMO_RATE = 1 / (window.NEON_DEMO_HZ || 30);
  var DEMO_STEPS = Math.max(1, Math.round(DEMO_RATE / STEP));
  var STORE_KEY = 'neondash.v1';
  var hex = R.hexRgb;

  var $ = function (id) { return document.getElementById(id); };
  var canvas = $('game');
  var root = document.documentElement;
  var renderer = new R.Renderer(canvas);
  var audio = new A.AudioEngine();

  /* ------------------------------------------------------------- storage */

  var store = { v: 1, muted: false, shake: true, levels: {} };
  try {
    var raw = localStorage.getItem(STORE_KEY);
    if (raw) {
      var parsed = JSON.parse(raw);
      if (parsed && parsed.v === 1) {
        store.muted = !!parsed.muted;
        store.shake = parsed.shake !== false;
        store.levels = parsed.levels || {};
      }
    }
  } catch (e) { /* private mode */ }

  function save() {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(store)); } catch (e) { /* ignore */ }
  }

  function rec(id) {
    if (!store.levels[id]) store.levels[id] = { best: 0, mask: 0, clears: 0, bestTime: 0 };
    return store.levels[id];
  }

  function popcount(n) {
    var c = 0;
    while (n) { n &= n - 1; c++; }
    return c;
  }

  function coinsIn(def) {
    var n = 0;
    for (var i = 0; i < def.objects.length; i++) if (def.objects[i].type === 'coin') n++;
    return n;
  }

  function stars(def) {
    var r = rec(def.id);
    var s = 0;
    if (r.best >= 100) s++;
    var total = coinsIn(def);
    if (total > 0 && popcount(r.mask) >= total) s++;
    return s;
  }

  /* ---------------------------------------------------------------- state */

  var state = 'menu';
  var levelIndex = 0;
  var levelDef = null;
  var level = null;
  var sim = null;
  var practice = false;
  var attempts = 0;
  var checkpoint = null;
  var lastCpTime = -99;
  var held = false;
  var acc = 0;
  var stateT = 0;
  var resultShown = false;
  var newBest = false;
  var seen = null;
  var hudCache = {};
  var trailAcc = 0;
  var demo = null;
  var demoSeen = null;
  var demoAcc = 0;
  var demoWait = 0;
  var cards = [];

  /* ------------------------------------------------------------ utilities */

  function snap(ev) {
    return {
      jump: ev.jump, land: ev.land, pad: ev.pad, orb: ev.orb,
      coin: ev.coin, portal: ev.portal, die: ev.die, win: ev.win, flip: ev.flip
    };
  }

  function show(el, yes) {
    if (!el) return;
    el.classList.toggle('hidden', !yes);
  }

  function clickSound() {
    audio.ensure();
    audio.sfx('click');
  }

  function formatTime(t) {
    return (Math.round(t * 100) / 100).toFixed(2) + 's';
  }

  function applyTheme(theme) {
    if (!theme) return;
    root.style.setProperty('--accent', theme.accent);
    root.style.setProperty('--accent2', theme.accent2);
  }

  /* ---------------------------------------------------------------- menu */

  var cardsEl = $('cards');

  function buildMenu() {
    cardsEl.innerHTML = '';
    cards = [];
    LEVELS.forEach(function (def, i) {
      var r = rec(def.id);
      var total = coinsIn(def);
      var el = document.createElement('article');
      el.className = 'card';
      el.tabIndex = 0;
      el.setAttribute('role', 'button');
      el.setAttribute('aria-label', 'Play ' + def.name);
      el.innerHTML =
        '<div class="thumb"><canvas></canvas><span class="num">0' + (i + 1) + '</span></div>' +
        '<div class="card-main">' +
          '<h2>' + def.name + '</h2>' +
          '<p class="tagline">' + def.tagline + '</p>' +
          '<div class="stats">' +
            '<span>BEST <b class="c-best">' + r.best + '%</b></span>' +
            '<span>◆ <b class="c-coins">' + popcount(r.mask) + '/' + total + '</b></span>' +
            '<span class="pips">' + [1, 2, 3].map(function (n) {
              return '<i class="' + (n <= def.difficulty ? 'on' : '') + '"></i>';
            }).join('') + '</span>' +
          '</div>' +
        '</div>' +
        '<div class="card-actions">' +
          '<button class="btn play" type="button">PLAY</button>' +
          '<button class="btn train" type="button">TRAIN</button>' +
        '</div>';

      var thumbCanvas = el.querySelector('canvas');
      var playBtn = el.querySelector('.play');
      var trainBtn = el.querySelector('.train');

      el.addEventListener('click', function (e) {
        if (e.target === trainBtn) return;
        clickSound();
        startLevel(i, false);
      });
      el.addEventListener('keydown', function (e) {
        if (e.code === 'Enter') { clickSound(); startLevel(i, false); }
      });
      trainBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        clickSound();
        startLevel(i, true);
      });
      playBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        clickSound();
        startLevel(i, false);
      });

      cardsEl.appendChild(el);
      cards.push({ el: el, def: def, canvas: thumbCanvas });
    });

    // Thumbnails only after the nodes are laid out.
    requestAnimationFrame(function () { drawThumbs(); });
    refreshMeta();
  }

  function drawThumbs() {
    cards.forEach(function (c) {
      try { R.drawThumb(c.canvas, c.def, { pct: rec(c.def.id).best }); } catch (e) { /* noop */ }
    });
  }

  function refreshMeta() {
    var starsTotal = 0, clears = 0, coins = 0, coinsMax = 0;
    cards.forEach(function (c) {
      var r = rec(c.def.id);
      var total = coinsIn(c.def);
      starsTotal += stars(c.def);
      clears += r.clears;
      coins += popcount(r.mask);
      coinsMax += total;
      var best = c.el.querySelector('.c-best');
      if (best) best.textContent = r.best + '%';
      var cc = c.el.querySelector('.c-coins');
      if (cc) cc.textContent = popcount(r.mask) + '/' + total;
    });
    $('starTotal').textContent = '★ ' + starsTotal + '/' + cards.length * 2;
    $('clearTotal').textContent = clears + (clears === 1 ? ' clear' : ' clears');
    $('coinTotal').textContent = '◆ ' + coins + '/' + coinsMax;
    $('soundBtn').textContent = 'SOUND: ' + (store.muted ? 'OFF' : 'ON');
    $('shakeBtn').textContent = 'SHAKE: ' + (store.shake ? 'ON' : 'OFF');
  }

  /* ---------------------------------------------------------------- demo */

  function parseFlips(str) {
    if (!str) return null;
    var parts = String(str).split(',');
    var out = [];
    for (var i = 0; i < parts.length; i++) {
      if (parts[i] === '') continue;
      var n = parseInt(parts[i], 10);
      if (!isFinite(n) || n < 0) return null;
      out.push(n);
    }
    return out;
  }

  function startDemo() {
    if (!LEVELS.length) return;
    var def = LEVELS[0];
    var lv = E.buildLevel(def);
    var flips = parseFlips(DEMOS[def.id]);
    if (!flips) { demo = null; return; }
    demo = { level: lv, flips: flips, fi: 0, decisions: 0, held: false, sim: null };
    resetDemo();
  }

  function resetDemo() {
    if (!demo) return;
    demo.sim = new E.Sim(demo.level);
    demo.fi = 0;
    demo.decisions = 0;
    demo.held = false;
    demoAcc = 0;
    demoWait = 0;
    demoSeen = snap(demo.sim.ev);
    renderer.fx.clear();
  }

  function tickDemo(dt) {
    if (!demo || !demo.sim) return;
    var s = demo.sim;
    if (s.dead || s.won) {
      demoWait += dt;
      if (demoWait > 1.8) resetDemo();
      return;
    }
    demoAcc += dt;
    var guard = 0;
    while (demoAcc >= DEMO_RATE && guard++ < 6) {
      demoAcc -= DEMO_RATE;
      if (demo.fi < demo.flips.length && demo.decisions === demo.flips[demo.fi]) {
        demo.held = !demo.held;
        demo.fi++;
      }
      demo.decisions++;
      s.run(DEMO_STEPS, demo.held);
      if (s.dead || s.won) break;
    }
    var ev = s.ev;
    var fx = renderer.fx;
    var col = hex(demo.level.theme.accent2);
    var gold = '255,205,80';
    if (ev.coin !== demoSeen.coin) {
      fx.ring(s.x + 0.5, s.y + 0.5, gold, 0.9, 0.4);
      fx.burst(s.x + 0.5, s.y + 0.6, 8, { speed: 3, life: 0.45, color: gold, g: -4 });
    }
    if (ev.portal !== demoSeen.portal) {
      fx.burst(s.x + 0.5, s.y + 0.5, 10, { speed: 5, life: 0.5, color: hex(demo.level.theme.accent), g: 0 });
    }
    if (s.dead && demoSeen.die !== s.ev.die) {
      fx.burst(s.x + 0.5, s.y + 0.4, 30, { speed: 8, life: 0.8, color: col, g: -8 });
      demoWait = 0;
    }
    demoSeen = snap(ev);
  }

  /* ---------------------------------------------------------------- flow */

  function startLevel(i, train) {
    if (i < 0 || i >= LEVELS.length) return;
    levelIndex = i;
    levelDef = LEVELS[i];
    level = E.buildLevel(levelDef);
    practice = !!train;
    attempts = 0;
    applyTheme(levelDef.theme);
    state = 'play';
    stateT = 0;
    resultShown = false;
    acc = 0;
    held = false;
    renderer.fx.clear();
    show($('menu'), false);
    show($('pause'), false);
    show($('result'), false);
    show($('hud'), true);
    $('hudName').textContent = levelDef.name;
    $('practiceTag').classList.toggle('hidden', !practice);
    startRun();
  }

  function startRun() {
    attempts++;
    sim = new E.Sim(level);
    seen = snap(sim.ev);
    checkpoint = null;
    lastCpTime = -99;
    held = false;
    acc = 0;
    stateT = 0;
    state = 'play';
    resultShown = false;
    renderer.fx.clear();
    show($('pause'), false);
    show($('result'), false);
    show($('hud'), true);
    $('practiceTag').classList.toggle('hidden', !practice);
    $('practiceBtn').textContent = 'TRAIN: ' + (practice ? 'ON' : 'OFF');
    audio.play(levelDef, 0);
    updateHud(true);
  }

  function respawn() {
    if (!checkpoint) { startRun(); return; }
    sim.restore(checkpoint);
    seen = snap(sim.ev);
    held = false;
    acc = 0;
    stateT = 0;
    state = 'play';
    renderer.fx.clear();
    audio.play(levelDef, sim.time);
    updateHud(true);
  }

  function toMenu() {
    state = 'menu';
    sim = null;
    level = null;
    held = false;
    practice = false;
    checkpoint = null;
    audio.suspend();
    renderer.fx.clear();
    show($('hud'), false);
    show($('pause'), false);
    show($('result'), false);
    show($('menu'), true);
    applyTheme(LEVELS[0].theme);
    refreshMeta();
    drawThumbs();
    if (!demo) startDemo();
    else if (demo.sim && demo.sim.won) resetDemo();
  }

  function pauseGame() {
    if (state !== 'play') return;
    state = 'pause';
    held = false;
    audio.suspend();
    $('pauseTitle').textContent = levelDef.name;
    $('pProgress').textContent = Math.floor(sim.progress * 100) + '%';
    $('pAttempts').textContent = attempts;
    $('pCoins').textContent = sim.coinsCollected() + '/' + level.coinCount;
    $('practiceBtn').textContent = 'TRAIN: ' + (practice ? 'ON' : 'OFF');
    show($('pauseNote'), practice);
    show($('pause'), true);
    document.activeElement && document.activeElement.blur && document.activeElement.blur();
  }

  function resumeGame() {
    if (state !== 'pause') return;
    state = 'play';
    show($('pause'), false);
    audio.resume();
    $('pauseBtn').blur();
  }

  function togglePractice() {
    if (state !== 'play' && state !== 'pause') return;
    practice = !practice;
    checkpoint = null;
    lastCpTime = -99;
    $('practiceTag').classList.toggle('hidden', !practice);
    $('practiceBtn').textContent = 'TRAIN: ' + (practice ? 'ON' : 'OFF');
    show($('pauseNote'), practice);
  }

  function onDeath() {
    audio.sfx('die');
    var fx = renderer.fx;
    fx.burst(sim.x + 0.5, sim.y + 0.4, 46, {
      speed: 10, life: 0.9, size: 0.14, color: hex(levelDef.theme.accent2), g: -10
    });
    fx.ring(sim.x + 0.5, sim.y + 0.4, hex(levelDef.theme.accent), 2.4, 0.5);
    fx.flash = 0.42;
    fx.flashColor = '255,255,255';
    fx.shake = 1.15;
    state = 'dead';
    stateT = 0;
    held = false;
    var pct = Math.floor(sim.progress * 100);
    if (!practice) {
      var r = rec(levelDef.id);
      newBest = pct > r.best;
      if (pct > r.best) r.best = pct;
      r.mask = r.mask | sim.mask;
      save();
    } else {
      newBest = false;
    }
  }

  function onWin() {
    audio.sfx('win');
    var fx = renderer.fx;
    fx.burst(sim.x + 0.5, sim.y + 0.5, 80, {
      speed: 12, life: 1.4, size: 0.16, color: '255,220,120', g: -7
    });
    fx.ring(sim.x + 0.5, sim.y + 0.5, '255,255,255', 3.2, 0.8);
    fx.flash = 0.6;
    fx.flashColor = '255,245,200';
    fx.shake = 0.6;
    state = 'win';
    stateT = 0;
    held = false;
    if (!practice) {
      var r = rec(levelDef.id);
      newBest = r.best < 100;
      r.best = 100;
      r.clears++;
      r.mask = r.mask | sim.mask;
      if (!r.bestTime || sim.time < r.bestTime) r.bestTime = Math.round(sim.time * 100) / 100;
      save();
    } else {
      newBest = false;
    }
    refreshMeta();
  }

  function showResult(won) {
    resultShown = true;
    var r = rec(levelDef.id);
    var pct = Math.floor(sim.progress * 100);
    $('resultKicker').textContent = practice ? 'TRAINING' : (won ? 'LEVEL COMPLETE' : 'RUN ENDED');
    $('resultTitle').textContent = levelDef.name;
    $('resultPct').textContent = (won ? 100 : pct) + '%';
    $('rAttempts').textContent = attempts;
    $('rTime').textContent = formatTime(sim.time);
    $('rCoins').textContent = sim.coinsCollected() + '/' + level.coinCount;
    $('rBest').textContent = r.best + '%';
    var badge = $('resultBadge');
    if (practice) {
      badge.textContent = 'NOT SAVED';
      badge.style.background = 'rgba(255,255,255,0.14)';
      badge.style.color = '#eaf6ff';
      badge.style.boxShadow = 'none';
      show(badge, true);
    } else if (newBest || won) {
      badge.textContent = won ? 'CLEARED' : 'NEW BEST';
      badge.style.background = '';
      badge.style.color = '';
      badge.style.boxShadow = '';
      show(badge, true);
    } else {
      show(badge, false);
    }
    show($('nextBtn'), won && levelIndex < LEVELS.length - 1);
    $('resultHint').textContent = won ? 'SPACE to play again' : 'SPACE or tap to retry';
    show($('result'), true);
    document.activeElement && document.activeElement.blur && document.activeElement.blur();
  }

  function nextLevel() {
    if (levelIndex < LEVELS.length - 1) startLevel(levelIndex + 1, false);
    else toMenu();
  }

  /* ---------------------------------------------------------------- input */

  function unlockAudio() {
    audio.ensure();
    if (store.muted) audio.setMuted(true);
  }

  function pressJump() {
    if (state === 'play') { held = true; return; }
    if (state === 'dead') {
      if (!practice && resultShown && stateT > 0.2) startRun();
      return;
    }
    if (state === 'win') {
      if (resultShown && stateT > 0.3) startRun();
      return;
    }
    if (state === 'pause') resumeGame();
  }

  function releaseJump() { held = false; }

  window.addEventListener('keydown', function (e) {
    var k = e.code;
    // The rotate overlay owns these keys until it is dismissed.
    if (rotateBlocked() && (k === 'Escape' || k === 'KeyR' || k === 'KeyP' || k === 'KeyM')) {
      e.preventDefault();
      return;
    }
    if (k === 'Space' || k === 'ArrowUp' || k === 'KeyW' || k === 'ArrowDown') {
      var focus = document.activeElement;
      var onCard = focus && focus.classList && focus.classList.contains('card');
      var onButton = focus && focus.tagName === 'BUTTON';
      // In the menu, a focused control keeps its own key. Cards need a nudge.
      if (state === 'menu' && (onCard || onButton)) {
        if (onCard && k === 'Space') {
          e.preventDefault();
          if (!e.repeat) focus.click();
        }
        return;
      }
      if (rotateBlocked()) {
        if (!e.target || e.target.id !== 'portraitBtn') e.preventDefault();
        return;
      }
      e.preventDefault();
      if (e.repeat) return;
      unlockAudio();
      if (state === 'menu') { startLevel(0, false); return; }
      pressJump();
      return;
    }
    if (k === 'Escape') {
      e.preventDefault();
      if (state === 'play') pauseGame();
      else if (state === 'pause') resumeGame();
      else if (state === 'dead' || state === 'win') toMenu();
      return;
    }
    if (k === 'KeyR') {
      if (state === 'play' || state === 'pause' || state === 'dead' || state === 'win') startRun();
      return;
    }
    if (k === 'KeyP') {
      togglePractice();
      return;
    }
    if (k === 'KeyM') {
      toggleMute();
    }
  });

  window.addEventListener('keyup', function (e) {
    if (e.code === 'Space' || e.code === 'ArrowUp' || e.code === 'KeyW' || e.code === 'ArrowDown') {
      releaseJump();
    }
  });

  canvas.addEventListener('pointerdown', function (e) {
    e.preventDefault();
    unlockAudio();
    if (state === 'menu') { startLevel(0, false); return; }
    if (state === 'pause') { resumeGame(); return; }
    pressJump();
  });
  window.addEventListener('pointerup', releaseJump);
  window.addEventListener('pointercancel', releaseJump);
  window.addEventListener('blur', function () { held = false; });

  var autoPause = true;
  document.addEventListener('visibilitychange', function () {
    if (autoPause && document.hidden && state === 'play') pauseGame();
  });

  function toggleMute() {
    store.muted = !store.muted;
    audio.setMuted(store.muted);
    save();
    refreshMeta();
  }

  $('soundBtn').addEventListener('click', function () { unlockAudio(); toggleMute(); clickSound(); });
  $('shakeBtn').addEventListener('click', function () {
    store.shake = !store.shake;
    save();
    refreshMeta();
    clickSound();
  });
  $('pauseBtn').addEventListener('click', function () { clickSound(); pauseGame(); });
  $('resumeBtn').addEventListener('click', function () { clickSound(); resumeGame(); });
  $('restartBtn').addEventListener('click', function () { clickSound(); startRun(); });
  $('practiceBtn').addEventListener('click', function () { clickSound(); togglePractice(); });
  $('pauseMenuBtn').addEventListener('click', function () { clickSound(); toMenu(); });
  $('retryBtn').addEventListener('click', function () { clickSound(); startRun(); });
  $('nextBtn').addEventListener('click', function () { clickSound(); nextLevel(); });
  $('menuBtn').addEventListener('click', function () { clickSound(); toMenu(); });

  $('result').addEventListener('pointerdown', function (e) {
    if (e.target.closest && e.target.closest('button')) return;
    pressJump();
  });
  $('pause').addEventListener('pointerdown', function (e) {
    if (e.target.closest && e.target.closest('.panel')) return;
    resumeGame();
  });

  /* ------------------------------------------------------------------ HUD */

  function updateHud(force) {
    if (!sim || !level) return;
    var pct = Math.floor(sim.progress * 100);
    if (force || hudCache.pct !== pct) {
      hudCache.pct = pct;
      $('barFill').style.width = pct + '%';
      $('barPct').textContent = pct + '%';
    }
    var t = sim.time.toFixed(1) + 's';
    if (force || hudCache.t !== t) { hudCache.t = t; $('hudTime').textContent = t; }
    var c = sim.coinsCollected();
    if (force || hudCache.c !== c) {
      hudCache.c = c;
      $('hudCoins').textContent = '◆ ' + c + '/' + level.coinCount;
    }
    if (force || hudCache.a !== attempts) {
      hudCache.a = attempts;
      $('hudAttempts').textContent = 'TRY ' + attempts;
    }
  }

  /* --------------------------------------------------------------- events */

  function consume() {
    var ev = sim.ev, fx = renderer.fx;
    var col = hex(levelDef.theme.player);
    var acc2 = hex(levelDef.theme.accent2);
    var acc = hex(levelDef.theme.accent);
    if (ev.jump !== seen.jump) {
      fx.dust(sim.x + 0.5, sim.y, 1, col);
      audio.sfx('jump');
    }
    if (ev.land !== seen.land) {
      fx.dust(sim.x + 0.5, sim.y, 1, acc);
      audio.sfx('land');
    }
    if (ev.pad !== seen.pad) {
      fx.ring(sim.x + 0.5, sim.y + 0.4, '255,225,120', 1.2, 0.4);
      fx.burst(sim.x + 0.5, sim.y + 0.4, 12, { speed: 5, life: 0.5, color: '255,225,120', g: -2 });
      audio.sfx('pad');
    }
    if (ev.orb !== seen.orb) {
      fx.ring(sim.x + 0.5, sim.y + 0.5, '255,235,150', 1.3, 0.4);
      audio.sfx('orb');
    }
    if (ev.coin !== seen.coin) {
      var cx = sim.lastCoin ? sim.lastCoin.x : sim.x + 0.5;
      var cy = sim.lastCoin ? sim.lastCoin.y : sim.y + 0.6;
      fx.burst(cx, cy, 14, { speed: 4.5, life: 0.6, color: '255,205,80', g: -5 });
      fx.ring(cx, cy, '255,215,90', 0.8, 0.4);
      fx.text(cx, cy + 0.8, '+1', '255,215,90');
      audio.sfx('coin');
    }
    if (ev.portal !== seen.portal) {
      fx.burst(sim.x + 0.5, sim.y + 0.5, 18, { speed: 7, life: 0.6, color: acc, g: 0 });
      fx.ring(sim.x + 0.5, sim.y + 0.5, acc, 1.6, 0.45);
      audio.sfx('portal');
    }
    if (ev.flip !== seen.flip) {
      fx.burst(sim.x + 0.5, sim.y + 0.5, 8, { speed: 4, life: 0.4, color: acc2, g: 0 });
      audio.sfx('flip');
    }
    seen = snap(ev);
  }

  function trail(dt, s) {
    if (!s || s.dead) return;
    trailAcc += dt;
    if (trailAcc < 0.021) return;
    trailAcc = 0;
    var col = hex((state === 'menu' ? demo.level.theme : levelDef.theme).player);
    renderer.fx.p({
      x: s.x + 0.25 + Math.random() * 0.5,
      y: s.y + 0.15 + Math.random() * 0.5,
      vx: -1.6 - Math.random() * 1.4,
      vy: 0,
      g: 0,
      drag: 0.9,
      life: 0.32 + Math.random() * 0.16,
      size: 0.045 + Math.random() * 0.04,
      color: col,
      add: true
    });
  }

  function safeAhead(s) {
    if (!level) return false;
    var x1 = s.x + 3.2;
    for (var i = 0; i < level.objects.length; i++) {
      var o = level.objects[i];
      if (o.x > x1) break;
      if (o.x + (o.w || 1) < s.x - 0.5) continue;
      if (o.type === 'spike' || o.type === 'lava' || o.type === 'saw' ||
          (o.type === 'block' && o.y < 1.2)) return false;
    }
    return true;
  }

  function practiceCheck() {
    if (!practice || state !== 'play' || !sim || sim.dead || sim.won) return;
    if (!sim.onGround || sim.mode === 'ship') return;
    if (sim.time < lastCpTime + 1.15) return;
    if (sim.x < 4) return;
    if (!safeAhead(sim)) return;
    checkpoint = sim.snapshot();
    lastCpTime = sim.time;
    renderer.fx.ring(sim.x + 0.5, sim.y + 0.5, '120,255,190', 0.9, 0.4);
  }

  /* ----------------------------------------------------------------- draw */

  function draw(dt) {
    var s, lv, focus;
    if (state === 'menu') {
      s = demo ? demo.sim : null;
      lv = demo ? demo.level : null;
      focus = 0.55;
    } else {
      s = sim;
      lv = level;
      focus = 0.29;
    }
    if (!lv) return;
    renderer.setLevel(lv);
    renderer.camera(s || { x: 0, speed: lv.baseSpeed }, focus);
    var spb = 60 / lv.bpm;
    var phase = s ? (s.time % spb) / spb : 0;
    var pulse = Math.pow(1 - phase, 3);
    renderer.begin(s ? s.time : 0, pulse);

    var off = store.shake ? renderer.shakeOffset(renderer.fx) : [0, 0];
    var ctx = renderer.ctx;
    ctx.save();
    ctx.translate(off[0], off[1]);
    renderer.drawGround(s ? s.time : 0, pulse);
    renderer.drawRoof(s ? s.time : 0, pulse);
    if (s) renderer.drawTrail(s);
    renderer.drawObjects(s ? s.time : 0, pulse);
    renderer.drawFX(renderer.fx, true);
    if (s && !s.dead) renderer.drawPlayer(s, s ? s.time : 0);
    renderer.drawFX(renderer.fx, false);
    ctx.restore();
    renderer.post(renderer.fx, pulse);
  }

  /* ------------------------------------------------------------- main loop */

  var last = performance.now();
  var manualFrame = false;

  function frame(now) {
    var dt = Math.max(0, Math.min(0.05, (now - last) / 1000));
    last = now;

    audio.tick();

    if (state === 'play') {
      acc += dt;
      var steps = 0;
      while (acc >= STEP && steps < 16) {
        sim.step(held);
        acc -= STEP;
        steps++;
        if (sim.dead || sim.won) break;
      }
      if (steps >= 16) acc = 0;
      trail(dt, sim);
      practiceCheck();
      consume();
      if (sim.dead) onDeath();
      else if (sim.won) onWin();
      updateHud(false);
    } else if (state === 'dead') {
      stateT += dt;
      trail(dt, sim);
      if (practice && checkpoint) {
        if (stateT > 0.55) respawn();
      } else if (stateT > 0.5 && !resultShown) {
        showResult(false);
      }
    } else if (state === 'win') {
      stateT += dt;
      if (stateT > 0.75 && !resultShown) showResult(true);
    } else if (state === 'menu') {
      tickDemo(dt);
      if (demo && demo.sim) trail(dt, demo.sim);
    }

    if (state !== 'pause') renderer.fx.update(dt);
    draw(dt);
    if (!manualFrame) requestAnimationFrame(frame);
  }

  /* --------------------------------------------------------------- startup */

  window.addEventListener('resize', function () {
    renderer.resize();
    clearTimeout(window.__thumbTimer);
    window.__thumbTimer = setTimeout(drawThumbs, 120);
  });

  var portraitOk = false;
  var pausedForRotate = false;
  var pendingStart = null;

  function rotateBlocked() {
    return !$('rotate').classList.contains('hidden');
  }

  function dismissRotate() {
    portraitOk = true;
    show($('rotate'), false);
    if (pendingStart) {
      var p = pendingStart;
      pendingStart = null;
      pausedForRotate = false;
      startLevel(p.idx, p.train);
      return;
    }
    if (pausedForRotate && state === 'pause') resumeGame();
    pausedForRotate = false;
  }

  function checkOrientation() {
    var portrait = window.innerHeight > window.innerWidth && window.innerWidth < 820;
    var block = portrait && !portraitOk;
    if (block && !rotateBlocked() && state === 'play') {
      // Never leave a run going behind the overlay: the player cannot jump.
      pausedForRotate = true;
      pauseGame();
    }
    show($('rotate'), block);
    if (!block) {
      if (pausedForRotate && state === 'pause') resumeGame();
      pausedForRotate = false;
      if (pendingStart) {
        var p = pendingStart;
        pendingStart = null;
        startLevel(p.idx, p.train);
      }
    }
  }

  $('portraitBtn').addEventListener('click', function () {
    clickSound();
    dismissRotate();
  });
  window.addEventListener('resize', checkOrientation);

  audio.setMuted(store.muted);
  buildMenu();
  startDemo();
  applyTheme(LEVELS[0].theme);
  show($('hud'), false);
  show($('menu'), true);
  checkOrientation();

  var params = new URLSearchParams(window.location.search);
  var jumpTo = params.get('play');
  if (jumpTo) {
    var idx = -1;
    for (var i = 0; i < LEVELS.length; i++) if (LEVELS[i].id === jumpTo) idx = i;
    if (idx < 0) idx = 0;
    var trainFirst = params.get('train') === '1';
    // Do not start a run hidden behind the rotate overlay.
    if (rotateBlocked()) pendingStart = { idx: idx, train: trainFirst };
    else startLevel(idx, trainFirst);
  }

  // Test surface for automated checks only. Enable with ?debug=1.
  if (params.get('debug') === '1') {
    window.NEON_DASH = {
      get state() { return state; },
      get level() { return levelDef ? levelDef.id : null; },
      get sim() { return sim; },
      get demo() { return demo; },
      get audio() { return audio; },
      start: startLevel,
      resume: resumeGame,
      renderer: renderer,
      setAutoPause: function (v) { autoPause = !!v; },
      // Deterministic frame driver while the tab is backgrounded. It runs the
      // same loop as requestAnimationFrame and does not queue another frame.
      advance: function (ms, input) {
        if (input !== undefined) held = !!input;
        manualFrame = true;
        last = performance.now() - Math.max(1, Math.min(48, ms || 16.7));
        try { frame(performance.now()); } finally { manualFrame = false; }
      }
    };
  }

  requestAnimationFrame(frame);
})();
