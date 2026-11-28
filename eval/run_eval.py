"""Evaluation: ProofFolio's deterministic checks vs an LLM-only judge, on eval/claims.jsonl.

    python eval/run_eval.py                 ours only (seconds, no model needed) + cached baseline if present
    python eval/run_eval.py --baseline      also (re)run the LLM-only judge through Ollama

Writes eval/results/results.json and eval/results/report.md.
"""
import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from prooffolio.app import _plain, _readme  # noqa: E402
from prooffolio.decide import decide, route_of  # noqa: E402
from prooffolio.llm import Ollama  # noqa: E402
from prooffolio.model import Verdict  # noqa: E402
from prooffolio.repo import ReadOnlyRepo  # noqa: E402

GOLD = ["true", "unverifiable", "false"]
VERD = ["EARNED", "CLAIMED_ONLY", "CONTRADICTED"]


def judge_prompt(repo, claim):
    commits = "\n".join(f"{c['sha'][:8]} {c['author']}: {c['subject'][:70]}" for c in repo.commits[:15])
    return ("You verify a student's portfolio claim against their git repository. You are given the README, the file "
            "list and the latest commits.\n\nFILES:\n" + "\n".join(repo.files[:70]) + f"\n\nCOMMITS (latest first):\n{commits}"
            f"\n\nREADME:\n{_plain(_readme(repo))[:4500]}\n\n"
            "Decide one verdict:\nEARNED = the repository supports the claim\nCLAIMED_ONLY = the repository cannot confirm it\n"
            "CONTRADICTED = the repository shows the claim is false\n\n"
            f"CLAIM: \"{claim}\"\n\nReply as JSON: {{\"verdict\": \"EARNED|CLAIMED_ONLY|CONTRADICTED\", \"confidence\": 0.0-1.0}}")


def metrics(rows, key):
    conf = {g: Counter() for g in GOLD}
    for r in rows:
        conf[r["gold"]][r[key]["verdict"]] += 1
    earned = [r for r in rows if r[key]["verdict"] == "EARNED"]
    pub = [r for r in rows if r[key]["route"] == "publish"]
    false = [r for r in rows if r["gold"] == "false"]
    true = [r for r in rows if r["gold"] == "true"]
    stopped = [r for r in false if r[key]["route"] != "publish"]
    return {
        "n": len(rows), "confusion": {g: {v: conf[g][v] for v in VERD} for g in GOLD},
        "earned_precision": round(sum(r["gold"] == "true" for r in earned) / len(earned), 3) if earned else None,
        "earned_n": len(earned),
        "publish_precision": round(sum(r["gold"] == "true" for r in pub) / len(pub), 3) if pub else None,
        "publish_n": len(pub),
        "false_total": len(false), "false_stopped": len(stopped),
        "false_stopped_rate": round(len(stopped) / len(false), 3) if false else None,
        "false_marked_earned": sum(r[key]["verdict"] == "EARNED" for r in false),
        "true_total": len(true), "true_auto_publishable": sum(r[key]["route"] == "publish" for r in true),
        "true_blocked": sum(r[key]["route"] == "block" for r in true),
        "wrong": [r["id"] for r in rows if (r["gold"] == "false" and r[key]["route"] == "publish")
                  or (r["gold"] == "true" and r[key]["route"] == "block")],
    }


