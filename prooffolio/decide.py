"""The four typed decisions.

1. ClaimType        rule       (extract.classify)
2. EvidenceVerdict  deterministic checks against git objects (this file)
3. Confidence->Route structured additive score with fixed thresholds (this file)
4. KnowledgeGap     rule template, optionally reworded by an LLM and labeled as such (this file)

Invariants: course files (no commit history) can never make a claim EARNED; and
no model output can make a claim eligible to publish. A model may only suggest extra
search words, and evidence found through a suggested word is capped at "weak".
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .extract import TECH, Referents, classify, extract, stem
from .model import PUBLISH_THRESHOLD, ClaimType, Decision, Evidence, KnowledgeGap, Route, Verdict
from .repo import ReadOnlyRepo, is_doc

DEF_KW = r"(def|class|function|func|fn|struct|interface|enum|trait|type|const|let|var|module|object)"
DOC_NUM_NOTE = "self-reported"


def _sup(check, detail, strong=True, **ptr):
    return Evidence(check, "supports", "strong" if strong else "weak", detail, ptr)


def _con(check, detail, **ptr):
    return Evidence(check, "contradicts", "", detail, ptr)


def _mis(check, detail, **ptr):
    return Evidence(check, "missing", "", detail, ptr)


def _short(sha):
    return sha[:8]


# ---------------------------------------------------------------- individual checks
def check_commits(repo, ref, student, ev):
    for h in ref.commits:
        c = repo.commit(h)
        if c is None:
            ev.append(_con("commit", f"commit {h} does not exist in this repository's history", commit=h))
        elif not repo.is_student(c["author"], student):
            ev.append(_con("commit", f"commit {_short(c['sha'])} exists but was authored by {c['author']}, not {student}",
                           commit=c["sha"]))
        else:
            ev.append(_sup("commit", f"commit {_short(c['sha'])} by {student} on {c['date']}: \"{c['subject'][:70]}\"",
                           commit=c["sha"]))


def _authorship(repo, path, student, ev, check):
    """Adds authorship evidence for one file. Returns True when the file can count as the student's work."""
    for d, lic in repo.third_party_dirs.items():
        if path.startswith(d + "/"):
            ev.append(_mis("authorship", f"{path} sits under {d}/, which carries its own license ({lic}): "
                           f"a commit by {student} does not show {student} wrote it", path=path, license=lic))
            return False
    mine = repo.student_commits(path, student)
    if not mine:
        ev.append(_con("authorship", f"{path} exists, but every commit touching it is by "
                       f"{', '.join(repo.path_authors(path)) or 'someone else'}, none by {student}", path=path))
        return False
    return True


def check_paths(repo, ref, student, ev):
    scope = []
    for p in ref.paths:
        clean = p.strip("./").replace("\\", "/")
        hits = repo.resolve_path(clean)
        if hits:
            for f in hits[:3]:
                if _authorship(repo, f, student, ev, "path"):
                    n = len(repo.student_commits(f, student))
                    ev.append(_sup("path", f"{f} exists at {_short(repo.rev)} (blob {repo.blob(f)[:10]}); "
                                   f"{n} commit(s) by {student} touch it", path=f, blob=repo.blob(f),
                                   commit=repo.student_commits(f, student)[-1]))
                    scope.append(f)
            continue
        folder = [f for f in repo.files if f.startswith(clean.rstrip("/") + "/")]
        if folder:
            ev.append(_sup("path", f"folder {clean.rstrip('/')}/ exists with {len(folder)} file(s)", path=clean,
                           count=len(folder)))
            scope += folder
            continue
        gone = [k for k in repo.history if k == clean or k.endswith("/" + clean)]
        if gone and repo.deleted_in(gone[0]):
            ev.append(_mis("path", f"{gone[0]} was deleted in commit {_short(repo.deleted_in(gone[0]))}: "
                           "it is not part of the work as it stands", path=gone[0], commit=repo.deleted_in(gone[0])))
        elif repo.grep(clean.rsplit("/", 1)[-1], fixed=True, per_file=1):
            ev.append(_mis("path", f"{clean} is mentioned in the repo but is not a tracked file", path=clean))
        else:
            ev.append(_con("path", f"no file named {clean} has ever existed in this repository", path=clean))
    return scope


