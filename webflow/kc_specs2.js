(function () {
  var D = document;
  function el(tag, cls, txt) { var e = D.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function run() {
    var page = D.querySelector('[data-kc-page]'), pane = D.querySelector('[data-kc-specs]');
    if (!page || !pane) return;
    var groups = window.KCSpecGroups || [];
    var tab = D.querySelector('[data-tab="specs"]');
    if (!groups.length) { if (tab) tab.style.display = 'none'; pane.style.display = 'none'; return; }
    var sz = (window.KC && KC.sizes) ? KC.sizes(page) : [];
    if (sz.length > 1) {
      var big = sz[sz.length - 1], sub = pane.querySelector('.spec-subtitle');
      if (sub) sub.textContent = 'Covers every size in this series (' + sz.map(function (x) { return x.size + '"'; }).join(', ') + '). Where a value changes by size, each size is listed.';
    }
    groups.forEach(function (gr, i) {
      var w = el('div'); w.setAttribute('data-spec-group', 'true'); if (i === 0) w.classList.add('is-open');
      var h = el('div', 'spec-acc-head'); h.setAttribute('role', 'button'); h.setAttribute('tabindex', '0'); h.setAttribute('aria-expanded', String(i === 0));
      h.appendChild(el('div', '', gr.name));
      h.insertAdjacentHTML('beforeend', '<svg class="spec-chev" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1e1e21" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>');
      var b = el('div', 'spec-acc-body');
      gr.rows.forEach(function (r) {
        var rw = el('div', 'spec-row');
        if (r[0] == null) { var v = el('div', 'spec-value', r[1]); v.style.gridColumn = '1 / -1'; v.style.fontWeight = '400'; rw.appendChild(v); }
        else if (r[1] == null) { var l = el('div', 'spec-label', r[0]); l.style.gridColumn = '1 / -1'; l.style.fontWeight = '600'; l.style.color = '#1e1e21'; rw.appendChild(l); }
        else { rw.appendChild(el('div', 'spec-label', r[0])); rw.appendChild(el('div', 'spec-value', r[1])); }
        b.appendChild(rw);
      });
      w.appendChild(h); w.appendChild(b); pane.appendChild(w);
    });
  }
  D.readyState === 'loading' ? D.addEventListener('DOMContentLoaded', run) : run();
})();
