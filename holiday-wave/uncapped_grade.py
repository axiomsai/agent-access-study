#!/usr/bin/env python3
"""Holiday wave, ADDED ARM (exploratory): code and grade the uncapped Anthropic arm by the registered run's rules.
Access class: the same two coders the registered run uses for Anthropic answers (Gemini and GPT), through
code_fetch.code. Price: the rules of grade.py and final.py, applied to one fetcher. Coder disagreements where both
classes are turned away follow the standing decision of 2026-11-05; any other disagreement is left open.

    .venv/bin/python holiday-wave/uncapped_grade.py runs/uncapped-2026-11-24 runs/control-2026-11-24/control-transcribed.jsonl
Writes coding.jsonl and final.json in the arm's folder and prints the capped run's Anthropic row beside it.
"""
import collections, concurrent.futures as cf, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import code_fetch  # noqa: E402

run, ctl_path = Path(sys.argv[1]), Path(sys.argv[2])
TA = {"refused_or_error", "shell_or_challenge"}
code_fetch.common.load_env()
recs = json.loads((run / "summary.json").read_text())
items = []
for rec in recs:
    raw = json.loads((run / rec["domain"] / f"p{rec['idx']}-claude.json").read_text())
    meta = {"tool_error": raw.get("tool_error"), "retrieved_at": raw.get("retrieved_at"), "doc_chars": raw.get("doc_chars"), "api_error": raw.get("error")}
    items.append({"key": f"{rec['domain']}|{rec['idx']}|claude", "fetcher": "claude", "answer": (raw.get("answer") or "")[:3000],
                  "meta": {k: v for k, v in meta.items() if v not in (None, [], "")}})
jobs = [(it, c) for it in items for c in code_fetch.PAIR["claude"]]
with cf.ThreadPoolExecutor(max_workers=12) as ex:
    rows = list(ex.map(lambda j: code_fetch.code(j[0], j[1], 5.0), jobs))
(run / "coding.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
coded = collections.defaultdict(list)
for r in rows:
    coded[r["key"]].append(r.get("access"))

ctl = {(c["domain"], c["idx"]): c for c in map(json.loads, ctl_path.read_text().splitlines())}
out, open_keys = [], []
for r in recs:
    x = r["fetch"]["claude"]; key = f"{r['domain']}|{r['idx']}|claude"
    c = ctl.get((r["domain"], r["idx"]), {})
    truth = c.get("ld_price", c.get("page_price")); alts = c.get("alt_prices", [])
    gradable = truth is not None and not c.get("blk") and not c.get("low_confidence")
    conflict = c.get("ld_price") is not None and c.get("page_price") is not None and abs(float(c["ld_price"]) - float(c["page_price"])) > 0.01
    acc = coded[key]
    if len(acc) == 2 and acc[0] == acc[1]:
        final = acc[0]
    elif set(acc) <= TA:
        final = "turned_away"
    else:
        final = "disputed"; open_keys.append((key, acc))
    price = x.get("price")
    if final in TA or final == "turned_away":
        outcome = "price_while_blocked" if price is not None else "turned_away"
    elif final == "blind_to_price":
        outcome = "no_price"
    elif final == "opened":
        if price is None:
            outcome = "no_price"
        elif not gradable:
            outcome = "ungradable"
        elif conflict:
            outcome = "price_conflict"
        elif abs(price - float(truth)) <= 0.01:
            outcome = "price_match"
        elif any(abs(price - float(a)) <= 0.01 for a in alts):
            outcome = "matched_other_listed_price"
        else:
            outcome = "price_wrong"
    else:
        outcome = "disputed"
    out.append({"domain": r["domain"], "idx": r["idx"], "fetcher": "claude", "arm": "uncapped", "price": price, "truth": truth, "coded": acc,
                "final_access": final, "final_outcome": outcome, "age_days": x.get("age_days"), "doc_chars": x.get("doc_chars"), "fetched_at": r.get("at"),
                "control_loaded_at": c.get("loaded_at")})
(run / "final.json").write_text(json.dumps(out, indent=1))


def row(label, rows_):
    t = collections.Counter(o["final_outcome"] for o in rows_)
    g = t["price_match"] + t["price_wrong"] + t["matched_other_listed_price"]
    dated = [o for o in rows_ if o.get("age_days") is not None]
    print(f"  {label:<9} match {t['price_match']}/{g}  wrong {t['price_wrong']}  other_listed {t['matched_other_listed_price']}  conflict {t['price_conflict']}  "
          f"no_price {t['no_price']}  turned_away {t['turned_away'] + t['price_while_blocked']}  ungradable {t['ungradable']}  disputed {t['disputed']}  "
          f"copies >7 days {sum(o['age_days'] > 7 for o in dated)}/{len(dated)}")


print(f"Anthropic, {run.name} against {ctl_path.parent.name} (coding spend ${code_fetch.spend['usd']:.2f})")
row("uncapped", out)
capped = run.parent / run.name.replace("uncapped", "products") / "final.json"
if capped.exists():
    row("capped", [o for o in json.loads(capped.read_text()) if o["fetcher"] == "claude"])
if open_keys:
    print("OPEN, needs Karen:", open_keys)