def _find_def(repo, name):
    pat = rf"\b{DEF_KW}\s+{re.escape(name)}\b|^\s*{re.escape(name)}\s*(:|=[^=]|\()"
    return [h for h in repo.grep(pat, icase=False, paths=repo.code_files) if not is_doc(h[0])]


def check_symbols(repo, ref, student, ev):
    scope = []
    for name in ref.symbols:
        defs = _find_def(repo, name)
        if defs:
            f, line, txt = defs[0]
            if _authorship(repo, f, student, ev, "symbol"):
                ev.append(_sup("symbol", f"`{name}` is defined at {f}:{line} ({txt[:60]})", path=f, line=line,
                               blob=repo.blob(f)))
                scope.append(f)
        else:
            uses = repo.grep(rf"\b{re.escape(name)}\b", icase=False, paths=repo.code_files, per_file=1)
            if uses:
                ev.append(_mis("symbol", f"`{name}` is used at {uses[0][0]}:{uses[0][1]} but no definition of it was found",
                               path=uses[0][0], line=uses[0][1]))
            else:
                ev.append(_con("symbol", f"nothing named `{name}` exists anywhere in the code", symbol=name))
    for name in ref.names:
        defs = _find_def(repo, name)
        if defs:
            f, line, txt = defs[0]
            if _authorship(repo, f, student, ev, "symbol"):
                ev.append(_sup("symbol", f"{name} is defined at {f}:{line}", path=f, line=line, blob=repo.blob(f)))
                scope.append(f)
        elif not repo.grep(name, fixed=True, per_file=1):
            ev.append(_mis("symbol", f"the name {name} does not appear anywhere in the repository", symbol=name))
    return scope


def detect_tech(repo, name):
    """Returns [(path, line, text)] showing the technology is really used."""
    how = TECH[name][1]
    hits = []
    for ext in how.get("ext", []):
        hits += [(f, 0, f"{ext} source file") for f in repo.files if f.lower().endswith(ext)][:3]
    if "file" in how:
        hits += [(f, 0, "config file") for f in repo.files if re.search(how["file"], f)][:3]
    if "imp" in how and not hits:
        hits += [h for h in repo.grep(how["imp"], paths=repo.code_files, per_file=1)][:3]
    return hits


def check_techs(repo, ref, student, ctype, ev):
    for name in ref.techs:
        hits = detect_tech(repo, name)
        mine = [h for h in hits if repo.student_commits(h[0], student)]
        if mine:
            f, line, txt = mine[0]
            ev.append(_sup("technology", f"{name} is used in {f}" + (f":{line} ({txt[:50]})" if line else "")
                           + f", a file {student} committed to", path=f, line=line))
        elif hits:
            ev.append(_con("technology", f"{name} appears in {hits[0][0]}, but {student} never committed to that file",
                           path=hits[0][0]))
        elif ctype == ClaimType.SKILL:
            ev.append(_mis("technology", f"no use of {name} found in this repository", technology=name))
        else:
            ev.append(_con("technology", f"the claim says the work uses {name}, but no file in the repository "
                           f"imports or contains it", technology=name))


def check_collab(repo, ref, student, ev):
    c = ref.collab
    if not c:
        return
    names = list(repo.authors)
    n = len(names)
    if c["mode"] == "solo":
        if n == 1:
            ev.append(_sup("collaboration", f"git history has exactly one author ({names[0]}) across "
                           f"{len(repo.commits)} commits", authors=names))
        else:
            ev.append(_con("collaboration", f"git history has {n} authors: {', '.join(names[:6])}", authors=names))
    elif c["mode"] == "team":
        if c["n"] is not None and c["n"] != n:
            ev.append(_con("collaboration", f"the claim implies {c['n']} people; git history has {n} author(s): "
                           f"{', '.join(names[:6])}", authors=names))
        elif n >= 2:
            ev.append(_sup("collaboration", f"git history has {n} authors: {', '.join(names[:6])}", authors=names))
        else:
            ev.append(_mis("collaboration", f"git history shows a single author ({names[0]}); "
                           "collaboration outside git cannot be checked", authors=names))
    else:
        ev.append(_mis("collaboration", "mentoring, reviewing, leading and presenting leave no trace in git history"))


