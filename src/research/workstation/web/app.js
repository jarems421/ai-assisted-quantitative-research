/* FORGEHALL interaction layer. Talks only to the local workstation API. */
(() => {
  'use strict';

  const view = document.getElementById('view');
  const modalRoot = document.getElementById('modal-root');
  const toastStack = document.getElementById('toast-stack');
  const veil = document.getElementById('veil');
  const navLinks = Array.from(document.querySelectorAll('.nav-btn'));
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  const state = { seq: 0, poll: null, overview: null, engineLoaded: false,
                  memory: { q: '', facet: '' }, memorySeq: 0 };

  const SUCCESS = new Set([
    'SUPPORTED_ASSOCIATION', 'INCREMENTAL_SKILL_SUPPORTED',
    'POSITIVE_NET_PERFORMANCE_AFTER_COSTS',
  ]);
  const GOOD = new Set([
    'READY', 'VERIFIED', 'COMPLETE', 'PASS', 'CONFIRMED', 'EXPLORATORY_CONFIRMED',
    'SUPPORTED_ASSOCIATION', 'INCREMENTAL_SKILL_SUPPORTED',
    'POSITIVE_NET_PERFORMANCE_AFTER_COSTS', 'COMPUTED', 'DONE', 'ELIGIBLE', 'FEASIBLE',
    'FROZEN', 'RECORDED',
  ]);
  const BAD = new Set([
    'REFUSED', 'FAILED', 'FAIL', 'REJECTED', 'ARTIFACT_CHANGED', 'NOT_ELIGIBLE',
    'UNDERPOWERED', 'ERROR', 'SERVER_FAULT',
  ]);
  const LIVE = new Set(['RUNNING', 'ACTIVE', 'SEALED', 'STARTED']);
  const WARN = new Set(['UNANCHORED', 'INTERRUPTED', 'WAITING', 'AT_ANVIL', 'OPEN']);

  const esc = (value) => String(value == null ? '' : value).replace(/[&<>"']/g, (char) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]
  ));
  const isNum = (value) => typeof value === 'number' && Number.isFinite(value);
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  function readable(value) {
    return String(value == null ? '—' : value).replaceAll('_', ' ');
  }
  function tone(value) {
    if (GOOD.has(value)) return 'good';
    if (BAD.has(value)) return 'bad';
    if (LIVE.has(value)) return 'live';
    if (WARN.has(value)) return 'warn';
    return 'idle';
  }
  function pill(value, label) {
    if (!value) return '<span class="pill tone-idle">—</span>';
    return `<span class="pill tone-${tone(value)}">${esc(label || readable(value))}</span>`;
  }
  function num(value, digits = 2) {
    return isNum(value) ? value.toFixed(digits) : '—';
  }
  function pct(value, digits = 2) {
    return isNum(value) ? `${(value * 100).toFixed(digits)}%` : '—';
  }
  function signedPct(value, digits = 2) {
    if (!isNum(value)) return '—';
    return `${value >= 0 ? '+' : ''}${(value * 100).toFixed(digits)}%`;
  }
  function sci(value) {
    if (!isNum(value)) return '—';
    if (value === 0) return '0';
    if (Math.abs(value) >= 0.001) return value.toFixed(3);
    return value.toExponential(2).replace('e-', 'e−');
  }
  function dt(iso, withTime = true) {
    if (!iso) return '—';
    const value = new Date(iso);
    if (Number.isNaN(value.getTime())) return String(iso);
    const options = { day: '2-digit', month: 'short', year: 'numeric' };
    if (withTime) Object.assign(options, { hour: '2-digit', minute: '2-digit' });
    return value.toLocaleString('en-GB', options).replace(',', ' ·').toUpperCase();
  }
  function dateOnly(iso) { return dt(iso, false); }
  function ago(iso) {
    if (!iso) return '—';
    const diff = (Date.now() - new Date(iso).getTime()) / 1000;
    if (!Number.isFinite(diff) || diff < 0) return dateOnly(iso);
    if (diff < 60) return 'JUST NOW';
    if (diff < 3600) return `${Math.floor(diff / 60)} MIN AGO`;
    if (diff < 86400) return `${Math.floor(diff / 3600)} HR AGO`;
    return dateOnly(iso);
  }
  function elapsed(start, end) {
    if (!start) return '—';
    const begin = new Date(start).getTime();
    const finish = end ? new Date(end).getTime() : Date.now();
    if (!Number.isFinite(begin) || !Number.isFinite(finish)) return '—';
    const seconds = Math.max(0, Math.round((finish - begin) / 1000));
    if (seconds < 60) return `${seconds}S`;
    if (seconds < 3600) return `${Math.floor(seconds / 60)}M ${seconds % 60}S`;
    return `${Math.floor(seconds / 3600)}H ${Math.floor((seconds % 3600) / 60)}M`;
  }
  function shortHash(value) {
    if (!value) return '—';
    return value.length > 22 ? `${value.slice(0, 10)}…${value.slice(-6)}` : value;
  }

  // ------------------------------------------------------------------- core
  async function api(path, options = {}) {
    const init = { method: options.method || 'GET', headers: {} };
    if (options.body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(options.body);
    }
    const response = await fetch(path, init);
    let data = null;
    try { data = await response.json(); } catch (error) { data = null; }
    if (!response.ok) {
      const message = (data && data.error) || `HTTP ${response.status}`;
      const failure = new Error(message);
      failure.code = (data && data.code) || '';
      failure.status = response.status;
      throw failure;
    }
    return data;
  }

  function humanError(error) {
    const raw = String(error && error.message ? error.message : error);
    const code = String(error && error.code ? error.code : raw.split(':')[0]).toUpperCase();
    const map = {
      APPROVAL_REQUIRED: 'The plan hash does not match the checked plan. Copy the exact hash.',
      OWNER_MISMATCH: 'The typed name must match the owner in the programme declaration.',
      OBJECTIVE_ALREADY_BUILT: 'This objective already has its one campaign.',
      RUN_ALREADY_SEALED: 'This campaign is already sealed. The Lab allows one attempt per plan.',
      PLAN_REFUSED: 'The Lab refused this plan. Read the check status.',
      CHECK_REFUSED: 'The plan could not be checked. The artifact may have changed.',
      HASH_REQUIRED: 'Type the exact plan hash to approve.',
      NOT_FOUND: 'That record is not in this hall.',
      OBJECTIVE_UNKNOWN: 'That objective is not in this workspace.',
      BUILD_UNKNOWN: 'That campaign is not in this workspace.',
      RUN_INCOMPLETE: 'The run has not written its summary yet.',
      COMPARE_INCOMPLETE: 'Both campaigns need a complete run.',
      COMPARE_SAME: 'Choose two different campaigns.',
      QUESTION_SHORT: 'Write at least twelve characters.',
      OWNER_SHORT: 'Write the owner name.',
      BODY_JSON: 'The request body was not valid.',
      RUN_START_FAILED: 'The conductor did not start. Read the log or check Python.',
      NOT_RUN: 'This campaign has not been sealed.',
    };
    return map[code] || readable(raw).replace(/\s+/g, ' ');
  }

  function notify(title, detail = '', kind = '') {
    const node = document.createElement('div');
    node.className = `toast ${kind}`;
    node.innerHTML = `<b>${esc(title)}</b>${detail ? `<small>${esc(detail)}</small>` : ''}`;
    toastStack.appendChild(node);
    setTimeout(() => node.remove(), 4400);
    if (kind === 'bad') {
      setTimeout(() => node.classList.add('out'), 4000);
    }
  }

  function setEngine(ok, data) {
    const lamp = document.getElementById('engine-lamp');
    const label = document.getElementById('engine-state');
    const sub = document.getElementById('engine-sub');
    if (!lamp || !label || !sub) return;
    lamp.classList.toggle('lit', ok);
    label.textContent = ok ? 'FIRE LIT' : 'FIRE OUT';
    sub.textContent = ok ? 'LOCAL ENGINE · SYNTHETIC ONLY' : 'LOCAL SERVER UNREACHABLE';
    if (ok && data) {
      const version = document.getElementById('foot-version');
      if (version) version.textContent = String(data.version || 'V001').replace('FORGEHALL_', '');
    }
  }

  async function refreshEngine() {
    try {
      const data = await api('/api/overview');
      state.overview = data;
      state.engineLoaded = true;
      setEngine(true, data);
    } catch (error) {
      setEngine(false);
    }
  }

  function stopPoll() {
    if (state.poll) {
      clearInterval(state.poll);
      state.poll = null;
    }
  }

  function stale(seq) { return seq !== state.seq; }

  function activeNav(name) {
    navLinks.forEach((link) => link.classList.toggle('active', link.dataset.route === name));
  }

  function renderError(error) {
    view.innerHTML = `<section class="screen"><div class="plate error-plate boot-error">
      <b>THE HALL REFUSED THIS PAGE</b>
      <code>${esc(humanError(error))}</code>
      <div class="row" style="margin-top:14px"><a class="btn btn-ember" href="#/hearth">RETURN TO HEARTH</a></div>
    </div></section>`;
    Art.paint(view);
  }

  function pageHead(kicker, title, hint, actions = '') {
    return `<div class="page-head"><div><p class="kicker">${esc(kicker)}</p>
      <h2>${esc(title)}</h2>${hint ? `<p class="hint">${esc(hint)}</p>` : ''}</div>
      <div class="head-actions">${actions}</div></div>`;
  }

  function hashline(label, value) {
    return `<div class="hashline"><b>${esc(label)}</b><code>${esc(value || '—')}</code>
      <button class="icon-btn" type="button" data-copy="${esc(value || '')}" title="Copy ${esc(label)}" aria-label="Copy ${esc(label)}">${Art.icon('copy')}</button></div>`;
  }

  function stampSynthetic() {
    return '<span class="stamp stamp-synth" title="Synthetic calibration fixture. Not a market claim.">SYNTHETIC</span>';
  }

  function stampRecorded() {
    return '<span class="stamp stamp-real stamp-flat" title="Recorded research artifact.">RECORDED</span>';
  }

  function emptyState(icon, title, note, cta = '') {
    return `<div class="empty">${Art.icon(icon)}<b>${esc(title)}</b><span>${esc(note)}</span>${cta}</div>`;
  }

  // ------------------------------------------------------------------ veil
  function veilOn(title, sub) {
    document.getElementById('veil-title').textContent = title;
    document.getElementById('veil-sub').textContent = sub;
    veil.hidden = false;
    const current = veil.querySelector('canvas');
    const fresh = current.cloneNode(false);
    current.replaceWith(fresh);
    Art.hammer(fresh, true);
  }

  function veilOff() {
    veil.hidden = true;
    const current = veil.querySelector('canvas');
    if (current) {
      const fresh = current.cloneNode(false);
      current.replaceWith(fresh);
    }
  }

  // ----------------------------------------------------------------- router
  const ROUTES = ['hearth', 'forge', 'anvil', 'blade', 'battle', 'armoury'];
  const SCREENS = { hearth: screenHearth, forge: screenForge, anvil: screenAnvil,
                    blade: screenBlade, battle: screenBattle, armoury: screenArmoury };

  async function route() {
    const raw = (location.hash || '#/hearth').replace(/^#\/?/, '');
    const parts = raw.split('/').filter(Boolean);
    const name = ROUTES.includes(parts[0]) ? parts[0] : 'hearth';
    const arg = parts[1] || '';
    closeModal();
    stopPoll();
    const seq = ++state.seq;
    activeNav(name);
    window.scrollTo({ top: 0, behavior: 'instant' });
    if (!state.engineLoaded) refreshEngine();
    document.title = `${name.toUpperCase()} · FORGEHALL`;
    try {
      await SCREENS[name](seq, arg);
    } catch (error) {
      if (!stale(seq)) renderError(error);
    }
  }

  function navigate(hash) {
    if (location.hash === hash) route();
    else location.hash = hash;
  }

  // ------------------------------------------------------------------ hearth
  async function screenHearth(seq) {
    const data = await api('/api/overview');
    if (stale(seq)) return;
    state.overview = data;
    state.engineLoaded = true;
    setEngine(true, data);
    const next = data.next || { label: 'DECLARE THE FIRST OBJECTIVE', route: '#/forge', detail: '' };
    const counters = [
      ['OBJECTIVES', data.counts.objectives],
      ['CAMPAIGNS', data.counts.builds],
      ['RUNS COMPLETE', data.counts.complete],
    ];
    const recent = data.recent || [];
    view.innerHTML = `<section class="screen">
      <div class="hero plate">
        <div class="hero-copy">
          <p class="kicker">THE HALL · ${esc(dateOnly(data.now))}</p>
          <h2>WORK THE METAL.<br><span>KEEP THE RECORD.</span></h2>
          <p class="hero-note">One question enters. The Lab decides what survives.</p>
          <div class="row">
            <a class="btn btn-ember" href="#/forge">OPEN THE FORGE ${Art.icon('chev')}</a>
            <a class="btn btn-iron" href="#/blade">THE BLADE</a>
          </div>
          <div class="counters">
            ${counters.map(([label, value]) => `<div class="counter"><b data-count="${Number(value) || 0}">${Number(value) || 0}</b><span>${esc(label)}</span></div>`).join('')}
          </div>
        </div>
        <div class="hero-scene"><canvas id="hall-scene"></canvas><span class="scene-tag">THE HALL · LOCAL LIGHT · NO ORDERS</span></div>
      </div>

      <div class="hearth-grid">
        <div class="plate next-plate">
          <div class="plate-head"><h3 class="plate-title">NEXT AT THE BENCH</h3><span class="plate-sub">ONE ACTION</span></div>
          <div class="next-label">${esc(next.label)}</div>
          <div class="next-detail">${esc(next.detail || '')}</div>
          <div class="next-row"><a class="btn btn-ember" href="${esc(next.route)}">GO ${Art.icon('chev')}</a>
          <span class="plate-sub">${data.counts.memory} MEMORY ROW${data.counts.memory === 1 ? '' : 'S'} · ${data.counts.confirmations} CONFIRMATION${data.counts.confirmations === 1 ? '' : 'S'}</span></div>
          <div class="flow-strip">
            ${[['forge', 'hammer', 'FORGE'], ['anvil', 'anvil', 'ANVIL'], ['blade', 'blade', 'BLADE'], ['armoury', 'chest', 'ARMOURY']].map(([kind, icon, label]) => `<span class="flow-step ${next.kind === kind ? 'on' : ''}">${Art.icon(icon)}<b>${label}</b></span>`).join('<i>›</i>')}
          </div>
          <div class="next-facts"><span>ONE PLAN</span><span>ONE SEAL</span><span>ONE RECORD</span></div>
        </div>
        <div class="plate">
          <div class="plate-head"><h3 class="plate-title">WHAT THIS HALL WILL NOT DO</h3><span class="plate-sub">BOUNDARIES</span></div>
          <div class="boundary-list">
            ${(data.boundaries || []).map((row) => `<div class="boundary-row">
              <span class="boundary-key">${Art.icon('warn')}${esc(row.label)}</span>
              <span class="boundary-detail">${esc(row.detail)}</span></div>`).join('')}
          </div>
        </div>
      </div>

      <div class="plate recent">
        <div class="plate-head"><h3 class="plate-title">ON THE BENCH</h3><span class="plate-sub">${esc(data.repo.branch || '')} · ${esc(data.repo.head || 'NO HEAD')}</span></div>
        ${recent.length ? recent.map((row) => `<a class="row-link" href="${esc(row.route)}">
          <span class="rid">${esc(row.id)}</span>
          <span><span class="kat">${row.kind === 'objective' ? 'OBJECTIVE' : 'CAMPAIGN'} · ${ago(row.at)}</span><span class="rtitle">${esc(row.title)}</span></span>
          ${pill(row.status)}</a>`).join('') : emptyState('anvil', 'THE HALL IS QUIET', 'No objective is declared. The forge is cold, not closed.',
            '<a class="btn btn-ember" href="#/forge">DECLARE THE FIRST OBJECTIVE</a>')}
      </div>
    </section>`;
    Art.paint(view);
    Art.scene(document.getElementById('hall-scene'), 'hall');
    animateCounters();
  }

  function animateCounters() {
    if (reduceMotion.matches) return;
    view.querySelectorAll('[data-count]').forEach((node) => {
      const target = Number(node.dataset.count) || 0;
      if (target === 0) return;
      const started = performance.now();
      const step = (now) => {
        const ratio = Math.min(1, (now - started) / 420);
        node.textContent = String(Math.round(target * (1 - Math.pow(1 - ratio, 3))));
        if (ratio < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  }

  // ------------------------------------------------------------------- forge
  async function screenForge(seq) {
    const data = await api('/api/objectives');
    if (stale(seq)) return;
    const lastOwner = (data.items[0] && data.items[0].owner) || localStorage.getItem('forgehall.owner') || '';
    view.innerHTML = `<section class="screen">
      ${pageHead('02 / THE FORGE', 'DECLARE THE CLAIM', 'One question. One owner. One declared synthetic campaign.',
        `<a class="btn btn-iron small" href="#/anvil">THE ANVIL ${Art.icon('chev')}</a>`)}
      <div class="split">
        <form class="plate forge-form" id="forge-form">
          <h3>STRIKE A NEW BILLET</h3>
          <p class="form-lead">The claim enters the Lab. Nothing is proven at the forge.</p>
          <div class="field"><label for="forge-owner"><span class="index">01</span>OWNER</label>
            <input id="forge-owner" name="owner" type="text" maxlength="80" autocomplete="off" value="${esc(lastOwner)}" placeholder="Your name">
            <span class="field-note">The name on the programme declaration. It must be typed again to seal.</span></div>
          <div class="field"><label for="forge-question"><span class="index">02</span>QUESTION / HYPOTHESIS</label>
            <textarea id="forge-question" name="question" maxlength="600" placeholder="What relationship will this hall test?"></textarea>
            <span class="field-note">State one claim. The Lab scratches it, tests it, and may break it.</span></div>
          <div class="sealed-grade">${Art.icon('lock')} <span>EXPLORATORY</span><small>Confirmatory handoffs are not wired here.</small></div>
          <div class="submit-row"><button class="btn btn-ember" id="forge-submit" type="submit">${Art.icon('hammer')} STRIKE THE FORGE</button></div>
          <p class="field-note" style="margin-top:10px">This writes a Lab synthetic fixture: 3 declared experiments, 23 reserved stage runs.</p>
        </form>
        <div>
          <div class="section-label">DECLARED OBJECTIVES · ${data.count}</div>
          <div class="order-list">
            ${data.items.length ? data.items.map((row) => `<a class="order ${row.status === 'DRAFT' ? 'draft' : ''}" href="${row.build_id ? `#/anvil/${esc(row.build_id)}` : `#/anvil/${esc(row.objective_id)}`}">
              <div class="order-top"><span class="oid">${esc(row.objective_id)}</span>${pill(row.status)}</div>
              <div class="oquestion">${esc(row.question)}</div>
              <div class="ofoot"><span class="ometa">${esc(row.owner)} · ${ago(row.created_at)} · ${row.claim_grade || 'EXPLORATORY'}</span>
              <span class="ometa">${row.build_id ? 'OPEN CAMPAIGN' : 'TAKE TO ANVIL'} ${Art.icon('chev')}</span></div>
            </a>`).join('') : emptyState('scroll', 'NO CLAIM IS POSTED', 'The forge needs one question before the fire can work.',
              '')}
          </div>
        </div>
      </div>
    </section>`;
    Art.paint(view);
    const form = document.getElementById('forge-form');
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const question = document.getElementById('forge-question').value.trim();
      const owner = document.getElementById('forge-owner').value.trim();
      if (question.length < 12) { notify('THE FORGE NEEDS A CLAIM', 'Write at least twelve characters.', 'bad'); document.getElementById('forge-question').focus(); return; }
      if (owner.length < 2) { notify('THE FORGE NEEDS AN OWNER', 'Write the name for the declaration.', 'bad'); document.getElementById('forge-owner').focus(); return; }
      const button = document.getElementById('forge-submit');
      button.disabled = true;
      veilOn('HEATING THE BILLET', 'DECLARING THE OBJECTIVE · NO STAGE HAS RUN');
      try {
        const objective = await api('/api/objectives', { method: 'POST', body: { question, owner } });
        localStorage.setItem('forgehall.owner', owner);
        await sleep(450);
        veilOff();
        Art.sparks(window.innerWidth / 2, window.innerHeight / 2, 34);
        notify('OBJECTIVE DECLARED', `${objective.objective_id} · TAKE IT TO THE ANVIL`, 'good');
        navigate(`#/anvil/${objective.objective_id}`);
      } catch (error) {
        veilOff();
        button.disabled = false;
        notify('THE FORGE REFUSED', humanError(error), 'bad');
      }
    });
  }

  // ------------------------------------------------------------------- anvil
  async function screenAnvil(seq, arg) {
    const [objectives, builds] = await Promise.all([api('/api/objectives'), api('/api/builds')]);
    if (stale(seq)) return;
    let build = builds.items.find((row) => row.build_id === arg) || null;
    const draft = objectives.items.find((row) => row.objective_id === arg) || null;
    if (draft && draft.build_id) build = builds.items.find((row) => row.build_id === draft.build_id) || build;
    if (!arg) build = builds.items.find((row) => row.run.state === 'NOT_RUN') || builds.items[0] || null;
    let detail = null;
    if (build) {
      detail = await api(`/api/builds/${encodeURIComponent(build.build_id)}`);
      if (stale(seq)) return;
    }
    const sealed = Boolean(detail && detail.run.state !== 'NOT_RUN');
    const actions = `${detail && detail.run.state === 'NOT_RUN' ? '<button class="btn btn-quiet small" id="recheck-btn">RE-VERIFY</button>' : ''}
      <a class="btn btn-iron small" href="#/forge">NEW OBJECTIVE</a>`;
    view.innerHTML = `<section class="screen">
      ${pageHead('03 / THE ANVIL', sealed ? 'THE BILLET IS SEALED' : 'DRESS THE BILLET',
        sealed ? 'The declaration is sealed. Stage results are read-only in the Blade.' : 'The campaign is declared and checked. The owner seals the exact plan.', actions)}
      <div class="split narrow">
        <aside>
          <div class="section-label">CAMPAIGNS · ${builds.count}</div>
          <div class="anvil-list">
            ${builds.items.length ? builds.items.map((row) => `<a class="build-chip ${build && row.build_id === build.build_id ? 'active' : ''}" href="#/anvil/${esc(row.build_id)}">
              ${Art.icon(row.run.state === 'COMPLETE' ? 'chest' : row.run.state === 'RUNNING' ? 'flame' : 'anvil')}
              <span><span class="bc-id">${esc(row.build_id)}</span><span class="bc-question">${esc(row.question)}</span></span>
              ${pill(row.run.state)}</a>`).join('') : emptyState('anvil', 'NO BILLET', 'Forge an objective first.', '<a class="btn btn-quiet small" href="#/forge">OPEN FORGE</a>')}
          </div>
          ${objectives.drafts ? `<p class="field-note" style="margin-top:12px">${objectives.drafts} objective${objectives.drafts === 1 ? '' : 's'} still waiting at the forge.</p>` : ''}
        </aside>
        <div id="anvil-detail">
          ${draft && (!build || draft.build_id === null) ? draftPlate(draft) : detail ? buildPlate(detail) : emptyState('anvil', 'NOTHING TO DRESS', 'Declare an objective, then stock the anvil with its campaign.', '<a class="btn btn-ember" href="#/forge">OPEN THE FORGE</a>')}
        </div>
      </div>
    </section>`;
    Art.paint(view);

    if (draft && (!build || draft.build_id === null)) {
      const button = document.getElementById('stock-btn');
      if (button) {
        button.addEventListener('click', async () => {
          button.disabled = true;
          veilOn('DRAWING THE BILLET', 'SYNTHETIC DATA · 3 DECLARED EXPERIMENTS · PLAN CHECK');
          try {
            const created = await api('/api/builds', { method: 'POST', body: { objective_id: draft.objective_id } });
            await sleep(550);
            veilOff();
            Art.sparks(window.innerWidth / 2, window.innerHeight / 2, 30);
            notify('BILLET STOCKED', `${created.build_id} · READY FOR THE SEAL`, 'good');
            navigate(`#/anvil/${created.build_id}`);
          } catch (error) {
            veilOff();
            button.disabled = false;
            notify('THE ANVIL REFUSED', humanError(error), 'bad');
          }
        });
      }
    }

    if (detail) {
      const recheck = document.getElementById('recheck-btn');
      if (recheck) {
        recheck.addEventListener('click', async () => {
          recheck.disabled = true;
          try {
            const checked = await api(`/api/builds/${encodeURIComponent(detail.build_id)}/check`, { method: 'POST' });
            notify(checked.status === 'READY' ? (checked.changed ? 'THE PLAN CHANGED' : 'PLAN RE-VERIFIED') : 'PLAN REFUSED',
              checked.status === 'READY' ? shortHash(checked.check.plan_sha256) : readable(checked.status),
              checked.status === 'READY' ? 'good' : 'bad');
            route();
          } catch (error) {
            recheck.disabled = false;
            notify('CHECK FAILED', humanError(error), 'bad');
          }
        });
      }
      if (detail.run.state === 'NOT_RUN') {
        const form = document.getElementById('seal-form');
        const hashInput = document.getElementById('seal-hash');
        const submit = document.getElementById('seal-submit');
        if (hashInput && submit) {
          const sync = () => { submit.disabled = hashInput.value.trim().length !== 64; };
          hashInput.addEventListener('input', sync);
          sync();
          form.addEventListener('submit', async (event) => {
            event.preventDefault();
            const owner = document.getElementById('seal-owner').value.trim();
            const confirm = hashInput.value.trim();
            submit.disabled = true;
            veilOn('STRIKING THE SEAL', 'THE LAB CONDUCTOR STARTS IN A LOCAL SUBPROCESS');
            try {
              await api(`/api/builds/${encodeURIComponent(detail.build_id)}/seal`,
                { method: 'POST', body: { owner, confirm } });
              await sleep(650);
              veilOff();
              Art.sparks(window.innerWidth / 2, window.innerHeight / 2, 46);
              notify('THE BLADE IS IN THE FIRE', 'WATCH THE CONDUCTOR. THE LOG IS LIVE.', 'good');
              navigate(`#/blade/${detail.build_id}`);
            } catch (error) {
              veilOff();
              submit.disabled = false;
              notify('THE SEAL WAS REFUSED', humanError(error), 'bad');
            }
          });
        }
      }
    }
  }

  function draftPlate(draft) {
    return `<div class="plate billet">
      <div class="billet-head"><div><span class="kicker">DRAFT OBJECTIVE</span><h3>${esc(draft.question)}</h3>
        <div class="billet-meta"><span>${esc(draft.objective_id)}</span><span>OWNER ${esc(draft.owner)}</span><span>${esc(draft.claim_grade)}</span></div></div>
        <span class="stamp stamp-local">UNBUILT</span></div>
      <div class="billet-stats">
        <div class="bstat"><b>0</b><span>CAMPAIGNS</span></div>
        <div class="bstat"><b>3</b><span>PLANNED EXPERIMENTS</span></div>
        <div class="bstat"><b>SYNTH</b><span>FIXTURE</span></div>
        <div class="bstat"><b>1</b><span>RUN PER PLAN</span></div>
      </div>
      ${emptyState('hammer', 'NO CAMPAIGN STANDS HERE', 'Stock the anvil to solve the synthetic dataset and declare its experiments. This writes a Lab fixture, not a market claim.',
        '<button class="btn btn-ember" id="stock-btn" type="button">STOCK THE ANVIL</button>')}
    </div>`;
  }

  function buildPlate(build) {
    const check = build.check || {};
    const reservation = check.reservation || {};
    const budget = check.budget || {};
    const rules = build.rules || {};
    const planned = build.experiments || [];
    const ready = check.status === 'READY';
    const mark = (ok, idle) => `<span class="check-mark ${idle ? 'idle' : ok ? '' : 'bad'}"></span>`;
    return `<article class="plate billet">
      <div class="billet-head"><div><span class="kicker">CAMPAIGN BILLET</span><h3>${esc(build.question)}</h3>
        <div class="billet-meta"><span>${esc(build.build_id)}</span><span>OWNER ${esc(build.owner)}</span><span>${esc(build.claim_grade || 'EXPLORATORY')}</span></div></div>
        ${stampSynthetic()}</div>
      <div class="billet-stats">
        <div class="bstat"><b>${(build.experiments || []).length || 3}</b><span>EXPERIMENTS</span></div>
        <div class="bstat"><b>${reservation.stage_runs || '—'}</b><span>RUNS RESERVED</span></div>
        <div class="bstat"><b>${num(rules.maximum_pbo, 2)}</b><span>MAX PBO</span></div>
        <div class="bstat"><b>${esc(build.policy || '—')}</b><span>POLICY</span></div>
      </div>
      <div class="check-list">
        <div class="check-row">${mark(ready)} <b>PLAN CHECK</b> ${pill(check.status || 'UNKNOWN')}</div>
        <div class="check-row">${mark(budget.status === 'FEASIBLE')} <b>BUDGET</b> ${pill(budget.status || 'UNKNOWN')}</div>
        <div class="check-row">${mark(ready)} <b>DATASET</b> <span>SEALED ${esc(shortHash(build.dataset_sha256))}</span></div>
        <div class="check-row">${mark(Boolean(build.programme_id))} <b>PROGRAMME</b> <span>${esc(build.programme_id || '—')}</span></div>
      </div>
      <div class="hash-grid">
        ${hashline('PLAN', build.plan_sha256)}
        ${hashline('DATASET', build.dataset_sha256)}
        ${hashline('PROGRAMME', build.programme_id)}
      </div>
      <div class="section-label">DECLARED EXPERIMENTS · ${planned.length}</div>
      <div class="exp-list">
        ${planned.map((row) => `<div class="exp-row"><span class="eid">${esc(row.id)}</span><span class="efam">${esc(row.family)}</span>
          <span class="estate" title="${esc(row.statement || '')}">${esc(row.statement || row.hypothesis_id || '')}</span>
          ${pill(row.review_tier || 'STANDARD')}</div>`).join('') || '<p class="field-note">No experiment is declared in the plan.</p>'}
      </div>
      <p class="field-note" style="margin-top:10px">Synthetic calibration fixture from the Lab demo generator. The declaration fixed the dataset, stage specs and plan hash.</p>
    </article>
    ${build.run.state === 'NOT_RUN' ? sealPlate(build) : sealedPlate(build)}`;
  }

  function sealPlate(build) {
    return `<div class="plate seal-plate mt">
      <div class="plate-head"><h3 class="plate-title">SEAL THE BILLET</h3><span class="plate-sub">OWNER + EXACT PLAN HASH</span></div>
      <h3 class="seal-title">STRIKE TO START THE CONDUCTOR</h3>
      <p class="seal-note">Typing the exact hash is the approval. The Lab allows one run for this plan.</p>
      <form id="seal-form">
        <div class="seal-grid">
          <div class="field"><label for="seal-owner">OWNER</label><input id="seal-owner" type="text" maxlength="80" autocomplete="off" value="${esc(build.owner || '')}"></div>
          <div class="field seal-hash"><label for="seal-hash">PLAN HASH · 64 HEX</label><input id="seal-hash" type="text" spellcheck="false" autocomplete="off" placeholder="paste the exact plan hash"></div>
        </div>
        <div class="seal-actions"><button class="btn btn-ember" id="seal-submit" type="submit" disabled>${Art.icon('hammer')} STRIKE TO SEAL</button>
          <span class="field-note">The plan hash is in the PLAN row above. The owner must match the declaration.</span></div>
      </form>
    </div>`;
  }

  function sealedPlate(build) {
    const run = build.run || {};
    return `<div class="plate seal-plate mt">
      <div class="plate-head"><h3 class="plate-title">THE SEAL IS SET</h3><span class="plate-sub">ONE RUN · READ ONLY</span></div>
      <div class="seal-result">
        <div><b class="hot">${esc(run.state)}</b><p class="seal-note mb0">Owner ${esc(run.owner || build.owner || '')} · started ${esc(dt(run.started_at))} · ${esc(elapsed(run.started_at, run.finished_at))}</p></div>
        <a class="btn btn-ember" href="#/blade/${esc(build.build_id)}">OPEN THE BLADE ${Art.icon('chev')}</a>
      </div>
      ${run.state === 'COMPLETE' ? '<p class="field-note" style="margin:10px 0 0">The run has a summary. The Blade and Armoury hold its recorded artifacts.</p>' : ''}
    </div>`;
  }

  // ------------------------------------------------------------------- blade
  async function screenBlade(seq, arg) {
    const runs = await api('/api/runs');
    if (stale(seq)) return;
    let build = runs.items.find((row) => row.build_id === arg);
    if (!build) build = runs.items.find((row) => row.run.state !== 'NOT_RUN') || runs.items[0];
    if (!build) {
      view.innerHTML = `<section class="screen">${pageHead('04 / THE BLADE', 'THE RUN WORKSPACE', 'Stage results appear here only after the Lab writes them.')}
        ${emptyState('blade', 'NO BLADE IN THE FIRE', 'Seal a campaign at the anvil. The conductor writes Crucible, Whetstone, Temper and Confirmation.',
          '<a class="btn btn-ember" href="#/anvil">OPEN THE ANVIL</a>')}</section>`;
      Art.paint(view);
      return;
    }
    const detail = await api(`/api/runs/${encodeURIComponent(build.build_id)}`);
    if (stale(seq)) return;
    paintBlade(detail);
    if (detail.state === 'RUNNING') startBladePoll(build.build_id, seq);
  }

  function paintBlade(detail) {
    state.blade = detail;
    view.innerHTML = bladeHTML(detail);
    Art.paint(view);
    afterBlade(detail);
  }

  function bladeHTML(detail) {
    const unsealed = detail.state === 'NOT_RUN';
    const hasSummary = Boolean(detail.has_summary || (detail.experiments && detail.experiments.length));
    const actions = `<button class="btn btn-quiet small" id="blade-refresh" type="button">REFRESH</button>
      <a class="btn btn-iron small" href="#/anvil/${esc(detail.build_id)}">ANVIL</a>`;
    return `<section class="screen">
      <div class="blade-head">
        <div><p class="kicker">04 / THE BLADE · ${esc(detail.build_id)}</p>
          <h2 class="blade-question">${esc(detail.question || 'UNNAMED CAMPAIGN')}</h2>
          <div class="blade-id">PLAN ${esc(shortHash(detail.plan_sha256))} · ${esc(detail.fixture || 'SYNTHETIC')}</div></div>
        <div class="row" id="blade-state-wrap">${stampSynthetic()} <span id="blade-state">${pill(detail.state)}</span>${actions}</div>
      </div>
      ${unsealed ? emptyState('lock', 'THE BILLET IS NOT SEALED', 'The owner must type the exact plan hash at the anvil before the conductor starts.',
        `<a class="btn btn-ember" href="#/anvil/${esc(detail.build_id)}">GO TO THE ANVIL</a>`) :
      `<div id="stations-wrap">${stationsHTML(detail)}</div>
       <div class="forge-grid">
         <div>
           <div class="plate progress-plate"><div id="progress-wrap">${progressHTML(detail)}</div></div>
           ${logHTML(detail)}
         </div>
         <aside class="blade-side">
           ${runStateHTML(detail)}
           ${hasSummary ? accountingHTML(detail) : ''}
           <div class="plate">
             <div class="plate-head"><h3 class="plate-title">THE LAB IS THE AUTHORITY</h3><span class="plate-sub">READ ONLY</span></div>
             <p class="field-note mb0">Stage results, the ledger and the confirmation are written by the Lab. This screen reads them. It cannot edit a result, repeat a plan or grant authority.</p>
           </div>
         </aside>
       </div>
       ${hasSummary ? resultsHTML(detail) : ''}`}
    </section>`;
  }

  function stageIcon(key) {
    return { CRUCIBLE: 'flame', WHETSTONE: 'blade', TEMPER: 'hammer', CONFIRMATION: 'shield' }[key] || 'anvil';
  }

  function stationsHTML(detail) {
    const rows = detail.stages || (detail.progress && detail.progress.stages) || [];
    const expected = (detail.plan && detail.plan.experiments && detail.plan.experiments.length) ||
      (detail.plan && detail.plan.rules && detail.plan.rules.max_experiments) || 3;
    return `<div class="stations" id="stations">
      ${rows.map((row, index) => {
        const done = row.state === 'DONE';
        const active = row.state === 'ACTIVE';
        const worked = row.state === 'WORKED';
        const width = row.key === 'CONFIRMATION'
          ? (done ? 100 : 0)
          : Math.min(100, Math.round(((row.experiments || 0) / expected) * 100));
        const meta = row.key === 'CONFIRMATION'
          ? (detail.confirmation && detail.confirmation.status ? readable(detail.confirmation.status) : done ? 'RECORDED' : 'AWAITING')
          : `${row.pass || 0} PASS · ${row.fail || 0} FAIL · ${row.experiments || 0}/${expected} REACHED`;
        return `<div class="station ${done ? 'done' : active ? 'active' : worked ? 'worked' : 'waiting'}">
          <div class="station-top">${Art.icon(stageIcon(row.key))}<span class="snum">0${index + 1}</span></div>
          <b>${esc(row.label)}</b><span class="smeta">${esc(meta)}</span>
          <div class="sbar"><i style="width:${width}%"></i></div>
          ${active && detail.state === 'RUNNING' ? '<canvas class="mini-hammer" width="44" height="31" aria-hidden="true"></canvas>' : ''}
        </div>`;
      }).join('')}
    </div>`;
  }

  function progressHTML(detail) {
    const progress = detail.progress || {};
    const complete = detail.state === 'COMPLETE' || Boolean(progress.complete);
    const expected = progress.experiments || 3;
    const done = complete ? expected : (progress.experiments_done || 0);
    const width = expected ? Math.min(100, Math.round((done / expected) * 100)) : 0;
    const running = detail.state === 'RUNNING';
    return `<div class="p-head"><h3>FORGE PROGRESS</h3>${pill(detail.state)}</div>
      <div class="meter"><i style="width:${width}%"></i></div>
      <div class="meter-labels"><span>${complete ? `RUN COMPLETE · ${expected} DECLARED EXPERIMENTS` : `${done} / ${expected} EXPERIMENTS TEMPERED`}</span><span>${progress.reserved || '—'} STAGE RUNS RESERVED</span></div>
      <div class="progress-facts">
        <span><b>${progress.rows || 0}</b> LEDGER ROWS</span>
        <span><b>${progress.experiments_done || 0}</b> REACHED TEMPER</span>
        <span><b>${(detail.ledger && detail.ledger.configurations) || '—'}</b> CONFIGURATIONS</span>
        <span><b>${elapsed(detail.started_at, detail.finished_at)}</b> ELAPSED</span>
        ${progress.last ? `<span>LAST <b>${esc(readable(progress.last.stage))}</b></span>` : ''}
      </div>
      <div class="run-hammer-plate">
        <canvas id="blade-hammer" width="84" height="59" aria-hidden="true"></canvas>
        <div><b>${running ? 'THE HAMMER IS FALLING' : detail.state === 'COMPLETE' ? 'THE HAMMER IS COOL' : 'THE HAMMER HAS STOPPED'}</b>
        <span>${running ? 'The conductor is writing stage results. The log reads live.' : 'Recorded artifacts remain read-only.'}</span></div>
      </div>`;
  }

  function activityText(detail) {
    const rows = (detail.activity || []).slice(-60);
    const extra = ['FAILED', 'INTERRUPTED'].includes(detail.state) && (detail.log_tail || []).length
      ? ['', 'CONDUCTOR OUTPUT', ...(detail.log_tail || []).slice(-24)] : [];
    return [...rows, ...extra].join('\n');
  }

  function logHTML(detail) {
    return `<div class="plate log-plate">
      <div class="log-head"><b>LEDGER ACTIVITY</b><span class="live">${detail.state === 'RUNNING' ? '<span class="lamp lit"></span> LIVE' : 'RECORDED TAIL'}</span></div>
      <pre class="log" id="blade-log">${esc(activityText(detail))}</pre>
    </div>`;
  }

  function runStateHTML(detail) {
    const progress = detail.progress || {};
    return `<div class="plate">
      <div class="plate-head"><h3 class="plate-title">RUN STATE</h3>${pill(detail.state)}</div>
      <div class="anchor-line"><span>OWNER</span><b>${esc(detail.owner || '—')}</b></div>
      <div class="anchor-line"><span>STARTED</span><b>${esc(dt(detail.started_at))}</b></div>
      <div class="anchor-line"><span>FINISHED</span><b>${esc(detail.finished_at ? dt(detail.finished_at) : '—')}</b></div>
      <div class="anchor-line"><span>RESERVED</span><b>${progress.reserved || '—'} STAGE RUNS</b></div>
      <div class="anchor-line"><span>EXIT</span><b>${detail.run && detail.run.exit_code != null ? esc(detail.run.exit_code) : '—'}</b></div>
      <div class="hash-grid">${hashline('PLAN', detail.plan_sha256)}</div>
    </div>`;
  }

  function accountingHTML(detail) {
    const ledger = detail.ledger || {};
    const selection = detail.selection_accounting || {};
    const tiers = detail.review_tiers || {};
    return `<div class="plate">
      <div class="plate-head"><h3 class="plate-title">ACCOUNTING</h3><span class="plate-sub">LEDGER</span></div>
      <div class="anchor-line"><span>CONFIGURATIONS</span><b>${ledger.configurations ?? '—'}</b></div>
      <div class="anchor-line"><span>LEDGER RECORDS</span><b>${ledger.records ?? '—'}</b></div>
      <div class="anchor-line"><span>SELECTION TRIALS</span><b>${selection.trial_count ?? selection.trials ?? '—'}</b></div>
      <div class="anchor-line"><span>DISPERSION</span><b>${num(selection.dispersion, 4)}</b></div>
      ${Object.keys(tiers).length ? `<div class="anchor-line"><span>REVIEW TIERS</span><b>${esc(Object.entries(tiers).map(([key, value]) => `${key} ${value}`).join(' · '))}</b></div>` : ''}
    </div>`;
  }

  function resultsHTML(detail) {
    const rows = detail.experiments || [];
    const expected = (detail.plan && detail.plan.rules && detail.plan.rules.max_experiments) || 3;
    const stageCell = (code) => {
      if (!code) return '<span class="mini idle">—</span>';
      const failure = /^(NO_|NOT_|UNSUPPORTED|UNINFORMATIVE|REJECT|INVALID|FAIL|ERROR)/i.test(code);
      if (SUCCESS.has(code)) return `<span class="mini good" title="${esc(code)}">PASS</span>`;
      if (failure) return `<span class="mini bad" title="${esc(code)}">FAIL</span>`;
      return `<span class="mini idle" title="${esc(code)}">RECORDED</span>`;
    };
    return `<div class="results">
      <div class="plate">
        <div class="plate-head"><h3 class="plate-title">EXPERIMENTS · ${rows.length}</h3><span class="plate-sub">CLICK FOR RECORDED DETAIL</span></div>
        <div class="table-scroll"><table class="exp-table">
          <thead><tr><th>ID</th><th>FAMILY</th><th>TIER</th><th>CRUCIBLE</th><th>WHETSTONE</th><th>TEMPER</th><th>VERDICT</th></tr></thead>
          <tbody>${rows.map((row) => `<tr class="clickable" data-experiment="${esc(row.id)}" tabindex="0">
            <td class="eid">${esc(row.id)}</td><td>${esc(row.family || '—')}</td><td>${esc(row.tier || row.review_tier || '—')}</td>
            <td>${stageCell(row.crucible)}</td><td>${stageCell(row.whetstone)}</td><td>${stageCell(row.temper)}</td>
            <td>${row.eligible ? '<span class="mini good">ELIGIBLE</span>' : row.candidate ? '<span class="mini idle">CANDIDATE</span>' : '<span class="mini idle">—</span>'}</td>
          </tr>`).join('')}</tbody>
        </table></div>
        <p class="field-note" style="margin:10px 0 0">${expected} experiments were declared. Click a row for its recorded Crucible, Whetstone and Temper artifacts.</p>
      </div>
      ${chartsHTML(detail)}
      ${verdictHTML(detail)}
    </div>`;
  }

  function chartsHTML(detail) {
    const equity = detail.equity;
    const ic = detail.ic;
    if (!equity && !ic) return '';
    return `<div class="chart-grid">
      ${equity ? `<div class="plate chart-box">
        <div class="chart-head"><b>TEMPER EQUITY · ${esc(equity.experiment)}</b><span>${esc(equity.first_date || '')} → ${esc(equity.last_date || '')}</span></div>
        <canvas id="equity-chart" width="320" height="126" aria-label="Cumulative temper equity"></canvas>
        <div class="chart-metrics">
          <span>RETURN <b>${pct(equity.metrics.total_return)}</b></span>
          <span>SHARPE <b>${num(equity.metrics.sharpe, 2)}</b></span>
          <span>SORTINO <b>${num(equity.metrics.sortino, 2)}</b></span>
          <span>MAX DD <b>${pct(equity.metrics.max_drawdown)}</b></span>
          <span>SPY-LIKE <b>${pct(equity.metrics.benchmark && equity.metrics.benchmark.total_return)}</b></span>
        </div>
        <p class="field-note" style="margin-top:6px">Equity compounds the recorded daily returns of ${esc(equity.experiment)}. It is not recomputed from prices.</p>
      </div>` : ''}
      ${ic ? `<div class="plate chart-box">
        <div class="chart-head"><b>WHETSTONE IC · ${esc(ic.experiment)}</b><span>${ic.periods || '—'} PERIODS</span></div>
        <canvas id="ic-chart" width="320" height="110" aria-label="Rank information coefficient by date"></canvas>
        <div class="chart-metrics">
          <span>MEAN IC <b>${num(ic.mean, 3)}</b></span>
          <span>T STAT <b>${num(ic.t, 2)}</b></span>
          <span>P VALUE <b>${sci(ic.p)}</b></span>
          <span>SKILL <b>${num(ic.skill, 4)}</b></span>
        </div>
        <p class="field-note" style="margin-top:6px">Bars are the recorded rank IC by date. Ember is positive, steel is negative.</p>
      </div>` : ''}
    </div>`;
  }

  function verdictHTML(detail) {
    const pbo = detail.pbo || {};
    const confirmation = detail.confirmation || {};
    const anchor = detail.anchor || {};
    const verify = detail.verify || {};
    const battle = detail.battle || {};
    const groups = pbo.groups || [];
    const candidate = (detail.candidates || []).find((row) => row.eligible) || (detail.candidates || [])[0] || {};
    const final = candidate.final || {};
    return `<div class="plate verdict-plate">
      <div class="plate-head"><h3 class="plate-title">THE SCALE</h3><span class="plate-sub">SELECTION · CONFIRMATION · INTEGRITY</span></div>
      <div class="verdict-grid">
        <div class="verdict"><span>PBO SCREEN</span><b>${esc(pbo.screen || '—')}</b><small>Gate ${num(pbo.maximum, 2)} · ${groups.length || 0} group${groups.length === 1 ? '' : 's'}</small></div>
        <div class="verdict"><span>CONFIRMATION</span><b>${esc(readable(confirmation.status || 'NOT RUN'))}</b><small>${esc(candidate.experiment_id || '—')} · ${esc(confirmation.procedure || '—')}</small></div>
        <div class="verdict"><span>INTEGRITY</span><b>${esc(verify.status || 'UNKNOWN')}</b><small>ANCHOR ${esc(anchor.status || 'NONE')} · BATTLE ${esc(readable(battle.status || 'NONE'))}</small></div>
      </div>
      ${groups.length ? `<div class="pbo-groups">${groups.map((group) => `<div class="pbo-row">
        <span>${esc(readable(group.status))}</span><span>${esc((group.experiments || []).join(' · ') || '—')}</span>
        <b>${num(group.pbo, 3)}</b><span>${pill(group.screen || '—')}</span></div>`).join('')}</div>` : '<p class="field-note" style="margin-top:10px">No PBO group is recorded.</p>'}
      <div class="hash-grid mt">
        ${candidate.experiment_id ? `<div class="anchor-line"><span>CANDIDATE</span><b>${esc(candidate.configuration_id || candidate.experiment_id)}</b></div>` : ''}
        <div class="anchor-line"><span>SELECTION RANGE</span><b>${esc((confirmation.selection_range && `${confirmation.selection_range.start} → ${confirmation.selection_range.end}`) || '—')}</b></div>
        <div class="anchor-line"><span>CONFIRMATION RANGE</span><b>${esc((confirmation.confirmation_range && `${confirmation.confirmation_range.start} → ${confirmation.confirmation_range.end}`) || '—')}</b></div>
        <div class="anchor-line"><span>DSR</span><b>${num(final.dsr ?? confirmation.dsr, 4)}</b></div>
        <div class="anchor-line"><span>DEFLATION BASIS</span><b>${esc(readable(final.deflation_basis || confirmation.deflation_basis || '—'))}</b></div>
        ${verify.reason ? `<div class="anchor-line"><span>VERIFY NOTE</span><b>${esc(verify.reason)}</b></div>` : ''}
      </div>
      <p class="field-note" style="margin:10px 0 0">PBO is a selection diagnostic. A confirmation is a recorded Lab outcome, not a live result or a permission to trade.</p>
    </div>`;
  }

  function afterBlade(detail) {
    const running = detail.state === 'RUNNING';
    view.querySelectorAll('.mini-hammer').forEach((canvas) => Art.hammer(canvas, running));
    const hammer = document.getElementById('blade-hammer');
    if (hammer) Art.hammer(hammer, running);
    const equity = detail.equity;
    if (equity && equity.levels && equity.levels.length) {
      const canvas = document.getElementById('equity-chart');
      if (canvas) Art.chart(canvas, equity.levels);
    }
    const ic = detail.ic;
    if (ic && ic.series && ic.series.length) {
      const canvas = document.getElementById('ic-chart');
      if (canvas) Art.bars(canvas, ic.series);
    }
    const log = document.getElementById('blade-log');
    if (log) log.scrollTop = log.scrollHeight;
    const refresh = document.getElementById('blade-refresh');
    if (refresh) refresh.addEventListener('click', () => route());
    view.querySelectorAll('[data-experiment]').forEach((row) => {
      const open = () => openExperiment(detail.build_id, row.dataset.experiment);
      row.addEventListener('click', open);
      row.addEventListener('keydown', (event) => {
        if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); open(); }
      });
    });
  }

  function startBladePoll(buildId, seq) {
    state.poll = setInterval(async () => {
      if (stale(seq)) { stopPoll(); return; }
      try {
        const detail = await api(`/api/runs/${encodeURIComponent(buildId)}`);
        if (stale(seq)) return;
        const changedPhase = detail.state !== 'RUNNING' || Boolean(detail.has_summary || (detail.experiments && detail.experiments.length));
        if (changedPhase) {
          stopPoll();
          paintBlade(detail);
          return;
        }
        const current = state.blade && state.blade.build_id === detail.build_id ? state.blade : null;
        if (current && (current.question !== detail.question)) { paintBlade(detail); return; }
        const stations = document.getElementById('stations-wrap');
        if (stations) { stations.innerHTML = stationsHTML(detail); stations.querySelectorAll('.mini-hammer').forEach((canvas) => Art.hammer(canvas, true)); }
        const progress = document.getElementById('progress-wrap');
        if (progress) { progress.innerHTML = progressHTML(detail); const hammer = document.getElementById('blade-hammer'); if (hammer) Art.hammer(hammer, true); }
        const log = document.getElementById('blade-log');
        if (log) { log.textContent = activityText(detail); log.scrollTop = log.scrollHeight; }
        const statePill = document.getElementById('blade-state');
        if (statePill) statePill.innerHTML = pill(detail.state);
      } catch (error) {
        /* A live poll can meet a file mid-write. The next tick tries again. */
      }
    }, 2200);
  }

  // ------------------------------------------------------------- experiment
  function metricBlock(label, value) {
    return `<div class="dm"><span>${esc(label)}</span><b>${esc(value ?? '—')}</b></div>`;
  }

  async function openExperiment(buildId, experimentId) {
    openModal(`<div class="modal-head"><div><h3>${esc(experimentId)}</h3><span class="mh-sub">RECORDED STAGE ARTIFACTS · ${esc(buildId)}</span></div><button class="icon-btn modal-close" type="button" data-close-modal aria-label="Close">${Art.icon('close')}</button></div>
      <div class="modal-body"><div class="boot-plate"><span class="boot-flame">${Art.icon('flame')}</span><p>READING THE RECORD…</p></div></div>`);
    try {
      const detail = await api(`/api/runs/${encodeURIComponent(buildId)}/experiments/${encodeURIComponent(experimentId)}`);
      const card = document.querySelector('.modal-card');
      if (!card) return;
      card.innerHTML = `<div class="modal-head"><div><h3>${esc(experimentId)}</h3><span class="mh-sub">RECORDED STAGE ARTIFACTS · ${esc(buildId)}</span></div><button class="icon-btn modal-close" type="button" data-close-modal aria-label="Close">${Art.icon('close')}</button></div>
        <div class="modal-body">${experimentBody(detail)}</div>`;
      Art.paint(card);
      const ic = detail.whetstone && detail.whetstone.series;
      if (ic && ic.length) { const canvas = document.getElementById('drawer-ic'); if (canvas) Art.bars(canvas, ic); }
      const levels = detail.temper && detail.temper.levels;
      if (levels && levels.length) { const canvas = document.getElementById('drawer-eq'); if (canvas) Art.chart(canvas, levels); }
      const close = card.querySelector('[data-close-modal]');
      if (close) close.focus();
    } catch (error) {
      const body = document.querySelector('.modal-body');
      if (body) body.innerHTML = `<div class="plate error-plate"><b>NO RECORD</b><code>${esc(humanError(error))}</code></div>`;
    }
  }

  function experimentBody(detail) {
    const crucible = detail.crucible;
    const whetstone = detail.whetstone;
    const temper = detail.temper;
    const confirmation = detail.confirmation;
    const primary = (crucible && crucible.primary) || {};
    const diagnostics = (crucible && crucible.diagnostics) || {};
    const wm = (whetstone && whetstone.metrics) || {};
    const tm = (temper && temper.metrics) || {};
    return `<div class="drawer-stage">
      <h4>${Art.icon('flame')} CRUCIBLE ${crucible ? pill(crucible.classification) : pill('NOT_RUN')}</h4>
      ${crucible ? `<div class="drawer-metrics">
        ${metricBlock('COEFFICIENT', num(primary.coefficient, 6))}
        ${metricBlock('P VALUE', sci(primary.p_value))}
        ${metricBlock('CI LOW', num(primary.ci_low, 6))}
        ${metricBlock('CI HIGH', num(primary.ci_high, 6))}
        ${metricBlock('OBSERVATIONS', diagnostics.n ?? crucible.sample.rows_used ?? '—')}
        ${metricBlock('R²', num(diagnostics.r_squared ?? diagnostics.adjusted_r_squared, 3))}
      </div><p class="drawer-note">Primary declared term: ${esc(primary.term || '—')}. The coefficient and inference are read from the recorded result.</p>` : '<p class="drawer-note">This stage has no recorded result.</p>'}
    </div>
    <div class="drawer-stage">
      <h4>${Art.icon('blade')} WHETSTONE ${whetstone ? pill(whetstone.classification) : pill('NOT_RUN')}</h4>
      ${whetstone ? `<div class="drawer-metrics">
        ${metricBlock('MEAN RANK IC', num(wm.mean_rank_ic, 3))}
        ${metricBlock('IC T STAT', num(wm.ic_t_stat_ewc ?? wm.ic_t_stat, 2))}
        ${metricBlock('IC P VALUE', sci(wm.ic_p_value_ewc ?? wm.ic_p_value))}
        ${metricBlock('PERIODS', wm.ic_periods ?? '—')}
        ${metricBlock('SKILL VS BASE', num(wm.skill_vs_baseline, 4))}
        ${metricBlock('BASELINE', wm.baseline || '—')}
      </div>${whetstone.series && whetstone.series.length ? '<div class="drawer-chart"><canvas id="drawer-ic" width="320" height="110"></canvas></div>' : ''}
      <p class="drawer-note">Out-of-sample rank IC on the declared folds. Ember bars are positive; steel bars are negative.</p>` : '<p class="drawer-note">This stage has no recorded result.</p>'}
    </div>
    <div class="drawer-stage">
      <h4>${Art.icon('hammer')} TEMPER ${temper ? pill(temper.classification) : pill('NOT_RUN')}</h4>
      ${temper ? `<div class="drawer-metrics">
        ${metricBlock('TOTAL RETURN', pct(tm.total_return))}
        ${metricBlock('SHARPE', num(tm.sharpe, 2))}
        ${metricBlock('SORTINO', num(tm.sortino, 2))}
        ${metricBlock('MAX DRAWDOWN', pct(tm.max_drawdown))}
        ${metricBlock('ANNUAL VOL', pct(tm.annualized_volatility))}
        ${metricBlock('SPY-LIKE', pct(tm.benchmark && tm.benchmark.total_return))}
      </div>${temper.levels && temper.levels.length ? '<div class="drawer-chart"><canvas id="drawer-eq" width="320" height="126"></canvas></div>' : ''}
      <p class="drawer-note">Net of the declared cost model. Equity compounds the recorded daily returns. The benchmark is descriptive, not an investable index.</p>` : '<p class="drawer-note">This stage has no recorded result.</p>'}
    </div>
    ${confirmation ? `<div class="drawer-stage">
      <h4>${Art.icon('shield')} CONFIRMATION ${pill(confirmation.status)}</h4>
      <div class="drawer-metrics">
        ${metricBlock('GATE', num(confirmation.gate, 3))}
        ${metricBlock('DSR', num(confirmation.dsr, 4))}
        ${metricBlock('SELECTION RANGE', confirmation.selection_range ? `${confirmation.selection_range.start} → ${confirmation.selection_range.end}` : '—')}
        ${metricBlock('CONFIRMATION RANGE', confirmation.confirmation_range ? `${confirmation.confirmation_range.start} → ${confirmation.confirmation_range.end}` : '—')}
        ${metricBlock('PROCEDURE', readable(confirmation.procedure || '—'))}
        ${metricBlock('ONE USE', confirmation.one_use === true ? 'TRUE' : '—')}
      </div>
      <p class="drawer-note">The confirmation panel is consumed once. This is the recorded outcome of that access.</p>
    </div>` : ''}`;
  }

  // ------------------------------------------------------------------ battle
  async function screenBattle(seq) {
    const data = await api('/api/battle');
    if (stale(seq)) return;
    const rows = data.items || [];
    view.innerHTML = `<section class="screen">
      ${pageHead('05 / THE BATTLE', 'FROZEN NOTES', 'A scalar forecast is recorded after confirmation. No live observation starts here.')}
      <div class="plate boundary-banner">${Art.icon('warn')}<div><b>FORWARD PANEL: NOT CONFIGURED</b>
        <p>No market feed, paper scoreboard or order route exists in this hall. Battle records are frozen artifacts and stay frozen.</p></div></div>
      ${rows.length ? `<div class="battle-list">${rows.map((row) => `<a class="plate forecast-card plate-hover" href="#/blade/${esc(row.build_id)}">
        <div class="between"><span class="plate-sub">${esc(row.forecast_id)}</span>${pill(row.confirmation)}</div>
        <div class="f-subject">${esc(row.subject)}</div>
        <div class="f-question">${esc(row.question || '')}</div>
        <div class="forecast-value"><b>${num(row.forecast, 4)}</b><span>FROZEN SCALAR</span></div>
        <div class="kv"><span>AS OF</span><b>${esc(row.as_of)} → ${esc(row.horizon_end)}</b></div>
        <div class="kv"><span>FROZEN AT</span><b>${esc(dt(row.frozen_at))}</b></div>
        <div class="kv"><span>SOURCE</span><b>${esc(shortHash(row.source_sha256))}</b></div>
        <div class="row" style="margin-top:10px">${stampSynthetic()}</div>
      </a>`).join('')}</div>` :
      emptyState('shield', 'NO FROZEN FORECAST', 'A Battle record appears only after a confirmed campaign writes one. The forward route is off.',
        '<a class="btn btn-quiet" href="#/blade">THE BLADE</a>')}
      <div class="plate mt">
        <div class="plate-head"><h3 class="plate-title">ROUTES THAT STAY CLOSED</h3><span class="plate-sub">BOUNDARIES</span></div>
        <div class="boundary-list">
          <div class="boundary-row"><span class="boundary-key">${Art.icon('warn')}FORWARD PANEL</span><span class="boundary-detail">Not wired. No new market observation enters this workspace.</span></div>
          <div class="boundary-row"><span class="boundary-key">${Art.icon('warn')}ORDER ROUTE</span><span class="boundary-detail">None. There is no brokerage, capital or paper execution path.</span></div>
          <div class="boundary-row"><span class="boundary-key">${Art.icon('warn')}SCOREBOARD</span><span class="boundary-detail">Frozen notes only. A recorded scalar is not a position or a recommendation.</span></div>
        </div>
      </div>
    </section>`;
    Art.paint(view);
  }

  // ----------------------------------------------------------------- armoury
  async function screenArmoury(seq, tab) {
    const selected = ['memory', 'findings', 'compare'].includes(tab) ? tab : 'memory';
    view.innerHTML = `<section class="screen">
      ${pageHead('06 / THE ARMOURY', 'THE RECORD', 'Memory, recorded findings and campaign comparison. Read only.')}
      <div class="tabs">
        <a class="tab ${selected === 'memory' ? 'active' : ''}" href="#/armoury/memory">MEMORY</a>
        <a class="tab ${selected === 'findings' ? 'active' : ''}" href="#/armoury/findings">FINDINGS</a>
        <a class="tab ${selected === 'compare' ? 'active' : ''}" href="#/armoury/compare">COMPARE</a>
      </div>
      <div id="armoury-body"><div class="boot-plate"><span class="boot-flame">${Art.icon('scroll')}</span><p>OPENING THE DRAWER…</p></div></div>
    </section>`;
    Art.paint(view);
    if (selected === 'memory') await loadMemoryPanel(seq);
    if (selected === 'findings') await loadFindings(seq);
    if (selected === 'compare') await loadCompare(seq);
  }

  async function loadMemoryPanel(seq) {
    const body = document.getElementById('armoury-body');
    if (!body) return;
    body.innerHTML = `<div class="plate">
      <div class="memory-tools">
        <div class="field mb0"><label for="memory-q">SEARCH THE SHELVES</label>
          <input id="memory-q" type="search" autocomplete="off" placeholder="predictor, outcome, stage, programme…" value="${esc(state.memory.q)}"></div>
        <button class="btn btn-quiet small" id="memory-clear" type="button">CLEAR</button>
      </div>
      <div id="memory-body"><div class="boot-plate"><p>READING…</p></div></div>
    </div>`;
    const input = document.getElementById('memory-q');
    const clear = document.getElementById('memory-clear');
    let timer = null;
    input.addEventListener('input', () => {
      state.memory.q = input.value;
      clearTimeout(timer);
      timer = setTimeout(() => refreshMemory(seq, true), 280);
    });
    clear.addEventListener('click', () => {
      state.memory.q = '';
      state.memory.facet = '';
      input.value = '';
      refreshMemory(seq, true);
    });
    await refreshMemory(seq, false);
  }

  async function refreshMemory(seq, replaceBody) {
    const body = document.getElementById('memory-body');
    if (!body) return;
    const token = ++state.memorySeq;
    try {
      const query = new URLSearchParams({ q: state.memory.q || '', facet: state.memory.facet || '', limit: '80' });
      const data = await api(`/api/memory?${query.toString()}`);
      if (stale(seq) || token !== state.memorySeq) return;
      const facets = Object.entries(data.facets || {});
      body.innerHTML = `<div class="facet-row">
        <button class="facet ${!state.memory.facet ? 'active' : ''}" data-facet="" type="button">ALL</button>
        ${facets.map(([key, count]) => `<button class="facet ${state.memory.facet === key ? 'active' : ''}" data-facet="${esc(key)}" type="button">${esc(readable(key))} <span class="dim">${count}</span></button>`).join('')}
      </div>
      <div class="between" style="margin-bottom:6px"><span class="plate-sub">${data.count} RECORD${data.count === 1 ? '' : 'S'}</span><span class="plate-sub">READ ONLY · HASH-CHAINED SOURCE</span></div>
      ${data.items.length ? data.items.map(memoryRow).join('') : emptyState('scroll', 'THE SHELVES ARE BARE', 'A completed campaign writes typed memory. Nothing is invented here.')}`;
      body.querySelectorAll('[data-facet]').forEach((button) => {
        button.addEventListener('click', () => {
          state.memory.facet = button.dataset.facet;
          refreshMemory(seq, true);
        });
      });
      Art.paint(body);
    } catch (error) {
      if (stale(seq)) return;
      body.innerHTML = `<div class="plate error-plate"><b>MEMORY UNREADABLE</b><code>${esc(humanError(error))}</code></div>`;
    }
  }

  function memoryRow(row) {
    const sample = row.sample || {};
    const stated = (value) => Boolean(value) && !/^UNSPECIFIED/i.test(String(value));
    const predictor = stated(row.predictor) ? row.predictor : '';
    const outcome = stated(row.outcome) ? row.outcome : '';
    const claim = predictor && outcome ? `${predictor} → ${outcome}` : (row.question || `${row.stage || 'STAGE'} RECORD`);
    const sampleN = sample.n || sample.rows_used || sample.periods;
    const meta = [readable(row.classification || row.failure_class || ''),
      stated(row.mechanism) ? readable(row.mechanism) : '', row.build_id,
      ago(row.created_at), sampleN ? `${sampleN} ROWS` : ''].filter(Boolean);
    return `<a class="memory-row" href="#/blade/${esc(row.build_id)}">
      <span class="m-stage">${esc(row.stage || '—')}</span>
      <span class="m-outcome">${esc(readable(row.outcome_class || '—'))}</span>
      <span class="m-body">
        <span class="m-claim">${esc(claim)}</span>
        <span class="m-meta">${esc(meta.join(' · '))}</span>
        <span class="m-tags">${(row.reconsider_if || []).slice(0, 3).map((tag) => `<span class="tag">${esc(tag)}</span>`).join('')}<span class="tag">${esc(row.fixture || 'SYNTHETIC')}</span></span>
      </span>
      <span class="plate-sub">${esc(shortHash(row.record_id))}</span>
    </a>`;
  }

  async function loadFindings(seq) {
    const body = document.getElementById('armoury-body');
    if (!body) return;
    try {
      const data = await api('/api/findings');
      if (stale(seq)) return;
      const byId = Object.fromEntries((data.periods || []).map((row) => [row.id, row]));
      const rows = [
        ['TOTAL RETURN', 'total_return', pct],
        ['SHARPE', 'sharpe', (value) => num(value, 2)],
        ['SORTINO', 'sortino', (value) => num(value, 2)],
        ['ANNUAL VOL', 'annualized_volatility', pct],
        ['MAX DRAWDOWN', 'maximum_drawdown', pct],
        ['SESSIONS', 'daily_return_count', (value) => (value ?? '—')],
      ];
      const table = (label, candidate, benchmark) => `<div class="plate">
        <div class="plate-head"><h3 class="plate-title">${esc(label)}</h3><span class="plate-sub">${esc(dateOnly(candidate.first_date))} → ${esc(dateOnly(candidate.last_date))}</span></div>
        <table class="metric-table"><thead><tr><th>METRIC</th><th>A</th><th>SPY</th></tr></thead><tbody>
          ${rows.map(([name, key, format]) => `<tr><td>${name}</td><td>${esc(format(candidate[key]))}</td><td>${esc(format(benchmark[key]))}</td></tr>`).join('')}
        </tbody></table>
      </div>`;
      const test = data.test_comparison || {};
      const difference = test.differences || {};
      body.innerHTML = `
        <div class="plate">
          <div class="finding-head"><div><p class="kicker">RECORDED RESEARCH · ${esc(data.experiment_id)}</p>
            <h3>A vs SPY · FROZEN PROCESSING</h3><p>The values below are recorded in ${esc(data.source)}. This hall does not re-run or re-score them.</p></div>${stampRecorded()}</div>
          <div class="finding-grid">
            ${table('VALIDATION · A vs SPY', byId.val_A || {}, byId.val_SPY || {})}
            ${table('TEST · A vs SPY', byId.test_A || {}, byId.test_SPY || {})}
          </div>
          <div class="hash-grid mt">
            <div class="anchor-line"><span>A − SPY RETURN</span><b>${signedPct(difference.total_return && difference.total_return.candidate_minus_spy)}</b></div>
            <div class="anchor-line"><span>A − SPY SHARPE</span><b>${num(difference.sharpe && difference.sharpe.candidate_minus_spy, 3)}</b></div>
            <div class="anchor-line"><span>A − SPY MAX DD</span><b>${signedPct(difference.maximum_drawdown && difference.maximum_drawdown.candidate_minus_spy)}</b></div>
            <div class="anchor-line"><span>INTEGRITY</span><b>RAW + MANIFEST ${data.integrity && data.integrity.raw_and_manifest_unchanged ? 'UNCHANGED' : 'CHECK'}</b></div>
          </div>
          ${hashline('METRICS FILE', data.source)}
          ${hashline('SHA256', data.sha256)}
          <div class="finding-notes">${(data.precision_limitations || []).map((line) => `<li>${esc(line)}</li>`).join('')}
            <li>Test was opened once under the recorded protocol, ${esc(dateOnly(data.test_extension && data.test_extension.period_start))} → ${esc(dateOnly(data.test_extension && data.test_extension.period_end))}. It is recorded evidence, not a live edge.</li>
          </div>
        </div>`;
      Art.paint(body);
    } catch (error) {
      if (!stale(seq)) body.innerHTML = `<div class="plate error-plate"><b>FINDINGS UNAVAILABLE</b><code>${esc(humanError(error))}</code></div>`;
    }
  }

  async function loadCompare(seq) {
    const body = document.getElementById('armoury-body');
    if (!body) return;
    try {
      const data = await api('/api/compare');
      if (stale(seq)) return;
      const runs = data.runs || [];
      if (runs.length < 2) {
        body.innerHTML = emptyState('chest', 'TWO FINISHED RUNS NEEDED', 'The armoury compares recorded campaigns. Seal and finish a second campaign to use the scales.',
          '<a class="btn btn-quiet" href="#/anvil">THE ANVIL</a>');
        return;
      }
      body.innerHTML = `<div class="plate">
        <div class="compare-controls">
          <div class="field"><label for="compare-left">LEFT CAMPAIGN</label><select id="compare-left">${runs.map((row) => `<option value="${esc(row.build_id)}">${esc(row.build_id)} · ${esc(row.question)}</option>`).join('')}</select></div>
          <div class="field"><label for="compare-right">RIGHT CAMPAIGN</label><select id="compare-right">${runs.map((row, index) => `<option value="${esc(row.build_id)}" ${index === 1 ? 'selected' : ''}>${esc(row.build_id)} · ${esc(row.question)}</option>`).join('')}</select></div>
          <button class="btn btn-ember" id="compare-go" type="button">COMPARE</button>
        </div>
        <div id="compare-out"></div>
      </div>`;
      Art.paint(body);
      const go = document.getElementById('compare-go');
      const left = document.getElementById('compare-left');
      const right = document.getElementById('compare-right');
      const run = async () => {
        if (left.value === right.value) { notify('CHOOSE TWO', 'The scales need different campaigns.', 'bad'); return; }
        go.disabled = true;
        try {
          const result = await api(`/api/compare?left=${encodeURIComponent(left.value)}&right=${encodeURIComponent(right.value)}`);
          if (stale(seq)) return;
          document.getElementById('compare-out').innerHTML = compareHTML(result);
          Art.paint(document.getElementById('compare-out'));
        } catch (error) {
          notify('COMPARISON REFUSED', humanError(error), 'bad');
        } finally { go.disabled = false; }
      };
      go.addEventListener('click', run);
      run();
    } catch (error) {
      if (!stale(seq)) body.innerHTML = `<div class="plate error-plate"><b>COMPARISON UNAVAILABLE</b><code>${esc(humanError(error))}</code></div>`;
    }
  }

  function compareHTML(result) {
    const left = result.left || {};
    const right = result.right || {};
    const cell = (value, formatter = (item) => esc(item ?? '—')) => formatter(value);
    const row = (label, pick, format) => `<div class="ck">${esc(label)}</div><div class="cv">${cell(pick(left), format)}</div><div class="cv">${cell(pick(right), format)}</div>`;
    const candidate = (side, key) => (side.candidate && side.candidate.final && side.candidate.final.metrics)
      ? side.candidate.final.metrics[key] : undefined;
    return `<div class="compare-grid">
      <div class="ch">FIELD</div><div class="ch">${esc(left.build_id || 'LEFT')}</div><div class="ch">${esc(right.build_id || 'RIGHT')}</div>
      ${row('CAMPAIGN', (side) => side.campaign_id || side.build_id)}
      ${row('QUESTION', (side) => side.question)}
      ${row('PBO', (side) => side.pbo, (value) => value ? pill(value) : '—')}
      ${row('PBO VALUE', (side) => side.pbo_value, (value) => esc(num(value, 3)))}
      ${row('CONFIRMATION', (side) => side.confirmation, (value) => value ? pill(value, readable(value)) : '—')}
      ${row('ELIGIBLE', (side) => side.eligible ? 'YES' : 'NO')}
      ${row('CONFIGURATIONS', (side) => side.ledger && side.ledger.configurations, (value) => esc(value ?? '—'))}
      ${row('CANDIDATE RETURN', (side) => candidate(side, 'total_return'), (value) => esc(pct(value)))}
      ${row('SHARPE', (side) => candidate(side, 'sharpe'), (value) => esc(num(value, 2)))}
      ${row('MAX DRAWDOWN', (side) => candidate(side, 'max_drawdown'), (value) => esc(pct(value)))}
      ${row('PLAN', (side) => side.plan_sha256, (value) => `<b title="${esc(value)}">${esc(shortHash(value))}</b>`)}
    </div>
    <p class="field-note" style="margin:10px 0 0">Two synthetic campaigns from the same deterministic demo fixture. The table sets recorded quantities side by side; it does not rank scientific value or imply a market edge.</p>`;
  }

  // ------------------------------------------------------------------- modal
  function openModal(html) {
    modalRoot.innerHTML = `<div class="modal" data-modal><div class="modal-card" role="dialog" aria-modal="true">${html}</div></div>`;
    document.body.classList.add('modal-open');
  }

  function closeModal() {
    modalRoot.innerHTML = '';
    document.body.classList.remove('modal-open');
  }

  // ------------------------------------------------------------------ events
  document.addEventListener('click', (event) => {
    const go = event.target.closest('[data-go]');
    if (go && !go.disabled) {
      event.preventDefault();
      navigate(go.dataset.go);
      return;
    }
    const copy = event.target.closest('[data-copy]');
    if (copy) {
      event.preventDefault();
      const text = copy.dataset.copy || '';
      const done = () => {
        notify('COPIED', shortHash(text), 'good');
        const rect = copy.getBoundingClientRect();
        Art.sparks(rect.left + rect.width / 2, rect.top + rect.height / 2, 10);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(() => notify('COPY REFUSED', 'Select the hash by hand.', 'bad'));
      } else if (text) {
        const area = document.createElement('textarea');
        area.value = text;
        document.body.appendChild(area);
        area.select();
        try { document.execCommand('copy'); done(); } catch (error) { notify('COPY REFUSED', 'Select the hash by hand.', 'bad'); }
        area.remove();
      }
      return;
    }
    if (event.target.closest('[data-close-modal]')) { closeModal(); return; }
    if (event.target.classList && event.target.classList.contains('modal')) { closeModal(); }
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      if (modalRoot.innerHTML) { closeModal(); return; }
      if (!veil.hidden) { veilOff(); return; }
    }
    if (event.key === '/' && !/input|textarea|select/i.test(document.activeElement.tagName)) {
      const search = document.getElementById('memory-q');
      if (search) { event.preventDefault(); search.focus(); }
    }
  });

  navLinks.forEach((link) => {
    link.addEventListener('click', () => {
      const target = `#/${link.dataset.route}`;
      if (location.hash === target) route();
    });
  });

  window.addEventListener('hashchange', route);
  window.addEventListener('beforeunload', stopPoll);

  Art.paint();
  Art.scene(document.getElementById('backdrop'), 'dim');
  route();
})();
