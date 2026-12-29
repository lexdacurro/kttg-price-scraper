(function () {
  var KC = window.KC, $ = KC.$, $$ = KC.$$, D = document;
  D.addEventListener('click', function (e) {
    var t = e.target;
    var a = t.closest('[data-kc-add]');
    if (a) { e.preventDefault(); KC.add(KC.readItem(a)); return; }
    var st = t.closest('[data-kc-step]');
    if (st) { var q = $('[data-kc-qty]', st.parentElement); if (q) q.textContent = Math.max(1, (parseInt(q.textContent, 10) || 1) + (+st.dataset.kcStep)); return; }
    var go = t.closest('[data-kc-go]');
    if (go) { var it = go.closest('[data-kc-tv]'); if (it && it.dataset.slug) location.href = '/products/' + it.dataset.slug; return; }
    var row = t.closest('.kct-row');
    if (row) {
      var s = row.dataset.slug, d = t.closest('[data-kc-d]');
      if (t.closest('[data-kc-rm]')) { e.preventDefault(); KirkCatalogCart.remove(s); }
      else if (d) { e.preventDefault(); var c = KC.get().filter(function (i) { return i.slug === s; })[0]; if (c) KirkCatalogCart.setQty(s, c.qty + (+d.dataset.kcD)); }
    }
  });
  D.addEventListener('keydown', function (e) {
    if ((e.key === 'Enter' || e.key === ' ') && e.target.closest && e.target.closest('[data-kc-add],[data-kc-step],[data-kc-go]')) { e.preventDefault(); e.target.click(); }
  });
  window.addEventListener('storage', function (e) { if (e.key === 'kcCart') KC.paint(); });
})();
