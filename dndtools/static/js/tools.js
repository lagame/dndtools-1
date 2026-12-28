(() => {
  'use strict';

  const roots = document.querySelectorAll('[data-tool-root]');
  if (!roots.length || !window.fetch || !window.history.replaceState) return;

  const pageUrl = (form, submitter) => {
    const params = new URLSearchParams();
    for (const [name, value] of new FormData(form, submitter || undefined)) {
      if (value !== '' && name !== 'partial') params.append(name, value);
    }
    const query = params.toString();
    return form.action.split('?')[0] + (query ? '?' + query : '');
  };

  const focusKey = (element, root) => {
    if (!element || !root.contains(element)) return null;
    return { id: element.id, name: element.name, value: element.tagName === 'BUTTON' ? element.value : null };
  };

  const restoreFocus = (root, key) => {
    if (!key) return;
    let target = key.id && root.querySelector('#' + CSS.escape(key.id));
    if (!target && key.name) {
      const selector = '[name="' + CSS.escape(key.name) + '"]' + (key.value !== null ? '[value="' + CSS.escape(key.value) + '"]' : '');
      target = root.querySelector(selector);
    }
    if (target && target.disabled) {
      target = target.closest('.ability-card, .tool-field, .tool-step')?.querySelector('button:not(:disabled), input, select');
    }
    if (target) target.focus({ preventScroll: true });
  };

  const setup = (root) => {
    let controller = null;
    let typingTimer = null;
    let suggestTimer = null;
    let suggestController = null;

    root.classList.add('js-tools');
    root.querySelectorAll('[data-copy-target]').forEach((button) => { button.hidden = false; });

    const header = document.querySelector('.site-header');
    const stickyTop = () => {
      const offset = header && getComputedStyle(header).position === 'sticky' ? header.offsetHeight : 0;
      root.style.setProperty('--tool-sticky-top', offset + 8 + 'px');
    };
    stickyTop();
    if (header && window.ResizeObserver) new ResizeObserver(stickyTop).observe(header);
    window.addEventListener('resize', stickyTop);

    const swap = (html, liveOnly) => {
      const fresh = document.createElement('div');
      fresh.innerHTML = html;
      if (liveOnly) {
        root.querySelectorAll('[data-tool-live]').forEach((region) => {
          const next = fresh.querySelector('#' + CSS.escape(region.id));
          if (next) region.replaceWith(next);
        });
      } else {
        const key = focusKey(document.activeElement, root);
        root.replaceChildren(...fresh.childNodes);
        restoreFocus(root, key);
      }
      root.querySelectorAll('[data-copy-target]').forEach((button) => { button.hidden = false; });
    };

    const refresh = async (form, submitter, liveOnly) => {
      const url = pageUrl(form, submitter);
      if (controller) controller.abort();
      controller = new AbortController();
      root.setAttribute('aria-busy', 'true');
      try {
        const response = await fetch(url + (url.includes('?') ? '&' : '?') + 'partial=1', {
          signal: controller.signal, headers: { Accept: 'text/html' },
        });
        if (!response.ok) throw new Error('HTTP ' + response.status);
        swap(await response.text(), liveOnly);
        const current = root.querySelector('[data-tool-form]');
        window.history.replaceState(null, '', current ? pageUrl(current) : url);
      } catch (error) {
        if (error.name !== 'AbortError') window.location.assign(url);
      } finally {
        root.removeAttribute('aria-busy');
      }
    };

    root.addEventListener('submit', (event) => {
      const form = event.target.closest('[data-tool-form]');
      if (!form) return;
      event.preventDefault();
      clearTimeout(typingTimer);
      const submitter = event.submitter && event.submitter.name ? event.submitter : null;
      refresh(form, submitter, false);
    });

    root.addEventListener('change', (event) => {
      const form = event.target.closest('[data-tool-form]');
      if (!form || event.target.matches('[data-tool-search]')) return;
      clearTimeout(typingTimer);
      refresh(form, null, false);
    });

    root.addEventListener('input', (event) => {
      const field = event.target;
      if (field.matches('[data-tool-search]')) {
        suggest(field);
        return;
      }
      if (!field.matches('input[type="number"]') || !field.form) return;
      clearTimeout(typingTimer);
      typingTimer = setTimeout(() => refresh(field.form, null, true), 350);
    });

    // Spell and item suggestions (combobox pattern).
    const listFor = (input) => document.getElementById(input.getAttribute('aria-controls'));

    const closeList = (input) => {
      const list = listFor(input);
      if (list) { list.hidden = true; list.replaceChildren(); }
      input.setAttribute('aria-expanded', 'false');
      input.removeAttribute('aria-activedescendant');
    };

    const choose = (input, option) => {
      clearTimeout(typingTimer);
      clearTimeout(suggestTimer);
      if (suggestController) suggestController.abort();
      const form = input.form;
      const target = form.querySelector('input[type="hidden"][name="' + CSS.escape(input.dataset.target) + '"]');
      if (!target) return;
      target.value = option.dataset.id;
      input.value = '';
      closeList(input);
      refresh(form, null, false);
    };

    const suggest = (input) => {
      clearTimeout(suggestTimer);
      const query = input.value.trim();
      if (query.length < 2) { closeList(input); return; }
      suggestTimer = setTimeout(async () => {
        if (suggestController) suggestController.abort();
        suggestController = new AbortController();
        try {
          const response = await fetch(input.dataset.endpoint + '&q=' + encodeURIComponent(query), {
            signal: suggestController.signal, headers: { Accept: 'application/json' },
          });
          if (!response.ok) return;
          const { results } = await response.json();
          const list = listFor(input);
          list.replaceChildren();
          if (!results.length) {
            const empty = document.createElement('li');
            empty.className = 'tool-options-empty';
            empty.textContent = input.dataset.msgEmpty;
            list.append(empty);
          }
          results.forEach((result, index) => {
            const option = document.createElement('li');
            option.id = list.id + '-' + index;
            option.setAttribute('role', 'option');
            option.dataset.id = result.id;
            const name = document.createElement('strong');
            name.textContent = result.name;
            const detail = document.createElement('small');
            detail.textContent = [result.original, result.book].filter(Boolean).join(' · ');
            option.append(name, detail);
            list.append(option);
          });
          list.hidden = false;
          input.setAttribute('aria-expanded', 'true');
        } catch (error) {
          if (error.name !== 'AbortError') closeList(input);
        }
      }, 180);
    };

    root.addEventListener('keydown', (event) => {
      const input = event.target;
      if (!input.matches('[data-tool-search]')) return;
      const list = listFor(input);
      const options = list && !list.hidden ? [...list.querySelectorAll('[role="option"]')] : [];
      const current = options.findIndex((option) => option.getAttribute('aria-selected') === 'true');
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        if (!options.length) return;
        event.preventDefault();
        const next = event.key === 'ArrowDown' ? (current + 1) % options.length : (current - 1 + options.length) % options.length;
        options.forEach((option, index) => option.setAttribute('aria-selected', String(index === next)));
        input.setAttribute('aria-activedescendant', options[next].id);
        options[next].scrollIntoView({ block: 'nearest' });
      } else if (event.key === 'Enter' && current >= 0) {
        event.preventDefault();
        choose(input, options[current]);
      } else if (event.key === 'Escape' && options.length) {
        closeList(input);
      }
    });

    root.addEventListener('mousedown', (event) => {
      if (event.target.closest('.tool-options')) event.preventDefault();
    });

    root.addEventListener('click', (event) => {
      const option = event.target.closest('.tool-options [role="option"]');
      if (option) {
        const input = root.querySelector('[aria-controls="' + CSS.escape(option.parentElement.id) + '"]');
        if (input) choose(input, option);
        return;
      }
      const copy = event.target.closest('[data-copy-target]');
      if (copy && navigator.clipboard) {
        const text = document.getElementById(copy.dataset.copyTarget)?.textContent.trim() || '';
        navigator.clipboard.writeText(text).then(() => {
          const label = copy.textContent;
          copy.textContent = copy.dataset.msgCopied;
          setTimeout(() => { copy.textContent = label; }, 1600);
        });
      }
    });

    root.addEventListener('focusout', (event) => {
      if (event.target.matches('[data-tool-search]')) setTimeout(() => closeList(event.target), 150);
    });
  };

  roots.forEach(setup);
})();
