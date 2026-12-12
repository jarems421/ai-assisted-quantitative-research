/* FORGEHALL pixel art: icons, hall scene, hammer, charts, sparks. No assets, no calls. */
(() => {
  'use strict';
  const PALETTE = {
    o: '#0a0806', s: '#a8b1ac', d: '#566360', l: '#d7ddd7',
    h: '#ffc45e', e: '#ff7a2f', r: '#b23b2e', p: '#e7d7b4',
    i: '#8a7657', w: '#7a5634', b: '#3a2a1c', m: '#6f7d4a', c: '#6f97a8',
  };
  const ICONS = {
    anvil: [
      '............',
      '..oooooooo..',
      '.olllllllllo',
      '.olsssssssso',
      '.odddddddddo',
      '..oooooooo..',
      '....oddo....',
      '....oddo....',
      '...obbbbo...',
      '..obbbbbbo..',
      '..oooooooo..',
      '............',
    ],
    hammer: [
      '.....oooo...',
      '....ollllo..',
      '...ollllllo.',
      '...olsssslo.',
      '....obbbbo..',
      '.....obbo...',
      '.....obbo...',
      '.....obbo...',
      '.....obbo...',
      '.....obbo...',
      '....oobboo..',
      '............',
    ],
    flame: [
      '......e.....',
      '.....ehe....',
      '....ehhhe...',
      '...eheeehe..',
      '...eheeehe..',
      '..eheeeehhe.',
      '..eheeeehhe.',
      '..eheeeehhe.',
      '...eeeeeee..',
      '....ooeoo...',
      '............',
      '............',
    ],
    blade: [
      '.........o..',
      '........olo.',
      '.......ollo.',
      '......ollo..',
      '.....ollo...',
      '....ollo....',
      '.h.ollo.....',
      '.hholo......',
      '.hhoo.......',
      'ohho........',
      '.oo.........',
      '............',
    ],
    shield: [
      '.oooooooooo.',
      'ollllllllllo',
      'olsssssssslo',
      'olseeeeeeclo',
      'olseeeeecclo',
      'olseeeeecclo',
      '.olseeeclo..',
      '.olseeeclo..',
      '..olseeclo..',
      '...olsclo...',
      '....oooo....',
      '............',
    ],
    chest: [
      '............',
      '..oooooooo..',
      '.obbbbbbbbo.',
      '.obsbbbbso..',
      '.obbooooobo.',
      '.obbolllobo.',
      '.obbolhhobo.',
      '.obsbbbbso..',
      '.obbbbbbbbo.',
      '..oooooooo..',
      '............',
      '............',
    ],
    scroll: [
      '..oooooooo..',
      '.oppppppppo.',
      '.opiiiiiipo.',
      '.oppppppppo.',
      '.opiiiiippo.',
      '.oppppppppo.',
      '.opiiiiiipo.',
      '.oppppppppo.',
      '..oooooooo..',
      '............',
      '............',
      '............',
    ],
    lock: [
      '....oooo....',
      '...oddddo...',
      '...od..do...',
      '...od..do...',
      '..oooooooo..',
      '..ollllllo..',
      '..olsooslo..',
      '..olsooslo..',
      '..ollllllo..',
      '..oooooooo..',
      '............',
      '............',
    ],
    close: [
      '............',
      '..s......s..',
      '...s....s...',
      '....s..s....',
      '.....ss.....',
      '.....ss.....',
      '....s..s....',
      '...s....s...',
      '..s......s..',
      '............',
      '............',
      '............',
    ],
    copy: [
      '............',
      '..ssssss....',
      '..spppps....',
      '..sp..ps....',
      '..sp..ps....',
      '..spppps....',
      '....ssssss..',
      '....spppps..',
      '....sp..ps..',
      '....spppps..',
      '....ssssss..',
      '............',
    ],
    chev: [
      '............',
      '...s........',
      '....s.......',
      '.....s......',
      '......s.....',
      '......s.....',
      '.....s......',
      '....o.......',
      '...o........',
      '............',
      '............',
      '............',
    ],
    clock: [
      '....oooo....',
      '..ooddddoo..',
      '.od.o..o.do.',
      '.od.o..o.do.',
      'od..o..o..do',
      'od..oooo..do',
      '.od......do.',
      '.od......do.',
      '..ooddddoo..',
      '....oooo....',
      '............',
      '............',
    ],
    warn: [
      '.....oo.....',
      '....oeeo....',
      '....oeeo....',
      '...oeeeeo...',
      '...oeeeeo...',
      '..oeeeeeeo..',
      '..oeeeeeeo..',
      '.oeeeeeeeeo.',
      '.oeeeeeeeeo.',
      'oooooooooooo',
      '.oooooooooo.',
      '............',
    ],
    spark: [
      '............',
      '......h.....',
      '.....hoh....',
      '..h..oeo..h.',
      '...hoeeeh...',
      '....eoooe...',
      '...hoeeeh...',
      '..h..oeo..h.',
      '.....hoh....',
      '......h.....',
      '............',
      '............',
    ],
    run: [
      '............',
      '..oooooo....',
      '..ollllo....',
      '..oloolo....',
      '..ollllo....',
      '..oooooo....',
      '.....ollllo.',
      '.....oloolo.',
      '.....ollllo.',
      '.....oooooo.',
      '............',
      '............',
    ],
  };

  function icon(name, cls = '') {
    const rows = ICONS[name] || ICONS.warn;
    let body = '';
    rows.forEach((row, y) => {
      let x = 0;
      while (x < 12) {
        const ch = row[x] || '.';
        let end = x + 1;
        while (end < 12 && (row[end] || '.') === ch) end += 1;
        if (ch !== '.' && PALETTE[ch]) {
          body += `<rect x="${x}" y="${y}" width="${end - x}" height="1" fill="${PALETTE[ch]}"/>`;
        }
        x = end;
      }
    });
    return `<svg class="px ${cls}" viewBox="0 0 12 12" width="12" height="12" shape-rendering="crispEdges" aria-hidden="true" focusable="false">${body}</svg>`;
  }

  function paint(root = document) {
    root.querySelectorAll('[data-art]').forEach((node) => {
      node.innerHTML = icon(node.dataset.art, node.dataset.artClass || '');
    });
  }

  // ------------------------------------------------------------------ scene
  const animations = [];
  let running = false;

  function frame(now) {
    running = false;
    for (let i = animations.length - 1; i >= 0; i -= 1) {
      const item = animations[i];
      if (!item.canvas.isConnected) {
        animations.splice(i, 1);
        continue;
      }
      try { item.draw(now); } catch (error) { animations.splice(i, 1); }
    }
    if (animations.length && !running) {
      running = true;
      requestAnimationFrame(frame);
    }
  }

  function animate(canvas, draw) {
    if (!canvas || canvas._forgehallAnim) return;
    canvas._forgehallAnim = true;
    animations.push({ canvas, draw });
    if (!running) {
      running = true;
      requestAnimationFrame(frame);
    }
  }

  function scene(canvas, mode = 'hall') {
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    canvas.width = 320;
    canvas.height = 180;
    ctx.imageSmoothingEnabled = false;
    const embers = Array.from({ length: 30 }, () => ({
      x: 42 + Math.random() * 30,
      y: 118 + Math.random() * 24,
      vy: 0.15 + Math.random() * 0.35,
      vx: (Math.random() - 0.5) * 0.12,
      life: Math.random() * 4,
    }));
    let last = 0;
    const draw = (now) => {
      if (now - last < 90) return;
      last = now;
      renderScene(ctx, embers, now, mode);
    };
    draw(0);
    animate(canvas, draw);
  }

  function renderScene(ctx, embers, now, mode) {
    const flicker = 0.55 + 0.12 * Math.sin(now / 280) + Math.random() * 0.06;
    ctx.fillStyle = '#0b0908';
    ctx.fillRect(0, 0, 320, 180);
    // stone wall
    for (let y = 0; y < 142; y += 9) {
      ctx.fillStyle = (y / 9) % 2 ? '#100d0a' : '#0e0b09';
      ctx.fillRect(0, y, 320, 8);
      ctx.fillStyle = '#15100c';
      for (let x = ((y / 9) % 2) * 13 - 13; x < 320; x += 27) {
        ctx.fillRect(x, y, 1, 8);
      }
    }
    // faint ceiling beams
    ctx.fillStyle = '#171008';
    ctx.fillRect(0, 0, 320, 7);
    ctx.fillStyle = '#241708';
    for (let x = 0; x < 320; x += 54) ctx.fillRect(x, 0, 6, 12);
    // floor
    ctx.fillStyle = '#16110c';
    ctx.fillRect(0, 142, 320, 38);
    ctx.fillStyle = '#1d1610';
    for (let x = 0; x < 320; x += 21) ctx.fillRect(x, 142, 1, 38);
    for (let y = 148; y < 180; y += 11) ctx.fillRect(0, y, 320, 1);

    // furnace arch (left)
    ctx.fillStyle = '#241a12';
    ctx.fillRect(22, 62, 68, 84);
    ctx.fillStyle = '#2f2217';
    for (let y = 66; y < 142; y += 11) {
      for (let x = 26 + ((y / 11) % 2) * 7; x < 88; x += 21) {
        ctx.fillRect(x, y, 16, 8);
      }
    }
    ctx.fillStyle = '#0b0908';
    ctx.fillRect(33, 84, 48, 58);
    ctx.beginPath();
    ctx.arc(57, 85, 24, Math.PI, 0);
    ctx.fill();
    // fire core
    ctx.fillStyle = `rgba(255,86,20,${0.16 + flicker * 0.12})`;
    ctx.fillRect(29, 74, 56, 68);
    ctx.fillStyle = `rgba(255,122,47,${0.25 + flicker * 0.2})`;
    ctx.fillRect(38, 100, 38, 42);
    ctx.fillStyle = '#7a2a0d';
    ctx.fillRect(40, 130, 34, 12);
    ctx.fillStyle = '#ff7a2f';
    ctx.fillRect(42, 132, 30, 9);
    ctx.fillStyle = '#ffc45e';
    for (let i = 0; i < 10; i += 1) {
      const x = 42 + ((i * 37 + Math.floor(now / 130)) % 29);
      const y = 129 + ((i * 11) % 11);
      ctx.fillRect(x, y, 2, 1);
    }
    ctx.fillStyle = '#3a1208';
    ctx.fillRect(44, 136, 6, 5);
    ctx.fillRect(56, 134, 8, 7);
    ctx.fillRect(66, 137, 4, 4);
    ctx.fillStyle = '#5c1d0c';
    ctx.fillRect(41, 140, 32, 2);
    // furnace stones
    ctx.fillStyle = '#3b2b1c';
    ctx.fillRect(18, 58, 76, 5);
    ctx.fillStyle = '#57402a';
    ctx.fillRect(18, 58, 76, 1);

    // hanging chains
    for (const x of [122, 148, 262]) {
      ctx.fillStyle = '#3c4544';
      for (let y = 0; y < 54; y += 4) ctx.fillRect(x + (y % 8 ? 1 : 0), y, 1, 2);
      ctx.fillStyle = '#566360';
      ctx.fillRect(x - 2, 52, 5, 2);
    }

    // workbench right
    ctx.fillStyle = '#33251a';
    ctx.fillRect(236, 112, 74, 6);
    ctx.fillStyle = '#4b3724';
    ctx.fillRect(236, 112, 74, 1);
    ctx.fillStyle = '#241a12';
    ctx.fillRect(242, 118, 4, 24);
    ctx.fillRect(296, 118, 4, 24);
    // tools on bench
    ctx.fillStyle = '#6d7875';
    ctx.fillRect(250, 104, 10, 2);
    ctx.fillRect(252, 100, 2, 12);
    ctx.fillStyle = '#3c4544';
    ctx.fillRect(272, 98, 2, 14);
    ctx.fillRect(268, 98, 10, 3);
    ctx.fillStyle = '#7a5634';
    ctx.fillRect(288, 102, 3, 10);
    // barrel
    ctx.fillStyle = '#3b2a1b';
    ctx.fillRect(210, 128, 20, 22);
    ctx.fillStyle = '#5a4228';
    ctx.fillRect(211, 130, 18, 2);
    ctx.fillRect(211, 140, 18, 2);
    ctx.fillRect(211, 147, 18, 2);

    // anvil on stump (hero)
    const ax = 150;
    const ay = 104;
    // stump with rings
    ctx.fillStyle = '#2a1d12';
    ctx.fillRect(ax + 18, ay + 22, 26, 22);
    ctx.fillStyle = '#3b2a1a';
    ctx.fillRect(ax + 18, ay + 22, 26, 3);
    ctx.fillRect(ax + 18, ay + 22, 2, 22);
    ctx.fillStyle = '#4b3724';
    ctx.fillRect(ax + 22, ay + 24, 3, 1);
    ctx.fillRect(ax + 34, ay + 24, 4, 1);
    // anvil body
    ctx.fillStyle = '#4e5856';
    ctx.fillRect(ax + 20, ay + 16, 22, 7);
    ctx.fillRect(ax + 24, ay + 12, 14, 5);
    ctx.fillRect(ax + 13, ay + 8, 36, 5);
    ctx.fillStyle = '#a8b1ac';
    ctx.fillRect(ax + 12, ay + 5, 40, 4);
    ctx.fillRect(ax + 4, ay + 6, 8, 2);
    ctx.fillRect(ax + 48, ay + 7, 4, 2);
    ctx.fillStyle = '#d7ddd7';
    ctx.fillRect(ax + 18, ay + 5, 22, 1);
    ctx.fillStyle = '#0a0806';
    ctx.fillRect(ax + 12, ay + 9, 40, 1);
    ctx.fillStyle = '#323b3a';
    ctx.fillRect(ax + 24, ay + 17, 14, 2);
    // resting hammer
    ctx.fillStyle = '#7a5634';
    ctx.fillRect(ax + 58, ay + 2, 2, 16);
    ctx.fillStyle = '#a8b1ac';
    ctx.fillRect(ax + 53, ay - 1, 12, 4);
    ctx.fillStyle = '#566360';
    ctx.fillRect(ax + 53, ay + 2, 12, 1);
    ctx.fillStyle = '#d7ddd7';
    ctx.fillRect(ax + 55, ay - 1, 5, 1);

    // sparks from the fire
    for (const spark of embers) {
      spark.y -= spark.vy;
      spark.x += spark.vx + Math.sin((now + spark.life * 1000) / 900) * 0.05;
      if (spark.y < 66 || spark.x < 18 || spark.x > 92) {
        spark.x = 42 + Math.random() * 30;
        spark.y = 128 + Math.random() * 12;
      }
      ctx.fillStyle = Math.random() > 0.85 ? '#ffc45e' : '#ff7a2f';
      ctx.fillRect(Math.round(spark.x), Math.round(spark.y), 1, 1);
    }

    // ember pool under anvil
    ctx.fillStyle = 'rgba(255,122,47,0.06)';
    ctx.fillRect(120, 146, 100, 3);

    // vignette dither
    ctx.fillStyle = 'rgba(5,4,3,0.55)';
    for (let x = 0; x < 320; x += 2) {
      const depth = Math.max(0, 34 - x) / 34;
      for (let y = 0; y < 180; y += 2) {
        if (depth > 0.5 && (x + y) % 4 === 0) ctx.fillRect(x, y, 2, 2);
        else if (depth > 0.85) ctx.fillRect(x, y, 2, 2);
      }
    }
    for (let x = 320; x > 280; x -= 2) {
      const depth = (x - 280) / 40;
      for (let y = 0; y < 180; y += 2) {
        if (depth > 0.55 && (x + y) % 4 === 0) ctx.fillRect(x, y, 2, 2);
      }
    }
    if (mode === 'dim') {
      ctx.fillStyle = 'rgba(8,6,4,0.35)';
      ctx.fillRect(0, 0, 320, 180);
    }
  }

  // ----------------------------------------------------------------- hammer
  function hammer(canvas, active = true) {
    if (!canvas) return;
    canvas.width = 120;
    canvas.height = 84;
    const ctx = canvas.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    const draw = (now) => {
      ctx.clearRect(0, 0, 120, 84);
      // stump
      ctx.fillStyle = '#2a1d12';
      ctx.fillRect(38, 62, 46, 18);
      ctx.fillStyle = '#4b3724';
      ctx.fillRect(38, 62, 46, 2);
      ctx.fillStyle = '#33251a';
      for (let x = 42; x < 82; x += 8) ctx.fillRect(x, 66, 1, 14);
      // anvil
      ctx.fillStyle = '#4e5856';
      ctx.fillRect(28, 50, 66, 6);
      ctx.fillRect(44, 56, 34, 6);
      ctx.fillRect(24, 47, 74, 4);
      ctx.fillStyle = '#a8b1ac';
      ctx.fillRect(24, 44, 74, 4);
      ctx.fillRect(18, 44, 8, 3);
      ctx.fillStyle = '#d7ddd7';
      ctx.fillRect(36, 44, 26, 1);
      ctx.fillStyle = '#0a0806';
      ctx.fillRect(24, 48, 74, 1);
      // hammer
      let phase = 0;
      if (active) {
        const cycle = 1250;
        const local = (now % cycle) / cycle;
        phase = local < 0.62 ? local / 0.62 : 1;
      }
      const angle = -1.15 + phase * 1.75;
      ctx.save();
      ctx.translate(96, 22);
      ctx.rotate(angle);
      ctx.fillStyle = '#7a5634';
      ctx.fillRect(-2, 0, 5, 28);
      ctx.fillStyle = '#a8b1ac';
      ctx.fillRect(-10, -6, 22, 11);
      ctx.fillStyle = '#566360';
      ctx.fillRect(-10, 3, 22, 3);
      ctx.fillStyle = '#d7ddd7';
      ctx.fillRect(-6, -5, 10, 2);
      ctx.restore();
      if (active && phase > 0.92) {
        const fade = 1 - (phase - 0.92) / 0.08;
        ctx.fillStyle = `rgba(255,196,94,${0.85 * fade})`;
        for (let i = 0; i < 9; i += 1) {
          const dx = (i % 3 - 1) * (3 + i);
          const dy = -2 - (i % 4) * 3;
          ctx.fillRect(48 + dx, 44 + dy, 2, 2);
        }
        ctx.fillStyle = `rgba(255,122,47,${0.5 * fade})`;
        ctx.fillRect(40, 42, 28, 2);
      }
    };
    draw(performance.now());
    if (active) animate(canvas, draw);
  }

  // ----------------------------------------------------------------- charts
  function chart(canvas, values, options = {}) {
    if (!canvas) return;
    const w = canvas.width = 320;
    const h = canvas.height = 126;
    const ctx = canvas.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, w, h);
    if (!Array.isArray(values) || values.length < 2) {
      ctx.fillStyle = '#8a7a62';
      ctx.font = '14px VT323, monospace';
      ctx.fillText('NO SERIES YET', 10, 62);
      return;
    }
    const pad = { l: 8, r: 8, t: 12, b: 14 };
    let min = Math.min(...values);
    let max = Math.max(...values);
    if (max - min < 1e-9) { max += 0.001; min -= 0.001; }
    if (options.zero) { max = Math.max(max, 0); min = Math.min(min, 0); }
    const span = max - min || 1;
    const x = (index) => pad.l + (index / (values.length - 1)) * (w - pad.l - pad.r);
    const y = (value) => pad.t + (1 - (value - min) / span) * (h - pad.t - pad.b);
    // grid dither
    for (let row = 0; row <= 4; row += 1) {
      const gy = Math.round(pad.t + row * (h - pad.t - pad.b) / 4);
      for (let gx = pad.l; gx < w - pad.r; gx += 4) {
        ctx.fillStyle = row === 4 ? '#463729' : '#2c231a';
        ctx.fillRect(gx, gy, 2, 1);
      }
    }
    const zero = options.zero ? y(0) : y(values[0]);
    const color = options.cold ? '#6f97a8' : '#ff7a2f';
    const hot = options.cold ? '#c3dbe4' : '#ffc45e';
    // dithered area
    for (let px = pad.l; px < w - pad.r; px += 1) {
      const index = Math.round((px - pad.l) / (w - pad.l - pad.r) * (values.length - 1));
      const py = Math.round(y(values[index]));
      for (let py2 = py; py2 < (options.zero ? Math.max(zero, py) : h - pad.b); py2 += 2) {
        if ((px + py2) % 4 === 0) {
          ctx.fillStyle = options.cold ? 'rgba(111,151,168,0.22)' : 'rgba(255,122,47,0.20)';
          ctx.fillRect(px, py2, 1, 1);
        }
      }
    }
    // stepped line
    ctx.fillStyle = color;
    for (let index = 1; index < values.length; index += 1) {
      const x0 = Math.round(x(index - 1));
      const y0 = Math.round(y(values[index - 1]));
      const x1 = Math.round(x(index));
      const y1 = Math.round(y(values[index]));
      ctx.fillRect(x0, Math.min(y0, y1), Math.max(1, x1 - x0), 2);
      ctx.fillRect(x1, Math.min(y0, y1), 2, Math.max(2, Math.abs(y1 - y0)));
    }
    // zero line
    if (options.zero || values[0] === 0) {
      ctx.fillStyle = '#5a4a37';
      const zy = Math.round(options.zero ? zero : y(0));
      for (let gx = pad.l; gx < w - pad.r; gx += 3) ctx.fillRect(gx, zy, 1, 1);
    }
    // final marker
    const lastX = Math.round(x(values.length - 1));
    const lastY = Math.round(y(values[values.length - 1]));
    ctx.fillStyle = hot;
    ctx.fillRect(lastX - 4, lastY - 1, 4, 3);
    ctx.fillStyle = '#0a0806';
    ctx.fillRect(lastX - 4, lastY, 1, 1);
  }

  function bars(canvas, series) {
    if (!canvas) return;
    const w = canvas.width = 320;
    const h = canvas.height = 110;
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, w, h);
    if (!Array.isArray(series) || !series.length) {
      ctx.fillStyle = '#8a7a62';
      ctx.font = '14px VT323, monospace';
      ctx.fillText('NO SIGNAL SERIES YET', 10, 56);
      return;
    }
    const values = series.map((row) => Number(row.ic) || 0);
    const top = Math.max(0.1, ...values);
    const bottom = Math.min(-0.1, ...values);
    const zero = 10 + (top / (top - bottom)) * 86;
    const step = (w - 16) / values.length;
    const width = Math.max(2, Math.min(7, Math.floor(step) - 1));
    for (let row = 0; row <= 2; row += 1) {
      const gy = Math.round(10 + row * 43);
      for (let gx = 8; gx < w - 8; gx += 4) {
        ctx.fillStyle = '#2c231a';
        ctx.fillRect(gx, gy, 2, 1);
      }
    }
    values.forEach((value, index) => {
      const height = Math.max(1, Math.abs(value) / (top - bottom) * 86);
      const bx = 8 + index * step;
      ctx.fillStyle = value >= 0 ? '#ff7a2f' : '#6f97a8';
      if (value >= 0) ctx.fillRect(Math.round(bx), Math.round(zero - height), width, Math.round(height));
      else ctx.fillRect(Math.round(bx), Math.round(zero), width, Math.round(height));
    });
    ctx.fillStyle = '#6c5a44';
    for (let gx = 8; gx < w - 8; gx += 3) ctx.fillRect(gx, Math.round(zero), 1, 1);
  }

  // ----------------------------------------------------------------- sparks
  function sparks(x, y, count = 22) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const canvas = document.createElement('canvas');
    canvas.className = 'spark-layer';
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    document.body.appendChild(canvas);
    const ctx = canvas.getContext('2d');
    const parts = Array.from({ length: count }, () => {
      const angle = -Math.PI / 2 + (Math.random() - 0.5) * 2.1;
      const speed = 1.5 + Math.random() * 3.5;
      return { x, y, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed,
               life: 1, color: Math.random() > 0.5 ? '#ffc45e' : '#ff7a2f' };
    });
    const start = performance.now();
    const step = (now) => {
      const elapsed = now - start;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      for (const part of parts) {
        part.x += part.vx;
        part.y += part.vy;
        part.vy += 0.11;
        part.vx *= 0.985;
        part.life = 1 - elapsed / 720;
        if (part.life <= 0) continue;
        ctx.globalAlpha = Math.max(0, part.life);
        ctx.fillStyle = part.color;
        ctx.fillRect(Math.round(part.x), Math.round(part.y), 2, 2);
      }
      ctx.globalAlpha = 1;
      if (elapsed < 760) requestAnimationFrame(step);
      else canvas.remove();
    };
    requestAnimationFrame(step);
  }

  window.Art = { icon, paint, scene, hammer, chart, bars, sparks, palette: PALETTE };
  if (document.readyState !== 'loading') paint();
  else document.addEventListener('DOMContentLoaded', () => paint());
})();
