#!/usr/bin/env python3
"""Agent Access Study, holiday wave: the registered comparisons H1 to H4 (osf.io/vmc36, section 5).

Reads each run day's final.json (written by final.py) and compares the sale days with a baseline.
  H1 / H3  price match share: of tries with final outcome price_match, price_wrong or matched_other_listed_price
           (the tool opened the page, gave a price, and the control could grade it), the share that are price_match.
  H2 / H4  turned-away share: of all tries, the share whose final access class is refused, error, challenge or shell.
Three live tools pooled (claude, gemini, openai). Perplexity is reported apart and is in no test.

Statistic: for each tool-page pair, the index over the sale days minus the index over the baseline days; then the mean
over pairs. H1 and H3 use only pairs with at least one graded try in both periods.
Interval: cluster bootstrap over the 20 stores with product pages, 10,000 resamples, seed 20261124, percentile ends.
Holm across the two hypotheses of a family (H1 with H2; H3 with H4): each hypothesis gets a one-sided bootstrap p (the
share of resamples on the wrong side of zero). The smaller p is tested against a 97.5 percent interval and, only if it
passes, the larger against the 95 percent interval. Supported = that interval lies wholly on the predicted side of zero.
An interval that includes zero is "no clear difference"; one wholly on the other side is "opposite".
Every printed interval is the plain 95 percent interval, for both hypotheses. When the Holm step decides a verdict
that the printed interval alone would not, the line says so.

    python3 holiday-wave/holiday_compare.py                      # H1, H2 against November, then H3, H4 against Nov 24
    python3 holiday-wave/holiday_compare.py --base 2026-11-05,2026-11-07 --sale 2026-11-09   # dry run on old data
"""
import argparse, collections, json, random
from pathlib import Path

RUNS = Path(__file__).resolve().parent.parent / "runs"
LIVE = ["claude", "gemini", "openai"]
GRADED = {"price_match", "price_wrong", "matched_other_listed_price"}
AWAY = {"refused_or_error", "shell_or_challenge", "turned_away"}
N_BOOT, SEED = 10_000, 20261124


def load(days):
    rows = []
    for d in days:
        for x in json.loads((RUNS / f"products-{d}" / "final.json").read_text()):
            if x["final_access"] == "disputed":
                raise SystemExit(f"{d}: open dispute on {x['domain']}|{x['idx']}|{x['fetcher']}; decide it before comparing")
            rows.append(x)
    return rows


def per_pair(rows, tools):
    """{(domain, idx, tool): {"match": [hits, graded], "away": [hits, tries]}}"""
    out = collections.defaultdict(lambda: {"match": [0, 0], "away": [0, 0]})
    for x in rows:
        if x["fetcher"] not in tools:
            continue
        p = out[(x["domain"], x["idx"], x["fetcher"])]
        p["away"][1] += 1
        p["away"][0] += x["final_access"] in AWAY
        if x["final_outcome"] in GRADED:
            p["match"][1] += 1
            p["match"][0] += x["final_outcome"] == "price_match"
    return out


def diffs(base, sale, index):
    """Per-pair (sale minus base), grouped by store. Pairs need a nonzero denominator in both periods."""
    by_store = collections.defaultdict(list)
    for k in base.keys() & sale.keys():
        (bh, bn), (sh, sn) = base[k][index], sale[k][index]
        if bn and sn:
            by_store[k[0]].append(sh / sn - bh / bn)
    return by_store


def boot(by_store, stores):
    rng = random.Random(SEED)
    stat = lambda ss: (lambda v: sum(v) / len(v) if v else None)([d for s in ss for d in by_store.get(s, [])])
    point = stat(stores)
    draws = sorted(v for v in (stat([rng.choice(stores) for _ in stores]) for _ in range(N_BOOT)) if v is not None)
    q = lambda p: draws[min(len(draws) - 1, max(0, int(p * len(draws))))]
    return point, draws, q


