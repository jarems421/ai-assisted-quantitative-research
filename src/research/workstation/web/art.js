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
      '.....llllllh',
      'lllllhssssse',
      '.scccscccssd',
      '..dddddddcd.',
      '.....dccc...',
      '......dcd...',
      '......ddd...',
      '.....dcsdd..',
      '....csscccd.',
      '...ldddddddc',
      '............',
    ],
    hammer: [
      '.....ll.....',
      '....lssl....',
      '...lscdsl...',
      '...scddcsl..',
      '....ddedcsl.',
      '.....ehddcsl',
      '....ehw.ddsc',
      '...ehw...dc.',
      '..ehw.......',
      '.ehw........',
      '.hw.........',
      '............',
    ],
    flame: [
      '......e.....',
      '.....reh....',
      '.....reh....',
      '...e.ehhe...',
      '...erehhe.e.',
      '..reehhhere.',
      '..eehhphhee.',
      '.rehhppphee.',
      '.rehhppphhe.',
      '..rehppphe..',
      '...rehhhe...',
      '....rree....',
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
      '..hhhhhhhhh.',
      '.hpplllppphh',
      '.hpwwwwpphhw',
      '.hpplllpph..',
      '.hpwwwppph..',
      '.hpplllpph..',
      '.hpwpppprer.',
      '.hpplllrehhr',
      '.hhppppprer.',
      'hpphhhhhrrr.',
      'hwwpppppr.r.',
      '.hhhhhhh....',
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
    if (name === 'chest') {
      const split = body.indexOf(' y="6"');
      const start = body.lastIndexOf('<rect', split);
      if (start > 0) body = `<g class="lid">${body.slice(0, start)}</g>${body.slice(start)}`;
    }
    const motes = ['flame', 'hammer', 'anvil'].includes(name)
      ? '<g class="motes" fill="#ffd274"><path d="M2 3h1v1H2z"/><path d="M7 1h1v1H7z"/><path d="M10 4h1v1h-1z"/></g>' : '';
    return `<svg class="px sprite-${name} ${cls}" viewBox="0 0 12 12" width="12" height="12" shape-rendering="crispEdges" aria-hidden="true" focusable="false"><g class="glyph">${body}</g>${motes}</svg>`;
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

  // Particles share the artwork's coordinate system at every crop.
  function scene(container) {
    const sparks = document.createDocumentFragment();
    for (let i = 0; i < 48; i++) {
      const spark = document.createElement('i');
      const nearFire = i < 32;
      spark.style.left = (nearFire ? 82 + Math.random() * 13 : 35 + Math.random() * 65) + '%';
      spark.style.top = (nearFire ? 51 + Math.random() * 3 : 60 + Math.random() * 40) + '%';
      spark.style.animationDuration = (nearFire ? 2 + Math.random() * 3 : 7 + Math.random() * 6) + 's';
      spark.style.animationDelay = -Math.random() * 12 + 's';
      spark.style.setProperty('--drift', (-6 + Math.random() * 9) + 'vw');
      sparks.append(spark);
    }
    container.replaceChildren(sparks);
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
    if (active && !matchMedia('(prefers-reduced-motion: reduce)').matches) animate(canvas, draw);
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
