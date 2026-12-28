/* Optional nonmusical sound textures. Original Sound recordings for fire/sonic,
 * local synthesis for the other families. No autoplay or gameplay properties. */
(() => {
  'use strict';
  const assetRoot = new URL('../audio/forge/', document.currentScript.src).href;
  const profiles = Object.freeze({
    fire: [3500, 10500, .72, 11], ice: [2200, 5300, .23, 17],
    lightning: [650, 3800, .12, 24], acid: [950, 2700, .46, 13],
    sonic: [4200, 11000, .87, 3], protection: [370, 1300, .78, 2],
    abjuration: [750, 2100, .40, 6], concealment: [180, 900, .93, 1],
    force: [140, 620, .75, 5], light: [1700, 4300, .86, 2],
    negative: [80, 480, .90, 2], positive: [1100, 3400, .76, 3],
    healing: [430, 1600, .94, 2], poison: [230, 1000, .40, 7]
  });
  const clamp = (x, max = 1) => Math.min(max, Math.max(0, Number(x) || 0));
  function texture(context, id) {
    const profile = profiles[id], length = Math.round(context.sampleRate * 4);
    const buffer = context.createBuffer(1, length, context.sampleRate), data = buffer.getChannelData(0);
    let seed = 8179 + Object.keys(profiles).indexOf(id) * 1153, low = 0;
    for (let i = 0; i < length; i++) {
      seed = seed * 16807 % 2147483647;
      const white = seed / 2147483647 * 2 - 1;
      low = .97 * low + .03 * white;
      const burst = Math.pow(.5 + .5 * Math.sin(i / length * Math.PI * 2 * profile[3]), 16);
      const grain = profile[2] * (white * .55 + low * 2) + (1 - profile[2]) * burst * white;
      // A short cosine window keeps the loop join free from a discontinuity.
      const join = Math.min(1, i / (context.sampleRate * .012), (length - 1 - i) / (context.sampleRate * .012));
      data[i] = grain * (.5 - .5 * Math.cos(Math.PI * join));
    }
    return buffer;
  }
  // Shared graph for real-time playback and offline signal regression tests.
  async function loadRecordings(context, signal) {
    const entries = await Promise.all(['fire', 'sonic'].map(async id => {
      const response = await fetch(new URL(id + '-v1.wav', assetRoot), {credentials: 'same-origin', signal});
      if (!response.ok) throw new Error('Sound asset unavailable');
      return [id, await context.decodeAudioData(await response.arrayBuffer())];
    }));
    return new Map(entries);
  }
  function createMixer(context, destination = context.destination, recordings = new Map()) {
    const master = context.createGain(); master.gain.value = 0; master.connect(destination);
    const voices = new Map(), buffers = new Map(recordings);
    const targets = new WeakMap();
    let disposed = false;
    function ramp(param, value) {
      if (targets.get(param) === value) return;
      targets.set(param, value);
      const now = context.currentTime;
      if (param.cancelAndHoldAtTime) param.cancelAndHoldAtTime(now);
      else { const held = param.value; param.cancelScheduledValues(now); param.setValueAtTime(held, now); }
      param.setTargetAtTime(value, now, .035);
    }
    function update(state, phase, volume, audible) {
      if (disposed) return;
      const selected = state.effects.filter(id => profiles[id]).slice(0, 3);
      for (const [id, voice] of voices) if (!selected.includes(id)) {
        ramp(voice.gain.gain, 0); voice.source.stop(context.currentTime + .18);
        voice.source.onended = () => { voice.source.disconnect(); voice.filter.disconnect(); voice.gain.disconnect(); };
        voices.delete(id);
      }
      for (const id of selected) {
        const p = profiles[id];
        if (!voices.has(id)) {
          if (!buffers.has(id)) {
            if (id === 'fire' || id === 'sonic') throw new Error('Sound recording not loaded');
            buffers.set(id, texture(context, id));
          }
          const source = context.createBufferSource(), filter = context.createBiquadFilter(), gain = context.createGain();
          source.buffer = buffers.get(id); source.loop = true;
          filter.type = 'lowpass'; filter.Q.value = .45; gain.gain.value = 0;
          source.connect(filter); filter.connect(gain); gain.connect(master);
          source.start(0, ((phase % 1 + 1) % 1) * source.buffer.duration);
          voices.set(id, {source, filter, gain});
        }
        const v = voices.get(id), level = clamp(state.effect_intensities?.[id] ?? state.intensity / Math.sqrt(Math.max(1, selected.length)), 150) / 150;
        // Pressure/breathing is driven by the visual clock, not a second timer.
        const pulse = .68 + .32 * Math.sin(phase * Math.PI * 2 * (id === 'sonic' ? 3 : 2)) ** 2;
        ramp(v.gain.gain, .24 * level ** .85 * pulse);
        ramp(v.filter.frequency, Math.min(context.sampleRate * .45, p[0] + (p[1] - p[0]) * level));
      }
      // Fixed headroom: adding a layer never changes another layer's gain.
      ramp(master.gain, audible ? clamp(volume) : 0);
    }
    return {update, destroy() {
      if (disposed) return; disposed = true;
      for (const v of voices.values()) { v.source.stop(); v.source.disconnect(); v.filter.disconnect(); v.gain.disconnect(); }
      voices.clear(); buffers.clear(); master.disconnect();
    }};
  }
  function create({onError = () => {}} = {}) {
    let context, mixer, enabled = false, volume = .25, phase = 0, disposed = false;
    let state = {effects: [], effect_intensities: {}, intensity: 100, paused: true};
    let suspendTimer, active = false;
    const loading = new AbortController();
    function fail() {
      enabled = false; active = false; mixer?.update(state, phase, volume, false);
      if (context && context.state !== 'closed') context.suspend().catch(() => {});
      onError();
    }
    function refresh() {
      if (!context || !mixer || disposed) return;
      const audible = enabled && !state.paused && !document.hidden && state.effects.some(id => profiles[id] && (state.effect_intensities?.[id] ?? state.intensity) > 0) && volume > 0;
      mixer.update(state, phase, volume, audible);
      if (audible !== active) {
        active = audible; clearTimeout(suspendTimer);
        if (audible) context.resume().catch(fail);
        else suspendTimer = setTimeout(() => { if (!active && !disposed) context.suspend().catch(fail); }, 180);
      }
    }
    const visibility = () => refresh();
    document.addEventListener('visibilitychange', visibility);
    return {
      async enable(value) {
        if (disposed) return false;
        enabled = !!value;
        try {
          if (enabled) {
            if (!context) {
              const AudioContext = window.AudioContext || window.webkitAudioContext;
              if (!AudioContext) throw new Error('Web Audio unavailable');
              context = new AudioContext();
            }
            // Called directly by the user's button gesture; never on page load.
            await context.resume();
            if (!mixer) {
              const recordings = await loadRecordings(context, loading.signal);
              if (disposed) return false;
              mixer = createMixer(context, context.destination, recordings);
            }
            if (disposed) return false;
            active = true;
          }
          refresh(); return enabled;
        } catch (_) { if (!disposed) fail(); return false; }
      },
      update(value, time = phase) { state = value; phase = time; refresh(); },
      setVolume(value) { volume = clamp(value); refresh(); },
      destroy() {
        if (disposed) return; disposed = true;
        loading.abort();
        clearTimeout(suspendTimer); document.removeEventListener('visibilitychange', visibility);
        mixer?.destroy(); if (context) context.close().catch(() => {});
      }
    };
  }
  window.ForgeVisualAudio = {create, createMixer, loadRecordings, families: Object.freeze(Object.keys(profiles))};
})();
