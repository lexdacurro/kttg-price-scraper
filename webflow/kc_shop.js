(function(){var D=document,A=D.addEventListener.bind(D),W=[],done=0,L='[data-kc-list="tv"]',H=D.documentElement,S=D.createElement('style');
S.textContent='.kc-cat [data-shop-item]:not([data-kc-tv]){display:none!important}';D.head.appendChild(S);H.classList.add('kc-cat');
D.addEventListener=function(t,f,o){if(t==='DOMContentLoaded'&&!done&&typeof f=='function'&&/shop|data-price|slide-slug|data-sort/i.test(String(f))){W.push(f);return}return A(t,f,o)};
function fin(){if(done)return;done=1;D.addEventListener=A;W.forEach(function(f){try{f.call(D,new Event('DOMContentLoaded'))}catch(e){console.warn('[shop]',e)}})}
setTimeout(fin,15000);
function its(r){var w=r.querySelector(L);return w?[].slice.call(w.querySelectorAll('.w-dyn-items > .w-dyn-item')):[]}
A('DOMContentLoaded',function(){var w=D.querySelector(L),m=its(D);if(!w||!m.length){H.classList.remove('kc-cat');return fin()}
var f=D.querySelector('[data-shop-item]:not([data-kc-tv])'),own=w.querySelector('.w-dyn-items'),g=f?f.parentElement:own;
[].forEach.call(D.querySelectorAll('[data-shop-item]:not([data-kc-tv])'),function(e){e.remove()});
function mv(els){els.forEach(function(e){g.appendChild(D.importNode(e,true))});var K=window.KirkCatalogCart;if(K)K.prepCards(g)}
if(g!==own){mv(m);m.forEach(function(e){e.remove()});w.style.display='none'}else mv([]);
[].forEach.call(w.querySelectorAll('.w-pagination-wrapper,.w-dyn-empty'),function(e){e.style.display='none'});
var a=w.querySelector('a.w-pagination-next'),q=a&&(a.getAttribute('href').match(/[?&]([^=]+_page)=/)||[])[1];if(!q)return fin();
var p=2;(function batch(){var n=[p,p+1,p+2,p+3];p+=4;Promise.all(n.map(function(i){return fetch('?'+q+'='+i,{credentials:'same-origin'}).then(function(r){return r.text()}).then(function(h){return its(new DOMParser().parseFromString(h,'text/html'))}).catch(function(){return[]})})).then(function(r){var more=1;r.forEach(function(x){if(x.length)mv(x);if(x.length<100)more=0});more&&p<60?batch():fin()})})()})})();
