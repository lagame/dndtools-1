(() => {
  'use strict';
  const root = document.querySelector('[data-forge-root]');
  if (!root || !window.fetch) return;
  const form = root.querySelector('#forge-form');
  const catalog = JSON.parse(document.getElementById('forge-catalog').textContent);
  const labels = root.querySelector('#forge-ui-labels').dataset;
  const status = root.querySelector('#forge-status');
  const result = root.querySelector('#forge-result-host');
  const picker = root.querySelector('#forge-ability-cards');
  const slot = root.querySelector('#forge-ability-slot');
  const query = root.querySelector('#forge-ability-query');
  const equipmentSelect = form.elements.equipment;
  const abilities = catalog.abilities;
  const equipment = new Map(catalog.equipment.map(row => [row.key, row]));
  const fold = value => String(value || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase();
  let controller, timer, sequence = 0, pageSize = 20, quoteToken = result.dataset.quoteToken || '';
  let currentState = catalog.current || {};
  let privateTransport = !!catalog.private_transport;
  let compatibility = catalog.compatibility || null;
  let materialCompatibility = catalog.material_compatibility || {};
  const make = (tag, text, cls) => { const node = document.createElement(tag); if (text !== undefined) node.textContent = text; if (cls) node.className = cls; return node; };
  const urlForForm = () => {
    const url = new URL(form.action, location.origin);
    for (const [key, value] of new FormData(form)) if (value !== '' && !['format', 'partial', 'export'].includes(key)) url.searchParams.append(key, value);
    return url;
  };
  const needsPrivateTransport = () => {
    privateTransport ||= !!(form.elements.saved_id.value || form.elements.name.value || form.elements.description.value || form.elements.compare.value) || urlForForm().toString().length > 3500;
    return privateTransport;
  };
  const syncHistory = () => history.replaceState(null, '', needsPrivateTransport() ? form.action : urlForForm());
  const selectedIds = name => new Set(Array.from(form.querySelector(`select[name="${name}"]`).selectedOptions, option => option.value));
  const fields = ['abilities', 'secondary_abilities', 'shield_abilities', 'existing_abilities', 'existing_secondary_abilities', 'existing_shield_abilities'];
  const bookIds = row => (row.book_ids || (row.sources || []).map(source => String(source.book_id || source.id || source.book || ''))).map(String);
  const bookNames = row => (row.sources || []).map(source => source.book || source.label || '').filter(Boolean).join(' · ');
  const permittedBooks = () => new Set(Array.from(root.querySelectorAll('#forge-books input:checked'), input => input.value));
  const selectedLabel = name => slot.querySelector(`option[value="${name}"]`).textContent;
  const setAbility = (id, name, selected) => {
    const option = Array.from(form.querySelector(`select[name="${name}"]`).options).find(o => o.value === id);
    if (!option) return;
    option.selected = selected;
    renderSelected(); renderAbilities(); refresh();
  };
  function renderSelected() {
    const target = root.querySelector('#forge-selected'); target.replaceChildren();
    for (const name of fields) {
      const ids = selectedIds(name); if (!ids.size) continue;
      target.append(make('h3', selectedLabel(name)));
      for (const id of ids) {
        const ability = abilities.find(a => a.key === id);
        const chip = make('span', undefined, 'forge-chip'); chip.append(make('span', ability ? ability.label : id));
        const remove = make('button', '×'); remove.type = 'button'; remove.setAttribute('aria-label', `${labels.remove}: ${ability ? ability.label : id}`);
        remove.addEventListener('click', () => setAbility(id, name, false)); chip.append(remove); target.append(chip);
      }
    }
  }
  function applyMaterials() {
    for (const [name, target] of [['material','abilities'], ['secondary_material','secondary_abilities'], ['shield_material','shield_abilities']]) {
      const allowed = materialCompatibility[target]; if (!allowed || !allowed.length) continue;
      for (const option of form.elements[name].options) option.disabled = !option.selected && !allowed.includes(option.value);
    }
  }
  function renderAbilities() {
    if (!equipmentSelect.value) { picker.replaceChildren(make('p', labels.chooseEquipment)); root.querySelector('#forge-ability-count').textContent = ''; root.querySelector('#forge-more-abilities').hidden = true; return; }
    const term = fold(query.value), books = permittedBooks(), selected = selectedIds(slot.value);
    const available = compatibility && compatibility[slot.value];
    const matches = abilities.filter(a => {
      if (term && !fold([a.label, a.name, a.description, bookNames(a)].join(' ')).includes(term)) return false;
      if (books.size && !bookIds(a).some(id => books.has(id))) return false;
      if (available && !available.includes(a.key) && !selected.has(a.key)) return false;
      return true;
    });
    root.querySelector('#forge-ability-count').textContent = `${matches.length} ${labels.found}`;
    picker.replaceChildren();
    for (const ability of matches.slice(0, pageSize)) {
      const card = make('article', undefined, 'forge-ability-card' + (selected.has(ability.key) ? ' is-selected' : ''));
      card.dataset.abilityId = ability.key;
      const text = make('div'); text.append(make('h3', ability.label));
      const price = ability.price_label || (ability.bonus_equivalent ? `+${ability.bonus_equivalent}` : ability.fixed_gp ? `${ability.fixed_gp} ${catalog.locale === 'pt-br' ? 'po' : 'gp'}` : '');
      text.append(make('p', [price, bookNames(ability)].filter(Boolean).join(' · ')));
      const required = ability.requires_abilities || [], alternatives = ability.requires_any_abilities || [];
      const requirementNames = ids => ids.map(id => (abilities.find(a => a.key === String(id)) || {}).label || id).join(', ');
      if (required.length) text.append(make('p', `${labels.requires}: ${requirementNames(required)}`));
      if (alternatives.length) text.append(make('p', `${labels.requiresOne}: ${requirementNames(alternatives)}`));
      if (required.some(id => !selected.has(String(id)))) {
        const addRequired = make('button', labels.addRequired, 'forge-button-light'); addRequired.type = 'button';
        addRequired.addEventListener('click', () => {
          const ids = new Set();
          const visit = id => { id = String(id); if (ids.has(id) || ids.size >= 30) return; ids.add(id); const row = abilities.find(a => a.key === id); for (const child of row && row.requires_abilities || []) visit(child); };
          required.forEach(visit);
          for (const option of form.querySelector(`select[name="${slot.value}"]`).options) if (ids.has(option.value)) option.selected = true;
          renderSelected(); renderAbilities(); refresh();
        }); text.append(addRequired);
      }
      if (ability.manual_conditions && ability.manual_conditions.length) text.append(make('p', labels.unknown));
      if (ability.description || ability.url) { const detail = make('details'); detail.append(make('summary', labels.details)); if (ability.description) detail.append(make('p', ability.description)); if (ability.url) { const link = make('a', labels.read); link.href = ability.url; detail.append(link); } text.append(detail); }
      const button = make('button', selected.has(ability.key) ? labels.remove : labels.add, 'forge-button-light'); button.type = 'button';
      button.setAttribute('aria-label', `${button.textContent}: ${ability.label}`);
      button.addEventListener('click', () => setAbility(ability.key, slot.value, !selected.has(ability.key)));
      card.append(text, button); picker.append(card);
    }
    if (!matches.length) picker.append(make('p', labels.empty));
    root.querySelector('#forge-more-abilities').hidden = matches.length <= pageSize;
  }
  function setSection(selector, visible) {
    const section = root.querySelector(selector); if (!section) return;
    section.hidden = !visible;
    section.querySelectorAll('input,select,textarea').forEach(input => { input.disabled = !visible; });
  }
  function adaptEquipment(changed = false) {
    const item = equipment.get(equipmentSelect.value);
    const ammo = !!item && (item.ammunition || item.kind === 'ammunition' || item.category === 'ammunition');
    const composite = !!item && (item.composite || item.composite_bow);
    const double = !!item && (item.double || item.double_weapon);
    const shield = !!item && (!!item.shield_weapon || item.kind === 'armor');
    setSection('[data-forge-ammunition]', ammo);
    setSection('[data-forge-composite]', composite);
    setSection('[data-forge-double]', double);
    setSection('[data-forge-shield]', shield);
    if (changed) { if (shield) { const weight = item.id.includes('light') ? 'light' : 'heavy'; form.elements.shield_equipment.value = item.kind === 'armor' ? 'spiked_armor' : 'shield_' + weight; } if (ammo) form.elements.quantity.value = '50'; if (double) form.elements.double.checked = true; }
    if (shield) { const weight = item.id.includes('light') ? 'light' : 'heavy'; for (const option of form.elements.shield_equipment.options) option.hidden = !!option.value && (item.kind === 'armor' ? option.value !== 'spiked_armor' : !['shield_' + weight, 'spiked_shield_' + weight].includes(option.value)); }
    if (shield && !form.elements.shield_equipment.value.startsWith('spiked_')) { form.elements.shield_material.value = form.elements.material.value; form.elements.shield_material.disabled = true; } else if (shield) { form.elements.shield_material.disabled = false; }
    const upgrade = form.elements.operation.value === 'upgrade';
    setSection('[data-forge-existing]', upgrade);
    for (const option of slot.options) {
      const name = option.value;
      option.disabled = (name.startsWith('existing_') && !upgrade) || (name.includes('secondary') && (!double || !form.elements.double.checked)) || (name.includes('shield') && (!shield || !form.elements.shield_attack.checked));
    }
    if (slot.selectedOptions[0].disabled) slot.value = 'abilities';
    for (const name of fields) {
      const control = form.querySelector(`select[name="${name}"]`);
      control.disabled = (name.startsWith('existing_') && !upgrade) || (name.includes('secondary') && (!double || !form.elements.double.checked)) || (name.includes('shield') && (!shield || !form.elements.shield_attack.checked));
    }
    renderAbilities(); renderSelected();
  }
  async function refresh() {
    clearTimeout(timer); if (controller) controller.abort(); controller = new AbortController();
    const current = ++sequence, publicUrl = urlForForm(), url = new URL(publicUrl); url.searchParams.set('format', 'json');
    root.dispatchEvent(new CustomEvent('forge:pending'));
    root.classList.add('is-refreshing'); root.classList.remove('is-stale'); root.setAttribute('aria-busy', 'true');
    root.querySelector('#forge-pin').disabled = true; status.textContent = labels.updating;
    try {
      const options = { signal: controller.signal, headers: { 'Accept': 'application/json' } };
      if (needsPrivateTransport()) {
        options.method = 'POST'; options.body = url.searchParams.toString();
        options.headers['Content-Type'] = 'application/x-www-form-urlencoded'; url.search = '';
      }
      const response = await fetch(url, options);
      if (!response.ok) throw new Error('quote');
      const data = await response.json(); if (current !== sequence) return;
      result.innerHTML = data.html; quoteToken = data.quote_token || ''; compatibility = data.compatibility || null; materialCompatibility = data.material_compatibility || {}; applyMaterials();
      root.querySelector('#forge-pin').disabled = !data.valid;
      currentState = {configuration: data.configuration, valid: data.valid};
      root.dispatchEvent(new CustomEvent('forge:quote', {detail: data}));
      root.querySelector('#forge-clear-comparison').hidden = !form.elements.compare.value;
      syncHistory(); status.textContent = labels.updated; renderAbilities();
    } catch (error) {
      if (error.name !== 'AbortError' && current === sequence) { status.textContent = labels.error; root.classList.add('is-stale'); }
    } finally { if (current === sequence) { root.classList.remove('is-refreshing'); root.removeAttribute('aria-busy'); } }
  }
  const books = new Map((catalog.sourcebooks || []).map(row => [row.id, row.label]));
  for (const ability of abilities) for (const source of ability.sources || []) {
    const id = String(source.book_id || source.id || source.book || ''); if (id) books.set(id, source.book || source.label || id);
  }
  const currentBooks = new Set(catalog.books || []);
  for (const [id, name] of Array.from(books.entries()).sort((a, b) => a[1].localeCompare(b[1]))) {
    const label = make('label'), input = make('input'); input.type = 'checkbox'; input.name = 'books'; input.value = id; input.checked = currentBooks.has(id);
    label.append(input, make('span', name)); root.querySelector('#forge-books').append(label);
  }
  form.addEventListener('submit', event => { event.preventDefault(); refresh(); });
  root.addEventListener('submit', event => {
    const exportForm = event.target;
    if (!exportForm.matches('[data-forge-export-form]')) return;
    exportForm.querySelectorAll('input[type="hidden"]').forEach(input => input.remove());
    for (const [name, value] of urlForForm().searchParams) {
      const input = make('input'); input.type = 'hidden'; input.name = name; input.value = value; exportForm.append(input);
    }
  });
  form.addEventListener('change', event => {
    if ([query, slot].includes(event.target) || event.target.id === 'forge-equipment-filter') return;
    // Text/number inputs already refresh on input. Repeating on blur cancels
    // a subsequent click on Save by disabling it midway through that click.
    if (event.target.matches('textarea,input:not([type="checkbox"]):not([type="radio"])')) return;
    adaptEquipment(event.target === equipmentSelect); refresh();
  });
  form.addEventListener('input', event => {
    if (event.target.matches('input[type="search"],input[type="checkbox"],select')) return;
    root.dispatchEvent(new CustomEvent('forge:pending'));
    clearTimeout(timer); root.classList.add('is-stale'); root.querySelector('#forge-pin').disabled = true;
    timer = setTimeout(refresh, 350);
  });
  query.addEventListener('input', () => { pageSize = 20; renderAbilities(); });
  slot.addEventListener('change', () => { pageSize = 20; renderAbilities(); });
  root.querySelector('#forge-more-abilities').addEventListener('click', () => { pageSize += 20; renderAbilities(); });
  root.querySelector('#forge-clear-search').addEventListener('click', () => { query.value = ''; pageSize = 20; renderAbilities(); query.focus(); });
  root.querySelector('#forge-equipment-filter').addEventListener('input', event => {
    const term = fold(event.target.value);
    for (const option of equipmentSelect.options) option.hidden = !!option.value && !option.selected && !fold(option.text).includes(term);
  });
  root.querySelector('#forge-copy').addEventListener('click', async () => {
    const sharedUrl = urlForForm().toString();
    if (sharedUrl.length > 3500) { status.textContent = labels.shareTooLong; return; }
    try { await navigator.clipboard.writeText(sharedUrl); status.textContent = labels.copied; }
    catch (_) {
      status.textContent = labels.copyFailed;
      const input = make('input'); input.type = 'text'; input.readOnly = true;
      input.value = sharedUrl; input.setAttribute('aria-label', labels.copyFailed);
      status.append(input); input.focus(); input.select();
    }
  });
  root.querySelector('#forge-pin').addEventListener('click', () => { if (!quoteToken || root.classList.contains('is-refreshing') || root.classList.contains('is-stale')) return; form.elements.compare.value = quoteToken; refresh(); });
  root.querySelector('#forge-clear-comparison').addEventListener('click', () => { form.elements.compare.value = ''; refresh(); });
  root.querySelector('#forge-reset').addEventListener('click', () => { location.href = form.action; });
  window.addEventListener('popstate', () => location.reload());
  window.DNDForge = {getState: () => ({...currentState, query: urlForForm().searchParams.toString(), custom: {name: form.elements.name.value, description: form.elements.description.value}}), urlForForm, syncHistory, refresh};
  root.classList.add('forge-ready'); adaptEquipment(); applyMaterials();

})();
