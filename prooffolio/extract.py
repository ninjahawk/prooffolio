"""Turn a prose claim into things that can be checked. Pure regex and word lists: no model involved."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# technology -> (how it is named in a claim, how it shows up in a repo)
#   ext: file extensions   imp: regex over file contents   file: regex over paths
TECH = {
    "Python": (r"\bpython\b", {"ext": [".py"]}),
    "JavaScript": (r"\bjavascript\b|\bnode\.?js\b", {"ext": [".js", ".mjs", ".jsx"]}),
    "TypeScript": (r"\btypescript\b", {"ext": [".ts", ".tsx"]}),
    "Rust": (r"\brust\b", {"ext": [".rs"]}),
    "Go": (r"\bgolang\b", {"ext": [".go"]}),
    "C++": (r"\bc\+\+", {"ext": [".cpp", ".cc", ".hpp", ".cxx"]}),
    "C#": (r"\bc#", {"ext": [".cs"]}),
    "Java": (r"\bjava\b", {"ext": [".java"]}),
    "Swift": (r"\bswift\b", {"ext": [".swift"]}),
    "Kotlin": (r"\bkotlin\b", {"ext": [".kt"]}),
    "GDScript": (r"\bgdscript\b|\bgodot\b", {"ext": [".gd"]}),
    "HTML": (r"\bhtml\b", {"ext": [".html", ".htm"]}),
    "CSS": (r"\bcss\b", {"ext": [".css"]}),
    "SQL": (r"\bsql\b", {"ext": [".sql"], "imp": r"\b(CREATE TABLE|SELECT .+ FROM)\b"}),
    "SQLite": (r"\bsqlite\b", {"imp": r"\bsqlite3?\b"}),
    "PostgreSQL": (r"\bpostgres(ql)?\b", {"imp": r"psycopg|postgres"}),
    "Redis": (r"\bredis\b", {"imp": r"\bredis\b"}),
    "MongoDB": (r"\bmongo(db)?\b", {"imp": r"pymongo|mongoose|mongodb"}),
    "PyTorch": (r"\bpytorch\b|\btorch\b", {"imp": r"^\s*(import|from)\s+torch\b"}),
    "TensorFlow": (r"\btensorflow\b|\bkeras\b", {"imp": r"^\s*(import|from)\s+(tensorflow|keras)\b"}),
    "JAX": (r"\bjax\b", {"imp": r"^\s*(import|from)\s+jax\b"}),
    "NumPy": (r"\bnumpy\b", {"imp": r"^\s*(import|from)\s+numpy\b"}),
    "SciPy": (r"\bscipy\b", {"imp": r"^\s*(import|from)\s+scipy\b"}),
    "pandas": (r"\bpandas\b", {"imp": r"^\s*(import|from)\s+pandas\b"}),
    "matplotlib": (r"\bmatplotlib\b", {"imp": r"^\s*(import|from)\s+matplotlib\b"}),
    "scikit-learn": (r"\bscikit-learn\b|\bsklearn\b", {"imp": r"^\s*(import|from)\s+sklearn\b"}),
    "Hugging Face": (r"\bhugging ?face\b", {"imp": r"^\s*(import|from)\s+(transformers|datasets|huggingface_hub)\b"}),
    "tiktoken": (r"\btiktoken\b", {"imp": r"^\s*(import|from)\s+tiktoken\b"}),
    "OpenCV": (r"\bopencv\b", {"imp": r"^\s*(import|from)\s+cv2\b"}),
    "Flask": (r"\bflask\b", {"imp": r"^\s*(import|from)\s+flask\b"}),
    "FastAPI": (r"\bfastapi\b", {"imp": r"^\s*(import|from)\s+fastapi\b"}),
    "Django": (r"\bdjango\b", {"imp": r"^\s*(import|from)\s+django\b"}),
    "React": (r"\breact\b", {"imp": r"from\s+['\"]react['\"]|require\(['\"]react['\"]\)"}),
    "Three.js": (r"\bthree\.js\b", {"imp": r"from\s+['\"]three['\"]|three(\.min|\.module)?\.js"}),
    "Docker": (r"\bdocker\b|\bcontaineri[sz]ed\b", {"file": r"(^|/)(Dockerfile[^/]*|docker-compose[^/]*)$"}),
    "Kubernetes": (r"\bkubernetes\b|\bk8s\b", {"imp": r"^apiVersion:\s"}),
    "GitHub Actions": (r"\bgithub actions\b|\bci/cd\b|\bcontinuous integration\b|\bci pipeline\b",
                       {"file": r"^\.github/workflows/"}),
    "pytest": (r"\bpytest\b", {"imp": r"^\s*(import|from)\s+pytest\b|@pytest\."}),
    "unittest": (r"\bunittest\b", {"imp": r"^\s*(import|from)\s+unittest\b"}),
    "LaTeX": (r"\blatex\b", {"ext": [".tex"]}),
    "CUDA": (r"\bcuda\b", {"imp": r"\bcuda\b"}),
    "asyncio": (r"\basyncio\b", {"imp": r"^\s*(import|from)\s+asyncio\b"}),
    "OpenAI API": (r"\bopenai\b", {"imp": r"^\s*(import|from)\s+openai\b"}),
    "LangChain": (r"\blangchain\b", {"imp": r"^\s*(import|from)\s+langchain"}),
    "assembly": (r"\bassembly\b|\basm\b", {"ext": [".asm", ".s"]}),
}

STOP = set("""
a an the and or but of in on at to for from by with without into onto over under between within across via per as is are was
were be been being it its this that these those i me my we our you your he she they them their which who whom whose what when
where why how not no nor so than then too very can could should would will shall may might must do does did done have has had
having also just only both each every all any some such own same other another more most less least few many much several
one two three four five six seven eight nine ten first second third new old real true full complete entire whole working
implemented implement implements implementing built build builds building wrote write writes writing written created create
creates creating developed develop develops developing designed design designs designing made make makes making added add
adds adding used use uses using based runs run running ran coded code codes coding program programmed programs project
projects repo repository app application system systems software tool tools feature features functionality support supports
supported supporting including includes include etc eg ie able allows allow lets let provides provide handles handle
handling works work worked custom simple small large big fast efficient robust clean modular scalable basic advanced
high low level quality performance well good great best better various multiple different single entire end ends
proficient experienced experience skilled skill skills expertise expert familiar knowledge fluent competent comfortable
learned learn learning understand understanding strong background practices practice hands
test tests tested testing unit suite coverage covering covers cover verified verify verifies
achieved achieve achieves reached reach reaches result results resulting score scores scored accuracy
team teammates collaborated collaborate collaboration solo sole author authored alone independently myself
from scratch ground up bottom top entirely fully completely about around roughly approximately over under
file files function functions class classes method methods module modules script scripts library libraries package
commit commits committed pull request requests line lines called named using like that's it's which's
total number count times time per cent percent
fixed fix fixes bug bugs issue issues problem problems see shown shows show evidence
""".split())

IGNORE_NAMES = {"github", "readme", "javascript", "typescript", "pytorch", "tensorflow", "numpy", "scipy", "opencv",
                "fastapi", "langchain", "openai", "latex", "sqlite", "postgresql", "mongodb", "gdscript", "matplotlib"}

SHA_RE = re.compile(r"(?<![\w/.-])([0-9a-f]{7,40})(?![\w.-])")
PATH_RE = re.compile(r"(?<![\w/@:.-])((?:[\w.-]+/)*[\w-][\w.-]*\.[A-Za-z][A-Za-z0-9]{0,5}|(?:[\w.-]+/)+[\w.-]+/?|[\w.-]{2,}/(?=\s|$|[,.;)]))(?![\w/])")
NUM_RE = re.compile(r"(?<![\w.$-])(~?\d[\d,]*(?:\.\d+)?)\s*([kKmMbB](?![a-zA-Z]))?\s*(%|[x×](?![a-zA-Z])|[A-Za-z][A-Za-z-]*)?")
WORD_NUM = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
PEOPLE_UNITS = r"teammates?|people|persons?|developers?|students?|contributors?|engineers?|collaborators?|others|members?|authors?|classmates?|peers?"

SOLO_RE = re.compile(r"\b(solo|sole (author|developer|contributor|maintainer)|by myself|on my own|single-handedly|alone|"
                     r"individually|only (author|contributor|developer)|one-person)\b", re.I)
TEAM_N_RE = re.compile(rf"\bteam of (\d+|{'|'.join(WORD_NUM)})\b|\b(\d+|{'|'.join(WORD_NUM)})[- ](?:person|member|developer|student) team\b|"
                       rf"\b(?:with|alongside|among|of) (\d+|{'|'.join(WORD_NUM)}) (?:other |fellow |more )?(?:{PEOPLE_UNITS})\b", re.I)
TEAM_RE = re.compile(r"\b(collaborat\w+|co-?authored?|co-?wrote|pair[- ]program\w+|teammates?|my team|our team|a team|"
                     r"contributors?|with a partner|group project|open[- ]source contributions? from)\b", re.I)
SOFT_RE = re.compile(r"\b(mentor\w*|presented|taught|tutor\w*|review(ed|ing)? (pull requests|prs|code)|code reviews?|"
                     r"stakeholders?|leadership|led|managed|coordinated|organi[sz]ed)\b", re.I)
RESULT_RE = re.compile(r"\b(achiev\w+|accura\w+|scor(e|es|ed|ing)|benchmark\w*|faster|speed-?up|reduc\w+|improv\w+|"
                       r"outperform\w*|pass(es|ed) (all|every|\d+)|converg\w+|state[- ]of[- ]the[- ]art|won|ranked|stars?|downloads?)\b", re.I)
SKILL_RE = re.compile(r"\b(proficien\w+|experienced? (in|with)|skilled|expertise|expert|familiar\w*|knowledge of|fluent|"
                      r"competen\w+|comfortable with|learned|understand\w*|strong (background|skills|grasp)|"
                      r"hands-on experience|can use|know how)\b", re.I)
TEST_WORD_RE = re.compile(r"\b(unit[- ])?test(s|ed|ing)?\b|\btest suite\b|\bcoverage\b", re.I)


@dataclass
class Referents:
    commits: list = field(default_factory=list)
    paths: list = field(default_factory=list)
    symbols: list = field(default_factory=list)     # explicitly cited: `name` or name()
    names: list = field(default_factory=list)       # look like identifiers: CamelCase / snake_case
    techs: list = field(default_factory=list)
    numbers: list = field(default_factory=list)     # (value, approx, unit, raw)
    anchors: list = field(default_factory=list)     # distinctive tokens: MMLU, GSM8K, ARC-Easy
    terms: list = field(default_factory=list)       # remaining content-word stems
    collab: dict = field(default_factory=dict)      # {"mode": solo|team|soft, "n": int|None}
    tests: bool = False


def stem(w: str) -> str:
    w = w.lower()
    for suf in ("izations", "ization", "ations", "ation", "ments", "ment", "ions", "ion", "ors", "or", "ers", "er",
                "ing", "ed", "es", "s", "ive", "ly", "e"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def parse_number(raw: str, suffix: str | None):
    approx = raw.startswith("~") or bool(suffix)
    v = float(raw.lstrip("~").replace(",", ""))
    if suffix:
        v *= {"k": 1e3, "m": 1e6, "b": 1e9}[suffix.lower()]
    return v, approx


def extract(text: str) -> Referents:
    r = Referents()
    work = text

    def blank(span_text: str):
        nonlocal work
        work = work.replace(span_text, " ")

    # 1. backticked code: a path or a symbol
    for raw in re.findall(r"`([^`\n]{1,120})`", text):
        tok = raw.strip()
        if "/" in tok or re.search(r"\.[A-Za-z][A-Za-z0-9]{0,5}$", tok) and not tok.endswith("()"):
            r.paths.append(tok)
        elif re.fullmatch(r"[A-Za-z_][\w.:]*(\(\))?", tok):
            r.symbols.append(re.split(r"[.:]+", tok.rstrip("()"))[-1])
        blank("`" + raw + "`")
    # 2. paths
    for m in PATH_RE.finditer(work):
        tok = m.group(1)
        if re.fullmatch(r"(e\.g|i\.e|etc|vs|v?\d[\d.]*\w?)\.?", tok, re.I) or tok.lower() in ("and/or", "ci/cd", "i/o", "input/output", "node.js", "three.js", "next.js", "vue.js"):
            continue
        if "/" not in tok and not re.search(r"\.(py|js|ts|tsx|jsx|rs|go|c|h|cpp|hpp|cs|java|kt|swift|gd|rb|php|sh|ps1|"
                                           r"md|txt|json|ya?ml|toml|csv|html|css|sql|asm|s|tex|ipynb|cfg|ini|flux|bin|"
                                           r"lock|xml|svg|png|jpg|gif|pdf|mjs)$", tok, re.I):
            continue
        r.paths.append(tok)
    for p in r.paths:
        blank(p)
    # 2b. technologies
    for name, (pat, _) in TECH.items():
        if re.search(pat, work, re.I):
            r.techs.append(name)
            work = re.sub(pat, " ", work, flags=re.I)
    # 3. commit hashes: hex with at least one letter and one digit
    for m in SHA_RE.finditer(work):
        h = m.group(1)
        if re.search(r"[a-f]", h) and re.search(r"\d", h):
            r.commits.append(h)
    for h in r.commits:
        blank(h)
    # 4. calls like name()
    for m in re.finditer(r"\b([A-Za-z_]\w*)\(\)", work):
        r.symbols.append(m.group(1))
    work = re.sub(r"\b[A-Za-z_]\w*\(\)", " ", work)
    # 6. collaboration
    m = TEAM_N_RE.search(text)
    if SOLO_RE.search(text):
        r.collab = {"mode": "solo", "n": 1}
    elif m:
        blank(m.group(0))
        g = next(x for x in m.groups() if x)
        n = WORD_NUM.get(g.lower()) or int(g)
        r.collab = {"mode": "team", "n": n + (1 if re.search(r"(with|alongside) .*(other|fellow|more) ", m.group(0), re.I) else 0)}
    elif TEAM_RE.search(text):
        r.collab = {"mode": "team", "n": None}
    elif SOFT_RE.search(text):
        r.collab = {"mode": "soft", "n": None}
    # 7. numbers with units
    for m in NUM_RE.finditer(work):
        raw, suf, unit = m.group(1), m.group(2), (m.group(3) or "")
        after = work[m.end(1): m.end(1) + 5].lower()
        if after.startswith(("-bit", " bit", "-d ", "d ")) or re.match(r"\d{4}$", raw) and 1990 <= int(raw) <= 2100 and not unit.startswith("%"):
            continue
        if not unit.startswith("%") and re.search(r"[A-Z][A-Z0-9]+[ -]$", work[:m.start()]):
            continue                      # a model number, as in "RTX 5070"
        try:
            v, approx = parse_number(raw, suf)
        except ValueError:
            continue
        unit = "x" if unit in ("x", "×") else unit.lower()
        if re.fullmatch(PEOPLE_UNITS, unit) and r.collab.get("mode") == "team":
            continue
        r.numbers.append((v, approx, unit, m.group(0).strip()))
    # 8. distinctive tokens and identifier-looking names
    for tok in re.findall(r"[A-Za-z][\w+#-]*", work):
        low = tok.lower()
        if low in IGNORE_NAMES:
            continue
        if re.search(r"[a-z][A-Z]|[A-Za-z]_[A-Za-z]", tok) and len(tok) > 4:
            r.names.append(tok)
        elif (re.fullmatch(r"[A-Z][A-Z0-9-]{2,}", tok) or re.search(r"[A-Za-z]\d|\d[A-Za-z]", tok)) and low not in STOP:
            r.anchors.append(tok)
    # 9. content words
    seen = set()
    cleaned = re.sub(r"\d[\d,.]*\s*(%|[kKmMbB]\b)?", " ", work)
    for tok in re.findall(r"[A-Za-z][A-Za-z0-9+#]*", cleaned):
        low = tok.lower()
        if len(low) < 3 or low in STOP or low in IGNORE_NAMES or tok in r.names:
            continue
        if any(low == (u or "") for _, _, u, _ in r.numbers) and low not in ("x",):
            continue
        s = stem(low)
        if s in STOP or s in seen:
            continue
        seen.add(s)
        r.terms.append(s)
    r.tests = bool(TEST_WORD_RE.search(text))
    for k in ("commits", "paths", "symbols", "names", "techs", "anchors"):
        setattr(r, k, list(dict.fromkeys(getattr(r, k))))
    return r


def classify(text: str, ref: Referents):
    """Decision 1 (rule). Returns (ClaimType value, the rule that fired)."""
    if ref.collab:
        return "collaboration", f"collaboration wording ({ref.collab['mode']})"
    result_units = [n for n in ref.numbers if n[2] not in ("commits", "commit", "files", "file", "lines", "loc")]
    if result_units:
        return "result", f"contains a measured quantity ({result_units[0][3]})"
    m = RESULT_RE.search(text)
    if m and not ref.tests:
        return "result", f"result wording ('{m.group(0)}')"
    m = SKILL_RE.search(text)
    if m:
        return "skill", f"skill wording ('{m.group(0)}')"
    return "code", "default: a statement about work product"
