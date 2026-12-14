#!/usr/bin/env node
/* Headless level verifier and demo-run generator.
 *
 * Plays every level with the real engine physics, using a beam search over
 * press/hold decisions at a fixed decision rate. If no route reaches the
 * finish, the level is not humanly playable and the tool fails.
 *
 *   node game/tools/verify_levels.js [--hz 30] [--beam 700] [--emit]
 */
'use strict';

const fs = require('fs');
const path = require('path');
const Engine = require(path.join(__dirname, '..', 'js', 'engine.js'));
const { LEVELS } = require(path.join(__dirname, '..', 'js', 'levels.js'));

const args = process.argv.slice(2);
function argNum(name, def) {
  const i = args.indexOf('--' + name);
  return i >= 0 ? Number(args[i + 1]) : def;
}
const HZ = argNum('hz', 30);
const BEAM = argNum('beam', 700);
const EMIT = args.includes('--emit');

const STEP = Engine.STEP;

function key(sim) {
  return (
    Math.round(sim.y * 8) + '|' +
    Math.round(sim.vy * 4) + '|' +
    sim.g + '|' +
    sim.modeIdx + '|' +
    (sim.onGround ? 1 : 0) + '|' +
    (sim.buf > 0 ? 1 : 0) + '|' +
    (sim.padCd > 0 ? 1 : 0) + '|' +
    (sim.orbCd > 0 ? 1 : 0)
  );
}

function verify(levelDef, opts) {
  const hz = opts.hz, beamWidth = opts.beam;
  const stepsPerDecision = Math.max(1, Math.round((1 / hz) / STEP));
  const level = Engine.buildLevel(levelDef);
  const start = new Engine.Sim(level);

  let frontier = [{ sim: start, hist: null }];
  let maxProgressX = 0;
  let deaths = 0;
  const maxDecisions = Math.ceil((level.endTime + 4) * hz);
  let solved = null;
  let hist = null;
  let peak = 0;

  for (let d = 0; d < maxDecisions; d++) {
    const next = new Map();
    outer:
    for (let i = 0; i < frontier.length; i++) {
      const base = frontier[i];
      for (let h = 0; h < 2; h++) {
        const held = h === 1;
        const sim = base.sim.clone();
        sim.run(stepsPerDecision, held);
        if (sim.dead) { deaths++; continue; }
        if (sim.x > maxProgressX) maxProgressX = sim.x;
        if (sim.won) {
          solved = sim;
          hist = { h: held, p: base.hist };
          break outer;
        }
        const k = key(sim);
        if (!next.has(k)) next.set(k, { sim, hist: { h: held, p: base.hist } });
      }
    }
    if (solved) break;

    let list = Array.from(next.values());
    peak = Math.max(peak, list.length);
    if (list.length > beamWidth) {
      const stride = list.length / beamWidth;
      const kept = [];
      for (let i = 0; i < beamWidth; i++) kept.push(list[Math.floor(i * stride)]);
      list = kept;
    }
    frontier = list;
    if (!frontier.length) break;
    maxProgressX = Math.max(maxProgressX, frontier[0].sim.x);
  }

  return {
    name: levelDef.name,
    id: levelDef.id,
    duration: level.endTime,
    coinCount: level.coinCount,
    solved: !!solved,
    hz,
    finalProgress: solved ? 1 : Math.min(1, maxProgressX / level.finishX),
    x: maxProgressX,
    finishX: level.finishX,
    frontier: frontier.length,
    peak,
    deaths,
    seconds: solved ? solved.time : null,
    hist
  };
}

function popcount(n) {
  let c = 0;
  while (n) { n &= n - 1; c++; }
  return c;
}

/* Coins are optional, so a finish route says nothing about them. Run a second,
 * mask-aware beam at 30 Hz and fail if any coin cannot be collected. */
