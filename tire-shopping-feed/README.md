# Tire Shopping Feed

Generates a Google Shopping product feed (XML, RSS 2.0 + `g:` namespace) for
tire inventory pulled from SQL Server, so it can be picked up by Google
Merchant Center on a schedule.

## 1. Install

```bash
cd tire-shopping-feed
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

You also need the SQL Server ODBC driver installed on the machine that runs
this script (e.g. "ODBC Driver 17/18 for SQL Server").

## 2. Configure

```bash
cp .env.example .env
```

Edit `.env` with your SQL Server connection string and store info.

Edit `sql/tire_feed_query.sql` so its `SELECT` matches your actual schema.
The column aliases (`id`, `title`, `description`, `link`, `image_link`,
`price`, `currency`, `availability`, `brand`, `condition`, `gtin`, `mpn`,
`custom_label_0`, `custom_label_1`) must stay as-is — `generate_feed.py` maps
rows to Google Shopping fields by these names. `custom_label_0`/`_1` are
free-form (e.g. tire size, season) and optional.

## 3. Generate the feed

```bash
python generate_feed.py
```

Writes `feeds/tires.xml`. Rows missing a required field (id, title,
description, link, image_link, price, availability) or with an unparseable
price are skipped and logged to stderr, not silently dropped.

## 4. Host the feed

Google Merchant Center needs to fetch the feed over HTTPS, so `feeds/tires.xml`
must be served at a stable public URL (e.g. copy it to your web server after
each generation, or serve it from static hosting).

## 5. Set up Google Merchant Center (manual, one-time)

1. Create/sign in to a [Merchant Center](https://merchants.google.com/) account.
2. Verify and claim your store's website URL.
3. Go to **Products > Feeds > Add feed**.
4. Choose **Scheduled fetch**, point it at your hosted feed URL, and pick a
   fetch frequency (daily is usually enough for tire pricing/stock).
5. Google will validate the feed and report any item-level errors/warnings.

## 6. Automate regeneration

Run `generate_feed.py` on a schedule wherever it has network access to your
SQL Server, then push the output to wherever your feed URL is served from.

Linux/macOS cron example (daily at 3am):

```cron
0 3 * * * cd /path/to/tire-shopping-feed && .venv/bin/python generate_feed.py >> feed.log 2>&1
```

Windows: create a Task Scheduler task that runs
`.venv\Scripts\python.exe generate_feed.py` from this directory on the same
schedule.

Match this schedule to the "Scheduled fetch" frequency configured in Merchant
Center in step 5, so Google always pulls a fresh file.
