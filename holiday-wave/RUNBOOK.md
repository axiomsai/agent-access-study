# Agent Access Study, holiday wave: run-day runbook

Registration: https://osf.io/vmc36/ (public, registered 2026-11-20). Run days: Tue 2026-11-24, Fri 2026-11-27, Mon 2026-11-30. A day that cannot be run is recorded as missed and never moved.

Open Claude Code at ~/cortex and say "run agent-access holiday day N". All commands run from `private/tools/agent-access/`. The session does, in order:

1. Lock check. `shasum -a 256` each file named in `holiday-wave/LOCK.txt` and compare. Stop if any hash differs. A change after the first fetch is reported with the results and needs a dated OSF update.
2. Keys. `pilot.load_env()` reads the deep-research `.env`; all four keys must be set (Anthropic, Google, OpenAI, Perplexity).
3. Homepages and robots.txt: `.venv/bin/python pilot.py --cap 30` (writes `runs/pilot-<date>`).
4. Product pages, store batch by store batch, so each control lands within 30 minutes of that store's fetches. The six November batches:
   1. `amazon.com,temu.com,walmart.com`
   2. `ebay.com,etsy.com,homedepot.com`
   3. `cvs.com,lowes.com,target.com`
   4. `bestbuy.com,samsung.com,walgreens.com`
   5. `costco.com,shein.com,wayfair.com`
   6. `aliexpress.com,depop.com,gap.com,kroger.com,macys.com`

   For each batch: `.venv/bin/python products.py --only <batch> --cap 40`, then move `runs/products-<date>/summary.json` to `summary-bN.json` (each batch overwrites it). Then run the control for that batch before starting the next one.
5. Control, in Chrome (Browser 1, signed out of every store; check the sign-in link on the first page of each store). For each of the batch's pages: load it, run `control.js` with the javascript tool, take a screenshot with `save_to_disk`, and copy the image to `runs/control-<date>/screenshots/<domain>-p<idx>.png`. Append one line per page to `runs/control-<date>/control-transcribed.jsonl` (domain, idx, ld_price, page_price, after, alt_prices, blk, loaded_at, at). Never solve a captcha: record `blk` true and screenshot the wall. A page that is gone, redirected or out of stock is recorded as found.
6. After batch 6, join the six `summary-bN.json` files into `summary.json` (100 records, `stores.yaml` order).
7. `python3 grade.py runs/products-<date> runs/control-<date>/control-transcribed.jsonl`
8. `.venv/bin/python code_fetch.py runs/products-<date> --cap 10`. Disagreements between the coders go to Karen; her decisions go in `runs/products-<date>/rulings.csv` with a reason. Then `python3 final.py runs/products-<date>`.
9. A call lost to our own error (a bad key, our network) is re-run the same day and logged in the tally. No fetch is dropped or re-run because of its result.
10. Uncapped Anthropic arm (OSF update of 2026-11-24, exploratory, outside H1 to H4). Run it right after batch 6's controls so it lands close to the control reads: `.venv/bin/python holiday-wave/uncapped_arm.py --cap 30`, then once the registered run's `final.json` exists, `.venv/bin/python holiday-wave/uncapped_grade.py runs/uncapped-<date> runs/control-<date>/control-transcribed.jsonl`. The registered capped run is never replaced. About $11.50 a day.
11. Commit the run folders (named paths only) and append one line per arm to `runs/TALLY.md`.

After Nov 30, once every disagreement is decided: `python3 holiday-wave/holiday_compare.py` prints H1 to H4 and writes `runs/HOLIDAY-RESULTS.json`.

Spend on Nov 24: $2 homepages, $14 product pages, $0.15 coding, $11.50 uncapped arm.

Control screenshots: save at scale 0.7 or larger so the price is legible.