function verifyCoins(levelDef, beamWidth) {
  const hz = 30;
  const steps = Math.max(1, Math.round((1 / hz) / STEP));
  const level = Engine.buildLevel(levelDef);
  const all = level.coinCount ? (1 << level.coinCount) - 1 : 0;
  if (!all) return { ok: true, count: 0, total: 0, best: 0 };

  let frontier = [new Engine.Sim(level)];
  let best = 0;
  let bestBits = 0;
  const maxDecisions = Math.ceil((level.endTime + 4) * hz);

  for (let d = 0; d < maxDecisions; d++) {
    const next = new Map();
    for (const base of frontier) {
      for (let h = 0; h < 2; h++) {
        const sim = base.clone();
        sim.run(steps, h === 1);
        if (sim.dead) continue;
        const bits = popcount(sim.mask);
        if (bits > bestBits) { bestBits = bits; best = sim.mask; }
        if (sim.mask === all) {
          return { ok: true, count: level.coinCount, total: level.coinCount, best };
        }
        const k = key(sim) + '|' + sim.mask;
        if (!next.has(k)) next.set(k, sim);
      }
    }
    let list = Array.from(next.values());
    if (list.length > beamWidth) {
      const stride = list.length / beamWidth;
      const kept = [];
      for (let i = 0; i < beamWidth; i++) kept.push(list[Math.floor(i * stride)]);
      list = kept;
    }
    frontier = list;
    if (!frontier.length) break;
  }
  return { ok: false, count: bestBits, total: level.coinCount, best };
}

function encodeFlips(hist) {
  const seq = [];
  let node = hist;
  while (node) { seq.push(node.h); node = node.p; }
  seq.reverse();
  let held = false;
  const flips = [];
  for (let i = 0; i < seq.length; i++) {
    if (seq[i] !== held) { flips.push(i); held = seq[i]; }
  }
  return flips.join(',');
}

let failed = 0;
const demos = {};
console.log('NEON DASH level verification');
console.log('decision rate: ' + HZ + ' Hz   beam: ' + BEAM);
console.log('');
for (const def of LEVELS) {
  const t0 = Date.now();
  const r = verify(def, { hz: HZ, beam: BEAM });
  const coins = verifyCoins(def, Math.max(4000, BEAM * 6));
  const ms = Date.now() - t0;
  const pct = (r.finalProgress * 100).toFixed(1);
  const ok = r.solved && coins.ok;
  const status = ok ? 'PASS' : 'FAIL';
  if (!ok) failed++;
  demos[def.id] = r.solved ? encodeFlips(r.hist) : '';
  console.log(
    status + '  ' + def.id.padEnd(9) +
    ' length ' + r.duration.toFixed(1).padStart(5) + 's' +
    '   finish at x=' + r.finishX.toFixed(1).padStart(6) +
    '   reached ' + pct.padStart(5) + '%' +
    (r.solved ? '   clear ' + r.seconds.toFixed(2) + 's' : '   stuck at x=' + r.x.toFixed(1)) +
    '   coins ' + (coins.count + '/' + coins.total).padStart(5) +
    '   peak ' + String(r.peak).padStart(4) +
    '   ' + ms + 'ms'
  );
}
console.log('');
if (failed) {
  console.log('RESULT: ' + failed + ' level(s) failed. Fix the layouts.');
  process.exit(1);
}
console.log('RESULT: all levels are completable at ' + HZ + ' Hz input and every coin is reachable.');

if (EMIT) {
  const out = path.join(__dirname, '..', 'js', 'demos.js');
  const body =
    '/* NEON DASH - verified attract-mode input scripts.\n' +
    ' * Generated by tools/verify_levels.js --emit. Each string lists the\n' +
    ' * 1/' + HZ + ' s decision indices where the held state flips, starting released.\n' +
    ' */\n' +
    'window.NEON_DEMO_HZ = ' + HZ + ';\n' +
    'window.NEON_DEMOS = ' + JSON.stringify(demos, null, 0) + ';\n';
  fs.writeFileSync(out, body);
  console.log('wrote ' + path.relative(process.cwd(), out));
}
