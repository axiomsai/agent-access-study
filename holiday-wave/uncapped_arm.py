#!/usr/bin/env python3
"""Holiday wave, ADDED ARM (not in the registration, exploratory): Anthropic web fetch on the same 100 product pages
with no max_content_tokens cap. Same model, prompt and tool as the registered run; only the cap is absent. The fetch
function is capcheck.fetch (the November control run, amendment 2026-11-11), called with limit=None.
The registered capped run in runs/products-<date> is untouched and stays the data for H1 to H4.

    .venv/bin/python holiday-wave/uncapped_arm.py [--cap 30]
Writes runs/uncapped-<date>/<domain>/p<idx>-claude.json and runs/uncapped-<date>/summary.json.
"""
import argparse, concurrent.futures as cf, datetime as dt, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import yaml
import pilot, products, capcheck  # noqa: E402

OUT = HERE / "runs" / f"uncapped-{dt.date.today().isoformat()}"


def one(domain, url, idx, cap):
    d = OUT / domain; d.mkdir(parents=True, exist_ok=True)
    at = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        res = capcheck.fetch(url, cap, None)
    except SystemExit:
        raise
    except Exception as e:
        res = {"error": f"{type(e).__name__}: {e}"[:400]}
    (d / f"p{idx}-claude.json").write_text(json.dumps(res, indent=1, default=str, ensure_ascii=False))
    verdict, why = pilot.classify("claude", res, re.sub(r"^https?://(www\.|us\.)?", "", url).split("/")[0])
    return {"domain": domain, "url": url, "idx": idx, "at": at,
            "fetch": {"claude": {"verdict": verdict, "why": why, **products.parse_line(res.get("answer")), "retrieved_at": res.get("retrieved_at"),
                                 "age_days": res.get("age_days"), "doc_chars": res.get("doc_chars"), "input_tokens": res.get("input_tokens"),
                                 "cost_usd": res.get("cost_usd", 0)}}}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cap", type=float, default=30.0); a = ap.parse_args()
    pilot.load_env()
    st = yaml.safe_load((HERE / "stores.yaml").read_text())["stores"]
    jobs = [(dom, u, i) for dom, v in st.items() for i, u in enumerate(v.get("products") or [], 1)]
    OUT.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(8) as ex:
        recs = list(ex.map(lambda j: one(*j, a.cap), jobs))
    (OUT / "summary.json").write_text(json.dumps(recs, indent=1, ensure_ascii=False))
    print(len(recs), "pages; spend $%.2f" % pilot.spend["usd"], "->", OUT)


if __name__ == "__main__":
    main()