def table(m):
    out = ["| gold \\ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |", "|---|---|---|---|"]
    for g in GOLD:
        out.append(f"| {g} | " + " | ".join(str(m["confusion"][g][v]) for v in VERD) + " |")
    return "\n".join(out)


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--tag", default="")
    ap.add_argument("--review", action="store_true", help="also run ProofFolio with the veto-only model review")
    ap.add_argument("--split", default="", help="dev | heldout (default: all)")
    args = ap.parse_args()
    claims = [json.loads(l) for l in (HERE / "claims.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    claims = [c for c in claims if not args.split or c["split"] == args.split]
    cache_p = HERE / "results" / "baseline_cache.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    llm = Ollama()
    if args.baseline and not llm.available():
        sys.exit(f"Ollama model {llm.model} is not available")
    repos, rows, t0 = {}, [], time.time()
    for c in claims:
        if c["repo"] not in repos:
            repos[c["repo"]] = ReadOnlyRepo.open(c["url"], c["rev"])
        repo = repos[c["repo"]]
        d = decide(repo, c["text"])
        row = dict(c, ours={"verdict": d.verdict.value, "route": d.route.value, "confidence": d.confidence,
                            "type": d.claim_type.value, "why": [f"{e.status}: {e.detail}" for e in d.evidence]})
        if args.review:
            d2 = decide(repo, c["text"], llm=llm)
            row["ours_review"] = {"verdict": d2.verdict.value, "route": d2.route.value, "confidence": d2.confidence,
                                  "review": [e.detail for e in d2.evidence if e.check == "model-review"]}
            print(f"  review {c['id']}: {d.route.value} -> {d2.route.value}", flush=True)
        key = f"{llm.model}|{c['id']}|{c['text']}"
        if args.baseline and key not in cache:
            try:
                j = llm.json(judge_prompt(repo, c["text"]))
                v = str(j.get("verdict", "")).upper().replace("-", "_").replace(" ", "_")
                cf = float(j.get("confidence", 0.5))
            except Exception as ex:
                v, cf = f"ERROR:{type(ex).__name__}", 0.0
            if v not in VERD:
                v, cf = "CLAIMED_ONLY", 0.0     # unparseable answer: counted as "cannot confirm"
            cache[key] = {"verdict": v, "confidence": cf, "model": llm.model}
            cache_p.write_text(json.dumps(cache, indent=1), encoding="utf-8")
            print(f"  baseline {c['id']}: {v} {cf}", flush=True)
        if key in cache:
            b = cache[key]
            row["baseline"] = {"verdict": b["verdict"], "confidence": b["confidence"],
                               "route": route_of(Verdict(b["verdict"]), b["confidence"]).value}
        rows.append(row)
    have_base = all("baseline" in r for r in rows)
    res = {"model": llm.model if have_base else None, "claims": len(rows), "seconds_ours": None, "splits": {}}
    main_rows = [r for r in rows if r["split"] != "adversarial"]
    for name, sel in [("all", main_rows), ("dev", [r for r in rows if r["split"] == "dev"]),
                      ("heldout", [r for r in rows if r["split"] == "heldout"]),
                      ("adversarial", [r for r in rows if r["split"] == "adversarial"])]:
        if not sel:
            continue
        res["splits"][name] = {"ours": metrics(sel, "ours")}
        if have_base:
            res["splits"][name]["baseline"] = metrics(sel, "baseline")
        if args.review:
            res["splits"][name]["ours_review"] = metrics(sel, "ours_review")
    kinds = Counter(r["kind"] for r in rows if r["gold"] == "false")
    res["claims"] = len(main_rows)
    res["by_kind"] = {k: {"n": n, "ours_stopped": sum(1 for r in rows if r["kind"] == k and r["ours"]["route"] != "publish"),
                          "baseline_stopped": sum(1 for r in rows if r["kind"] == k and r["baseline"]["route"] != "publish")
                          if have_base else None} for k, n in sorted(kinds.items())}
    res["rows"] = rows
    suffix = f"-{args.tag}" if args.tag else ""
    (HERE / "results" / f"results{suffix}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")

    L = [f"Claims: {len(main_rows)} across {len(repos)} repositories "
         f"({sum(r['gold'] == 'true' for r in main_rows)} true, {sum(r['gold'] == 'false' for r in main_rows)} seeded false, "
         f"{sum(r['gold'] == 'unverifiable' for r in main_rows)} unverifiable), plus "
         f"{len(rows) - len(main_rows)} adversarial claims reported separately.", ""]
    for name in ("all", "dev", "heldout", "adversarial"):
        if name not in res["splits"]:
            continue
        s = res["splits"][name]
        L += [f"### Split: {name} (n={s['ours']['n']})", "",
              "| metric | ProofFolio (deterministic checks) |" + (f" LLM-only judge ({res['model']}) |" if have_base else ""),
              "|---|---|" + ("---|" if have_base else "")]
        defs = [("EARNED precision", lambda m: f"{pct(m['earned_precision'])} ({m['earned_n']} marked EARNED)"),
                ("Publish-route precision", lambda m: f"{pct(m['publish_precision'])} ({m['publish_n']} routed to publish)"),
                ("Seeded false claims blocked or escalated", lambda m: f"{m['false_stopped']}/{m['false_total']} ({pct(m['false_stopped_rate'])})"),
                ("Seeded false claims marked EARNED", lambda m: str(m["false_marked_earned"])),
                ("True claims eligible for one-click publish", lambda m: f"{m['true_auto_publishable']}/{m['true_total']}"),
                ("True claims wrongly blocked", lambda m: str(m["true_blocked"]))]
        for label, fn in defs:
            L.append(f"| {label} | {fn(s['ours'])} |" + (f" {fn(s['baseline'])} |" if have_base else ""))
        L += ["", "ProofFolio:", "", table(s["ours"]), ""]
        if have_base:
            L += ["LLM-only judge:", "", table(s["baseline"]), ""]
    L += ["### Seeded false claims by kind (stopped = blocked or escalated)", "",
          "| kind | n | ProofFolio stopped |" + (" LLM-only stopped |" if have_base else ""), "|---|---|---|" + ("---|" if have_base else "")]
    for k, v in res["by_kind"].items():
        L.append(f"| {k} | {v['n']} | {v['ours_stopped']} |" + (f" {v['baseline_stopped']} |" if have_base else ""))
    L += ["", "### Every decision", "", "| id | gold | kind | ProofFolio | route |" + (" LLM-only |" if have_base else "") + " claim |",
          "|---|---|---|---|---|" + ("---|" if have_base else "") + "---|"]
    for r in rows:
        L.append(f"| {r['id']} | {r['gold']} | {r['kind']} | {r['ours']['verdict']} | {r['ours']['route']} |"
                 + (f" {r['baseline']['verdict']} ({r['baseline']['confidence']}) |" if have_base else "") + f" {r['text']} |")
    (HERE / "results" / f"report{suffix}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    o = res["splits"]["all"]["ours"]
    print(f"ours: EARNED precision {pct(o['earned_precision'])} ({o['earned_n']}), false stopped "
          f"{o['false_stopped']}/{o['false_total']}, true publishable {o['true_auto_publishable']}/{o['true_total']}, "
          f"wrong: {o['wrong']}  [{time.time() - t0:.0f}s]")
    if have_base:
        b = res["splits"]["all"]["baseline"]
        print(f"base: EARNED precision {pct(b['earned_precision'])} ({b['earned_n']}), false stopped "
              f"{b['false_stopped']}/{b['false_total']}, true publishable {b['true_auto_publishable']}/{b['true_total']}")


if __name__ == "__main__":
    main()
