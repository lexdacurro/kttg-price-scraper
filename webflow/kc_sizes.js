(function () {
  var KC = window.KC, $ = KC.$, $$ = KC.$$, D = document;
  var css = D.createElement('style');
  css.textContent = '.size-pill.is-active{background:#1e1e21;color:#fff;border-color:#1e1e21}[data-kc-tv] .badge{cursor:pointer}[data-kc-tv] .badge.is-active{background:#224291;border-color:#224291}[data-kc-tv] .badge.is-active *{color:#fff}.kcs-list{margin:4px 0 18px}.kcs-row{display:flex!important;flex-wrap:wrap;gap:6px}.kcs-row .div-57{margin:0}';
  D.head.appendChild(css);
  KC.sizes = function (el) {
    return (el && el.dataset.kcSizes || '').split(';').map(function (x) {
      var p = x.split('|'); return { size: p[0], model: p[1] || '', sku: p[2] || '', price: KC.num(p[3]) };
    }).filter(function (s) { return s.size; });
  };
  /* Shop cards: one badge per size (the size filter reads these) */
  var prep = KC.prepCards;
  KC.prepCards = window.KirkCatalogCart.prepCards = function (root) {
    $$('[data-kc-tv][data-kc-sizes]', root).forEach(function (card) {
      var s = KC.sizes(card), b = $('.badge', card);
      if (card.dataset.kcSz || !s.length || !b) return;
      card.dataset.kcSz = '1';
      var cell = b.closest('.div-57'), wrap = cell.parentElement; wrap.classList.add('kcs-row');
      wrap.innerHTML = s.map(function (x) {
        return '<div class="div-57"><div class="badge" role="button" tabindex="0" data-kc-pick="' + x.size + '"><div class="badge-text">' + x.size + '"</div></div></div>';
      }).join('');
      var t = $('.text-block-11', card); if (t) card.dataset.kcBase = t.textContent.trim();
    });
    prep(root);
  };
})();
