(() => {
  // Fit complete words to the visible preview; CSS remains the no-script fallback.
  const excerpts = [...document.querySelectorAll('.news-excerpt')];
  const previewWords = new WeakMap(excerpts.map(node => [node, node.textContent.trim().split(/\s+/)]));
  const previewWidths = new WeakMap();
  function fitExcerpt(node) {
    const words = previewWords.get(node);
    const style = getComputedStyle(node);
    const maximum = parseFloat(style.lineHeight) * parseInt(style.webkitLineClamp, 10);
    node.textContent = words.join(' ');
    if (node.scrollHeight <= maximum + 1) return;
    const truncated = count => words.slice(0, count).join(' ').replace(/[.,;:!?…]+$/u, '') + '…';
    let low = 0, high = words.length;
    while (low < high) {
      const count = Math.ceil((low + high) / 2);
      node.textContent = truncated(count);
      if (node.scrollHeight <= maximum + 1) low = count;
      else high = count - 1;
    }
    node.textContent = truncated(low);
  }
  if (excerpts.length) {
    const previewSize = new ResizeObserver(entries => entries.forEach(({target, contentRect}) => {
      if (previewWidths.get(target) === contentRect.width) return;
      previewWidths.set(target, contentRect.width);
      fitExcerpt(target);
    }));
    excerpts.forEach(node => previewSize.observe(node));
    document.fonts.ready.then(() => excerpts.forEach(fitExcerpt));
  }
  document.querySelectorAll('[data-copy-feed]').forEach(button => {
    button.addEventListener('click', async () => {
      const panel = button.closest('.news-follow-panel');
      const input = panel.querySelector('[data-news-feed-url]');
      const status = panel.querySelector('[role="status"]');
      button.disabled = true;
      try {
        await navigator.clipboard.writeText(input.value);
        status.textContent = button.dataset.copied;
      } catch (_) {
        input.focus();
        input.select();
        status.textContent = button.dataset.copyError;
      } finally {
        button.disabled = false;
      }
    });
  });
  const themes = new Set(['standard', 'modern', 'simple', 'dark', 'oled']);
  const frames = [...document.querySelectorAll('[data-news-frame]')];
  function sendTheme(frame) {
    frame.contentWindow?.postMessage({type: 'dnd-news-theme', theme: document.documentElement.dataset.theme}, location.origin);
  }
  if (frames.length) {
    frames.forEach(frame => {
      const widget = frame.closest('[data-news-widget]');
      const failed = () => {
        clearTimeout(frame.newsLoadTimer);
        widget.classList.add('is-failed');
        widget.querySelector('.news-widget-fallback span').hidden = true;
        widget.querySelectorAll('.news-widget-fallback button, .news-widget-fallback a').forEach(x => x.hidden = false);
      };
      const watchLoad = () => {
        clearTimeout(frame.newsLoadTimer);
        frame.newsLoadTimer = setTimeout(() => { if (!widget.classList.contains('is-ready')) failed(); }, 12000);
      };
      const visible = new IntersectionObserver(entries => {
        if (entries.some(entry => entry.isIntersecting)) { watchLoad(); visible.disconnect(); }
      });
      visible.observe(frame);
      frame.addEventListener('load', () => {
        try { if (!frame.contentDocument?.querySelector('#news-social')) failed(); else sendTheme(frame); } catch (_) { failed(); }
      });
      frame.addEventListener('error', failed);
      widget.querySelector('[data-news-retry]').addEventListener('click', () => {
        widget.classList.remove('is-failed', 'is-ready');
        widget.querySelector('.news-widget-fallback span').hidden = false;
        watchLoad();
        frame.src = frame.src;
      });
    });
    window.addEventListener('message', event => {
      if (event.origin !== location.origin || event.data?.type !== 'dnd-news-height') return;
      const frame = frames.find(x => x.contentWindow === event.source);
      if (!frame || !Number.isFinite(event.data.height)) return;
      clearTimeout(frame.newsLoadTimer);
      const compact = frame.closest('[data-news-widget]').classList.contains('news-widget-compact');
      frame.classList.toggle('is-expanded', compact && event.data.expanded === true);
      frame.style.height = `${Math.max(compact ? 44 : 100, Math.min(16000, event.data.height))}px`;
      frame.closest('[data-news-widget]').classList.remove('is-failed');
      frame.closest('[data-news-widget]').classList.add('is-ready');
      sendTheme(frame);
    });
    new MutationObserver(() => frames.forEach(sendTheme)).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
  }
  if (!document.getElementById('news-social')) return;
  let storedTheme;
  try { storedTheme = localStorage.getItem('dnd_theme_v2'); } catch (_) { /* Use the default palette. */ }
  document.documentElement.dataset.theme = themes.has(storedTheme) ? storedTheme : 'standard';
  const reportHeight = () => {
    if (window.parent !== window) window.parent.postMessage({type: 'dnd-news-height', height: Math.ceil(document.body.getBoundingClientRect().height), expanded: !!document.querySelector('.news-social-compact .news-reaction-picker[open]')}, location.origin);
  };
  window.addEventListener('message', event => {
    if (event.origin === location.origin && event.source === window.parent && event.data?.type === 'dnd-news-theme' && themes.has(event.data.theme)) {
      document.documentElement.dataset.theme = event.data.theme;
    }
  });
  new ResizeObserver(reportHeight).observe(document.body);
  document.addEventListener('toggle', reportHeight, true);
  window.addEventListener('load', reportHeight);
  reportHeight();
  let busy = false;
  let panelReceivedAt = performance.now();
  async function replacePanel(url, options, source) {
    if (busy) return;
    busy = true;
    const panel = document.getElementById('news-social');
    const errorBox = panel.querySelector('.news-social-error');
    const status = panel.querySelector('.news-social-status');
    const focusKey = source?.querySelector('[name="reaction"]')?.value;
    const action = source?.querySelector('[name="action"]')?.value;
    const drafts = [...panel.querySelectorAll('textarea')].map(x => [x.id, x.value]);
    const buttons = [...panel.querySelectorAll('button')];
    buttons.forEach(x => x.disabled = true);
    panel.setAttribute('aria-busy', 'true');
    status.textContent = panel.dataset.loading;
    errorBox.hidden = true;
    try {
      // phpBB rejects tokens submitted in their creation second. Preserve that check.
      if (options.method === 'POST') {
        await new Promise(resolve => setTimeout(resolve, Math.max(0, 1100 - (performance.now() - panelReceivedAt))));
      }
      const response = await fetch(url, {...options, credentials: 'same-origin', headers: {'X-Requested-With': 'XMLHttpRequest'}});
      const html = await response.text();
      const parsed = new DOMParser().parseFromString(html, 'text/html');
      const next = parsed.getElementById('news-social');
      if (!response.ok) {
        const message = next?.querySelector('.news-error-message')?.textContent?.trim();
        throw new Error(message || panel.dataset.networkError);
      }
      if (!next || next.dataset.newsId !== panel.dataset.newsId) throw new Error(panel.dataset.networkError);
      next.querySelectorAll('noscript, script').forEach(x => x.remove());
      panel.replaceWith(next);
      panelReceivedAt = performance.now();
      drafts.forEach(([id, value]) => {
        if (action === 'comment' && id === 'news-comment-message') return;
        const textarea = next.querySelector(`#${CSS.escape(id)}`);
        if (textarea) textarea.value = value;
      });
      if (action === 'comment') next.querySelector('textarea')?.focus({preventScroll: true});
      else if (focusKey !== undefined) next.querySelector('.news-reaction-picker summary')?.focus({preventScroll: true});
      reportHeight();
    } catch (error) {
      errorBox.querySelector('.news-error-message').textContent = error.message || panel.dataset.networkError;
      errorBox.hidden = false;
      status.textContent = '';
      // Keep the current counts, comments and draft until the server confirms a save.
    } finally {
      buttons.forEach(x => x.disabled = false);
      panel.removeAttribute('aria-busy');
      busy = false;
    }
  }
  document.addEventListener('submit', event => {
    const form = event.target.closest('[data-news-form]');
    if (!form) return;
    event.preventDefault();
    const panel = document.getElementById('news-social');
    if (form.hasAttribute('data-delete') && !confirm(panel.dataset.deleteConfirm)) return;
    const data = new FormData(form);
    data.set('comments_open', panel.querySelector('.news-comments-toggle')?.getAttribute('aria-expanded') === 'true' ? '1' : '0');
    replacePanel(form.getAttribute('action'), {method: 'POST', body: data}, form);
  });
  document.addEventListener('click', event => {
    if (event.target.closest('[data-news-reload]')) {
      const panel = document.getElementById('news-social');
      const url = new URL(panel.querySelector('form')?.getAttribute('action') || location.href, location.href);
      if (panel.querySelector('#news-comments')?.hidden === false) url.searchParams.set('comments', '1');
      replacePanel(url.href, {}, null);
    }
    const toggle = event.target.closest('.news-comments-toggle');
    if (toggle) {
      const expanded = toggle.getAttribute('aria-expanded') === 'true';
      toggle.setAttribute('aria-expanded', expanded ? 'false' : 'true');
      document.getElementById('news-comments').hidden = expanded;
      if (!expanded) document.querySelector('.news-comment-compose textarea')?.focus({preventScroll: true});
    }
    const page = event.target.closest('[data-news-page]');
    if (page) { event.preventDefault(); replacePanel(page.href, {}, null); }
  });
})();
