/* NEON DASH - hand-authored levels.
 * Positions are in musical beats from the level start, so every hazard sits on
 * the soundtrack's grid. The builder converts beats to world units with the
 * level's BPM and speed portals. Y is height in units; the arena is 6.4 tall.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.NEON_LEVELS = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var ROOF = 6.4;

  function spike(b, y, dir) {
    return { type: 'spike', b: b, y: y || 0, dir: dir === -1 ? -1 : 1 };
  }
  function ceilSpike(b) {
    return { type: 'spike', b: b, y: ROOF - 1, dir: -1 };
  }
  function block(b, y, len, h) {
    return { type: 'block', b: b, y: y || 0, len: len == null ? 1 : len, h: h == null ? 1 : h };
  }
  function lava(b, len) {
    return { type: 'lava', b: b, len: len == null ? 0.6 : len };
  }
  function pad(b, dir) {
    return { type: 'pad', b: b, y: dir === -1 ? ROOF - 0.34 : 0, dir: dir === -1 ? -1 : 1 };
  }
  function orb(b, y, dir) {
    return { type: 'orb', b: b, y: y == null ? 2.2 : y, dir: dir === -1 ? -1 : 1 };
  }
  function saw(b, y, size) {
    return { type: 'saw', b: b, y: y || 0, size: size || 1.8 };
  }
  function coin(b, y) {
    return { type: 'coin', b: b, y: y == null ? 2.2 : y };
  }
  function grav(b, dir) {
    return { type: 'portal', kind: 'gravity', b: b, value: dir === -1 ? -1 : 1 };
  }
  function mode(b, value) {
    return { type: 'portal', kind: 'mode', b: b, value: value };
  }
  function speed(b, value) {
    return { type: 'speed', b: b, value: value };
  }
  // A hazard pair used for doubles: two touching spikes.
  function double(b) {
    return [spike(b), spike(b + 0.25)];
  }

  var THEMES = {
    neon: {
      sky0: '#04030f', sky1: '#1b0b3f', sky2: '#3a1160',
      accent: '#2fe8ff', accent2: '#ff3dcf', warm: '#ffd166',
      ground: '#08061a', grid: '#2fe8ff', player: '#8dfbff',
      ridge: '#120a2e', ridge2: '#1d1043'
    },
    voltage: {
      sky0: '#060310', sky1: '#240a3a', sky2: '#47104f',
      accent: '#ffe94a', accent2: '#b06bff', warm: '#ff9d3d',
      ground: '#0a0518', grid: '#ffe94a', player: '#fff3a1',
      ridge: '#150a2b', ridge2: '#22103f'
    },
    hyper: {
      sky0: '#0a0304', sky1: '#360910', sky2: '#5c1014',
      accent: '#ff8a2a', accent2: '#ff2d55', warm: '#ffd166',
      ground: '#10060a', grid: '#ff8a2a', player: '#ffe2b0',
      ridge: '#1e0a10', ridge2: '#2e0f16'
    }
  };

  var LEVELS = [];

  /* ---------------------------------------------------------------- 01 --- */
  var objects = [];
  function add() { for (var i = 0; i < arguments.length; i++) {
    var a = arguments[i];
    if (Array.isArray(a)) objects = objects.concat(a); else objects.push(a);
  } }
  objects = [];
  add(
    coin(4, 2.2),
    spike(5),
    spike(7.5),
    spike(10),
    double(12.5),
    block(15, 0, 1.5),
    spike(18),
    block(20.5, 0, 1.5),
    spike(23.5),
    spike(26),
    lava(28.5, 0.5),
    spike(31),
    pad(33.5),
    spike(36.5),
    spike(39),
    coin(49.2, 3.2),
    grav(41, -1),
    ceilSpike(45),
    ceilSpike(48),
    ceilSpike(50.5),
    grav(53, 1),
    spike(57),
    double(59.5),
    block(62, 0, 1.5),
    spike(65),
    lava(67.5, 0.5),
    spike(70),
    spike(72),
    coin(74.5, 2.35),
    pad(74.5),
    spike(77.5),
    spike(80)
  );

  LEVELS.push({
    id: 'neon',
    name: 'NEON ASCENT',
    tagline: 'Find the rhythm.',
    difficulty: 1,
    bpm: 120,
    baseSpeed: 8,
    track: 'neon',
    theme: THEMES.neon,
    outro: 3,
    objects: objects
  });

  /* ---------------------------------------------------------------- 02 --- */
  objects = [];
  add(
    coin(6, 2.2),
    spike(5),
    spike(7.5),
    spike(10),
    double(12.5),
    block(15, 0, 1.5),
    spike(17.5),
    mode(19, 'ball'),
    spike(21.5),
    ceilSpike(23.5),
    spike(26),
    ceilSpike(28.5),
    spike(31),
    coin(31, 3.9),
    mode(33.5, 'cube'),
    spike(36),
    speed(38, 10.4),
    spike(40.5),
    double(43),
    lava(45.5, 0.6),
    spike(48),
    pad(49.5),
    spike(52.5),
    coin(55.0, 3.4),
    orb(55.5, 2.3),
    lava(54.5, 1.0),
    spike(58.5),
    speed(60.5, 8.8),
    spike(63),
    ceilSpike(65.5),
    spike(68),
    double(70.5),
    lava(73, 0.7),
    spike(76)
  );

  LEVELS.push({
    id: 'voltage',
    name: 'VOLTAGE',
    tagline: 'Flip the world.',
    difficulty: 2,
    bpm: 126,
    baseSpeed: 8.8,
    track: 'voltage',
    theme: THEMES.voltage,
    outro: 3,
    objects: objects
  });

  /* ---------------------------------------------------------------- 03 --- */
  objects = [];
  add(
    coin(6, 2.3),
    spike(5),
    spike(7.5),
    spike(10),
    double(12.5),
    spike(15),
    mode(17, 'ship'),
    block(20, 0, 0.7, 2.4), spike(20, 2.4),
    block(23, 4.0, 0.7, 2.4), spike(23, 3.0, -1),
    block(26, 0, 0.7, 2.4), spike(26, 2.4),
    coin(27.5, 5.0),
    block(29, 4.0, 0.7, 2.4), spike(29, 3.0, -1),
    block(32, 0, 0.7, 2.4), spike(32, 2.4),
    block(35, 4.0, 0.7, 2.4), spike(35, 3.0, -1),
    mode(38, 'cube'),
    spike(41),
    speed(43, 11.2),
    spike(45.5),
    double(48),
    lava(51, 0.5),
    mode(53, 'ball'),
    spike(56),
    ceilSpike(58.5),
    spike(61),
    mode(63, 'cube'),
    spike(66),
    double(68.5),
    grav(71, -1),
    ceilSpike(74.5),
    coin(75.7, 4.6),
    ceilSpike(77.5),
    grav(80, 1),
    spike(83),
    double(85.5)
  );

  LEVELS.push({
    id: 'hyper',
    name: 'HYPERDRIVE',
    tagline: 'No brakes.',
    difficulty: 3,
    bpm: 132,
    baseSpeed: 9.6,
    track: 'hyper',
    theme: THEMES.hyper,
    outro: 3,
    objects: objects
  });

  return { LEVELS: LEVELS, THEMES: THEMES, ROOF: ROOF };
});
