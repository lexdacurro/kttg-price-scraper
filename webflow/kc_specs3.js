(function () {
  var D = document;
  var st = D.createElement('style');
  st.textContent = '[data-kc-specs] .spec-acc-head{cursor:pointer;user-select:none}[data-kc-specs] .spec-chev{transition:transform .2s}[data-kc-specs] [data-spec-group].is-open .spec-chev{transform:rotate(180deg)}[data-kc-specs] [data-spec-group]:not(.is-open) .spec-acc-body{display:none}[data-kc-specs] .spec-acc-head:focus-visible{outline:2px solid #1e1e21;outline-offset:2px}@media (max-width:767px){[data-kc-specs] .spec-row{grid-template-columns:1fr 1fr!important}}';
  D.head.appendChild(st);
  function run() {
    if (!D.querySelector('[data-kc-specs]')) return;
    /* tabs */
    var tabs = [].slice.call(D.querySelectorAll('[data-tab]'));
    if (tabs.length > 1) {
      var aC = tabs[0].className, iC = tabs[1].className, aT = tabs[0].firstElementChild && tabs[0].firstElementChild.className, iT = tabs[1].firstElementChild && tabs[1].firstElementChild.className;
      var sel = function (name) {
        tabs.forEach(function (t) {
          var on = t.getAttribute('data-tab') === name; t.className = on ? aC : iC;
          if (t.firstElementChild && aT) t.firstElementChild.className = on ? aT : iT;
          t.setAttribute('aria-selected', String(on));
        });
        D.querySelectorAll('[data-pane]').forEach(function (p) { p.style.display = p.getAttribute('data-pane') === name ? '' : 'none'; });
      };
      tabs.forEach(function (t) {
        t.setAttribute('role', 'tab'); t.setAttribute('tabindex', '0');
        t.addEventListener('click', function () { sel(t.getAttribute('data-tab')); });
        t.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); sel(t.getAttribute('data-tab')); } });
      });
      sel(location.hash === '#specs' ? 'specs' : 'overview');
    }
    function acc(e) {
      var h = e.target.closest && e.target.closest('[data-kc-specs] .spec-acc-head'); if (!h) return;
      if (e.type === 'keydown') { if (e.key !== 'Enter' && e.key !== ' ') return; e.preventDefault(); }
      var gp = h.parentElement, on = !gp.classList.contains('is-open'); gp.classList.toggle('is-open', on); h.setAttribute('aria-expanded', String(on));
    }
    D.addEventListener('click', acc); D.addEventListener('keydown', acc);
  }
  D.readyState === 'loading' ? D.addEventListener('DOMContentLoaded', run) : run();
})();
