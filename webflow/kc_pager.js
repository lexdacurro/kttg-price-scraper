(function () {
  var D = document, PER = 24, page = 1, grid, items, nav;
  function shown() { return items().filter(function (e) { return e.style.display !== 'none'; }); }
  function render(keep) {
    var list = shown(), pages = Math.max(1, Math.ceil(list.length / PER));
    if (!keep) page = 1;
    page = Math.min(page, pages);
    items().forEach(function (e) { e.classList.add('kcp-off'); });
    list.slice((page - 1) * PER, page * PER).forEach(function (e) { e.classList.remove('kcp-off'); });
    var b = [], i, from = Math.max(1, page - 2), to = Math.min(pages, from + 4);
    from = Math.max(1, to - 4);
    b.push('<button type="button" data-p="' + (page - 1) + '"' + (page < 2 ? ' disabled' : '') + '>‹ Prev</button>');
    for (i = from; i <= to; i++) b.push('<button type="button" data-p="' + i + '"' + (i === page ? ' class="is-on" aria-current="page"' : '') + '>' + i + '</button>');
    b.push('<button type="button" data-p="' + (page + 1) + '"' + (page >= pages ? ' disabled' : '') + '>Next ›</button>');
    nav.innerHTML = list.length > PER ? b.join('') + '<span>Showing ' + ((page - 1) * PER + 1) + '–' + Math.min(page * PER, list.length) + ' of ' + list.length + '</span>' : '';
  }
  function start() {
    var f = D.querySelector('[data-shop-item]');
    if (!f) return;
    grid = f.parentElement;
    items = function () { return [].slice.call(grid.children).filter(function (e) { return e.hasAttribute('data-shop-item'); }); };
    nav = D.createElement('nav'); nav.className = 'kcp'; nav.setAttribute('aria-label', 'Product pages');
    grid.insertAdjacentElement('afterend', nav);
    nav.addEventListener('click', function (e) {
      var t = e.target.closest('[data-p]'); if (!t || t.disabled) return;
      page = +t.dataset.p; render(1);
      grid.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    var p = D.querySelector('.shop-refine'), s = D.querySelector('select[data-sort]');
    if (p) { p.addEventListener('change', function () { setTimeout(render, 0); }); p.addEventListener('click', function (e) { if (e.target.closest('[data-filter-clear]')) setTimeout(render, 0); }); }
    if (s) s.addEventListener('change', function () { setTimeout(render, 0); });
    render();
  }
  /* wait until the Shop's filters and sort have started (they mark each card with data-orig-index) */
  var n = 0, w = setInterval(function () {
    var f = D.querySelector('[data-shop-item]');
    if ((f && f.dataset.origIndex !== undefined) || ++n > 100) { clearInterval(w); if (f) start(); }
  }, 200);
})();
