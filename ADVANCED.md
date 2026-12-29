# Kirk The TV Guy Product Sync: full reference

**Author:** Alexe Dacurro (disenyo.studio)

Every option and setting in detail. For everyday use, start with README.md.

Collects Samsung, TCL, Sony and LG **TVs** from your 21st Century Distributing dealer account and loads them into the Kirk The TV Guy Webflow store. It runs on your own computer.

## One-time setup

1. Install **Python 3.10 or newer** from python.org. On Windows, tick "Add Python to PATH" during install.
2. Unzip this folder somewhere easy, e.g. `Documents/kirk-scraper`.
3. Open a terminal in that folder (Windows: right-click the folder → "Open in Terminal"; Mac: Terminal, then `cd ` and drag the folder in) and run:

   ```
   pip install -r requirements.txt
   python -m playwright install chromium
   ```

   On a Mac, use `pip3` and `python3` if `pip` and `python` aren't found.
4. Copy `.env.example` to a new file named `.env` and fill in:
   - `TCD_EMAIL` and `TCD_PASSWORD`: your 21st Century dealer login
   - `WEBFLOW_TOKEN`: your Webflow API token (instructions are inside the file)

   On Windows, if the file ends up named `.env.txt`, rename it to exactly `.env`.

## Every time you run it

```
python kirk_sync.py scrape          # signs in by itself, collects products → data/products.csv
python kirk_sync.py push            # preview what would change in Webflow
python kirk_sync.py push --apply    # write the changes
```

### Signing in

With `TCD_EMAIL` and `TCD_PASSWORD` in `.env`, **scrape** signs in on its own whenever the saved session has expired. It sends them only to 21stcenturydist.com, the same way their Sign In button does.

- `python kirk_sync.py login` signs in and saves the session without scraping. It's a good first test of your login.
- `python kirk_sync.py login --manual` opens Chrome so you sign in by hand instead. Use this if your account ever asks for a code or a captcha, or if you'd rather not keep the password in `.env`.

**Keep `.env` and the `auth` folder private.** `.env` holds your password in plain text, and `auth/state.json` is a live sign-in. Don't email this folder or put it in a shared drive with those files inside. If you change your 21st Century password, update `.env`.

**scrape** searches each brand and keeps only that brand's **TVs** (21st Century item codes starting with `TVS`, minus projectors, which share that code). Mounts, soundbars, receivers, stands and other accessories are skipped. It opens every TV's page and saves:
name, model, 21st part number, stock status and per-warehouse stock, dealer cost / MAP / MSRP (signed in only), shipping weight, dimensions, photo, specs, features and overview.

**push** is a dry run unless you add `--apply`:
- New products are created as **drafts**, so nothing appears on your site until you review them in Webflow and publish.
- Products already in Webflow (matched by 21st part number or URL slug) get their text, specs and photo refreshed. Their prices and your own edits to Featured, perks and "bought together" are left alone.
- Each TV also gets a **Tech Specs** entry (see below), linked to the product so its spec table fills in.
- With prices on, products without a price are skipped (Webflow requires a price). With prices off, everything goes in at $0.
- A summary is written to `data/push_report.csv`.

## Useful options

