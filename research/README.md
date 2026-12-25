# The research record

Everything the site says about a plant comes from this folder. AI agents did the reading, the scoring and the checking, under rules that were written first. No botanist, food scientist or food lawyer has reviewed the result. The quotes and links are here so that you do not have to take our word for anything.

## What is here

| Path | What it holds |
| --- | --- |
| `PROTOCOL.md` | The rules: evidence grades, the US food-use gate, score anchors, weights, tie-breaks. Fixed on 2026-12-25, before the first plant record was finished. Later clarifications are marked and dated. |
| `RATING.md` | What the blind raters were given. |
| `plants/*.json` | One record per plant. Every statement lists claims. Every claim holds a verbatim quote, its place in the source, and the source. |
| `serving/*.json` | Which measured rows feed one serving of each product, with every density or moisture conversion written out. |
| `reviews/*.json` | What an independent skeptic found wrong, overstated or missing in each record, and what changed. |
| `ratings-raw.json`, `ratings.json` | Both blind readers, the third reader, and the merged scores. |
| `baseline.json` | The published ranking and robustness counts, frozen. |
| `redteam.json` | Objections raised against the five after the ranking, with our answers. |
| `market.json` | How many US packaged foods name each plant, from 466,727 barcodes. |
| `library.json`, `relinks.json` | One citation per source, and the few links we had to correct by hand. |
| `color.json` | Published color readings of butterfly pea against acidity. |
| `shapes.json`, `teases.json`, `first-sheets.json` | Links to molecule drawings, one-line card text, and the earliest pressed specimen found for each plant. |

## Check it yourself

You need Node 24 and Python 3.11 or later. The first four commands work offline. The rest open the sources again, so they need the internet and take a while.

```sh
node research/tools/validate.mjs             # structure, length limits, every claim resolves
node research/tools/prose.mjs                # every number in our sentences exists in a cited quote
node research/tools/compile.mjs --check      # the app's data matches this folder
node research/tools/baseline.mjs --show      # recompute the ranking

export LIT_CACHE=/some/folder                # pages and papers are cached here
python3 research/tools/audit.py --all        # string-match every quote against its source
python3 research/tools/links.py              # open every link the site shows
python3 research/tools/library.py            # citations, and a retraction and correction check
python3 research/tools/searches.py           # rerun the logged literature searches
```

A quote passes only if the same words, in the same order, occur in the source text. Letter case, spacing and the style of dashes and quote marks are ignored. Nothing else is. For a table cell, the row label and the values must appear in one row.

## Rebuild the bulk data

Only the label counts, the USDA nutrient values and the native ranges need this. Point `LIT_BULK` at a folder that holds:

- `branded/`, `sr/`, `foundation/`, `survey/`: the CSV downloads from [USDA FoodData Central](https://fdc.nal.usda.gov/download-datasets) (Branded 2026-10-29, SR Legacy 2018-04, Foundation 2026-10-29, FNDDS 2024-10-31).
- `wcvp/`: [World Checklist of Vascular Plants](https://sftp.kew.org/pub/data-repositories/WCVP/wcvp.zip), Royal Botanic Gardens, Kew, CC BY 3.0.
- `fdc.duckdb`, made with DuckDB:

```sql
create table b as
select b.fdc_id, b.gtin_upc, b.brand_owner, b.brand_name, lower(b.ingredients) as ing,
       b.branded_food_category as cat, b.modified_date, b.available_date, b.market_country,
       b.discontinued_date, f.description
from read_csv('branded/branded_food.csv', header = true, all_varchar = true, ignore_errors = true) b
left join read_csv('branded/food.csv', header = true, all_varchar = true, ignore_errors = true) f using (fdc_id);
```

Then `python3 research/tools/market.py` rewrites `market.json`. One barcode counts once, however many versions it has.

## Known limits

- **Who read it.** Agents wrote, challenged and rated the records. They can share blind spots. A specialist should read any finalist before money is spent.
- **What we could not open.** Papers behind a paywall were read as abstracts and graded C at best. FDA letters that exist only as scans or drafts are marked as unread.
- **Search logs.** The records list the searches behind each "nobody has tested this". The five searches that support a claim of no human evidence reproduce exactly. Of the other logged searches that can be rerun, many were written from memory in slightly different words and return a different count. Treat those logs as a description of where we looked, not as an exact query history.
- **Food use.** The gate is our reading of public US documents. A supplier may hold a private safety determination that nobody can look up.
- **Labels.** Many labels say only "natural flavor" or "vegetable juice (color)". A low count is a floor.
- **Blind rating.** Names and places were hidden, but an expert could still recognize some plants from their chemistry.
