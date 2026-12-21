/* Progressive enhancement: canonical GET fields also work with JavaScript disabled. */
document.querySelectorAll('[data-alignment-filter]').forEach((group) => {
  const output = group.querySelector('.alignment-preview');
  const show = () => {
    const a = Array.from(group.querySelectorAll('[name="alignment_order"]'));
    const b = Array.from(group.querySelectorAll('[name="alignment_moral"]'));
    const selectedA = a.filter((item) => item.checked), selectedB = b.filter((item) => item.checked);
    if (!selectedA.length && !selectedB.length) { output.textContent = ''; return; }
    const names = [];
    (selectedA.length ? selectedA : a).forEach((first) => {
      (selectedB.length ? selectedB : b).forEach((second) => {
        names.push(first.labels[0].textContent.trim() + ' / ' + second.labels[0].textContent.trim());
      });
    });
    output.textContent = output.dataset.caption + ': ' + names.join('; ');
  };
  group.addEventListener('change', show); show();
});
document.querySelectorAll('[data-class-skill-filter]').forEach((group) => {
  const control = group.querySelector('#class-skill-mode');
  const wrappers = {
    class: group.querySelector('[data-skill-kind="class"]'),
    required: group.querySelector('[data-skill-kind="required"]'),
  };
  const fields = Object.fromEntries(Object.entries(wrappers).map(([key, wrapper]) => [key, wrapper.querySelector('select')]));
  const values = (field) => Array.from(field.selectedOptions, (option) => option.value).filter(Boolean);
  const setValues = (field, selected) => {
    Array.from(field.options).forEach((option) => { option.selected = selected.includes(option.value); });
  };
  const hasClass = values(fields.class).length || wrappers.class.querySelector('.errorlist');
  const hasRequired = values(fields.required).length || wrappers.required.querySelector('.errorlist');
  let mode = hasRequired ? (hasClass ? 'both' : 'required') : 'class';
  const display = () => {
    Object.entries(wrappers).forEach(([key, wrapper]) => {
      const active = mode === 'both' || mode === key;
      wrapper.hidden = !active;
      fields[key].disabled = !active;
    });
    control.value = mode;
  };
  control.addEventListener('change', () => {
    const next = control.value;
    if (mode !== 'both' && next !== 'both' && next !== mode) {
      setValues(fields[next], values(fields[mode]));
    }
    Object.entries(fields).forEach(([key, field]) => {
      if (next !== 'both' && next !== key) setValues(field, []);
    });
    mode = next;
    display();
  });
  // Existing links can combine two independent criteria; keep both visible there.
  group.querySelector('.class-skill-mode').hidden = mode === 'both';
  display();
});

document.querySelectorAll('[data-class-reference]').forEach((root) => {
  const field = root.querySelector('select');
  const input = root.querySelector('input[type="search"]');
  const tags = root.querySelector('.class-reference-tags');
  const popup = root.querySelector('.class-reference-popup');
  const list = root.querySelector('[role="listbox"]');
  const status = root.querySelector('[role="status"]');
  const more = root.querySelector('.class-reference-more');
  const retry = root.querySelector('.class-reference-retry');
  let timer, controller, query = '', page = 1, active = -1, entries = [];
  root.classList.add('reference-enhanced');
  input.setAttribute('role', 'combobox');
  input.setAttribute('aria-autocomplete', 'list');
  input.setAttribute('aria-controls', list.id);
  const close = () => { popup.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); active = -1; };
  const renderTags = () => {
    tags.replaceChildren();
    Array.from(field.selectedOptions).forEach((option) => {
      const tag = document.createElement('span');
      tag.textContent = option.textContent;
      const remove = document.createElement('button');
      remove.type = 'button'; remove.textContent = '×';
      remove.setAttribute('aria-label', root.dataset.remove + ' ' + option.textContent);
      remove.addEventListener('click', () => { option.remove(); renderTags(); input.focus(); });
      tag.append(remove); tags.append(tag);
    });
  };
  const choose = (entry) => {
    if (!Array.from(field.options).some((option) => option.value === entry.id)) {
      field.add(new Option(entry.label + ' — ' + entry.book, entry.id, true, true));
    }
    renderTags(); input.value = ''; status.textContent = ''; close(); input.focus();
  };
  const highlight = (index) => {
    active = index;
    Array.from(list.children).forEach((item, i) => { item.setAttribute('aria-selected', i === active ? 'true' : 'false'); });
    if (list.children[active]) {
      input.setAttribute('aria-activedescendant', list.children[active].id);
      list.children[active].scrollIntoView({block: 'nearest'});
    }
  };
  const search = async (append = false) => {
    const term = input.value.trim();
    if (term.length < 2) { close(); status.textContent = ''; return; }
    if (controller) controller.abort();
    controller = new AbortController();
    if (!append) { page = 1; entries = []; list.replaceChildren(); active = -1; }
    query = term; status.textContent = root.dataset.loading; more.disabled = true; retry.hidden = true;
    const url = new URL(root.dataset.url, location.origin);
    url.search = new URLSearchParams({kind: root.dataset.kind, q: term, page: String(page)});
    try {
      const response = await fetch(url, {signal: controller.signal, headers: {'Accept': 'application/json'}});
      if (!response.ok) throw new Error('lookup');
      const data = await response.json();
      if (input.value.trim() !== term) return;
      data.results.forEach((entry) => {
        const item = document.createElement('li');
        item.id = list.id + '-' + entries.length; item.setAttribute('role', 'option');
        item.setAttribute('aria-selected', 'false');
        const title = document.createElement('span'); title.textContent = entry.label;
        const book = document.createElement('small'); book.textContent = entry.book + (entry.untranslated ? ' · ' + root.dataset.original : '');
        item.append(title, book); item.addEventListener('mousedown', (event) => event.preventDefault());
        item.addEventListener('click', () => choose(entry));
        entries.push(entry); list.append(item);
      });
      more.hidden = !data.more;
      popup.hidden = entries.length === 0; input.setAttribute('aria-expanded', String(!popup.hidden));
      status.textContent = entries.length ? '' : root.dataset.empty;
    } catch (error) {
      if (error.name !== 'AbortError' && input.value.trim() === term) { close(); status.textContent = root.dataset.error; retry.hidden = false; }
    } finally { more.disabled = false; }
  };
  input.addEventListener('input', () => {
    clearTimeout(timer); if (controller) controller.abort(); close(); retry.hidden = true;
    timer = setTimeout(() => search(), 200);
  });
  input.addEventListener('keydown', (event) => {
    if (!popup.hidden && entries.length) {
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        const next = active < 0 ? (event.key === 'ArrowDown' ? 0 : entries.length - 1)
          : (active + (event.key === 'ArrowDown' ? 1 : -1) + entries.length) % entries.length;
        highlight(next);
      } else if (event.key === 'Enter' && active >= 0) { event.preventDefault(); choose(entries[active]); }
    }
  });
  root.addEventListener('keydown', (event) => { if (event.key === 'Escape') { close(); input.focus(); } });
  more.addEventListener('click', () => { if (input.value.trim() === query) { page += 1; search(true); } });
  retry.addEventListener('click', () => search());
  document.addEventListener('click', (event) => { if (!root.contains(event.target)) close(); });
  renderTags(); close();
});
