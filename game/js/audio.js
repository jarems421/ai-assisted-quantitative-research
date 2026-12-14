/* NEON DASH - procedural synthwave engine.
 * Every note is generated with WebAudio. No audio files, no network.
 */
(function (root) {
  'use strict';

  function midi(n) { return 440 * Math.pow(2, (n - 69) / 12); }
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }

  var TRACKS = {
    neon: {
      prog: [[45, 'min'], [41, 'maj'], [48, 'maj'], [43, 'maj']],
      kick: [0, 4, 8, 12],
      clap: [4, 12],
      bassGain: 0.5,
      arpGain: 0.16,
      padGain: 0.1,
      hatEvery: 2,
      arpWave: 'square',
      cutoff: 2400,
      liftBars: 8
    },
    voltage: {
      prog: [[48, 'min'], [44, 'maj'], [51, 'maj'], [46, 'maj']],
      kick: [0, 6, 8, 14],
      clap: [4, 12],
      bassGain: 0.52,
      arpGain: 0.15,
      padGain: 0.11,
      hatEvery: 2,
      arpWave: 'triangle',
      cutoff: 2000,
      liftBars: 8
    },
    hyper: {
      prog: [[38, 'min'], [34, 'maj'], [41, 'maj'], [36, 'maj']],
      kick: [0, 4, 8, 12],
      clap: [4, 12],
      bassGain: 0.55,
      arpGain: 0.18,
      padGain: 0.09,
      hatEvery: 1,
      arpWave: 'sawtooth',
      cutoff: 3000,
      liftBars: 8
    }
  };

  function AudioEngine() {
    this.ctx = null;
    this.ready = false;
    this.running = false;
    this.muted = false;
    this.musicVol = 0.62;
    this.sfxVol = 0.85;
    this.step = 0;
    this.nextTime = 0;
    this.stepDur = 0.125;
    this.track = TRACKS.neon;
    this.voices = [];
    this.lastSfx = 0;
  }

  AudioEngine.prototype.ensure = function () {
    if (this.ctx) {
      if (this.ctx.state === 'suspended') this.ctx.resume();
      return this.ctx;
    }
    var Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return null;
    var ctx = new Ctx();
    this.ctx = ctx;

    var master = ctx.createGain();
    master.gain.value = this.muted ? 0 : 1;

    var comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -14;
    comp.knee.value = 24;
    comp.ratio.value = 3;
    comp.attack.value = 0.004;
    comp.release.value = 0.22;

    this.master = master;
    this.comp = comp;
    master.connect(comp);
    comp.connect(ctx.destination);

    var music = ctx.createGain();
    music.gain.value = this.musicVol;
    this.musicBus = music;
    this.musicFilter = ctx.createBiquadFilter();
    this.musicFilter.type = 'lowpass';
    this.musicFilter.frequency.value = 16000;
    this.musicFilter.Q.value = 0.6;
    music.connect(this.musicFilter);
    this.musicFilter.connect(master);

    var sfx = ctx.createGain();
    sfx.gain.value = this.sfxVol;
    this.sfxBus = sfx;
    sfx.connect(master);

    // Generated reverb impulse.
    var len = Math.floor(ctx.sampleRate * 1.8);
    var ir = ctx.createBuffer(2, len, ctx.sampleRate);
    for (var ch = 0; ch < 2; ch++) {
      var data = ir.getChannelData(ch);
      for (var i = 0; i < len; i++) {
        data[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 2.6);
      }
    }
    var conv = ctx.createConvolver();
    conv.buffer = ir;
    var send = ctx.createGain();
    send.gain.value = 0.32;
    send.connect(conv);
    conv.connect(music);
    this.reverbSend = send;

    // Dotted delay for the arp.
    var delay = ctx.createDelay(1);
    delay.delayTime.value = 0.36;
    var fb = ctx.createGain();
    fb.gain.value = 0.26;
    var wet = ctx.createGain();
    wet.gain.value = 0.2;
    delay.connect(fb);
    fb.connect(delay);
    delay.connect(wet);
    wet.connect(music);
    this.delay = delay;

    this.ready = true;
    return ctx;
  };

  AudioEngine.prototype.setMuted = function (m) {
    this.muted = m;
    if (this.master) this.master.gain.value = m ? 0 : 1;
  };

  AudioEngine.prototype.trackFor = function (name) {
    return TRACKS[name] || TRACKS.neon;
  };

  AudioEngine.prototype.play = function (level, fromSeconds) {
    var ctx = this.ensure();
    if (!ctx) return;
    // Short bus fade so a retry does not cut live voices with a click.
    if (this.musicBus) {
      var now = ctx.currentTime;
      var g = this.musicBus.gain;
      g.cancelScheduledValues(now);
      g.setValueAtTime(this.musicVol, now);
      g.linearRampToValueAtTime(0.0001, now + 0.025);
      var self = this;
      setTimeout(function () {
        if (!self.musicBus) return;
        self.musicBus.gain.cancelScheduledValues(self.ctx.currentTime);
        self.musicBus.gain.setValueAtTime(self.musicVol, self.ctx.currentTime);
      }, 45);
    }
    this.stopVoices();
    this.track = this.trackFor(level.track);
    this.stepDur = 60 / level.bpm / 4;
    this.step = Math.max(0, Math.floor((fromSeconds || 0) / this.stepDur));
    this.nextTime = ctx.currentTime + 0.08;
    this.running = true;
    if (this.musicFilter) {
      this.musicFilter.frequency.cancelScheduledValues(ctx.currentTime);
      this.musicFilter.frequency.setValueAtTime(500, ctx.currentTime);
      this.musicFilter.frequency.exponentialRampToValueAtTime(16000, ctx.currentTime + 0.7);
    }
  };

  AudioEngine.prototype.suspend = function () {
    this.running = false;
  };

  AudioEngine.prototype.resume = function () {
    if (!this.ctx) return;
    if (this.ctx.state === 'suspended') this.ctx.resume();
    this.nextTime = this.ctx.currentTime + 0.06;
    this.running = true;
  };

  AudioEngine.prototype.stopVoices = function () {
    var ctx = this.ctx;
    if (!ctx) return;
    var now = ctx.currentTime;
    for (var i = 0; i < this.voices.length; i++) {
      try { this.voices[i].stop(now); } catch (e) { /* already stopped */ }
      try { this.voices[i].disconnect(); } catch (e) { /* noop */ }
    }
    this.voices = [];
  };

  AudioEngine.prototype.tick = function () {
    if (!this.running || !this.ctx || this.ctx.state !== 'running') return;
    var horizon = this.ctx.currentTime + 0.16;
    var guard = 0;
    while (this.nextTime < horizon && guard++ < 64) {
      this.scheduleStep(this.step, this.nextTime);
      this.step++;
      this.nextTime += this.stepDur;
    }
  };

  AudioEngine.prototype.voice = function (node, stopAt) {
    this.voices.push(node);
    try { node.stop(stopAt); } catch (e) { /* noop */ }
  };

  AudioEngine.prototype.scheduleStep = function (step, time) {
    var ctx = this.ctx, tr = this.track;
    var s = step % 16;
    var bar = Math.floor(step / 16);
    var chord = tr.prog[bar % tr.prog.length];
    var root = chord[0];
    var third = chord[1] === 'min' ? 3 : 4;

    var accent = (bar % tr.liftBars) >= tr.liftBars - 2 ? 1.12 : 1;

    if (tr.kick.indexOf(s) >= 0) this.kick(time, 0.9 * accent);
    if (tr.clap.indexOf(s) >= 0) this.clap(time, 0.42);
    if (s % tr.hatEvery === 0 && s % 4 !== 0) this.hat(time, s % 4 === 2 ? 0.16 : 0.09);
    if (s === 14) this.hat(time, 0.2, true);

    // Bass on eighths.
    if (s % 2 === 0) {
      var bassSeq = [0, 0, 12, 0, 0, 7, 12, 0];
      var note = root - 12 + bassSeq[(s / 2) % 8];
      this.bass(time, note, this.stepDur * 1.6, tr.bassGain);
    }

    // Arp every 16th, with a rest on the last step of each half bar.
    if (s % 8 !== 7) {
      var tones = [0, third, 7, 12];
      var arpNote = root + 12 + tones[s % 4] + (s >= 8 ? 12 : 0);
      this.arp(time, arpNote, tr.arpWave, tr.arpGain * (s % 4 === 0 ? 1 : 0.8));
    }

    if (s === 0) {
      this.pad(time, root, third, this.stepDur * 16, tr.padGain);
    }
  };

  AudioEngine.prototype.kick = function (t, gain) {
    var ctx = this.ctx;
    var o = ctx.createOscillator();
    var g = ctx.createGain();
    o.type = 'sine';
    o.frequency.setValueAtTime(142, t);
    o.frequency.exponentialRampToValueAtTime(46, t + 0.11);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(gain, t + 0.005);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.24);
    o.connect(g); g.connect(this.musicBus);
    o.start(t); this.voice(o, t + 0.26);
  };

  AudioEngine.prototype.noiseBuffer = function (seconds) {
    if (this._noise && this._noise.duration >= seconds) return this._noise;
    var ctx = this.ctx;
    var len = Math.floor(ctx.sampleRate * Math.max(seconds, 1));
    var buf = ctx.createBuffer(1, len, ctx.sampleRate);
    var d = buf.getChannelData(0);
    for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    this._noise = buf;
    return buf;
  };

  AudioEngine.prototype.clap = function (t, gain) {
    var ctx = this.ctx;
    var src = ctx.createBufferSource();
    src.buffer = this.noiseBuffer(0.3);
    var f = ctx.createBiquadFilter();
    f.type = 'bandpass';
    f.frequency.value = 1700;
    f.Q.value = 1.1;
    var g = ctx.createGain();
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.16);
    src.connect(f); f.connect(g);
    g.connect(this.musicBus);
    g.connect(this.reverbSend);
    src.start(t); this.voice(src, t + 0.18);
  };

  AudioEngine.prototype.hat = function (t, gain, open) {
    var ctx = this.ctx;
    var src = ctx.createBufferSource();
    src.buffer = this.noiseBuffer(0.2);
    var f = ctx.createBiquadFilter();
    f.type = 'highpass';
    f.frequency.value = 7200;
    var g = ctx.createGain();
    var dur = open ? 0.16 : 0.045;
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f); f.connect(g); g.connect(this.musicBus);
    src.start(t); this.voice(src, t + dur + 0.02);
  };

  AudioEngine.prototype.bass = function (t, note, dur, gain) {
    var ctx = this.ctx;
    var o = ctx.createOscillator();
    var f = ctx.createBiquadFilter();
    var g = ctx.createGain();
    o.type = 'sawtooth';
    o.frequency.value = midi(note);
    f.type = 'lowpass';
    f.frequency.setValueAtTime(260, t);
    f.frequency.exponentialRampToValueAtTime(680, t + 0.03);
    f.frequency.exponentialRampToValueAtTime(180, t + dur);
    f.Q.value = 7;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(gain, t + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(f); f.connect(g); g.connect(this.musicBus);
    o.start(t); this.voice(o, t + dur + 0.02);
  };

  AudioEngine.prototype.arp = function (t, note, wave, gain) {
    var ctx = this.ctx;
    var o = ctx.createOscillator();
    var f = ctx.createBiquadFilter();
    var g = ctx.createGain();
    o.type = wave;
    o.frequency.value = midi(note);
    f.type = 'lowpass';
    f.frequency.setValueAtTime(4200, t);
    f.frequency.exponentialRampToValueAtTime(1100, t + 0.16);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(gain, t + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.17);
    o.connect(f); f.connect(g);
    g.connect(this.musicBus);
    if (this.delay) g.connect(this.delay);
    if (this.reverbSend) g.connect(this.reverbSend);
    o.start(t); this.voice(o, t + 0.2);
  };

  AudioEngine.prototype.pad = function (t, root, third, dur, gain) {
    var ctx = this.ctx;
    var notes = [root + 12, root + 12 + third, root + 19];
    for (var i = 0; i < notes.length; i++) {
      for (var d = -1; d <= 1; d += 2) {
        var o = ctx.createOscillator();
        var f = ctx.createBiquadFilter();
        var g = ctx.createGain();
        o.type = 'sawtooth';
        o.frequency.value = midi(notes[i]);
        o.detune.value = d * 7;
        f.type = 'lowpass';
        f.frequency.value = 1500;
        g.gain.setValueAtTime(0.0001, t);
        g.gain.linearRampToValueAtTime(gain / 6, t + 0.35);
        g.gain.linearRampToValueAtTime(0.0001, t + dur);
        o.connect(f); f.connect(g); g.connect(this.musicBus);
        if (this.reverbSend) g.connect(this.reverbSend);
        o.start(t); this.voice(o, t + dur + 0.05);
      }
    }
  };

  /* ------------------------------------------------------------------ SFX */

  AudioEngine.prototype.sfx = function (name) {
    if (!this.ready || !this.ctx) return;
    if (this.ctx.state !== 'running') return;
    var ctx = this.ctx;
    var t = ctx.currentTime + 0.001;
    var bus = this.sfxBus;
    var self = this;

    function blip(type, f0, f1, dur, gain, curve) {
      var o = ctx.createOscillator();
      var g = ctx.createGain();
      o.type = type;
      o.frequency.setValueAtTime(f0, t);
      o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(gain, t + 0.008);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      o.connect(g); g.connect(bus);
      o.start(t); o.stop(t + dur + 0.02);
    }

    function noise(dur, gain, type, freq, q) {
      var src = ctx.createBufferSource();
      src.buffer = self.noiseBuffer(dur + 0.05);
      var f = ctx.createBiquadFilter();
      f.type = type;
      f.frequency.value = freq;
      if (q) f.Q.value = q;
      var g = ctx.createGain();
      g.gain.setValueAtTime(gain, t);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      src.connect(f); f.connect(g); g.connect(bus);
      src.start(t); src.stop(t + dur + 0.02);
    }

    if (name === 'jump') {
      blip('triangle', 520, 860, 0.085, 0.16);
    } else if (name === 'land') {
      noise(0.06, 0.1, 'lowpass', 900, 0.7);
    } else if (name === 'pad') {
      blip('sawtooth', 300, 1200, 0.16, 0.18);
    } else if (name === 'orb') {
      blip('sine', 900, 1500, 0.18, 0.2);
      blip('sine', 1350, 2100, 0.14, 0.08);
    } else if (name === 'coin') {
      blip('sine', 1320, 1320, 0.1, 0.16);
      setTimeout(function () { blip('sine', 1760, 1760, 0.16, 0.14); }, 70);
    } else if (name === 'portal') {
      blip('sawtooth', 180, 900, 0.22, 0.14);
      noise(0.18, 0.07, 'bandpass', 1400, 1.4);
    } else if (name === 'flip') {
      blip('square', 220, 160, 0.1, 0.1);
    } else if (name === 'die') {
      noise(0.4, 0.35, 'lowpass', 1600, 0.6);
      blip('sawtooth', 320, 38, 0.45, 0.3);
    } else if (name === 'win') {
      var notes = [523, 659, 784, 1046];
      notes.forEach(function (f, i) {
        setTimeout(function () { blip('triangle', f, f, 0.3, 0.15); }, i * 95);
      });
    } else if (name === 'click') {
      blip('square', 760, 980, 0.045, 0.08);
    }
  };

  root.NEAudio = { AudioEngine: AudioEngine };
})(typeof window !== 'undefined' ? window : this);
