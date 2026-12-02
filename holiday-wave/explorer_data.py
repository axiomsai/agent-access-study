#!/usr/bin/env python3
"""Holiday wave: the numbers the Product.ai data explorer shows, for any three run days.

One function, period(days), computes every explorer figure from the run files: the every-try bars, the store grid,
the no-price counts and table, the price-match rates, and the ages of Anthropic's saved copies. It is run on the
three November days and on the three holiday days with the same code. The November output must equal what the
published study already shows (data.json and the study page), which build_explore.py asserts before it uses the
holiday output. Nothing here grades or changes a run; it only counts final.json, summary.json and the robots reads.

    python3 holiday-wave/explorer_data.py ~/wt-axiomsai-web-agent-access/scripts/site/agent_access/data.json
Writes data.json["holiday"] (keeps the file's one-line format).
"""
import collections, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
NOV = ["2026-11-05", "2026-11-07", "2026-11-09"]
HOL = ["2026-11-24", "2026-11-27", "2026-11-30"]
TOOLS = ["gemini", "openai", "claude", "perplexity"]          # data.json's own order
LIVE = ["claude", "gemini", "openai"]
TA = {"refused_or_error", "shell_or_challenge", "turned_away"}
GRADED = ("price_match", "price_wrong", "matched_other_listed_price")


def load(days):
    final = {d: json.loads((HERE / f"runs/products-{d}/final.json").read_text()) for d in days}
    summ = {d: {(r["domain"], r["idx"]): r for r in json.loads((HERE / f"runs/products-{d}/summary.json").read_text())} for d in days}
    return final, summ


def bars(rows):
    out = {}
    for t in TOOLS:
        c = collections.Counter(x["final_outcome"] for x in rows if x["fetcher"] == t)
        out[t] = {"match": c["price_match"], "wrong": c["price_wrong"] + c["matched_other_listed_price"], "none": c["no_price"],
                  "away": c["turned_away"] + c["price_while_blocked"], "ng": c["ungradable"] + c["price_conflict"],
                  "pwb": c["price_while_blocked"], "total": sum(c.values())}
        assert sum(out[t][k] for k in ("match", "wrong", "none", "away", "ng")) == out[t]["total"]
    return out


def period(days, names):
    final, summ = load(days)
    allrows = [x for d in days for x in final[d]]
    domains = sorted({x["domain"] for x in allrows})
    P = {"days": days, "bars": {"pooled": bars(allrows), **{d: bars(final[d]) for d in days}}}

    # store grid: a page turns a tool away when it does so on at least 2 of the 3 days (results.py, lead 1)
    page_days = collections.Counter((x["domain"], x["idx"], x["fetcher"]) for x in allrows if x["final_access"] in TA)
    pages = {(x["domain"], x["idx"]) for x in allrows}
    stores = {}
    for s in domains:
        away = {t: sum(1 for (dom, i) in pages if dom == s and page_days[(dom, i, t)] >= 2) for t in TOOLS}
        rows = [x for x in allrows if x["domain"] == s]
        stores[s] = {"name": names[s], "pages": {t: away[t] for t in ("claude", "gemini", "openai", "perplexity")},
                     "out": [t for t in ("claude", "gemini", "openai", "perplexity") if away[t] >= 3],
                     "blind": {t: sum(1 for x in rows if x["fetcher"] == t and x["final_outcome"] == "no_price") for t in ("claude", "gemini", "openai", "perplexity")},
                     "wrong": sum(1 for x in rows if x["final_outcome"] == "price_wrong"),
                     "other": sum(1 for x in rows if x["final_outcome"] == "matched_other_listed_price")}
    P["stores"] = stores

    # Anthropic refusals that came from its own tool, not the store: every turned-away try at the store has the
    # tool error url_not_allowed
    refused = []
    for s in domains:
        errs = []
        for d in days:
            for x in final[d]:
                if x["domain"] == s and x["fetcher"] == "claude" and x["final_access"] in TA:
                    raw = json.loads((HERE / f"runs/products-{d}/{s}/p{x['idx']}-claude.json").read_text())
                    errs.append(raw.get("tool_error"))
        if errs and all(e == "url_not_allowed" for e in errs):
            refused.append(s)
    P["tool_refused"] = refused

    # price match per tool: pooled, per day, and prices that matched another listed price
    P["match"] = {}
    for t in TOOLS:
        per = []
        for d in days:
            c = collections.Counter(x["final_outcome"] for x in final[d] if x["fetcher"] == t)
            per.append([c["price_match"], sum(c[k] for k in GRADED)])
        oth = sum(1 for x in allrows if x["fetcher"] == t and x["final_outcome"] == "matched_other_listed_price")
        P["match"][t] = {"m": sum(p[0] for p in per), "n": sum(p[1] for p in per), "days": per, "other": oth}

    # no-price tries per store and tool, out of 15 (5 pages on 3 days)
    P["noprice_by_store"] = {s: {t: stores[s]["blind"][t] for t in ("claude", "gemini", "openai", "perplexity")} for s in domains}

    # ages of Anthropic's saved copies (summary.json age_days, as results.py lead 4 reads it)
    ages = collections.defaultdict(dict)
    for d in days:
        for (dom, i), rec in summ[d].items():
            a = rec["fetch"]["claude"].get("age_days")
            if a is not None:
                ages[(dom, i)][d] = a
    flat = [a for v in ages.values() for a in v.values()]
    P["ages"] = {"dated": len(flat), "same_day": sum(a == 0 for a in flat), "d1_7": sum(1 <= a <= 7 for a in flat),
                 "d8_30": sum(8 <= a <= 30 for a in flat), "d31_up": sum(a >= 31 for a in flat), "older_than_week": sum(a > 7 for a in flat),
                 "max": max(flat) if flat else None}
    full = [(k, [v[d] for d in days]) for k, v in ages.items() if len(v) == len(days)]
    full.sort(key=lambda kv: (-max(kv[1]), -sum(kv[1])))
    P["oldest"] = [[f"{names[k[0]]} p{k[1]}", v] for k, v in full[:4]]

    # turned away by tool and by store (three live tools pooled), for the holiday comparison
    def away(tools, store=None):
        r = [x for x in allrows if x["fetcher"] in tools and (store is None or x["domain"] == store)]
        return [sum(x["final_access"] in TA for x in r), len(r)]
    P["away_tools"] = {t: away([t]) for t in ("claude", "gemini", "openai", "perplexity")}
    P["away_stores"] = {s: away(LIVE, s) for s in domains}
    P["away_pooled"] = away(LIVE)

    # robots.txt: which stores' file we could read on at least one of the days, and the names it disallows
    rob = {}
    for s in domains:
        readable, tokens = False, None
        for d in days:
            rec = json.loads((HERE / f"runs/pilot-{d}/{s}/record.json").read_text())
            rules = (rec.get("robots") or {}).get("rules") or {}
            if rules:
                readable = True
                tk = [k for k, v in rules.items() if k != "*" and v.get("homepage_allowed") is False]
                assert tokens is None or tokens == tk, f"{s}: robots rules changed inside the period"
                tokens = tk
        rob[s] = {"readable": readable, "tokens": tokens or []}
    P["robots"] = rob
    return P


