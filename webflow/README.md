# Website code for the TV Catalog (reference copy)

These files are already installed on the Webflow site. Keep them for reference or future edits.

- kc_*.js: the catalog cart (Add to Cart, cart drawer, TV page gallery). Each is registered in Webflow as a
  small site script and loaded by KirkCatalogLoader (Site settings > Custom code shows only the loader).
- kc_shop.js: puts catalog TVs into the Shop grid before the filters and sort start. Loaded at the top of the
  Shop page's head code.
- order-flow.js: the Confirm Order and Checkout page code (readable version; the pages hold a minified copy).
