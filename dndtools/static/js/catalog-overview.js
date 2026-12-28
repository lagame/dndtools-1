(() => {
  'use strict';
  const element = document.getElementById('catalog-overview-data');
  const svg = document.getElementById('catalog-history-chart');
  if (!element || !svg) return;
  let data;
  try { data = JSON.parse(element.textContent); } catch (_) { return; }
  const pt = document.documentElement.lang.toLowerCase().startsWith('pt');
  const locale = pt ? 'pt-BR' : 'en-US';
  const number = new Intl.NumberFormat(locale);
  const shortNumber = new Intl.NumberFormat(locale, { notation: 'compact', maximumFractionDigits: 1 });
  const dateFormat = new Intl.DateTimeFormat(locale, { day: '2-digit', month: 'short', timeZone: 'America/Sao_Paulo' });
  const fullDate = new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeZone: 'America/Sao_Paulo' });
  const time = (row) => new Date(row.date + 'T12:00:00-03:00').getTime();
  const parts = new Intl.DateTimeFormat('en', { year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'America/Sao_Paulo' }).formatToParts(new Date(data.observed_at));
  const datePart = (type) => parts.find(p => p.type === type).value;
  const today = `${datePart('year')}-${datePart('month')}-${datePart('day')}`;
  const byDate = new Map((data.history || []).map(row => [row.date, row]));
  byDate.set(today, { date: today, total: data.total, portuguese: data.portuguese, current: true });
  const history = [...byDate.values()].sort((a, b) => a.date.localeCompare(b.date));
  const ns = 'http://www.w3.org/2000/svg';
  const add = (tag, attrs, text) => {
    const node = document.createElementNS(ns, tag);
    Object.entries(attrs || {}).forEach(([key, value]) => node.setAttribute(key, String(value)));
    if (text !== undefined) node.textContent = text;
    svg.appendChild(node);
    return node;
  };
  const readout = document.getElementById('catalog-chart-readout');
  const caption = document.getElementById('catalog-chart-caption');
  const show = (row) => {
    readout.textContent = `${fullDate.format(new Date(time(row)))}${row.current ? (pt ? ' · agora' : ' · now') : ''}: ${number.format(row.total)} ${pt ? 'registros' : 'entries'} · ${number.format(row.portuguese)} ${pt ? 'com conteúdo em português' : 'with Portuguese content'}.`;
  };
  function draw(period) {
    const end = time(history[history.length - 1]);
    const rows = period === 'all' ? history : history.filter(row => time(row) >= end - (Number(period) - 1) * 86400000);
    svg.querySelectorAll(':scope > :not(title):not(desc)').forEach(node => node.remove());
    const left = 52, right = 570, top = 20, bottom = 200;
    const max = Math.max(1, ...rows.map(row => row.total));
    const topValue = Math.ceil(max / 4) * 4;
    const first = time(rows[0]);
    const x = row => rows.length === 1 ? (left + right) / 2 : left + (time(row) - first) / (end - first || 1) * (right - left);
    const y = value => bottom - value / topValue * (bottom - top);
    for (let i = 0; i <= 4; i += 1) {
      const value = topValue * i / 4;
      add('line', { x1: left, x2: right, y1: y(value), y2: y(value), class: 'chart-grid' });
      add('text', { x: left - 9, y: y(value) + 4, 'text-anchor': 'end' }, shortNumber.format(value));
    }
    ['total', 'portuguese'].forEach(key => {
      if (rows.length > 1) add('polyline', { points: rows.map(row => `${x(row)},${y(row[key])}`).join(' '), class: key === 'total' ? 'chart-total' : 'chart-portuguese' });
      rows.forEach(row => {
        const label = `${fullDate.format(new Date(time(row)))}: ${number.format(row.total)} / ${number.format(row.portuguese)} PT-BR`;
        const point = add('circle', { cx: x(row), cy: y(row[key]), r: rows.length > 60 ? 2.5 : 4.5,
          fill: key === 'total' ? 'var(--co-purple)' : 'var(--co-teal)', class: 'catalog-chart-point',
          tabindex: rows.length > 90 && row !== rows[rows.length - 1] ? '-1' : '0', role: 'img', 'aria-label': label });
        ['mouseenter', 'focus', 'click'].forEach(event => point.addEventListener(event, () => show(row)));
      });
    });
    const labels = rows.length === 1 ? rows : [rows[0], rows[Math.floor(rows.length / 2)], rows[rows.length - 1]];
    [...new Set(labels)].forEach(row => add('text', { x: x(row), y: bottom + 25, 'text-anchor': 'middle' }, dateFormat.format(new Date(time(row)))));
    if (rows.length === 1) {
      caption.textContent = pt ? 'Primeira medição disponível. A evolução aparecerá com as próximas coletas; não estimamos datas anteriores.' : 'First available observation. Progress will appear with future measurements; earlier dates are not estimated.';
    } else {
      const delta = rows[rows.length - 1].portuguese - rows[0].portuguese;
      caption.textContent = pt
        ? `${delta >= 0 ? '+' : ''}${number.format(delta)} registros com conteúdo em português desde ${dateFormat.format(new Date(first))}. Cada ponto representa uma coleta real.`
        : `${delta >= 0 ? '+' : ''}${number.format(delta)} entries with Portuguese content since ${dateFormat.format(new Date(first))}. Each point is an actual observation.`;
    }
    show(rows[rows.length - 1]);
    const table = document.getElementById('catalog-history-rows');
    table.replaceChildren();
    rows.slice().reverse().forEach(row => {
      const tr = document.createElement('tr');
      [fullDate.format(new Date(time(row))), number.format(row.total), number.format(row.portuguese)].forEach((value, i) => {
        const cell = document.createElement(i === 0 ? 'th' : 'td');
        if (i === 0) cell.scope = 'row';
        cell.textContent = value;
        tr.appendChild(cell);
      });
      table.appendChild(tr);
    });
  }
  document.querySelectorAll('[data-catalog-period]').forEach(button => button.addEventListener('click', () => {
    document.querySelectorAll('[data-catalog-period]').forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    draw(button.dataset.catalogPeriod);
  }));
  draw('30');
})();
