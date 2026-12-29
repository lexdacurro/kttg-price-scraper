() => {
  // Author: Alexe Dacurro 
  const txt = (e) => (e ? e.textContent.replace(/\s+/g, ' ').trim() : '');
  const out = [];
  const seen = new Set();
  document.querySelectorAll('a[href*="itemsearch="]').forEach((a) => {
    const code = new URL(a.href, location.href).searchParams.get('itemsearch');
    if (!code || seen.has(code)) return;
    let card = a;
    for (let i = 0; i < 8 && card && !card.querySelector('.productDescription'); i++) card = card.parentElement;
    if (!card) return;
    seen.add(code);
    const descs = [...card.querySelectorAll('.productDescription')].map(txt);
    const title = descs[0] || '';
    const model = (descs.find((d) => /^Model:/i.test(d)) || '').replace(/^Model:\s*/i, '');
    const logo = [...card.querySelectorAll('img')].map((i) => i.getAttribute('src') || '').find((s) => /logos\//.test(s)) || '';
    const thumb = [...card.querySelectorAll('img')].map((i) => i.getAttribute('src') || '').find((s) => /wce\//.test(s)) || '';
    const stock = {};
    card.querySelectorAll('tr').forEach((tr) => {
      const loc = txt(tr.querySelector('.location')).replace(/:$/, '');
      const qty = txt(tr.querySelector('.inventoryNumber'));
      if (loc) stock[loc] = qty;
    });
    const status = txt(card.querySelector('.inStock, .outOfStock, .specialOrder')) ||
      (card.textContent.match(/IN STOCK|OUT OF STOCK|Special Order|Backorder[^\n]*/i) || [''])[0];
    const prices = (card.textContent.match(/\$\s?[\d,]+(?:\.\d{2})?/g) || []).map((p) => p.replace(/\s/g, ''));
    out.push({ code, title, model, logo, thumb, status: status.trim(), stock, list_prices: prices });
  });
  const showing = [...document.querySelectorAll('*')].find((e) => e.children.length === 0 && /Showing Items/i.test(e.textContent));
  const m = showing ? showing.textContent.match(/Showing Items\s+(\d+)\s+to\s+(\d+)\s+of\s+(\d+)/i) : null;
  const pages = [...document.querySelectorAll('.paginationButton[data-page]')].map((b) => +b.getAttribute('data-page'));
  return { items: out, from: m ? +m[1] : null, to: m ? +m[2] : null, total: m ? +m[3] : null, maxPage: pages.length ? Math.max(...pages) : 1 };
}