| Command | What it does |
|---|---|
| `scrape --limit 3` | Quick test: 3 products per brand |
| `scrape --brands TCL Sony` | Only some brands |
| `scrape --images` | Also download photos to `data/images` |
| `scrape --refresh` | Re-read products already collected (otherwise they're reused from `data/raw`) |
| `scrape --headed` | Watch the browser while it works |
| `scrape --all-products` | Also collect non-TV items (mounts, soundbars, projectors…) |
| `push --only-prefix TVS` | Only TVs (21st item codes starting with TVS) |
| `push --limit 5 --apply` | Try a few products first |
| `push --apply --update-prices` | Also update prices on products already in Webflow |
| `push --apply --keep-names` | Don't rename products you've already renamed |
| `push --apply --live` | Create new products as published instead of drafts |
| `push --apply --prices off` | Send everything at $0 this run, whatever `.env` says |
| `push --apply --no-specs` | Skip Tech Specs entries this run |
| `push --target cms --apply` | Send products to Catalog Products instead of the store |
| `push --apply --refresh-photos` | Replace gallery photos already in Webflow |
| `push --apply --no-icecat` | Use only your `photos/` folders |
| `push --apply --no-photos` | Skip gallery photos this run |

## Prices

**Turning prices on or off.** Set `SHOW_PRICES` in `.env`:
- `SHOW_PRICES=off`: every product goes into Webflow at **$0** and the shop shows "Contact us for pricing" instead of a price. Products already in Webflow are set to $0 too, and products with no scraped price are still added.
- `SHOW_PRICES=on`: products get their real selling price. Anything sitting at $0 from when prices were off gets its price filled in automatically. Products that already have a price keep it unless you add `--update-prices`.

`push --prices on` or `--prices off` overrides `.env` for one run. The switch only changes what is sent to Webflow: `data/products.csv` always keeps the scraped prices.

How the price is chosen (when prices are on), set by `PRICE_SOURCE` in `.env`:
- `PRICE_SOURCE=msrp` (default): the price shown is the manufacturer's **MSRP**, exactly as 21st Century lists it, with no crossed-out "was" price. TVs with no MSRP go in at $0 and show "Contact us for pricing".
- `PRICE_SOURCE=auto`: MAP when 21st Century shows one, otherwise dealer cost × `MARKUP` (capped at MSRP, rounded to .99). MSRP then shows as a crossed-out "compare at" price.
- `MARKUP=1.30` means 30% over your cost (only used by `auto` and `markup`).

To switch products that are already in Webflow to MSRP, run `push --apply --update-prices`. This also removes any old crossed-out price.

`data/products.csv` contains your **dealer cost**. It stays on your computer and is never sent to Webflow.

## Catalog (more products than the store allows)

Your Webflow plan only fits about 120 store products. Everything can go into the **Catalog** (the "Catalog Products" collection in Webflow), a regular CMS collection with room for thousands of items. It holds every kind of product, not just TVs:

```
py kirk_sync.py push --target cms            # dry run: shows what would be added
py kirk_sync.py push --target cms --apply    # adds/updates products in Catalog Products (as drafts)
```

- **TV sizes are combined.** Every size of the same TV series (for example the 55", 65", 77", 83" and 97" LG G6) becomes one product, like the store's "Select Screen Size". Each size keeps its own model, SKU, price and Tech Specs entry (stored in the product's **Sizes** field). The product's price is the lowest size price ("from $..."). Old one-per-size catalog items are archived (not deleted) when their series product is made.
- Every scraped product is sent: TVs, soundbars, speakers, players, mounts and accessories, each in its matching Shop category. To collect non-TV products you must scrape with `--all-products`. Add `--tvs-only` to send TVs only.
- Every TV is copied into the catalog, including your store products. The Shop then shows the catalog copy and hides the store product, so nothing appears twice. The store products stay in Webflow for later. Add `--skip-store` to leave store TVs out.
- Catalog products get their own page at `/products/<model>`, show up in the Shop grid with the same filters and sort, and have an **Add to Cart** button. They go through the same cart, Confirm Order and Checkout pages as store products, and appear in the order email.
- New TVs are added as drafts. Review them in Webflow (CMS > Catalog Products), then publish. Add `--live` to skip the drafts step.
- Photos, prices, `--update-prices`, `--keep-names` and Tech Specs work the same as for the store.
- To always push to the catalog, put `PUSH_TARGET=cms` in `.env`.

Switching to full ecommerce later: the catalog fields match the store's (name, model, SKU, price, images, overview, highlights, Tech Specs), so on an ecommerce plan you can run `push --target store` for the same TVs and then delete the catalog copies.

## Photos (3–6 per TV)

Photo 1 is always the 21st Century picture. The script adds up to 5 more to the product's **More Images** gallery (set the total with `MAX_PHOTOS` in `.env`). It looks in this order:

1. **Your own folder** `photos/<Brand>/<Series>/`, e.g. `photos/Samsung/S90F/`. Put 2–5 photos in it (jpg, png or webp; they're used in file-name order, so `1.jpg`, `2.jpg`…). One folder covers every size in the series: `S90F` matches QN55S90F, QN65S90F, QN77S90F and so on. Use a full model number as the folder name (`photos/LG/OLED65C5PUA/`) to give one TV its own photos.
2. **Open Icecat**, automatically, by brand and model number. In testing it had LG and most TCL models, but not Samsung's US models, and Sony needs a paid plan. Sign up free at icecat.biz and put your username in `ICECAT_USER`.
3. Otherwise the TV keeps just its one photo and is listed in **`data/photos_needed.csv`**, with a suggested folder name for each series.

Photos already in a product's Webflow gallery are left alone (so photos you add by hand in Webflow are safe) unless you run `push --apply --refresh-photos`. Each of your photo files is uploaded to Webflow only once.

Get Samsung and Sony photos from their dealer portals or your 21st Century rep, not from retail sites like Best Buy or Amazon.

Your Webflow token needs **Assets: read and write** for photos from your folders. If you made the token before, edit it in Webflow and add that permission.

## Tech Specs

For every TV or display, **push** creates or updates one entry in your **Tech Specs** collection, named after the model number (e.g. `65QM8L`). It links that entry to the product through the product's **Features** field, the same way your existing LG specs are set up. Rerunning updates the same entry instead of making a duplicate. Links you added by hand are kept.

21st Century's spec lines are matched to your fields by their labels: screen size, resolution, refresh rate, panel, backlight, brightness, HDMI / USB / LAN / audio-out counts, Wi-Fi, OS, speakers, power, dimensions, weight, shipping size and weight, VESA, warranty, what's in the box, and more. Anything that doesn't match a field goes into **Notes**, so nothing is lost. The full spec list is also in the product's description.

Check the matching before you upload: in `data/products.csv`, the `tech_specs` column shows what was matched and `tech_specs_notes` shows what went to Notes. Each brand words its specs a little differently. If a spec you care about keeps landing in Notes, add its label to `RULES` in `techspecs.py`.

## Good to know

- Only TVs (item codes starting with `TVS`) get a category automatically. Other products are created without one; add more mappings in `CATEGORY_BY_PREFIX` near the top of `kirk_sync.py`.
- Photos and descriptions belong to the manufacturers and 21st Century. Check your dealer agreement before publishing them on your site.
- Run it a few times a week at most, and leave `DELAY` at 1.5 seconds or more, so 21st Century doesn't flag your account.
- If 21st Century redesigns its pages, the two `.js` files (which read the pages) may need updating.

## Clean product names

21st Century adds notes for dealers to some product names, like `*`, `(XXL PROGRAM MODEL)`, `(CONSTRAINED SEE 98LS03H)` and `(See Matching Mount WMN46VD)`. The sync removes these before anything goes to Webflow, so customers never see them. Every push sends the cleaned name, which also fixes products that were added before this change (unless you use `--keep-names`).

To remove another kind of note, add it to `SUPPLIER_NOTE_RX` near `clean_name` in `kirk_sync.py`.

## Accessory and AV brands

Besides TVs, the sync can collect these brands, in this order: Sonos, Eero, Sanus, Mantel Mount, Strong, Episode, Denon, Marantz, Yamaha, Sony projectors, Ring, Lutron and URC.

```
py kirk_sync.py scrape --accessories                  # all of them, added to the TVs you already collected
py kirk_sync.py scrape --accessories --brands Sonos Eero   # just some
py kirk_sync.py push --target cms                     # dry run
py kirk_sync.py push --target cms --apply             # add them to Catalog Products as drafts
```

- `--accessories` **adds** to `data/products.json` instead of replacing it, so your TVs stay. Running it again refreshes those brands.
- Use `--target cms`: these go into Catalog Products, since the store is full.
- Each brand is linked to its entry in the Brands collection, so it shows up in the Shop's Brand filter.
- **Categories:** Sanus, Mantel Mount and Strong go to **TV Mount**, Eero to **Network**, Ring to **Home Security**, Lutron and URC to **Smart Home & Control**, and Sony projectors to **Projectors**. The other brands are sorted by their 21st Century item code (speakers, audio, etc.).
- From Sony, only projectors are collected here. Sony TVs still come from the normal `scrape`.
- Only brands 21st Century carries for your account will return products. If one comes back empty, check with your rep. If a brand's names start differently on 21st Century (for example "MantelMount"), add the spelling to its `aliases` in `ACCESSORY_BRANDS` near the top of `kirk_sync.py`.

## Commercial products

21st Century uses the same `TVS` code for home TVs and business displays, so the sync recognises commercial products itself, from the name, model number and description. That covers digital signage, video walls, interactive/flip displays, Samsung QM/QH/QB/QE/QP, BE..-H, WM/WA, VM/VH and The Wall, LG UL/UH/UM, Sony Professional (FW-), and anything described as 16/7 or 24/7, MagicInfo, webOS Signage, hospitality, etc.

Those products get the **Commercial** category as their main category, and **TV** as a second one. The store copy then shows on the Commercial Products page, and the catalog copy appears under Commercial in the Shop filters. To tune what counts as commercial, edit `COMMERCIAL_NAME_RX`, `COMMERCIAL_MODEL_RX` and `COMMERCIAL_TEXT_RX` near the top of `kirk_sync.py`.

## Faster photos (optimize-images)

21st Century photos are large PNGs (often 1-1.5 MB each) but the Shop shows them at about 200px. This command shrinks
every product photo on the site to a WebP of at most 800px (usually 20-80 KB), uploads it to Webflow Assets and points
the product at it. The original photo stays in Assets, nothing is deleted.

One time, install the image library:

    pip install -r requirements.txt

Then:

    python .\kirk_sync.py optimize-images                # dry run: shows what it would do and how much it saves
    python .\kirk_sync.py optimize-images --apply --limit 5   # try it on 5 products first
    python .\kirk_sync.py optimize-images --apply        # all products (about 20-30 minutes)

Then publish the site in Webflow. Finished photos are remembered in data/optimized_images.json. A `push` sends
the original main photos again, so run `optimize-images --apply` after every push. `--catalog-only` skips the
store products. Size and quality are set at the top of images.py (MAX_PX, QUALITY).
