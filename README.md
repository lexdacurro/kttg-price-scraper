# Kirk The TV Guy Product Sync

**Author:** Alexe Dacurro (disenyo.studio)

This tool keeps the Kirk The TV Guy shop up to date. It does three jobs:

1. **Collects** products from the 21st Century Distributing dealer account.
2. **Sends** them to the website in Webflow.
3. **Shrinks** the product photos so the shop loads faster.

Nothing changes on the website unless you add `--apply` to a command. Without it, you only see a preview.

## Setting up (one time only)

1. Install **Python** from python.org. On Windows, tick **"Add Python to PATH"** while installing.
2. Open this folder, right-click an empty area and choose **Open in Terminal**.
3. Copy and paste these two lines, one at a time:

   ```
   pip install -r requirements.txt
   python -m playwright install chromium
   ```

4. Make a copy of the file `.env.example` and name the copy `.env`. Open it in Notepad and fill in:
   - your 21st Century email and password
   - your Webflow token (the key that lets this tool update the website)

**Getting the Webflow token:** in Webflow, go to **Site settings > Apps & integrations > API access > Generate API token**. Set **Assets, CMS, Ecommerce** and **Sites** to **Read and write**, then copy the token into `.env`.

## Updating the shop

Open the terminal in this folder, then follow these steps in order.

**Step 1. Collect the TVs**

```
python kirk_sync.py scrape
```

**Step 2. Collect the accessories** (Sonos, Sanus, Denon, Ring, Lutron and others)

```
python kirk_sync.py scrape --accessories
```

Always do this after Step 1, because Step 1 starts a fresh list.

**Step 3. Preview what will change**

```
python kirk_sync.py push --target cms
```

**Step 4. Send the products to the website**

```
python kirk_sync.py push --target cms --apply
```

**Step 5. Shrink the photos**

```
python kirk_sync.py optimize-images --apply
```

This can take 20 to 30 minutes. Do it every time after Step 4, because Step 4 sends the full-size main photos again.

**Step 6. Review and publish**

New products arrive as **drafts**, so customers can't see them yet. In Webflow, open **CMS > Catalog Products**, check them, then publish the site.

## Handy extras

Add these to the end of a command:

| Add this | To the command | What it does |
|---|---|---|
| `--limit 5` | any step | Tries just a few products first |
| `--brands Sony LG` | `scrape` or `push` | Only does the brands you name |
| `--update-prices` | `push` | Also updates prices already on the website |
| `--keep-names` | `push` | Keeps product names you changed by hand |

## Showing or hiding prices

Open `.env` and find `SHOW_PRICES`:

- `SHOW_PRICES=on` shows prices on the website.
- `SHOW_PRICES=off` shows "Contact us for pricing" instead.

Save the file, then do Step 4 again and publish.

## Adding your own photos

Put photos in the `photos` folder, sorted by brand and TV series. For example, photos for every size of the Samsung S90F go in `photos/Samsung/S90F`. The next time you do Step 4, they're added to that TV. If the TV already has extra photos on the website, add `--refresh-photos` to the Step 4 command to replace them.

The file `data/photos_needed.csv` lists the TVs that still have only one photo.

## Keep these private

- **`.env`** has your password and your Webflow token.
- **The `auth` folder** keeps you signed in to 21st Century.
- **`data/products.csv`** shows your dealer cost.

Don't email or share this folder with those inside.

## If something goes wrong

| What you see | What to do |
|---|---|
| "the following arguments are required: cmd" | A word is missing after `kirk_sync.py`, such as `scrape` or `push`. |
| "missing scopes" or "can't upload files" | The Webflow token is missing a permission. Make a new one (see "Getting the Webflow token"). |
| It can't sign in to 21st Century | Check the email and password in `.env`, or run `python kirk_sync.py login --manual` to sign in yourself. |
| It ran, but the website didn't change | Check that you added `--apply`, then publish in Webflow. |
| A brand has no products | 21st Century may not carry it for your account. Ask your rep. |

Every option and setting is explained in **ADVANCED.md**.
