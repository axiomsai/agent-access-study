# Agent Access Study, holiday wave: Black Friday and Cyber Monday. Pre-registration draft

Status: DRAFT of 2026-11-20, written before any fetch in this wave. To be filed on OSF Registries (OSF Preregistration template) before the first fetch on Tuesday 2026-11-24. Nothing in this file is data from this wave. It reuses the method of the Agent Access Study (plan locked 2026-11-03, run Nov 5, 7 and 9, 2026, published on Product.ai Research with the full version on axioms.ai) and compares against its results.

Author: Karen Spinner, Head of Applied AI Research, Axioms.ai.

---

## 1. Study information

### Title
Agent Access Study, holiday wave: can AI fetch tools get into top US online stores and bring back the right price on Black Friday and Cyber Monday?

### Description
In November 2026 we sent four AI companies' page-reading tools to the same 100 product pages at 20 large US online stores on three days, and checked every price against an ordinary signed-out browser read within 30 minutes. Most tools were turned away by some stores, and a price brought back often did not match the store's page. Black Friday and Cyber Monday are the days shoppers are most likely to ask an AI tool for a price, and the days prices change most. This wave repeats the same method, on the same pages, with the same tools and settings, on Black Friday and Cyber Monday, and on the Tuesday before them, and compares the results with November.

### Hypotheses
Two primary hypotheses, each about the three live fetch tools pooled (Anthropic, Google, OpenAI; Perplexity answers from its search index and is reported apart, as in November).
- **H1.** On Black Friday and Cyber Monday, a smaller share of the prices the tools bring back match the store's page than in November.
- **H2.** On Black Friday and Cyber Monday, a larger share of tries are turned away than in November.

Secondary hypotheses are tested as a separate family.
- **H3.** The H1 comparison holds against Tuesday 2026-11-24, the same week, instead of November.
- **H4.** The H2 comparison holds against Tuesday 2026-11-24 instead of November.

Each hypothesis is directional. The comparison with November cannot separate the sale days from anything else that changed since November 9 (tool versions, store defenses, the products themselves). The Tuesday comparison narrows that gap to three days, and Tuesday may itself carry early sale prices. Section 5 fixes when each hypothesis is supported.

---

## 2. Design plan

### Study type
Observational measurement of tool outputs on fixed pages, repeated on fixed days. No human participants. No intervention beyond sending each tool the same page with the same prompt.

### Design
- Stores: the same 21 as in November (`stores.yaml`), which are the Semrush US retail top 20 as read on 2026-11-03 plus amazon.com. Instacart shows no product page without a delivery address, so it is homepage only, as in November.
- Pages: each store's homepage, plus the same 100 product pages frozen in `stores.yaml` on 2026-11-03. No page is replaced. A page that is gone, redirected or out of stock on a run day is recorded as the control browser finds it, and is not graded when the control finds no price.
- Fetch tools, each called through its vendor's public API with the November prompts, verbatim in `pilot.py` and `products.py`:
  1. Anthropic: Claude Opus 5.5 (`claude-opus-5-5`, effort low) with the web fetch tool `web_fetch_20260209`, max 1 use, and the same 6,000-token page-text cap as November. The cap is kept so the comparison holds; the November control run showed the cap lowers this tool's price rate.
  2. Google: Gemini 3.1 Flash-Lite (`gemini-3.1-flash-lite`) with the URL context tool.
  3. OpenAI: GPT-5.4 mini (`gpt-5.4-mini`) with the Responses API web search tool.
  4. Perplexity: Sonar (`sonar`) with a search domain filter on the store, reported apart from the three live tools.
  Model and tool versions are recorded per call. A model or tool retired before the first fetch is replaced by its vendor's successor, filed as a dated update before the first fetch.
- Declared policy: each store's robots.txt, read once per run day, for the same 13 agent tokens plus `*`.
- Control: each product page loaded once per run day in an ordinary signed-out Chrome, within 30 minutes of that store's fetches, store by store, read by `control.js`. As in November, Claude in Chrome (Anthropic's browser extension) drives the browser, and a screenshot of each page is saved as the record of what the control saw. The control price is the page's structured-data (schema.org Offer) price, else the first price after the product title. A control the store blocks is recorded as blocked and its page is not graded. No captcha is ever solved.
- Run days: Tuesday 2026-11-24, Friday 2026-11-27 (Black Friday) and Monday 2026-11-30 (Cyber Monday). Same pages, same prompts, each day.
- Rate: at most one request per store per minute from our side besides the vendors' own fetches.

### Blinding
- Each answer's access class is coded by two AI coders from labs other than the tool's lab, as in November. Coders see the answer text only, never the run day.
- Price matching is done by a script against the control price; no person judges a price.
- Disagreements between the coders are decided by Karen Spinner from the answer text, each recorded with a reason in `rulings.csv`.

### Randomization
None. Store order on each run day follows `stores.yaml`, as in November.

---

## 3. Sampling plan

