/* Presentation and local media only. Game rules always come from forge.js/server. */
(() => {
  'use strict';
  const root = document.querySelector('[data-forge-root]');
  if (!root || !window.DNDForge) return;
  const bootstrap = JSON.parse(document.getElementById('forge-catalog').textContent);
  const initial = bootstrap.visual;
  const form = root.querySelector('#forge-form');
  const labels = root.querySelector('#forge-visual-labels').dataset;
  const panel = root.querySelector('#forge-visual-panel');
  const saveButton = root.querySelector('#forge-save');
  const saveStatus = root.querySelector('#forge-save-status');
  const effectBox = root.querySelector('#forge-visual-effects');
  const make = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
  let visual = {...initial.state, effects: [...initial.state.effects]};
  visual.effect_intensities = Object.fromEntries(visual.effects.map(id => [id, initial.state.effect_intensities?.[id] ?? visual.intensity / Math.sqrt(Math.max(1, visual.effects.length))]));
  let renderer, registry, exportAbort, mode = initial.mode, step = initial.step, currentValid = !!bootstrap.current.valid;
  let followEquipment = initial.follow_equipment;
  let hasArtwork = initial.has_artwork;
  const mediaPreference = matchMedia('(prefers-reduced-motion: reduce)');
  let preferredPaused = mediaPreference.matches;
  const soundButton = root.querySelector('#forge-sound-toggle');
  const soundVolume = root.querySelector('#forge-sound-volume');
  const rangeFill = input => input.style.setProperty('--forge-level', ((Number(input.value) - Number(input.min)) / (Number(input.max) - Number(input.min)) * 100) + '%');
  rangeFill(soundVolume);
  let soundEnabled = false;
  let sonicSound = 'riser';
  function soundControls(enabled) {
    soundEnabled = enabled;
    soundButton.textContent = enabled ? labels.soundMute : labels.soundEnable;
    soundButton.setAttribute('aria-pressed', String(enabled));
    soundVolume.hidden = !enabled;
    root.querySelector('#forge-sound-volume-label').hidden = !enabled;
  }
  const sound = window.ForgeVisualAudio?.create({onError() {
    soundControls(false); root.querySelector('#forge-sound-status').textContent = labels.soundFailed;
  }});
  soundButton.addEventListener('click', async () => {
    soundButton.disabled = true;
    root.querySelector('#forge-sound-status').textContent = '';
    const enabled = await sound.enable(!soundEnabled);
    soundControls(enabled); soundButton.disabled = false;
  });
  soundVolume.addEventListener('input', () => {
    rangeFill(soundVolume);
    sound.setVolume(Number(soundVolume.value) / 100);
    root.querySelector('#forge-sound-volume-value').textContent = soundVolume.value + '%';
  });
  const mobileLayout = matchMedia('(max-width: 1000px)');
  const labelOf = row => row.labels && row.labels[bootstrap.locale] || (bootstrap.locale === 'pt-br' && row.label_pt ? row.label_pt : row.label);
  const canonicalVisual = () => ({model: visual.model, art_tier: visual.art_tier || 'base', effects: [...visual.effects], intensity: Number(visual.intensity), ...(visual.effects.length ? {effect_intensities: {...visual.effect_intensities}} : {}), duration: 4, follow_equipment: followEquipment});
  function syncUrl() {
    const holder = root.querySelector('#forge-visual-state-inputs'); holder.replaceChildren();
    const fields = {visual_model: visual.model, visual_art_tier: visual.art_tier || 'base', visual_intensity: visual.intensity, visual_duration: 4, visual_follow_equipment: followEquipment ? 'yes' : 'no'};
    if (visual.effects.length) fields.visual_effect_intensities = JSON.stringify(visual.effect_intensities);
    for (const [name, value] of Object.entries(fields)) { const input = make('input'); input.type = 'hidden'; input.name = name; input.value = value; holder.append(input); }
    for (const value of visual.effects) { const input = make('input'); input.type = 'hidden'; input.name = 'visual_effects'; input.value = value; holder.append(input); }
    form.elements.mode.value = mode; form.elements.step.value = step;
    window.DNDForge.syncHistory();
  }
  function applyGuide(focus = false) {
    root.dataset.forgeMode = mode; root.dataset.forgeStep = step;
    for (const node of root.querySelectorAll('[data-guide-step]')) node.classList.toggle('forge-guide-hidden', mode === 'guided' && Number(node.dataset.guideStep) !== step);
    for (const button of root.querySelectorAll('[data-forge-mode]')) button.setAttribute('aria-pressed', String(button.dataset.forgeMode === mode));
    for (const button of root.querySelectorAll('[data-forge-step]')) { if (Number(button.dataset.forgeStep) === step) button.setAttribute('aria-current', 'step'); else button.removeAttribute('aria-current'); }
    root.querySelector('#forge-guide-steps').hidden = mode !== 'guided';
    root.querySelector('.forge-guide-controls').hidden = mode !== 'guided';
    root.querySelector('#forge-guide-back').disabled = step === 1;
    root.querySelector('#forge-guide-next').hidden = step === 3;
    const position = root.querySelector('#forge-guide-position');
    position.textContent = `${step} ${labels.of} 3`;
    position.setAttribute('aria-label', `${labels.step} ${step} ${labels.of} 3`);
    root.querySelector('[data-forge-review-panel]').classList.toggle('forge-guide-hidden', mode === 'guided' && step !== 3);
    root.querySelector('#forge-visual-controls').open = mode === 'advanced' || step === 2;
    syncUrl();
    if (focus) { const first = root.querySelector(`[data-guide-step="${step}"] input:not([type=hidden]),[data-guide-step="${step}"] select`); if (first) first.focus({preventScroll: false}); }
  }
  root.querySelectorAll('[data-forge-mode]').forEach(button => button.addEventListener('click', () => { mode = button.dataset.forgeMode; applyGuide(); }));
  root.querySelectorAll('[data-forge-step]').forEach(button => button.addEventListener('click', () => { step = Number(button.dataset.forgeStep); applyGuide(true); }));
  root.querySelector('#forge-guide-back').addEventListener('click', () => { step = Math.max(1, step - 1); applyGuide(true); });
  root.querySelector('#forge-guide-next').addEventListener('click', () => { if (step === 1 && !form.elements.equipment.value) { form.elements.equipment.reportValidity(); return; } step = Math.min(3, step + 1); applyGuide(true); });
  function readyToSave() { return currentValid && !root.classList.contains('is-stale') && !root.classList.contains('is-refreshing'); }
  function updateSave() { saveButton.disabled = !readyToSave(); saveStatus.textContent = readyToSave() ? labels.ready : labels.invalid; }
  root.addEventListener('forge:pending', () => { currentValid = false; updateSave(); });
  root.addEventListener('forge:quote', event => { currentValid = event.detail.valid; setTimeout(updateSave, 0); associations(event.detail.visual_catalog); });
  root.querySelector('#forge-save-form').addEventListener('submit', event => {
    if (!readyToSave()) { event.preventDefault(); saveStatus.textContent = labels.invalid; return; }
    const state = window.DNDForge.getState(), params = new URLSearchParams(state.query);
    for (const key of [...params.keys()]) if (key.startsWith('visual_') || ['compare', 'format', 'partial', 'export', 'saved_id', 'saved_revision'].includes(key)) params.delete(key);
    for (const name of ['saved_id', 'saved_revision']) event.currentTarget.elements[name].disabled = !event.currentTarget.elements[name].value;
    event.currentTarget.elements.configuration.value = JSON.stringify({version: 1, name: state.custom.name || form.elements.equipment.selectedOptions[0].textContent, forge_query: params.toString(), visual: canonicalVisual()});
  });
  root.querySelector('#forge-interest-copy').addEventListener('click', async () => {
    const target = root.querySelector('#forge-interest-status');
    try { await navigator.clipboard.writeText(root.querySelector('#forge-interest-draft').value); target.textContent = labels.copied; }
    catch (_) { target.textContent = labels.copyFailed; root.querySelector('#forge-interest-draft').select(); }
  });
  function selectedEffects() { return Array.from(effectBox.querySelectorAll('input:checked'), input => input.value); }
  function effectControls() {
    const host = root.querySelector('#forge-effect-controls'); host.replaceChildren();
    host.hidden = !visual.effects.length;
    if (host.hidden) return;
    for (const id of visual.effects) {
      const row = (visualCatalog.families || []).find(f => f.id === id) || registry.effects[id];
      const card = make('fieldset', undefined, 'forge-effect-control'); card.dataset.effect = id;
      card.append(make('legend', labelOf(row)));
      const caption = make('label', labels.intensity + ' '), output = make('output');
      const input = make('input'); input.type = 'range'; input.id = 'forge-intensity-' + id;
      input.min = 0; input.max = 150; input.step = 1; input.value = visual.effect_intensities[id];
      rangeFill(input);
      caption.htmlFor = input.id; output.htmlFor = input.id; output.id = input.id + '-value';
      output.textContent = Math.round(visual.effect_intensities[id]) + '%'; caption.append(output);
      const hint = make('p', labels['hint' + id[0].toUpperCase() + id.slice(1)] || labels.hintGeneric, 'forge-hint');
      hint.id = input.id + '-hint'; input.setAttribute('aria-describedby', hint.id);
      const presets = make('div', undefined, 'forge-effect-presets');
      for (const [level, text] of [[35, labels.subtle], [100, labels.normal], [150, labels.strong]]) {
        const button = make('button', text, 'forge-button-light'); button.type = 'button';
        button.setAttribute('aria-label', `${text}: ${labelOf(row)}`);
        button.addEventListener('click', () => { input.value = level; input.dispatchEvent(new Event('input', {bubbles: true})); }); presets.append(button);
      }
      input.addEventListener('input', () => updateVisual({effect_intensities: {...visual.effect_intensities, [id]: Number(input.value)}}));
      card.append(caption, input, presets);
      if (id === 'sonic' && sound) {
        const soundLabel = make('label', labels.soundCharacter), choice = make('select');
        choice.id = 'forge-sonic-sound'; soundLabel.htmlFor = choice.id;
        for (const [value, text] of [['riser', labels.soundSonicRiser], ['tech', labels.soundSonicTech]]) {
          const option = make('option', text); option.value = value; choice.append(option);
        }
        choice.value = sonicSound;
        choice.addEventListener('change', () => { sonicSound = choice.value; sound.setSonicVariant(sonicSound); });
        card.append(soundLabel, choice);
      }
      card.append(hint); host.append(card);
    }
  }
  function updateVisual(patch) {
    visual = {...visual, ...patch};
    if (patch.effects) visual.effect_intensities = Object.fromEntries(visual.effects.map(id => [id, visual.effect_intensities[id] ?? 100]));
    if (renderer) renderer.update({...patch, effect_intensities: visual.effect_intensities});
    if (patch.effects) effectControls();
    for (const id of visual.effects) {
      const value = visual.effect_intensities[id], input = root.querySelector('#forge-intensity-' + id);
      if (input) { input.value = value; rangeFill(input); root.querySelector('#forge-intensity-' + id + '-value').textContent = Math.round(value) + '%'; }
    }
    syncUrl(); associations(); updateCaption();
  }
  effectBox.addEventListener('change', event => {
    const effects = selectedEffects();
    if (effects.length > 3) { event.target.checked = false; root.querySelector('#forge-visual-limit').textContent = labels.limit; return; }
    root.querySelector('#forge-visual-limit').textContent = ''; updateVisual({effects});
  });
  root.querySelector('#forge-visual-clear').addEventListener('click', () => { effectBox.querySelectorAll('input').forEach(input => { input.checked = false; }); updateVisual({effects: []}); });
  root.querySelector('#forge-visual-model').addEventListener('change', event => {
    followEquipment = event.target.value === 'auto';
    if (followEquipment) followSelectedEquipment();
    else { updateVisual({model: event.target.value, art_tier: 'base'}); updateTiers(); }
  });
  root.querySelector('#forge-visual-art-tier').addEventListener('change', event => updateVisual({art_tier: event.target.value}));
  function pause(value) { preferredPaused = value; if (!renderer) return; renderer.pause(value || !hasArtwork); const button = root.querySelector('#forge-visual-pause'); button.textContent = value ? labels.resume : labels.pause; button.setAttribute('aria-pressed', String(value)); }
  root.querySelector('#forge-visual-pause').addEventListener('click', () => { if (renderer) pause(!renderer.getState().paused); });
  mediaPreference.addEventListener('change', event => { if (event.matches) pause(true); });
  function followSelectedEquipment() {
    if (!registry) return;
    const matches = Object.entries(registry.models).filter(([, row]) => (row.equipment_ids || []).includes(form.elements.equipment.value));
    root.querySelector('#forge-visual-model').value = 'auto';
    if (matches.length === 1 && visual.model !== matches[0][0]) updateVisual({model: matches[0][0], art_tier: 'base'});
    updateCaption(); updateTiers(); syncUrl();
  }
  form.elements.equipment.addEventListener('change', () => { followEquipment = true; followSelectedEquipment(); });
  function updateCaption() {
    const chosen = form.elements.equipment.selectedOptions[0];
    root.querySelector('#forge-visual-caption').textContent = form.elements.name.value || (form.elements.equipment.value && chosen ? chosen.textContent : '');
    const matched = registry && (registry.models[visual.model].equipment_ids || []).includes(form.elements.equipment.value);
    hasArtwork = !followEquipment || !!matched;
    root.querySelector('#forge-visual-unmatched').hidden = !form.elements.equipment.value || !!matched || followEquipment;
    root.querySelector('#forge-visual-canvas').hidden = !hasArtwork;
    root.querySelector('#forge-visual-missing').hidden = hasArtwork || !registry;
    root.querySelector('#forge-visual-pause').disabled = !hasArtwork;
    root.querySelector('#forge-visual-art-tier').disabled = !hasArtwork;
    root.querySelectorAll('[data-forge-media-format]').forEach(button => { button.disabled = !hasArtwork || !!exportAbort; });
    if (renderer) renderer.pause(preferredPaused || !hasArtwork);
  }
  form.elements.name.addEventListener('input', updateCaption);
  form.elements.equipment.addEventListener('change', updateCaption);
  let visualCatalog = bootstrap.visual_catalog || {matches: []};
  function associations(value) {
    if (value) visualCatalog = value;
    const host = root.querySelector('#forge-visual-associations'); host.replaceChildren();
    const matches = visualCatalog.matches || [];
    for (const family of visual.effects) {
      const matching = matches.filter(row => row.family === family);
      const definition = (visualCatalog.families || []).find(row => row.id === family) || registry && registry.effects[family];
      const line = make('p'); line.append(make('strong', `${definition ? labelOf(definition) : family}: `));
      if (!matching.length) line.append(make('span', labels.cosmetic));
      else { line.append(make('span', labels.matched + ' — ')); matching.forEach((row, index) => { if (index) line.append(document.createTextNode('; ')); const text = `${row.label || row.ability_id}${row.role_label || row.role ? ' (' + (row.role_label || row.role) + ')' : ''}`; if (row.url && row.url.startsWith('/') && !row.url.startsWith('//')) { const link = make('a', text); link.href = row.url; line.append(link); } else line.append(make('span', text)); }); }
      host.append(line);
    }
    for (const family of [...new Set(matches.map(row => row.family))].filter(id => !visual.effects.includes(id))) {
      const definition = (visualCatalog.families || []).find(row => row.id === family) || registry && registry.effects[family]; if (!definition) continue;
      const button = make('button', `${labels.suggest}: ${labelOf(definition)}`, 'forge-button-light'); button.type = 'button'; button.disabled = visual.effects.length >= 3;
      button.addEventListener('click', () => { const input = effectBox.querySelector(`input[value="${family}"]`); if (input) input.checked = true; updateVisual({effects: [...visual.effects, family]}); }); host.append(button);
    }
  }
  function updateTiers() {
    if (!registry) return;
    const model = registry.models[visual.model], tiers = model.art_tiers || model.tiers || {base: {}};
    const select = root.querySelector('#forge-visual-art-tier');
    for (const option of select.options) option.disabled = !(Array.isArray(tiers) ? tiers.includes(option.value) : tiers[option.value] && tiers[option.value].available !== false);
    if (!Array.from(select.options).some(option => option.value === visual.art_tier && !option.disabled)) visual.art_tier = 'base';
    select.value = visual.art_tier; if (renderer) renderer.update({art_tier: visual.art_tier}); syncUrl();
  }
  async function exportMedia(format) {
    if (!renderer || exportAbort || !hasArtwork) return;
    exportAbort = new AbortController();
    const status = root.querySelector('#forge-media-status'), progress = root.querySelector('#forge-media-progress'), cancel = root.querySelector('#forge-media-cancel');
    status.textContent = labels.exporting; progress.hidden = false; progress.value = 0; cancel.hidden = false;
    root.querySelectorAll('[data-forge-media-format]').forEach(button => { button.disabled = true; });
    try {
      const audio = format === 'mp4' && root.querySelector('#forge-export-audio').checked ? sound.getSettings() : null;
      const output = await window.ForgeVisualExport.exportAnimation({controller: renderer, format, audio, signal: exportAbort.signal, onProgress: info => { progress.value = info.percent; }});
      const url = URL.createObjectURL(output.blob), link = make('a'); link.href = url; link.download = output.filename; document.body.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 30000); status.textContent = output.audio ? labels.exportedSound : labels.exported;
    } catch (error) { status.textContent = error.name === 'AbortError' ? labels.exportCancelled : labels.exportFailed; }
    finally { exportAbort = null; progress.hidden = true; cancel.hidden = true; root.querySelectorAll('[data-forge-media-format]').forEach(button => { button.disabled = !hasArtwork; }); }
  }
  root.querySelector('#forge-media-cancel').addEventListener('click', () => { if (exportAbort) exportAbort.abort(); });
  async function initializeVisual() {
    try {
      const response = await fetch(panel.dataset.registry); if (!response.ok) throw new Error('registry'); registry = await response.json();
      const modelSelect = root.querySelector('#forge-visual-model'); modelSelect.replaceChildren();
      const automatic = make('option', labels.automatic); automatic.value = 'auto'; modelSelect.append(automatic);
      for (const [id, row] of Object.entries(registry.models)) { if (row.available === false) continue; const option = make('option', labelOf(row)); option.value = id; modelSelect.append(option); } modelSelect.value = followEquipment ? 'auto' : visual.model;
      for (const [id, row] of Object.entries(registry.effects)) { if (id === 'none') continue; const label = make('label'), input = make('input'); input.type = 'checkbox'; input.value = id; input.checked = visual.effects.includes(id); label.append(input, make('span', labelOf((visualCatalog.families || []).find(f => f.id === id) || row))); effectBox.append(label); }
      renderer = await window.ForgeVisual.create({canvas: root.querySelector('#forge-visual-canvas'), assetUrl: panel.dataset.asset, registry, initialState: {...visual, paused: mediaPreference.matches}, onFrame: (phase, state) => sound?.update(state, phase)});
      soundButton.disabled = !sound || !(window.AudioContext || window.webkitAudioContext);
      pause(preferredPaused); if (followEquipment) followSelectedEquipment(); updateTiers(); associations(); effectControls(); updateCaption(); root.querySelector('#forge-visual-loading').hidden = true;
      const capabilities = window.ForgeVisualExport ? await window.ForgeVisualExport.getCapabilities() : {formats: {}};
      for (const [id, available] of Object.entries(capabilities.formats)) { if (!['png','gif','mp4','webp'].includes(id) || !available) continue; const button = make('button', id.toUpperCase(), 'forge-button-light'); button.type = 'button'; button.dataset.forgeMediaFormat = id; button.addEventListener('click', () => exportMedia(id)); root.querySelector('#forge-media-formats').append(button); }
      const includeAudio = root.querySelector('#forge-export-audio');
      includeAudio.disabled = !capabilities.mp4Audio; includeAudio.checked = !!capabilities.mp4Audio;
      if (!capabilities.mp4Audio) root.querySelector('#forge-export-audio-help').textContent = labels.audioUnsupported;
      const mp4Label = () => { const button = root.querySelector('[data-forge-media-format=mp4]'); if (button) button.textContent = includeAudio.checked ? labels.mp4Sound : labels.mp4Silent; };
      includeAudio.addEventListener('change', mp4Label); mp4Label();
      updateCaption();
    } catch (_) { root.querySelector('#forge-visual-loading').textContent = labels.failed; root.querySelector('#forge-visual-pause').disabled = true; }
  }
  function placePreview() {
    if (mobileLayout.matches) root.querySelector('.forge-workspace').insertBefore(panel, form);
    else root.querySelector('.forge-output').prepend(panel);
  }
  mobileLayout.addEventListener('change', placePreview);
  placePreview(); applyGuide(); updateSave(); initializeVisual();
  window.addEventListener('pagehide', () => { sound?.destroy(); if (renderer) renderer.destroy(); if (exportAbort) exportAbort.abort(); });
  window.addEventListener('pageshow', event => { if (event.persisted) location.reload(); });
})();