def family(name, base_days, sale_days, labels):
    base_rows, sale_rows = load(base_days), load(sale_days)
    stores = sorted({x["domain"] for x in base_rows + sale_rows})
    print(f"\n{name}: sale days {', '.join(sale_days)} against {', '.join(base_days)}; {len(stores)} stores")
    b, s = per_pair(base_rows, LIVE), per_pair(sale_rows, LIVE)
    tests = []
    for label, index, sign in ((labels[0], "match", -1), (labels[1], "away", +1)):
        by_store = diffs(b, s, index)
        point, draws, q = boot(by_store, stores)
        p = sum(1 for v in draws if sign * v <= 0) / len(draws)   # share of resamples on the wrong side of zero
        tot = lambda per: [sum(v[index][i] for v in per.values()) for i in (0, 1)]
        tests.append({"label": label, "index": index, "sign": sign, "point": point, "p": p, "q": q, "pairs": sum(map(len, by_store.values())),
                      "base": tot(b), "sale": tot(s)})
    order = sorted(tests, key=lambda t: t["p"])
    passed_first = None
    for rank, t in enumerate(order):
        level = 0.975 if rank == 0 else 0.95
        lo, hi = t["q"]((1 - level) / 2), t["q"](1 - (1 - level) / 2)
        if t["sign"] * lo > 0 and t["sign"] * hi > 0:
            verdict = "supported" if (rank == 0 or passed_first) else "not supported (Holm: the other hypothesis of the family did not pass)"
        elif t["sign"] * lo < 0 and t["sign"] * hi < 0:
            verdict = "opposite"
        else:
            verdict = "no clear difference"
        if rank == 0:
            passed_first = verdict == "supported"
        lo95, hi95 = t["q"](0.025), t["q"](0.975)
        if rank == 0 and verdict == "no clear difference" and (lo95 > 0 or hi95 < 0):
            verdict += " (Holm: the 97.5% interval " + f"{lo:+.3f} to {hi:+.3f}" + " includes zero)"
        t.update(level=level, lo=lo95, hi=hi95, holm_lo=lo, holm_hi=hi, verdict=verdict)
    for t in tests:
        (bh, bn), (sh, sn) = t["base"], t["sale"]
        small = "  [under 20 graded tries in a period: no rate reported]" if min(bn, sn) < 20 else ""
        print(f"  {t['label']} {('price match share' if t['index'] == 'match' else 'turned-away share')}: baseline {bh}/{bn}, sale {sh}/{sn}; "
              f"mean pair difference {t['point']:+.3f} over {t['pairs']} pairs; 95% interval {t['lo']:+.3f} to {t['hi']:+.3f}; "
              f"one-sided p {t['p']:.4f}; {t['verdict']}{small}")
    px_b, px_s = per_pair(base_rows, ["perplexity"]), per_pair(sale_rows, ["perplexity"])
    for index, word in (("match", "price match"), ("away", "turned away")):
        tb = [sum(v[index][i] for v in px_b.values()) for i in (0, 1)]
        ts = [sum(v[index][i] for v in px_s.values()) for i in (0, 1)]
        print(f"  Perplexity (apart, no test) {word}: baseline {tb[0]}/{tb[1]}, sale {ts[0]}/{ts[1]}")
    return [{k: v for k, v in t.items() if k != "q"} for t in tests]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base"); ap.add_argument("--sale")
    a = ap.parse_args()
    if a.base or a.sale:
        family("Dry run", a.base.split(","), a.sale.split(","), ("first", "second"))
        return
    sale = ["2026-11-27", "2026-11-30"]
    out = {"primary": family("Primary family", ["2026-11-05", "2026-11-07", "2026-11-09"], sale, ("H1", "H2")),
           "secondary": family("Secondary family", ["2026-11-24"], sale, ("H3", "H4"))}
    (RUNS / "HOLIDAY-RESULTS.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