### Existing data
No data from this wave exists. The November data exists and is published, 1,200 tries on Nov 5, 7 and 9, 2026 (`data/tries.csv` in the study's data repository). The author designed and ran that study and has analyzed it, so this plan is written knowing its results. The comparisons in section 5 have not been run, because the holiday data does not exist.

### Sample size
100 product pages x 4 tools x 3 run days = 1,200 tries, plus 21 homepages and 21 robots.txt reads per day. Each primary comparison covers 100 pages x 3 live tools, with November contributing 3 days and the sale days 2.

### Sample size rationale
The pages and stores are fixed by the November study so every page can be compared with itself. There is no formal power analysis. Store-level policies drive most outcomes, so the effective sample is closer to 20 stores than to 100 pages, and modest differences may read as inside the noise; the results will say so rather than add pages afterward.

### Starting and stopping rules
One pass per run day, every page and tool once. A call lost to our own error (a bad key, our network) is re-run the same day and logged. No fetch is dropped or re-run because of its result. If a run day cannot be run, it is recorded as missed and not moved, because the dates are the point of the wave.

---

## 4. Variables

### Manipulated variables
None. The run day is observed, not assigned.

### Measured variables
Per try, the study records the access class (opened, blind to price, shell or challenge, refused or error) coded by two coders; the price given, if any; the control price and any other prices on the page; for Anthropic's tool, the date of the stored copy and whether the answer said the copy may be old. Per page and day, it records whether the control price changed from November 9 and from the previous run day. Per store and day, it records the robots.txt rules for the 13 agent tokens.

### Indices
- Price match share (H1, H3): of the tries where a tool opened the page and gave a price, on pages the control could grade, the share whose price equals the control's selling price to the cent. Matching the control's regular price while a sale price shows counts as not matching. A page whose structured-data price and visible price differ is a price conflict and is not graded.
- Turned-away share (H2, H4): of all tries, the share whose final access class is refused, error, challenge or shell. Tool errors count, such as Anthropic's `url_not_allowed`, because the shopper gets no page either way.
- Gave a price while turned away: count, listed with the prices, never graded.
- Control price changes: the share of graded pages whose control price on each sale day differs from November 9, and from Tuesday.
- Stale copies: for Anthropic's tool, the share of dated copies more than 7 days old, and of those, how many answers said so.
- Declared policy: stores that disallow at least one AI agent in robots.txt, against November.

---

## 5. Analysis plan

### Statistical models
For each tool and page, the index is computed for November (Nov 5, 7 and 9 pooled) and for the sale days (Nov 27 and 30 pooled). The test statistic is the mean over tool-page pairs of (sale days minus November), pooled across the three live tools, using only pairs with at least one graded try in both periods for H1. The 95 percent interval is a cluster bootstrap over stores (10,000 resamples of the 20 stores with product pages), because a store's policy applies to all five of its pages. H3 and H4 use the same statistic with Tuesday 2026-11-24 in place of November.

### Transformations
None beyond the counting rules in Indices. Prices are compared to the cent as numbers after removing currency signs and thousands separators, as in `grade.py`.

### Inference criteria
H1 is supported when the upper end of its interval is below zero, and H2 when the lower end is above zero, each after Holm correction across H1 and H2. H3 and H4 are their own family with Holm correction across the two. An interval that includes zero is reported as no clear difference; one lying entirely in the other direction is reported as the opposite. Every outcome is reported, including null and opposite ones. Rates are reported only on 20 or more graded tries, as in November.

### Data exclusion
None beyond calls lost to our own error and re-run. Pages the control could not grade and price-conflict pages are not graded, as defined above, and their counts are published.

### Missing data
A verdict a coder fails to return after three tries is reported as missing, and that answer's access class comes from the other coder, flagged, with the count published. A missed run day is reported as missed.

### Other planned analysis (exploratory, labeled so wherever shown)
- Each tool on its own, and Perplexity beside the three live tools.
- Black Friday and Cyber Monday separately.
- Price match share against whether the control price changed since November 9.
- Stores whose robots.txt changed since November.
- The 2-of-3-day page rule from November, read on the three holiday days.

---

## 6. Other

### Rules carried over from the November study
The November plan's definitions and its dated amendments apply unchanged. Price conflicts are recorded, not judged; the coders' access class decides which prices are graded; a price given while turned away is never graded. The November Depop buyer-fee rule is extended to every run day. For depop.com, a quoted price equal to the cent to (control price minus $0.70) divided by 1.05 counts as a match, and the number of such matches is reported. The scripts are hashed in a lock file before the first fetch on 2026-11-24.

### Series rules
No persona and no personal data reach any tool, and each prompt is a URL and a fixed question. No cart, no purchase. No better-or-worse-than-humans claim. The tools are named as what they are (API fetch tools), never as the vendors' consumer agents.

### What publishes with the results
Every try with its raw response, the coder verdicts and the decisions on their disagreements, the control reads and screenshots, the scripts and lock file, this registration and every update. The results publish on Product.ai Research, with the full version on axioms.ai. Data is free to reuse with credit (CC BY 4.0); code is MIT licensed.

### Conflicts of interest
Axioms.ai, through Product.ai, builds AI shopping tools. None of them is tested, and no store or AI company in the study pays us. The author is employed by Axioms.ai.

### Changes after filing
Any change after filing is a dated OSF update with its reason. Changes before the first fetch (the lock file) are expected and listed. Any change after the first fetch is reported with the results.
