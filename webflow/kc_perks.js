(function () {
  var D = document, U = 'https://cdn.prod.website-files.com/6ad3e12093de629792cd4c93/';
  /* Default guarantee perks (same as the Shop page). A product's own Perk 1-4 fields win when filled. */
  var P = [
    ['6ae64eddc515c98bc56a4990_tv_blue.png', 'Pro installation', 'Mounting, wiring and setup'],
    ['6ae64f761ec8070a64f7c291_warranty-blue.png', 'Warranty support', 'Help with what you buy here'],
    ['6ae64f74d3a8fbe029933cfe_money-blue.png', 'Upfront pricing', 'No surprise add-ons'],
    ['6ae64f0f11f1a87357d244ea_verified-blue.png', 'Local & trusted', 'A real person you can call']
  ];
  /* Gallery: keep the main photo the same size for every image */
  var st = D.createElement('style');
  st.textContent = '[data-kc-page] .main-product-image{width:100%!important;height:auto!important;max-height:none!important;aspect-ratio:4/3;object-fit:contain!important;object-position:center;background:#fff}';
  D.head.appendChild(st);
  function empty(e) { return !e || !e.textContent.trim() || e.classList.contains('w-dyn-bind-empty'); }
  function run() {
    var box = D.querySelector('[data-kc-perks]'); if (!box) return;
    var cs = [].slice.call(box.querySelectorAll('.perk-container')), custom = cs.some(function (c) { return !empty(c.querySelector('.perk-title')); });
    cs.forEach(function (c, i) {
      var t = c.querySelector('.perk-title'), d = c.querySelector('.perk-description'), im = c.querySelector('img'), p = P[i];
      if (custom) { if (empty(t)) c.style.display = 'none'; return; }
      if (!p) { c.style.display = 'none'; return; }
      t.textContent = p[1]; t.classList.remove('w-dyn-bind-empty');
      if (d) { d.textContent = p[2]; d.classList.remove('w-dyn-bind-empty'); }
      if (im) { im.src = U + p[0]; im.removeAttribute('srcset'); im.alt = ''; im.classList.remove('w-dyn-bind-empty'); }
    });
  }
  D.readyState === 'loading' ? D.addEventListener('DOMContentLoaded', run) : run();
})();
