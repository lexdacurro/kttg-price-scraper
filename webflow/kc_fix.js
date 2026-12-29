(function () {
  var KC = window.KC, D = document, st = D.createElement('style');
  /* 1) Hide "ghost" Webflow cart lines whose product no longer exists (empty name)
     2) Catalog product pages: show the photo gallery on phones/tablets, above the details */
  st.textContent = '.w-commerce-commercecartitem:has(.w-commerce-commercecartproductname.w-dyn-bind-empty){display:none!important}' +
    '@media (max-width:991px){[data-kc-page] .image-gallery-column{display:flex!important;flex-direction:column;width:100%;order:-1}}';
  D.head.appendChild(st);
  /* Ghost lines don't count toward the cart badge */
  KC.wfCount = function () {
    var l = KC.$('.w-commerce-commercecartlist');
    return l ? KC.$$('.w-commerce-commercecartitem', l).reduce(function (s, it) {
      var n = KC.$('.w-commerce-commercecartproductname', it), q = KC.$('.w-commerce-commercecartquantity', it);
      return n && n.textContent.trim() ? s + (q ? parseInt(q.value, 10) || 0 : 0) : s;
    }, 0) : 0;
  };
  /* Store product pages: the sticky top "Add to Cart" presses the real Add to Cart button */
  D.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-kc-proxy-add]'); if (!b) return;
    e.preventDefault();
    var real = KC.$('form.w-commerce-commerceaddtocartform [type=submit]');
    if (real) real.click();
  });
})();
