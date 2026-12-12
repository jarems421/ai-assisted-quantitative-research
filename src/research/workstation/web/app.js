/* FORGEHALL interaction layer. Talks only to the local workstation API. */
(() => {
  'use strict';

  const view = document.getElementById('view');
  const modalRoot = document.getElementById('modal-root');
  const toastStack = document.getElementById('toast-stack');
  const veil = document.getElementById('veil');
  const navLinks = Array.from(document.querySelectorAll('.nav-btn'));

  const state = { seq: 0, poll: null,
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
    'ERROR', 'SERVER_FAULT',
  ]);
  const LIVE = new Set(['RUNNING', 'ACTIVE', 'SEALED', 'STARTED']);
  const WARN = new Set(['UNANCHORED', 'INTERRUPTED', 'WAITING', 'AT_ANVIL', 'OPEN',
                        'SUPPORTED_BELOW_DECLARED_EFFECT', 'UNDERPOWERED']);

  const esc = (value) => String(value == null ? '' : value).replace(/[&<>"']/g, (char) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]
  ));
  const isNum = (value) => typeof value === 'number' && Number.isFinite(value);
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve,
    matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : ms));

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
      PROVIDER_NOT_CONFIGURED: 'Configure a live provider in Setup before a live run.',
      PROVIDER_SECRET_FIELD: 'Enter the environment variable name only. Never paste the key.',
      PROVIDER_KEY_MISSING: 'The key variable is empty in the engine process. Set it there, not here.',
      PROVIDER_MODEL_UNKNOWN: 'That model is not in the verified registry.',
      PROVIDER_ADAPTER_MODEL: 'That model does not use that adapter.',
      PROVIDER_CALL_CEILING: 'A live Scout needs six calls. Raise the call ceiling.',
      PROVIDER_MAX_USD: 'The money ceiling must be a positive number.',
      LIVE_SCOUT_CATALOGUE: 'Register a verified dataset first. A live Scout needs declared fields.',
      BUILD_DATASET_REQUIRED: 'Choose a verified dataset. A live review cannot use the synthetic panel.',
      BUILD_REVIEW_NOT_LIVE: 'The selected review is not a live review.',
      DATASET_FIELD_MISSING: 'A reviewed card names a field that the dataset does not contain.',
      DATASET_MANIFEST_MISSING: 'That manifest file is not present.',
      DATASET_MANIFEST_ABSOLUTE: 'Use an absolute path to the verified manifest.',
      DATASET_ALREADY_REGISTERED: 'That dataset is already registered.',
      DATASET_UNVERIFIED: 'That dataset manifest did not verify.',
      FOLDS_REQUIRED: 'The campaign needs its declared folds.',
      SCOUT_ALREADY_RECORDED: 'This objective already has its one Scout review.',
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

  function pageHead(title, actions = '') {
    return `<div class="page-head"><h2>${esc(title)}</h2>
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

  function stampFixture(fixture) {
    if (!fixture || fixture === 'SYNTHETIC') return stampSynthetic();
    return `<span class="stamp stamp-real" title="Dataset fixture class.">${esc(fixture)}</span>`;
  }

  function emptyState(icon, title, cta = '') {
    return `<div class="empty">${Art.icon(icon)}<b>${esc(title)}</b>${cta}</div>`;
  }

  // ------------------------------------------------------------------ veil
  function veilOn(stage, title, sub) {
    document.getElementById('veil-title').textContent = title;
    document.getElementById('veil-sub').textContent = sub;
    const scene = document.getElementById('forge-scene');
    scene.className = stage;
    scene.innerHTML = `${Art.icon('flame')}${Art.icon('hammer')}${Art.icon('anvil')}
      <i class="billet-bar"></i>${Art.icon('scroll')}`;
    veil.hidden = false;
  }

  function veilOff() {
    veil.hidden = true;
    document.getElementById('forge-scene').replaceChildren();
  }

  function journey(step) {
    return `<ol class="journey">${['Forge', 'Anvil', 'Seal', 'Run'].map((name, index) =>
      `<li class="${index === step ? 'here' : index < step ? 'done' : ''}">
      ${Art.icon(['flame', 'anvil', 'lock', 'run'][index])}${name}</li>`).join('')}</ol>`;
  }

  const ROUTES = ['hearth', 'forge', 'anvil', 'blade', 'battle', 'armoury', 'setup'];
  const SCREENS = { hearth: screenHearth, forge: screenForge, anvil: screenAnvil,
                    blade: screenBlade, battle: screenBattle, armoury: screenArmoury,
                    setup: screenSetup };

  async function route() {
    const raw = (location.hash || '#/hearth').replace(/^#\/?/, '');
    const parts = raw.split('/').filter(Boolean);
    const name = ROUTES.includes(parts[0]) ? parts[0] : 'hearth';
    const arg = parts[1] || '';
    closeModal();
    stopPoll();
    const seq = ++state.seq;
    activeNav(name);
    document.body.classList.toggle('home', name === 'hearth');
    document.body.classList.toggle('creating', name === 'forge');
    window.scrollTo({ top: 0, behavior: 'instant' });
    const section = { hearth: 'Home', forge: 'New run', anvil: 'Campaigns', blade: 'Results', battle: 'Forecasts', armoury: 'Archive', setup: 'Setup' };
    document.title = `${section[name]} · FORGEHALL`;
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
  function screenHearth() {
    view.innerHTML = `<section class="title-screen">
      <div class="title-menu">
        <h1>Forge<span>Hall</span></h1>
        <div class="ornament">${Art.icon('flame')}</div>
        <nav aria-label="Main menu">
          <a href="#/forge">${Art.icon('hammer')}New run</a>
          <a href="#/anvil">${Art.icon('anvil')}Campaigns</a>
          <a href="#/blade">${Art.icon('scroll')}Results</a>
        </nav>
      </div>
    </section>`;
  }

  async function screenForge(seq) {
    const [history, providers] = await Promise.all([api('/api/builds'), api('/api/providers')]);
    if (stale(seq)) return;
    const prior = history.items.filter(item => item.run.state === 'COMPLETE');
    const liveReady = providers.configured && providers.current.key_present;

    view.innerHTML = `<section class="screen new-run">
      ${journey(0)}
      <form class="plate forge-form" id="forge-form">
        <div class="eyebrow">Offline · James</div>
        <h2>New run</h2>
        <div class="mode-switch three">
          <label><input type="radio" name="mode" value="scout" checked>Scout rehearsal</label>
          <label><input type="radio" name="mode" value="live" ${liveReady ? '' : 'disabled'}>Live Scout</label>
          <label><input type="radio" name="mode" value="demo">Classic demo</label>
        </div>
        <p class="context" id="live-note">${liveReady
          ? `${esc(providers.current.model_id)} · ${esc(providers.current.adapter)} · key set`
          : '<a href="#/setup">Configure a provider in Setup</a> to enable a live run.'}</p>
        <div class="field"><label for="forge-question">Objective</label>
          <textarea id="forge-question" name="question" maxlength="600">Does the simulated signal predict returns when measured with noise?</textarea>
        </div>
        <div id="scout-settings">
          <div class="field"><label for="focus">Compare the original signal with</label>
            <select id="focus"><option value="proxy">A noisy proxy</option><option value="weak">A weak proxy</option></select>
          </div>
          <details><summary>Memory &amp; evaluation</summary>
            <div class="field"><label for="prior">Memory from a previous run</label>
              <select id="prior"><option value="">None</option>${prior.map(row =>
                `<option value="${esc(row.build_id)}">${esc(row.build_id)} · ${esc(row.question)}</option>`).join('')}</select>
            </div>
            <label><input type="checkbox" id="comparison"> Rehearse blinded comparison · 4 extra calls</label>
          </details>
          <p class="context" id="budget"></p>
        </div>
        <div class="seal-grid" id="live-ceilings" hidden>
          <div class="field"><label for="live-calls">CALLS</label><input id="live-calls" type="number" min="6" max="24" value="6"></div>
          <div class="field"><label for="live-usd">USD CEILING</label><input id="live-usd" type="text" value="${esc((providers.current && providers.current.ceilings.max_usd) || '2.00')}"></div>
        </div>
        <p class="context" id="demo-note" hidden>Fixed demo · 3 experiments · The objective is a label.</p>
        <div class="submit-row"><button class="btn btn-ember" id="forge-submit" type="submit">
          ${Art.icon('hammer')}<span id="forge-label">Review hypotheses</span></button></div>
      </form>
    </section>`;
    const form = document.getElementById('forge-form');
    const mode = () => form.elements.mode.value;
    const useScout = () => mode() === 'scout';
    const useLive = () => mode() === 'live';
    const ceiling = () => form.querySelector('#comparison').checked ? 10 : 6;
    function sync() {
      form.querySelector('#scout-settings').hidden = !useScout();
      form.querySelector('#demo-note').hidden = mode() !== 'demo';
      form.querySelector('#live-ceilings').hidden = !useLive();
      form.querySelector('#budget').textContent = `Scripted replies · ${ceiling()} fixture calls · $0 billed`;
      form.querySelector('#forge-label').textContent = useLive() ? 'Live review' :
        useScout() ? 'Review hypotheses' : 'Forge objective';
    }
    sync();
    form.addEventListener('change', sync);
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const question = document.getElementById('forge-question').value.trim();
      const owner = 'James';
      if (question.length < 12) { notify('THE FORGE NEEDS A CLAIM', 'Write at least twelve characters.', 'bad'); document.getElementById('forge-question').focus(); return; }
      const button = document.getElementById('forge-submit');
      button.disabled = true;
      veilOn('heat', 'Forging objective', 'Forge → Anvil');
      try {
        const body = { question, owner };
        if (useScout()) {
          body.scout = { focus: form.querySelector('#focus').value, limit: ceiling() };
          const previous = form.querySelector('#prior').value;
          if (previous) body.scout.prior = previous;
        }
        const objective = await api('/api/objectives', { method: 'POST', body });
        if (useLive()) {
          veilOn('heat', 'Calling the model', 'Objective → Review');
          await api('/api/live/scout', { method: 'POST', body: {
            objective_id: objective.objective_id,
            max_calls: Number(document.getElementById('live-calls').value || 6),
            max_usd: document.getElementById('live-usd').value.trim() || '2.00',
          } });
        }
        await sleep(800);
        veilOff();
        Art.sparks(window.innerWidth / 2, window.innerHeight / 2, 34);
        navigate(`#/anvil/${objective.objective_id}`);
      } catch (error) {
        veilOff();
        button.disabled = false;
        notify('THE FORGE REFUSED', humanError(error), 'bad');
      }
    });
  }

  // ------------------------------------------------------------------ setup
  async function screenSetup(seq) {
    const [providers, datasets] = await Promise.all([api('/api/providers'),
                                                     api('/api/datasets')]);
    if (stale(seq)) return;
    const current = providers.current || {};
    const ceilings = current.ceilings || providers.defaults;
    const models = providers.models;
    const usable = (adapter) => models.filter(row => row.adapters.includes(adapter));
    view.innerHTML = `<section class="screen">
      ${pageHead('Setup', '<a class="btn btn-quiet small" href="#/forge">NEW RUN</a>')}
      <div class="grid-2">
        <form class="plate" id="provider-form">
          <div class="eyebrow">Provider · live model</div>
          <p class="context">${providers.configured
            ? (current.key_present ? 'Key present in the engine process. Only the variable name is stored here.'
                                   : `Configured, but ${esc(current.credential_env)} is empty in the engine process.`)
            : 'No provider configured. Scripted Scout remains available.'}</p>
          <div class="field"><label for="prov-adapter">ADAPTER</label>
            <select id="prov-adapter">${providers.adapters.map(adapter =>
              `<option value="${esc(adapter)}" ${current.adapter === adapter ? 'selected' : ''}>${esc(readable(adapter))}</option>`).join('')}</select></div>
          <div class="field"><label for="prov-model">MODEL</label><select id="prov-model"></select></div>
          <div class="field"><label for="prov-env">KEY VARIABLE NAME</label>
            <input id="prov-env" type="text" spellcheck="false" autocomplete="off" value="${esc(current.credential_env || 'ANTHROPIC_API_KEY')}"></div>
          <div class="field"><label for="prov-wire">OPENAI WIRE</label>
            <select id="prov-wire"><option value="responses" ${current.openai_mode !== 'chat' ? 'selected' : ''}>Responses API</option><option value="chat" ${current.openai_mode === 'chat' ? 'selected' : ''}>Chat completions (compatible)</option></select></div>
          <div class="seal-grid">
            <div class="field"><label for="prov-reasoning">REASONING</label><select id="prov-reasoning"></select></div>
            <div class="field"><label for="prov-output">MAX OUTPUT TOKENS</label>
              <input id="prov-output" type="number" min="256" max="128000" value="${esc(current.max_output_tokens || 4096)}"></div>
          </div>
          <div class="seal-grid">
            <div class="field"><label for="prov-calls">MAX CALLS</label>
              <input id="prov-calls" type="number" min="1" max="100" value="${esc(ceilings.max_calls)}"></div>
            <div class="field"><label for="prov-usd">MAX USD</label>
              <input id="prov-usd" type="text" value="${esc(ceilings.max_usd)}"></div>
          </div>
          <div class="field"><label for="prov-endpoint">ENDPOINT · OPTIONAL HTTPS</label>
            <input id="prov-endpoint" type="text" spellcheck="false" value="${esc(current.endpoint || '')}" placeholder="vendor default"></div>
          <button class="btn btn-ember" id="prov-save" type="submit">${Art.icon('lock')}Save provider</button>
        </form>
        <div class="plate">
          <div class="eyebrow">Datasets · verified manifests</div>
          <form id="dataset-form" class="row dataset-add">
            <input id="dataset-path" type="text" spellcheck="false" placeholder="absolute path to manifest.json">
            <button class="btn btn-ember" id="dataset-add" type="submit">Add</button></form>
          <div class="dataset-list">${datasets.items.length ? datasets.items.map((row) =>
            `<div class="dataset-row"><span class="entry"><b>${esc(row.dataset_id || 'UNVERIFIED')}</b>
              <small>${esc(row.fixture || '')} ${row.range ? `· ${esc(row.range.start)} → ${esc(row.range.end)}` : ''} ${row.rows ? `· ${row.rows} rows · ${row.entities} entities` : esc(row.error || '')}</small>
              ${row.eligibility && !row.eligibility.error ? `<small>${Object.entries(row.eligibility).map(([purpose, status]) => `${esc(purpose.replace('_PILOT', ''))} ${esc(readable(status))}`).join(' · ')}</small>` : ''}
              <small><code>${esc(shortHash(row.sha256))}</code></small></span>
              ${pill(row.status || 'UNVERIFIED')}</div>`).join('')
            : '<p class="field-note">No dataset registered. The campaign needs a verified manifest.</p>'}</div>
        </div>
      </div>
    </section>`;
    const adapterSelect = document.getElementById('prov-adapter');
    const modelSelect = document.getElementById('prov-model');
    const reasoningSelect = document.getElementById('prov-reasoning');
    const sync = () => {
      const choices = usable(adapterSelect.value);
      const previous = current.model_id || (choices[0] && choices[0].model_id);
      modelSelect.innerHTML = choices.map(row => `<option value="${esc(row.model_id)}" ${previous === row.model_id ? 'selected' : ''}>${esc(row.model_id)} · ${esc(row.provider)}</option>`).join('');
      const entry = choices.find(row => row.model_id === modelSelect.value) || choices[0];
      if (!entry) return;
      reasoningSelect.innerHTML = entry.reasoning_values.map(value => `<option value="${esc(value)}" ${(current.reasoning || entry.default_reasoning) === value ? 'selected' : ''}>${esc(value)}</option>`).join('');
    };
    adapterSelect.addEventListener('change', sync);
    modelSelect.addEventListener('change', sync);
    sync();
    document.getElementById('provider-form').addEventListener('submit', async (event) => {
      event.preventDefault();
      const button = document.getElementById('prov-save');
      button.disabled = true;
      try {
        await api('/api/providers', { method: 'POST', body: {
          adapter: adapterSelect.value, model_id: modelSelect.value,
          credential_env: document.getElementById('prov-env').value.trim().toUpperCase(),
          reasoning: reasoningSelect.value,
          openai_mode: document.getElementById('prov-wire').value,
          max_output_tokens: Number(document.getElementById('prov-output').value || 4096),
          endpoint: document.getElementById('prov-endpoint').value.trim() || null,
          ceilings: {
            max_calls: Number(document.getElementById('prov-calls').value || 6),
            max_tokens: 200000,
            max_usd: document.getElementById('prov-usd').value.trim() || '2.00',
            max_retries: 0, timeout_s: 180,
          },
        } });
        notify('PROVIDER SAVED', 'Only the variable name was stored.', 'good');
        route();
      } catch (error) {
        button.disabled = false;
        notify('PROVIDER REFUSED', humanError(error), 'bad');
      }
    });
    document.getElementById('dataset-form').addEventListener('submit', async (event) => {
      event.preventDefault();
      const button = document.getElementById('dataset-add');
      button.disabled = true;
      try {
        const item = await api('/api/datasets', { method: 'POST',
          body: { manifest: document.getElementById('dataset-path').value.trim() } });
        notify('DATASET REGISTERED', `${item.dataset_id} · ${item.rows} rows`, 'good');
        route();
      } catch (error) {
        button.disabled = false;
        notify('DATASET REFUSED', humanError(error), 'bad');
      }
    });
  }

  // ------------------------------------------------------------------- anvil
  async function screenAnvil(seq, arg) {
    const [objectives, builds, datasets] = await Promise.all([
      api('/api/objectives'), api('/api/builds'), api('/api/datasets')]);
    if (stale(seq)) return;
    let build = builds.items.find((row) => row.build_id === arg) || null;
    const draft = objectives.items.find((row) => row.objective_id === arg) || null;
    if (draft && draft.build_id) build = builds.items.find((row) => row.build_id === draft.build_id) || build;

    let detail = null;
    if (build) {
      detail = await api(`/api/builds/${encodeURIComponent(build.build_id)}`);
      if (stale(seq)) return;
    }

    if (!detail && draft?.has_scout) {
      draft.scout = await api('/api/reviews/' + encodeURIComponent(draft.objective_id));
      if (stale(seq)) return;
    }
    if (!detail && !draft) {
      const drafts = objectives.items.filter(row => !row.build_id);
      view.innerHTML = `<section class="screen">${pageHead('Campaigns')}
        ${drafts.length ? `<h3 class="group-title">Drafts</h3>${drafts.map(row => runLink(row, false)).join('')}` : ''}
        ${builds.items.length ? `<h3 class="group-title">Synthetic plans</h3>${builds.items.map(row => runLink(row, false)).join('')}` :
          drafts.length ? '' : emptyState('anvil', 'No campaigns yet', '<a class="btn" href="#/forge">New run</a>')}
      </section>`;
      return;
    }
    const pending = detail && detail.run.state === 'NOT_RUN';
    view.innerHTML = `<section class="screen plan-page">
      <a class="back" href="#/anvil">← Campaigns</a>
      ${!detail || pending ? journey(detail ? 2 : 1) : ''}
      ${detail?.scout ? `<details class="past-review"><summary>Scout review</summary>${scoutReview(detail.scout)}</details>` : ''}
      <div id="anvil-detail">${detail ? buildPlate(detail) : draftPlate(draft, datasets)}</div>
    </section>`;
    Art.paint(view);

    const blind = view.querySelector('#blind-sheet');
    if (blind) blind.onclick = async () => {
      try {
        const items = await api('/api/blind/' + encodeURIComponent(blind.dataset.id));
        if (stale(seq)) return;
        openModal(`<div class="plate"><button class="btn" data-close-modal>Close</button>
          <h2>Blind sheet · Synthetic</h2>
          ${items.items.map(item => `<details><summary>${esc(item.item_id)} · ${esc(item.fields.title)}</summary>
          <p>${esc(item.fields.mechanism)}</p><p>${esc(item.fields.predictor)} → ${esc(item.fields.outcome)}</p>
          <p>${esc(item.fields.falsifier)}</p><p>${esc(item.fields.measurement.cheapest_weakening_check)}</p></details>`).join('')}</div>`);
      } catch (error) { notify('Sheet unavailable', humanError(error), 'bad'); }
    };
    if (draft && (!build || draft.build_id === null)) {
      const liveForm = document.getElementById('live-campaign-form');
      if (liveForm) {
        liveForm.addEventListener('submit', async (event) => {
          event.preventDefault();
          const select = document.getElementById('live-dataset');
          const index = Number(select.value);
          const button = document.getElementById('stock-btn');
          button.disabled = true;
          veilOn('strike', 'Assembling campaign', 'Review → Anvil');
          try {
            const folds = await api(`/api/datasets/folds?index=${encodeURIComponent(index)}`);
            const created = await api('/api/builds', { method: 'POST', body: {
              objective_id: draft.objective_id,
              dataset_manifest: select.value ? select.options[select.selectedIndex].getAttribute('data-manifest') : '',
              folds: folds.folds,
              max_stage_runs: Number(document.getElementById('live-stage-runs').value || 120),
            } });
            await sleep(850);
            veilOff();
            Art.sparks(window.innerWidth / 2, window.innerHeight / 2, 30);
            navigate(`#/anvil/${created.build_id}`);
          } catch (error) {
            veilOff();
            button.disabled = false;
            notify('THE ANVIL REFUSED', humanError(error), 'bad');
          }
        });
      }
      const button = document.getElementById('stock-btn');
      if (button && !liveForm) {
        button.addEventListener('click', async () => {
          button.disabled = true;
          veilOn('strike', 'Building campaign', 'Anvil → Seal');
          try {
            const created = await api('/api/builds', { method: 'POST', body: { objective_id: draft.objective_id } });
            await sleep(850);
            veilOff();
            Art.sparks(window.innerWidth / 2, window.innerHeight / 2, 30);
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
            veilOn('imprint', 'Sealing plan', 'Seal → Run');
            try {
              await api(`/api/builds/${encodeURIComponent(detail.build_id)}/seal`,
                { method: 'POST', body: { owner, confirm } });
              await sleep(800);
              veilOff();
              Art.sparks(window.innerWidth / 2, window.innerHeight / 2, 46);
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

  function runLink(row, result) {
    const run = row.run || {};
    const id = row.build_id || row.objective_id;
    const status = run.state || 'DRAFT';
    const date = result ? run.finished_at || run.started_at : row.created_at;
    return `<a class="build-chip" href="#/${result ? 'blade' : 'anvil'}/${esc(id)}">
      ${Art.icon(result ? 'scroll' : row.build_id ? 'anvil' : 'hammer')}
      <span class="entry"><strong>${esc(row.question)}</strong>
      <small>${esc(dt(date))} · ${esc(row.owner)} · ${esc(id)}</small></span>
      ${pill(status, status === 'NOT_RUN' ? 'Awaiting seal' : readable(status))}
      <span class="go">${result ? 'View results' : !row.build_id ? 'Build' : status === 'NOT_RUN' ? 'Review' : 'View plan'} →</span>
    </a>`;
  }

  function scoutReview(review) {
    const live = review.fixture === 'LIVE';
    return `<div class="review">
      <div class="eyebrow">Scout · ${live ? `Live · ${esc(review.provider.model_id)}` : 'Synthetic rehearsal'}</div>
      <h2>${esc(review.question)}</h2>
      <p class="context">${review.ideas.length} ideas · ${review.rejected.length} dropped · ${review.cards.length} for review</p>
      <div class="proposals">${review.cards.map(card => `<article class="plate">
        <h3>${esc(card.title)}</h3><code>${esc(card.predictor)} → ${esc(card.outcome)}</code>
        <p>${esc(card.mechanism)}</p>
        <details><summary>Measurement</summary>
        <p>${esc(card.measurement.source)} · ${esc(card.measurement.field)}</p>
        <p>${esc(card.measurement.population)} · ${esc(card.measurement.window)}</p>
        <p>Join on ${esc(card.measurement.join_key)} · Expected rows ${card.measurement.expected_n}</p>
        <p>Falsifier · ${esc(card.falsifier)}</p>
        <p>Proposed check · ${esc(card.measurement.cheapest_weakening_check)}</p>
        </details></article>`).join('')}</div>
      <details><summary>Critique &amp; revision · ${review.findings.length} finding</summary>
        ${review.findings.map(row => `<p>${esc(row.dimension)} · ${esc(row.problem)} ${esc(row.proposed_change)}</p>`).join('')}
        ${review.responses.map(row => `<p>${esc(row.disposition)} · ${esc(row.justification)}</p>`).join('')}
        <p>Economic and adversarial fixtures returned no findings.</p>
      </details>
      <details><summary>Dropped ideas · ${review.rejected.length}</summary>
        ${review.rejected.map(row => `<p>${esc(review.ideas.find(idea => idea.predictor === row.id)?.title || row.id)} · ${esc(row.reason)}</p>`).join('')}
      </details>
      <details><summary>Routing &amp; memory · ${live ? 'Live' : 'Offline'}</summary>
        <p>${esc(review.calls.map(readable).join(' → '))}</p>
        <p>${live
          ? `${esc(review.provider.adapter)} · ${review.receipt.totals.attempts} calls · $${num(Number(review.usage.spent_usd), 4)} spent · $${num(Number(review.usage.reserved_usd), 4)} reserved`
          : `Fixture calls ${review.receipt.totals.attempts} · ${review.limit} calls · $0 billed`}</p>
        <p>${review.prior ? `${esc(review.prior)} · ${review.memory.records} records in prompt` : 'No prior memory'}</p>
      </details>
      ${review.comparison ? `<p>3 methods · 6 blinded items · Unrated</p>
        <button class="btn btn-iron" id="blind-sheet" data-id="${esc(review.objective_id)}">View blind sheet</button>` : ''}
    </div>`;
  }

  function draftPlate(draft, datasets = { items: [] }) {
    if (draft.scout && draft.scout.fixture === 'LIVE') {
      const usable = datasets.items.filter(row => row.status === 'VERIFIED');
      return `${scoutReview(draft.scout)}
        <form class="plate seal-plate mt" id="live-campaign-form">
          <div class="plate-head"><h3 class="plate-title">Assemble campaign</h3><span class="plate-sub">REVIEWED CARDS · VERIFIED DATA</span></div>
          ${usable.length ? `<div class="seal-grid">
            <div class="field"><label for="live-dataset">DATASET</label>
              <select id="live-dataset">${usable.map((row) => `<option value="${usable.indexOf(row)}" data-manifest="${esc(row.manifest)}">${esc(row.dataset_id)} · ${esc(row.fixture)} · ${row.rows} rows</option>`).join('')}</select>
            </div>
            <div class="field"><label for="live-stage-runs">STAGE-RUN CEILING</label>
              <input id="live-stage-runs" type="number" min="12" max="2000" value="120"></div>
          </div>
          <p class="field-note">Suggested expanding folds are generated from the verified range. The Lab check must pass before any seal.</p>
          <button class="btn btn-ember" id="stock-btn" type="submit">${Art.icon('anvil')}Assemble campaign</button>`
          : `<p class="field-note">No verified dataset is registered. <a href="#/setup">Add one in Setup</a>.</p>`}
        </form>`;
    }
    if (draft.scout) return `${scoutReview(draft.scout)}
      <button class="btn btn-ember" id="stock-btn" type="button">${Art.icon('anvil')}Build both experiments</button>`;
    return `<article class="plate billet">
      <div class="eyebrow">Synthetic demo · ${esc(draft.owner)}</div>
      <h2>${esc(draft.question)}</h2>
      <p class="context">3 experiments · Exploratory</p>
      <button class="btn btn-ember" id="stock-btn" type="button">${Art.icon('anvil')}Build campaign</button>
    </article>`;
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
      <div class="billet-head"><div><span class="kicker">Campaign</span><h3>${esc(build.question)}</h3>
        <div class="billet-meta"><span>${esc(build.build_id)}</span><span>OWNER ${esc(build.owner)}</span><span>${esc(build.claim_grade || 'EXPLORATORY')}</span>${build.dataset_id ? `<span>DATA ${esc(build.dataset_id)}</span>` : ''}</div></div>
        ${stampFixture(build.fixture)}</div>
      ${build.run.state === 'NOT_RUN' ? `<div class="between">${hashline('PLAN', build.plan_sha256)}
        <button class="btn btn-quiet small" id="recheck-btn">Recheck</button></div>` : ''}
      <details><summary>Plan details · ${esc(check.status || 'UNKNOWN')}</summary>
      <div class="billet-stats">
        <div class="bstat"><b>${(build.experiments || []).length || 3}</b><span>EXPERIMENTS</span></div>
        <div class="bstat"><b>${reservation.stage_runs || '—'}</b><span>RUNS RESERVED</span></div>
        <div class="bstat"><b>${num(rules.maximum_pbo, 2)}</b><span>MAX PBO</span></div>
        <div class="bstat"><b>${esc(build.policy || '—')}</b><span>POLICY</span></div>
      </div>
      ${build.provider ? `<p class="field-note">Live Scout · ${esc(build.provider.model_id)} · ${esc((build.provider_usage && build.provider_usage.calls) || 0)} calls · $${num(Number((build.provider_usage && build.provider_usage.spent_usd) || 0), 4)} spent</p>` : ''}
      <div class="check-list">
        <div class="check-row">${mark(ready)} <b>PLAN CHECK</b> ${pill(check.status || 'UNKNOWN')}</div>
        <div class="check-row">${mark(budget.status === 'FEASIBLE')} <b>BUDGET</b> ${pill(budget.status || 'UNKNOWN')}</div>
        <div class="check-row">${mark(ready)} <b>DATASET</b> <span>SEALED ${esc(shortHash(build.dataset_sha256))}</span></div>
        <div class="check-row">${mark(Boolean(build.programme_id))} <b>PROGRAMME</b> <span>${esc(build.programme_id || '—')}</span></div>
      </div>
      <div class="hash-grid">
        ${build.run.state !== 'NOT_RUN' ? hashline('PLAN', build.plan_sha256) : ''}
        ${hashline('DATASET', build.dataset_sha256)}
        ${hashline('PROGRAMME', build.programme_id)}
      </div>
      <div class="section-label">DECLARED EXPERIMENTS · ${planned.length}</div>
      <div class="exp-list">
        ${planned.map((row) => `<div class="exp-row"><span class="eid">${esc(row.id)}</span><span class="efam">${esc(row.family)}</span>
          <span class="estate" title="${esc(row.statement || '')}">${esc(row.statement || row.hypothesis_id || '')}</span>
          ${pill(row.review_tier || 'STANDARD')}</div>`).join('') || '<p class="field-note">No experiment is declared in the plan.</p>'}
      </div>
      </details>
    </article>
    ${build.run.state === 'NOT_RUN' ? sealPlate(build) : sealedPlate(build)}`;
  }

  function sealPlate(build) {
    return `<div class="plate seal-plate mt">
      <div class="plate-head"><h3 class="plate-title">Seal &amp; run</h3><span class="plate-sub">ONE RUN PER PLAN</span></div>
      <form id="seal-form">
        <div class="seal-grid">
          <div class="field"><label for="seal-owner">OWNER</label><input id="seal-owner" type="text" maxlength="80" autocomplete="off" value="${esc(build.owner || '')}"></div>
          <div class="field seal-hash"><label for="seal-hash">PLAN HASH · 64 HEX</label><input id="seal-hash" type="text" spellcheck="false" autocomplete="off" placeholder="paste the exact plan hash"></div>
        </div>
        <div class="seal-actions"><button class="btn btn-ember" id="seal-submit" type="submit" disabled>${Art.icon('hammer')} SEAL &amp; RUN</button></div>
      </form>
    </div>`;
  }

  function sealedPlate(build) {
    const run = build.run || {};
    return `<div class="plate seal-plate mt">
      <div class="plate-head"><h3 class="plate-title">Run</h3><span class="plate-sub">ONE RUN · READ ONLY</span></div>
      <div class="seal-result">
        <div><b class="hot">${esc(run.state)}</b><p class="seal-note mb0">Owner ${esc(run.owner || build.owner || '')} · started ${esc(dt(run.started_at))} · ${esc(elapsed(run.started_at, run.finished_at))}</p></div>
        <a class="btn btn-ember" href="#/blade/${esc(build.build_id)}">VIEW RESULTS ${Art.icon('chev')}</a>
      </div>
    </div>`;
  }

  // ------------------------------------------------------------------- blade
  async function screenBlade(seq, arg) {
    const runs = await api('/api/runs');
    if (stale(seq)) return;
    const build = runs.items.find(row => row.build_id === arg);
    if (!build) {
      const started = runs.items.filter(row => row.run.state !== 'NOT_RUN');
      view.innerHTML = `<section class="screen">${pageHead('Results')}
        <h3 class="group-title">Synthetic runs</h3>
        ${started.length ? started.map(row => runLink(row, true)).join('') :
          emptyState('scroll', 'No runs yet', '<a class="btn btn-ember" href="#/anvil">Campaigns</a>')}</section>`;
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
      <a class="btn btn-iron small" href="#/anvil/${esc(detail.build_id)}">Plan</a>`;
    return `<section class="screen">
      <a class="back" href="#/blade">← Results</a>
      ${detail.state === 'RUNNING' ? journey(3) : ''}
      <div class="blade-head">
        <div><p class="kicker">${esc(detail.build_id)}</p>
          <h2 class="blade-question">${esc(detail.question || 'UNNAMED CAMPAIGN')}</h2>
          <div class="blade-id">PLAN ${esc(shortHash(detail.plan_sha256))} · ${esc(detail.fixture || 'SYNTHETIC')}</div></div>
        <div class="row" id="blade-state-wrap">${stampSynthetic()} <span id="blade-state">${pill(detail.state)}</span>${actions}</div>
      </div>
      ${unsealed ? emptyState('lock', 'Unsealed plan',
        `<a class="btn btn-ember" href="#/anvil/${esc(detail.build_id)}">Review plan</a>`) :
      `${hasSummary ? resultsHTML(detail) : ''}
       <details ${hasSummary ? '' : 'open'}><summary>Run activity</summary>
       <div id="stations-wrap">${stationsHTML(detail)}</div>
       <div class="forge-grid">
         <div>
           <div class="plate progress-plate"><div id="progress-wrap">${progressHTML(detail)}</div></div>
           ${logHTML(detail)}
         </div>
         <aside class="blade-side">
           ${runStateHTML(detail)}
           ${hasSummary ? accountingHTML(detail) : ''}
         </aside>
       </div>
       </details>`}
    </section>`;
  }

  function stageIcon(key) {
    return { CRUCIBLE: 'flame', WHETSTONE: 'blade', TEMPER: 'hammer', CONFIRMATION: 'shield' }[key] || 'anvil';
  }

  function stationsHTML(detail) {
    const rows = detail.stages || (detail.progress && detail.progress.stages) || [];
    const expected = (detail.plan && detail.plan.experiments && detail.plan.experiments.length) ||
      detail.plan?.rules?.max_experiments || detail.progress?.experiments || 3;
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
      <div class="hash-grid">
        ${hashline('PLAN', detail.plan_sha256)}</div>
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
    const unresolvedLabel = (code) => code === 'UNRESOLVED_INSUFFICIENT_PERIODS'
      ? 'UNRESOLVED PERIODS' : code === 'UNRESOLVED_HIGH_PERSISTENCE'
        ? 'UNRESOLVED PERSISTENCE' : 'UNRESOLVED';
    const stageCell = (code) => {
      if (!code) return '<span class="mini idle">—</span>';
      const failure = /^(NO_|NOT_|UNSUPPORTED|UNINFORMATIVE|REJECT|INVALID|FAIL|ERROR)/i.test(code);
      if (SUCCESS.has(code)) return `<span class="mini good" title="${esc(code)}">PASS</span>`;
      if (/^UNRESOLVED/i.test(code)) return `<span class="mini idle" title="${esc(code)}">${unresolvedLabel(code)}</span>`;
      if (failure) return `<span class="mini bad" title="${esc(code)}">FAIL</span>`;
      return `<span class="mini idle" title="${esc(code)}">RECORDED</span>`;
    };
    const decision = detail.confirmation || {};
    const confirmed = ['EXPLORATORY_CONFIRMED', 'CONFIRMED'].includes(decision.status);
    const winner = confirmed && decision.experiment_id;
    const label = winner
      ? `${winner} passed ${decision.status === 'EXPLORATORY_CONFIRMED' ? 'exploratory ' : ''}confirmation`
      : readable(decision.status || 'No confirmation recorded');
    return `<div class="results">
      <div class="decision"><strong>${esc(label)}</strong>
        <span>${rows.filter(row => row.candidate).length} of ${rows.length} marked as candidates · ${esc(readable(detail.anchor?.status || 'No anchor'))}</span>
      </div>
      <div class="plate">
        <div class="plate-head"><h3 class="plate-title">EXPERIMENTS · ${rows.length}</h3></div>
        <div class="table-scroll"><table class="exp-table">
          <thead><tr><th>ID</th><th>FAMILY</th><th>TIER</th><th>Association</th><th>Prediction</th><th>After costs</th><th>VERDICT</th></tr></thead>
          <tbody>${rows.map((row) => `<tr class="clickable" data-experiment="${esc(row.id)}" tabindex="0">
            <td class="eid">${esc(row.id)}</td><td>${esc(row.family || '—')}</td><td>${esc(row.tier || row.review_tier || '—')}</td>
            <td>${stageCell(row.crucible)}</td><td>${stageCell(row.whetstone)}</td><td>${stageCell(row.temper)}</td>
            <td>${row.id === winner ? '<span class="mini good">SELECTED</span>' : row.eligible ? '<span class="mini good">ELIGIBLE</span>' : row.candidate ? '<span class="mini idle">CANDIDATE</span>' : row.stop_reason && /^UNRESOLVED/i.test(row.stop_reason) ? `<span class="mini idle" title="${esc(row.stop_reason)}">${unresolvedLabel(row.stop_reason)}</span>` : '<span class="mini idle">—</span>'}</td>
          </tr>`).join('')}</tbody>
        </table></div>
      </div>
      ${detail.equity || detail.ic ? `<details class="breakdown"><summary>Performance charts</summary>${chartsHTML(detail)}</details>` : ''}
      <details class="breakdown"><summary>Selection &amp; verification</summary>${verdictHTML(detail)}</details>
    </div>`;
  }

  function chartsHTML(detail) {
    const equity = detail.equity;
    const ic = detail.ic;
    if (!equity && !ic) return '';
    return `<div class="chart-grid">
      ${equity ? `<div class="plate chart-box">
        <div class="chart-head"><b>Equity after costs · ${esc(equity.experiment)}</b><span>${esc(equity.first_date || '')} → ${esc(equity.last_date || '')}</span></div>
        <canvas id="equity-chart" width="320" height="126" aria-label="Cumulative temper equity"></canvas>
        <div class="chart-metrics">
          <span>RETURN <b>${pct(equity.metrics.total_return)}</b></span>
          <span>SHARPE <b>${num(equity.metrics.sharpe, 2)}</b></span>
          <span>SORTINO <b>${num(equity.metrics.sortino, 2)}</b></span>
          <span>MAX DD <b>${pct(equity.metrics.max_drawdown)}</b></span>
          <span>SPY-LIKE <b>${pct(equity.metrics.benchmark && equity.metrics.benchmark.total_return)}</b></span>
        </div>
      </div>` : ''}
      ${ic ? `<div class="plate chart-box">
        <div class="chart-head"><b>Rank correlation · ${esc(ic.experiment)}</b><span>${ic.periods || '—'} PERIODS</span></div>
        <canvas id="ic-chart" width="320" height="110" aria-label="Rank information coefficient by date"></canvas>
        <div class="chart-metrics">
          <span>MEAN IC <b>${num(ic.mean, 3)}</b></span>
          <span>T STAT <b>${num(ic.t, 2)}</b></span>
          <span>P VALUE <b>${sci(ic.p)}</b></span>
          <span>SKILL <b>${num(ic.skill, 4)}</b></span>
        </div>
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
      <div class="plate-head"><h3 class="plate-title">Run checks</h3><span class="plate-sub">SELECTION · CONFIRMATION · INTEGRITY</span></div>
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
      ${evidenceHTML(detail)}
    </div>`;
  }

  function evidenceHTML(detail) {
    const evidence = detail.evidence || {};
    const captured = evidence.status === 'CAPTURED';
    const denominators = evidence.denominators || {};
    const comparison = denominators.comparison || {};
    const campaign = denominators.campaign || {};
    const rates = evidence.rates || {};
    const effort = evidence.effort || {};
    return `<details class="breakdown"><summary>Cohort evidence</summary>
      ${captured ? `<div class="verdict-grid">
        <div class="verdict"><span>DELIVERED</span><b>${comparison.delivered_batches ?? '—'}/${comparison.assigned_batches ?? '—'}</b><small>BATCHES</small></div>
        <div class="verdict"><span>EXECUTION</span><b>${campaign.advanced ?? '—'}/${campaign.declared_experiments ?? '—'}</b><small>EXPERIMENTS</small></div>
        <div class="verdict"><span>CALLS</span><b>${effort.provider_calls ?? '—'}</b><small>${effort.cost_status === 'UNKNOWN_OR_ESTIMATE_ONLY' ? 'COST UNKNOWN' : '$' + num(Number(effort.usd_settled || 0), 4)}</small></div>
      </div>
      <p class="field-note">Handoff ${pct(rates.handoff_card_acceptance && rates.handoff_card_acceptance.value)} · Evidence ${esc((evidence.verification || {}).status || 'UNKNOWN')}</p>`
      : '<p class="field-note">No cohort record.</p>'}
      ${captured ? '' : '<button class="btn btn-quiet small" id="evidence-btn" type="button">Capture evidence</button>'}
    </details>`;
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
    const evidenceBtn = document.getElementById('evidence-btn');
    if (evidenceBtn) evidenceBtn.addEventListener('click', async () => {
      evidenceBtn.disabled = true;
      try {
        await api(`/api/builds/${encodeURIComponent(detail.build_id)}/evidence`, { method: 'POST' });
        notify('EVIDENCE CAPTURED', 'Cohort record written', 'good');
        route();
      } catch (error) {
        evidenceBtn.disabled = false;
        notify('EVIDENCE REFUSED', humanError(error), 'bad');
      }
    });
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
      ${pageHead('Forecasts')}
      <p class="context">Frozen next-day scores from confirmed synthetic runs. Each row links to its source run.</p>
      ${rows.map(row => `<details class="forecast plate">
        <summary><span class="entry"><strong>${esc(row.question)}</strong>
        <small>${esc(row.as_of)} → ${esc(row.horizon_end)} · ${esc(row.build_id)}</small></span>
        <span class="score">Score <b>${num(row.forecast, 4)}</b></span></summary>
        <div class="row">${pill(row.confirmation)} ${stampSynthetic()}
        <span>Frozen ${esc(dt(row.frozen_at))}</span>
        <a href="#/blade/${esc(row.build_id)}">Source results →</a></div>
        <p class="context">${esc(row.subject)} · ${esc(row.forecast_id)} · ${esc(shortHash(row.source_sha256))}</p>
      </details>`).join('') || emptyState('shield', 'No forecasts yet')}
    </section>`;
    Art.paint(view);
  }

  // ----------------------------------------------------------------- armoury
  async function screenArmoury(seq, tab) {
    const selected = ['memory', 'findings', 'compare'].includes(tab) ? tab : 'growth';
    view.innerHTML = `<section class="screen">
      ${pageHead('Archive')}
      <div class="tabs">
        <a class="tab ${selected === 'growth' ? 'active' : ''}" href="#/armoury">Growth</a>
        <a class="tab ${selected === 'memory' ? 'active' : ''}" href="#/armoury/memory">Records</a>
        <a class="tab ${selected === 'findings' ? 'active' : ''}" href="#/armoury/findings">EXP001 findings</a>
        <a class="tab ${selected === 'compare' ? 'active' : ''}" href="#/armoury/compare">Compare</a>
      </div>
      <div id="armoury-body"><div class="boot-plate"><span class="boot-flame">${Art.icon('scroll')}</span><p>OPENING THE DRAWER…</p></div></div>
    </section>`;
    Art.paint(view);
    if (selected === 'growth') await loadGrowth(seq);
    if (selected === 'memory') await loadMemoryPanel(seq);
    if (selected === 'findings') await loadFindings(seq);
    if (selected === 'compare') await loadCompare(seq);
  }

  async function loadGrowth(seq) {
    const data = await api('/api/memory?limit=200');
    if (stale(seq)) return;
    const body = document.getElementById('armoury-body');
    if (!data.items.length) {
      body.innerHTML = emptyState('chest', 'No records yet');
      return;
    }
    const records = data.items.slice().reverse();
    const outcomes = new Map();
    const runs = new Map();
    for (const item of records) {
      const key = item.outcome_class || 'Unclassified';
      outcomes.set(key, (outcomes.get(key) || 0) + 1);
      const run = runs.get(item.build_id) || { ...item, count: 0 };
      run.count++;
      runs.set(item.build_id, run);
    }
    const n = records.length;
    const trail = Array.from(runs.values());
    let total = 0;
    const bars = trail.map(run => {
      total += run.count;
      return `<a href="#/blade/${esc(run.build_id)}" class="column" title="${esc(run.build_id)} · +${run.count} records">
        <b>${total}</b><i style="height:${(total / n * 72).toFixed(2)}%"></i>
        <span>${esc(run.build_id)}<br>${esc(dt(run.created_at))}</span></a>`;
    }).join('');
    body.innerHTML = `<p class="context">${n < data.count ? `Latest ${n} of ${data.count}` : n} synthetic records across ${runs.size} run${runs.size === 1 ? '' : 's'} · Saved evidence · Skill improvement is unmeasured.</p>
      <div class="growth-grid">
        <article class="plate"><h3>Records accumulated by run</h3>
          <div class="columns">${bars}</div></article>
        <article class="plate"><h3>Evidence outcomes</h3>
          ${Array.from(outcomes).map(([name, count]) => `<button class="outcome" data-outcome="${esc(name)}">
          <span>${esc(readable(name))}</span><b>${count}</b>
          <i><em style="width:${(100 * count / n).toFixed(2)}%"></em></i></button>`).join('')}
        </article>
      </div>`;
    body.querySelectorAll('[data-outcome]').forEach(button => {
      button.onclick = () => {
        state.memory.q = '';
        state.memory.facet = button.dataset.outcome;
        navigate('#/armoury/memory');
      };
    });
  }

  async function loadMemoryPanel(seq) {
    const body = document.getElementById('armoury-body');
    if (!body) return;
    body.innerHTML = `<div class="plate">
      <div class="memory-tools">
        <div class="field mb0"><label for="memory-q">Search records</label>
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
      const query = new URLSearchParams({ q: state.memory.q || '', facet: state.memory.facet || '', limit: '200' });
      const data = await api(`/api/memory?${query.toString()}`);
      if (stale(seq) || token !== state.memorySeq) return;
      const facets = Object.entries(data.facets || {});
      body.innerHTML = `<div class="facet-row">
        <button class="facet ${!state.memory.facet ? 'active' : ''}" data-facet="" type="button">ALL</button>
        ${facets.map(([key, count]) => `<button class="facet ${state.memory.facet === key ? 'active' : ''}" data-facet="${esc(key)}" type="button">${esc(readable(key))} <span class="dim">${count}</span></button>`).join('')}
      </div>
      <p class="context">${data.count > data.items.length ? 'Latest ' + data.items.length + ' of ' : ''}${data.count} records</p>
      ${memoryGroups(data.items) || emptyState('scroll', 'No matches')}`;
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

  function memoryGroups(items) {
    const groups = new Map();
    for (const item of items) {
      if (!groups.has(item.build_id)) groups.set(item.build_id, []);
      groups.get(item.build_id).push(item);
    }
    return Array.from(groups.values()).map(rows => {
      const first = rows[0];
      return `<details class="bundle" ${groups.size === 1 ? 'open' : ''}>
        <summary>${esc(first.question)}<small>${esc(first.build_id)} · ${rows.length} records</small></summary>
        ${rows.map(memoryRow).join('')}
      </details>`;
    }).join('');
  }

  function memoryRow(row) {
    const sample = row.sample || {};
    const stated = (value) => Boolean(value) && !/^UNSPECIFIED/i.test(String(value));
    const predictor = stated(row.predictor) ? row.predictor : '';
    const outcome = stated(row.outcome) ? row.outcome : '';
    const claim = predictor && outcome ? `${predictor} → ${outcome}` : readable(row.classification || row.failure_class || shortHash(row.record_id));
    const sampleN = sample.n || sample.rows_used || sample.periods;
    const meta = [row.fixture, readable(row.classification || row.failure_class || ''),
      stated(row.mechanism) ? readable(row.mechanism) : '', row.build_id,
      ago(row.created_at), sampleN ? `${sampleN} ROWS` : ''].filter(Boolean);
    return `<details class="record"><summary>
      <span>${esc(readable(row.stage))}</span>
      <span class="entry">${esc(claim)}<small>${esc(dt(row.created_at))}</small></span>
      ${pill(row.outcome_class)}
      </summary>
      <p>${esc(meta.join(' · '))}</p>
      <p>${esc((row.reconsider_if || []).map(readable).join(' · '))}</p>
      <div class="between">${esc(row.record_id)} <a href="#/blade/${esc(row.build_id)}">View run →</a></div>
    </details>`;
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
        body.innerHTML = emptyState('chest', 'TWO FINISHED RUNS NEEDED',
          '<a class="btn btn-quiet" href="#/anvil">Campaigns</a>');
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
    </div>`;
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
    if (document.body.classList.contains('home') && ['ArrowUp', 'ArrowDown'].includes(event.key)) {
      const links = [...view.querySelectorAll('.title-menu a')];
      if (links.length) {
        event.preventDefault();
        const index = links.indexOf(document.activeElement);
        links[index < 0 ? 0 : (index + (event.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length].focus();
      }
    }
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
  Art.scene(document.getElementById('embers'));
  route();
})();