def main():
    path = Path(sys.argv[1]).expanduser()
    raw = path.read_text()
    dj = json.loads(raw)
    names = {s: v["name"] for s, v in dj["stores"].items()}
    nov, hol = period(NOV, names), period(HOL, names)

    # the November pass must reproduce what data.json already publishes
    for k in ["pooled"] + NOV:
        assert nov["bars"][k] == dj["bars"][k], f"bars {k}"
    for s, v in dj["stores"].items():
        if s not in nov["stores"]:
            continue                                   # a store tested on its homepage only
        n = nov["stores"][s]
        for f in ("pages", "out", "blind", "wrong", "other"):
            assert n[f] == v[f], (s, f, n[f], v[f])
        assert sorted(nov["robots"][s]["tokens"]) == sorted(v["tokens"]), (s, "tokens")
        assert sorted(hol["robots"][s]["tokens"]) == sorted(v["tokens"]), (s, "robots rules changed by the holiday week")
    assert sorted(nov["tool_refused"]) == ["aliexpress.com", "amazon.com", "target.com"], nov["tool_refused"]

    live = ["claude", "gemini", "openai"]
    sale = period(HOL[1:], names)                      # Black Friday and Cyber Monday only, for the comparison chart
    dj["holiday"] = {
        "bars": {d: hol["bars"][d] for d in HOL},
        "dayLabel": {HOL[0]: "Tue Nov 24", HOL[1]: "Black Friday, Nov 27", HOL[2]: "Cyber Monday, Nov 30"},
        "stores": {s: {"name": names[s], "base": nov["away_stores"][s], "sale": sale["away_stores"][s]} for s in nov["away_stores"]},
        "tools": {t: {"base": nov["away_tools"][t], "tue": period(HOL[:1], names)["away_tools"][t], "sale": sale["away_tools"][t]} for t in ("claude", "gemini", "openai", "perplexity")},
        "pooled": {"base": nov["away_pooled"], "sale": sale["away_pooled"]},
        "period": hol, "check": nov,
    }
    path.write_text(json.dumps(dj, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print("November pass reproduces data.json: bars, store grid, robots names, tool refusals")
    print("holiday dated copies", hol["ages"], "oldest", hol["oldest"])
    print("holiday tool refusals", hol["tool_refused"], "| pooled away", dj["holiday"]["pooled"])


if __name__ == "__main__":
    main()