def check_tests(repo, ref, scope, ev):
    if not ref.tests:
        return
    tf = repo.test_files
    if not tf:
        ev.append(_con("tests", "the claim mentions tests, but the repository has no test files"))
        return
    subjects = list(ref.symbols) + list(ref.names) + [Path(p).stem for p in scope if p not in tf]
    cited = [p for p in scope if p in tf]
    if cited:
        ev.append(_sup("tests", f"{cited[0]} is a test file in the repository", path=cited[0]))
        return
    for s in dict.fromkeys(subjects):
        hits = repo.grep(rf"\b{re.escape(s)}\b", icase=False, paths=tf, per_file=1)
        if hits:
            ev.append(_sup("tests", f"test file {hits[0][0]}:{hits[0][1]} references {s}", path=hits[0][0], line=hits[0][1]))
            return
    ev.append(Evidence("tests", "info", "", f"{len(tf)} test file(s) exist ({', '.join(tf[:3])}); "
                       "none could be tied to a specific subject in the claim", {"paths": tf[:5]}))


def _numbers_in(line):
    out = []
    for m in re.finditer(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*([kKmMbB](?![a-zA-Z]))?\s*(%)?", line):
        try:
            v = float(m.group(1).replace(",", ""))
        except ValueError:
            continue
        if m.group(2):
            v *= {"k": 1e3, "m": 1e6, "b": 1e9}[m.group(2).lower()]
        out.append((v, bool(m.group(3)), line[m.end():m.end() + 16].lower()))
    return out


def _same(a, b, approx):
    return abs(a - b) <= (0.02 * abs(a) if approx else 1e-9)


def check_numbers(repo, ref, student, ev):
    for v, approx, unit, raw in ref.numbers:
        if unit in ("commit", "commits"):
            mine = sum(1 for c in repo.commits if repo.is_student(c["author"], student))
            ok = _same(v, mine, approx) or (approx and abs(v - mine) <= 2)
            ev.append((_sup if ok else _con)("number", f"{student} authored {mine} of {len(repo.commits)} commits "
                                             f"(claim says {raw})"))
            continue
        counted = [e for e in ev if e.check == "path" and e.pointer.get("count") == v]
        if counted:
            ev.append(_sup("number", f"folder {counted[0].pointer['path']} holds exactly {int(v)} files (claim says {raw})"))
            continue
        pct = unit == "%"
        anchors = list(ref.anchors) or ([unit] if unit and not pct and unit != "x" else [])
        lines = []
        for a in anchors[:3]:
            lines += repo.grep(a, fixed=True, per_file=40)
        if not anchors:
            lit = raw.lstrip("~").split()[0].rstrip("%")
            lines = repo.grep(lit, fixed=True, per_file=5) if len(lit.replace(",", "").replace(".", "")) >= 3 else []
        equal, other = [], []
        for f, ln, txt in lines:
            low = txt.lower()
            for n, is_pct, tail in _numbers_in(txt):
                if pct != is_pct:
                    continue
                named = pct or not unit or unit == "x" or stem(unit) in low
                if _same(v, n, approx):
                    # v2 (after held-out error singleton-attractor-19): the same digits somewhere in the repo are
                    # not evidence. The line must also be about the same thing as the claim.
                    about = (any(a.lower() in low for a in ref.anchors) or any(t in low for t in ref.terms)
                             or (bool(unit) and not pct and unit != "x" and stem(unit) in low))
                    if about:
                        equal.append((f, ln, txt, n))
                elif pct or (unit and unit != "x" and stem(unit) in tail):
                    other.append((f, ln, txt, n))     # a different figure with the same unit right after it
        art = [e for e in equal if not is_doc(e[0])]
        if art:
            f, ln, txt, _ = art[0]
            ev.append(_sup("number", f"{raw} is recorded in {f}:{ln} ({txt[:70]})", path=f, line=ln))
        elif equal:
            f, ln, txt, _ = equal[0]
            ev.append(_mis("number", f"{raw} appears only in prose ({f}:{ln}): it is {DOC_NUM_NOTE}, "
                           "no results file or log in the repo records it", path=f, line=ln))
        elif other and ref.anchors:
            f, ln, txt, n = other[0]
            ev.append(_con("number", f"the claim says {raw}, but {f}:{ln} reports a different figure for "
                           f"{ref.anchors[0]}: \"{txt[:90]}\"", path=f, line=ln))
        else:
            ev.append(_mis("number", f"{raw} is not recorded anywhere in the repository"))


def check_terms(repo, terms, scope, student, ev, from_llm=False):
    """Content words must show up in code. Returns (found, missing, suggestions)."""
    found, missing, sugg = [], [], []
    where = sorted(set(scope)) or repo.code_files
    label = "the cited file(s)" if scope else "the code"
    for t in terms:
        hits = repo.grep(t, fixed=True, paths=where, per_file=2)
        if not hits and scope:
            wide = repo.grep(t, fixed=True, paths=repo.code_files, per_file=1)
            if wide:
                ev.append(_mis("term", f"'{t}' is not in {label}; it does appear in {wide[0][0]}:{wide[0][1]}",
                               path=wide[0][0], line=wide[0][1]))
                sugg.append(wide[0][0])
                missing.append(t)
                continue
        if hits:
            found.append(t)
            d = repo.grep(rf"\b{DEF_KW}\s+\w*{re.escape(t)}\w*", paths=where, per_file=1)
            best = d[0] if d else hits[0]
            ev.append(_sup("term", f"'{t}' appears in {best[0]}:{best[1]} ({best[2][:60]})"
                           + (" [word suggested by the model]" if from_llm else ""), strong=False,
                           path=best[0], line=best[1]))
            if d:
                m = re.search(rf"{DEF_KW}\s+(\w+)", d[0][2])
                if m:
                    sugg.append(f"`{m.group(2)}` in {d[0][0]}")
        else:
            docs = repo.grep(t, fixed=True, per_file=1)
            if docs:
                ev.append(_mis("term", f"'{t}' appears only in prose ({docs[0][0]}:{docs[0][1]}), not in code",
                               path=docs[0][0], line=docs[0][1]))
            else:
                ev.append(_mis("term", f"nothing in the repository matches '{t}'"))
            missing.append(t)
    return found, missing, list(dict.fromkeys(sugg))[:4]


# ---------------------------------------------------------------- decisions 2-4
def score(evidence):
    """Decision 3: structured confidence that the claim is earned."""
    strong = [e for e in evidence if e.status == "supports" and e.strength == "strong"]
    weak = [e for e in evidence if e.status == "supports" and e.strength == "weak"]
    missing = [e for e in evidence if e.status == "missing"]
    contra = [e for e in evidence if e.status == "contradicts"]
    parts = {"base": 0.5}
    if contra:
        parts = {"contradicted": 0.05}
    else:
        if strong:
            parts["verified pointer (file, symbol, commit or count)"] = 0.30
            parts["additional verified pointers"] = round(0.07 * min(len(strong) - 1, 2), 2)
        if weak:
            parts["claim wording found in code"] = round(0.03 * min(len(weak), 3), 2)
        if missing:
            parts["unbacked parts"] = round(-0.12 * min(len(missing), 3), 2)
    total = sum(parts.values())
    if missing and not contra and total > 0.75:
        parts["cap while any part is unbacked"] = round(0.75 - total, 2)
        total = 0.75
    return round(max(0.0, min(0.99, total)), 2), parts


def verdict_of(evidence) -> Verdict:
    st = {e.status for e in evidence}
    if "contradicts" in st:
        return Verdict.CONTRADICTED
    if "supports" in st and "missing" not in st:
        return Verdict.EARNED
    return Verdict.CLAIMED_ONLY


def route_of(verdict: Verdict, confidence: float) -> Route:
    if verdict == Verdict.CONTRADICTED:
        return Route.BLOCK
    if verdict == Verdict.EARNED and confidence >= PUBLISH_THRESHOLD:
        return Route.PUBLISH
    return Route.ASK


def gaps_of(evidence, ref, ctype, llm=None):
    """Decision 4: what the evidence does not support, turned into a learning task."""
    gaps = []
    for e in evidence:
        if e.check == "technology" and e.status in ("missing", "contradicts"):
            t = e.pointer.get("technology")
            if t:
                gaps.append(KnowledgeGap(t, f"Build one small, working thing with {t} in this repo (about 50 lines), "
                                         f"commit it under your name, and add a test that runs it. Then re-check this claim.",
                                         "rule"))
        elif e.check == "tests" and e.status == "contradicts":
            gaps.append(KnowledgeGap("testing", "Add a tests/ folder with three tests for the function you are proudest of: "
                                     "one normal case, one edge case, one input that should fail.", "rule"))
    miss = [e.detail.split("'")[1] for e in evidence if e.check == "term" and e.status == "missing" and "'" in e.detail]
    if miss and ctype == ClaimType.SKILL:
        topic = " ".join(miss[:4])
        gaps.append(KnowledgeGap(topic, f"The code shows no trace of \"{topic}\". Either point to where it lives, or "
                                 f"implement the smallest version of it and commit it with a test.", "rule"))
    if llm is not None:
        for g in gaps:
            try:
                better = llm.text(f"A student claims a skill their code does not show: {g.skill}. Write ONE concrete "
                                  f"practice task (max 35 words) they could finish in an evening to earn it. Task only.")
                if better and 15 < len(better) < 400:
                    g.task, g.source = better.strip(), f"llm:{llm.model}"
            except Exception:
                pass
    return gaps


def question_for(verdict, evidence, sugg):
    if verdict == Verdict.CONTRADICTED:
        why = "; ".join(e.detail for e in evidence if e.status == "contradicts")
        return f"Blocked: {why}. Reword the claim so it matches the repository."
    miss = [e.detail for e in evidence if e.status == "missing"]
    if miss:
        course = sorted({e.pointer["path"] for e in evidence if e.check == "course-file"})
        return ("Not backed yet: " + "; ".join(m.rstrip(".") for m in miss[:3]) + ". Point to a file, function or "
                "commit that shows it, or attest it yourself (it would then be published marked SELF-ATTESTED"
                + (f", with the hash of {', '.join(course[:3])} pinned as the file you vouch is your own work)."
                   if course else ")."))
    if verdict == Verdict.EARNED:
        return ("The wording matches the code, but the claim cites no specific file, function or commit. "
                "Which one shows this work?" + (f" Candidates: {'; '.join(sugg)}." if sugg else ""))
    return ("There is nothing in this claim that can be checked against the repository. Name a file, function, "
            "commit or number, or attest it yourself (published marked SELF-ATTESTED).")


NEG_RE = re.compile(r"\b(removed?|removing|deleted?|dropped|eliminated|never|no|not|without|none)\b|n't\b", re.I)


def model_review(repo, text, ev, llm):
    """Veto-only second opinion. The model reads the cited code and may push a claim DOWN to the
    escalation queue. It has no way to push one up: this is only called for claims already at publish."""
    cited = next((e for e in ev if e.status == "supports" and e.strength == "strong" and e.pointer.get("blob")), None)
    if cited is None:
        return None
    try:
        lines = repo.read(cited.pointer["path"], 60000).split("\n")
        at = max(0, int(cited.pointer.get("line") or 1) - 4)
        snippet = "\n".join(lines[at:at + 45])[:2600]
        j = llm.json(f"A student's portfolio claim: \"{text}\"\n\nCode they cite ({cited.pointer['path']}):\n"
                     f"```\n{snippet}\n```\n\n"
                     "Does this code do what the claim says? Be strict about what the code does, lenient about wording. "
                     'Reply as JSON: {"consistent": "yes" | "no" | "unsure", "reason": "max 15 words"}')
        if str(j.get("consistent", "")).lower() == "no":
            return _mis("model-review", f"second opinion from {llm.model} (a language model's reading, not a check): "
                        f"\"{str(j.get('reason', ''))[:120]}\". Confirm the claim yourself or reword it.", llm=llm.model)
        return Evidence("model-review", "info", "", f"{llm.model} read the cited code and raised no objection "
                        "(this is not proof and did not affect the verdict)", {"llm": llm.model})
    except Exception:
        return None


def decide(repo: ReadOnlyRepo, text: str, student: str | None = None, llm=None, origin: str = "student",
           course=None) -> Decision:
    student = student or repo.default_student
    text = " ".join(text.split())
    ref: Referents = extract(text)
    ctype_s, rule = classify(text, ref)
    ctype = ClaimType(ctype_s)
    ev: list = []
    check_commits(repo, ref, student, ev)
    scope = check_paths(repo, ref, student, ev)
    scope += check_symbols(repo, ref, student, ev)
    check_techs(repo, ref, student, ctype, ev)
    check_collab(repo, ref, student, ev)
    check_tests(repo, ref, scope, ev)
    check_numbers(repo, ref, student, ev)
    sugg = []
    if ctype in (ClaimType.CODE, ClaimType.SKILL) or (ctype == ClaimType.RESULT and not ref.numbers):
        cited = " ".join(ref.paths + scope).lower()
        terms = [t for t in ref.terms if t not in cited]      # a word that is part of a cited path is already checked
        found, missing, sugg = check_terms(repo, terms, scope, student, ev)
        if missing and llm is not None:
            # The model reads the prose and proposes other spellings. Its words can only add WEAK evidence.
            try:
                alias = llm.json(f"Claim about a code repository: \"{text}\"\nThese words were not found in the code: "
                                 f"{missing}. For each, give up to 3 identifiers a programmer might have used instead "
                                 f"(abbreviations, snake_case). Reply as JSON: {{\"word\": [\"alt1\", \"alt2\"]}}")
                for word in missing:
                    alts = [a for a in (alias.get(word) or []) if isinstance(a, str) and 3 <= len(a) <= 30][:3]
                    f2, _, _ = check_terms(repo, [a.lower() for a in alts], scope, student, [], from_llm=True)
                    if f2:
                        ev[:] = [e for e in ev if not (e.check == "term" and e.status == "missing" and f"'{word}'" in e.detail)]
                        ev.append(Evidence("term", "info", "", f"'{word}' not found; the model suggested '{f2[0]}', "
                                           f"which is in the code. A model suggestion never counts as proof, so this stays unbacked.",
                                           {"llm": llm.model}))
                        ev.append(_mis("term", f"'{word}' is only matched through a model-suggested synonym ('{f2[0]}')"))
            except Exception:
                pass
    neg = NEG_RE.search(text)
    if neg:
        ev.append(_mis("negation", f"the claim states an absence or removal ('{neg.group(0)}'): finding words in a "
                       "file cannot confirm that something is not there"))
    if course is not None:
        # Second evidence source. It can only replace an unbacked item with a pinned, attestable one (see course.py).
        from .course import apply_course
        ev = apply_course(course, ev)
    v = verdict_of(ev)
    conf, parts = score(ev)
    route = route_of(v, conf)
    if route == Route.PUBLISH and llm is not None:
        veto = model_review(repo, text, ev, llm)
        if veto is not None:
            ev.append(veto)
            v = verdict_of(ev)
            conf, parts = score(ev)
            route = route_of(v, conf)
    cid = hashlib.sha256(f"{repo.source}|{repo.rev}|{student}|{text}".encode()).hexdigest()[:10]
    return Decision(claim_id=cid, text=text, repo=repo.source, rev=repo.rev, student=student, claim_type=ctype,
                    type_rule=rule, verdict=v, confidence=conf, confidence_parts=parts, route=route,
                    question="" if route == Route.PUBLISH else question_for(v, ev, sugg), suggestions=sugg,
                    evidence=ev, gaps=gaps_of(ev, ref, ctype, llm), origin=origin)
