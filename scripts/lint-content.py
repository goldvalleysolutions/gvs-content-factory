#!/usr/bin/env python3
"""lint-content.py: lightweight checks for Content Factory content. Standard library only.

Usage:
  python3 scripts/lint-content.py [PATH ...]      # default: the repository root
  python3 scripts/lint-content.py --strict PATH   # enforce every rule, even in rule-definition files

Rules (errors fail the run):
  forbidden-term   "Professor", the personal X handle, the "SMB" acronym, internal absolute paths
  gold-text        brand gold #EDAA4B used as text or text fill on a light background (SVG, HTML, CSS, inline styles)
  dash             em dash or en dash in content
  scorecard        review scorecard is missing required fields, has bad grades, or breaks the B floor
  link             broken internal Markdown link

Guides, skills, templates, the README, scripts and tests define the rules, so they are
"rule-definition" files: the "Professor" term and dash checks are skipped there, while the
internal paths are still checked everywhere. Every other file
(drafts, articles, social copy, diagrams, packages) is checked strictly.
Exit: 0 clean, 1 findings, 2 usage error.
"""
import argparse
import os
import pathlib
import re
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXT_EXT = {".md", ".markdown", ".svg", ".html", ".htm", ".css", ".txt"}
MARKUP_EXT = {".svg", ".html", ".htm", ".css"}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv"}
RULE_DEF_DIRS = {"guides", "skills", "templates", "scripts", "tests", ".github"}
RULE_DEF_FILES = {"README.md"}

PROFESSOR = "Prof" + "essor"
PERSONAL_X = "@mike" + "cbowers"
INTERNAL_PATH = "/" + "workspace/"
EM, EN = "\u2014", "\u2013"
BRAND_GOLD = "#edaa4b"
DARK_BACKGROUNDS = {"#0f172a", "#000", "#000000", "black", "#111827", "#1e293b", "#334155"}
LIGHT_BACKGROUNDS = {"#fff", "#ffffff", "white", "#fffbf3", "#f8fafc", "#f1f5f9", "#e2e8f0", "#edaa4b1a"}
BT = chr(96)


class Finding:
    def __init__(self, path, line, rule, message):
        self.path, self.line, self.rule, self.message = path, line, rule, message

    def __str__(self):
        return f"{self.path}:{self.line}: [{self.rule}] {self.message}"


def is_rule_definition(rel):
    parts = pathlib.PurePosixPath(rel).parts
    return bool(parts) and (parts[0] in RULE_DEF_DIRS or rel in RULE_DEF_FILES)


def rel_to_root(path, root):
    try:
        return pathlib.Path(path).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return pathlib.Path(path).name


def collect(paths):
    files = []
    for p in paths:
        p = pathlib.Path(p)
        if p.is_dir():
            for dirpath, dirnames, filenames in os.walk(p):
                dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
                for f in sorted(filenames):
                    if pathlib.Path(f).suffix.lower() in TEXT_EXT:
                        files.append(pathlib.Path(dirpath) / f)
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(str(p))
    return files


def strip_code(text):
    """Blank out fenced and inline code so examples don't trip link checks; keep line numbers."""
    fence = re.compile(r"^\s*(" + BT + "{3,}|~{3,})")
    inline = re.compile(BT + "[^" + BT + "]*" + BT)
    out, in_fence = [], False
    for line in text.split("\n"):
        if fence.match(line):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else inline.sub(lambda m: " " * len(m.group(0)), line))
    return "\n".join(out)


# ---------------------------------------------------------------- text rules
def check_forbidden(rel, text, strict_terms):
    findings = []
    for n, line in enumerate(text.split("\n"), 1):
        low = line.lower()
        if strict_terms and re.search(r"\b" + PROFESSOR.lower() + r"\b", low):
            findings.append(Finding(rel, n, "forbidden-term", f'"{PROFESSOR}" is never used in GVS content'))
        if strict_terms and PERSONAL_X.lower() in low:
            findings.append(Finding(rel, n, "forbidden-term", "personal X handle must stay out of GVS content"))
        if strict_terms and re.search(r"\bsmbs?\b", low):
            findings.append(Finding(rel, n, "forbidden-term",
                                    '"SMB" is jargon; write "small businesses" or "small and mid-sized businesses" instead'))
        if INTERNAL_PATH in low:
            findings.append(Finding(rel, n, "forbidden-term", "internal absolute path must not appear in the repository"))
    return findings


def check_dashes(rel, text):
    findings = []
    for n, line in enumerate(text.split("\n"), 1):
        if EM in line:
            findings.append(Finding(rel, n, "dash", "em dash in content; use a comma, colon or period"))
        if EN in line:
            findings.append(Finding(rel, n, "dash", "en dash in content; use a comma, colon, period or 'to'"))
    return findings


# ---------------------------------------------------------------- gold text
def _decls(style):
    d = {}
    for part in (style or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            d[k.strip().lower()] = v.strip().lower()
    return d


def _is_brand(value):
    if not value:
        return False
    v = value.replace(" ", "").lower()
    return v in (BRAND_GOLD, BRAND_GOLD + "ff")


def _bg_kind(value):
    if not value:
        return None
    v = value.split()[0].strip().lower()
    if v in DARK_BACKGROUNDS:
        return "dark"
    if v in LIGHT_BACKGROUNDS or v.startswith("#f") or v.startswith("#e"):
        return "light"
    return None


def _attr(attrs, name):
    m = re.search(r'(?<![\w-])' + name + r'\s*=\s*["\']([^"\']*)["\']', attrs, re.I)
    return m.group(1).strip().lower() if m else None


def _classes(attrs):
    c = _attr(attrs, "class")
    return c.split() if c else []


def _css_rules(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(m.group(1).strip(), _decls(m.group(2)), m.start()) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)]


SHAPES = {"rect", "circle", "ellipse", "polygon", "path"}
VOID = SHAPES | {"line", "polyline", "marker", "stop", "use", "image", "br", "img", "hr", "meta", "link", "input"}
TEXT_TAGS = {"text", "tspan", "textpath"}


def _num(attrs, name, default=None):
    v = _attr(attrs, name)
    if v is None:
        return default
    m = re.match(r"\s*(-?[0-9.]+)", v)
    try:
        return float(m.group(1)) if m else default
    except ValueError:
        return default


def _shape_box(tag, attrs, d, canvas):
    """Bounding box (x0, y0, x1, y1) of a simple shape, or None."""
    if tag == "rect":
        x, y = _num(attrs, "x", 0.0), _num(attrs, "y", 0.0)
        w, h = _num(attrs, "width"), _num(attrs, "height")
        if w is None and _attr(attrs, "width") == "100%" and canvas:
            w = canvas[0]
        if h is None and _attr(attrs, "height") == "100%" and canvas:
            h = canvas[1]
        if w is None or h is None:
            return None
        return (x, y, x + w, y + h)
    if tag in ("circle", "ellipse"):
        cx, cy = _num(attrs, "cx", 0.0), _num(attrs, "cy", 0.0)
        rx = _num(attrs, "r") if tag == "circle" else _num(attrs, "rx")
        ry = _num(attrs, "r") if tag == "circle" else _num(attrs, "ry")
        if rx is None or ry is None:
            return None
        return (cx - rx, cy - ry, cx + rx, cy + ry)
    pts = _attr(attrs, "points") if tag == "polygon" else _attr(attrs, "d") if tag == "path" else None
    if pts:
        nums = [float(n) for n in re.findall(r"-?(?:[0-9]+\.?[0-9]*|\.[0-9]+)", pts)]
        xs, ys = nums[0::2], nums[1::2]
        if xs and ys and len(xs) == len(ys):
            return (min(xs), min(ys), max(xs), max(ys))
    return None


def _canvas(text):
    m = re.search(r"<svg\b([^>]*)>", text, re.I)
    if not m:
        return None
    vb = _attr(m.group(1), "viewbox")
    if vb:
        nums = [float(n) for n in re.findall(r"-?(?:[0-9]+\.?[0-9]*|\.[0-9]+)", vb)]
        if len(nums) == 4:
            return (nums[2], nums[3])
    w, h = _num(m.group(1), "width"), _num(m.group(1), "height")
    return (w, h) if w and h else None


def check_gold_text(rel, text, suffix):
    """Flag brand gold used as text color or text fill, unless the background is dark."""
    findings = []
    low = text.lower()
    if not (suffix in MARKUP_EXT or "<svg" in low or "style=" in low):
        return findings
    line_of = lambda pos: text.count("\n", 0, pos) + 1

    css_blocks = [(m.start(1), m.group(1)) for m in re.finditer(r"<style[^>]*>(.*?)</style>", text, re.S | re.I)]
    if suffix == ".css":
        css_blocks = [(0, text)]
    class_decl, tag_decl = {}, {}
    for offset, css in css_blocks:
        for sel, decls, pos in _css_rules(css):
            for sel_part in (x.strip() for x in sel.split(",")):
                if sel_part.startswith("."):
                    class_decl.setdefault(sel_part[1:], {}).update(decls)
                elif re.fullmatch(r"[a-zA-Z][\w-]*", sel_part):
                    tag_decl.setdefault(sel_part.lower(), {}).update(decls)
            if _is_brand(decls.get("color")):
                bg = _bg_kind(decls.get("background-color") or decls.get("background"))
                if bg != "dark":
                    findings.append(Finding(rel, line_of(offset + pos), "gold-text",
                                            f"brand gold #EDAA4B as text color in '{sel[:40]}' on a light background; use Antique gold #945D17"))
    if suffix == ".css":
        return findings

    def computed(tag, attrs):
        d = dict(tag_decl.get(tag, {}))
        for c in _classes(attrs):
            d.update(class_decl.get(c, {}))
        inline = _decls(_attr(attrs, "style"))
        d.update(inline)
        for a in ("fill", "color"):
            v = _attr(attrs, a)
            if v and a not in inline:
                d[a] = v
        return d

    canvas = _canvas(text)
    shapes = []  # (box, kind) of filled shapes drawn so far, in paint order
    stack = []   # entries: dict(tag, bg, fill)

    def shape_bg_at(x, y):
        if x is None or y is None:
            return None
        for box, kind in reversed(shapes):
            if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                return kind
        return None

    skip_until = None
    for m in re.finditer(r"<(/?)([a-zA-Z][\w:-]*)\b([^>]*?)(/?)>", text, re.S):
        closing, tag, attrs, selfclose = m.group(1), m.group(2).lower(), m.group(3), m.group(4)
        if skip_until:
            if closing and tag == skip_until:
                skip_until = None
            continue
        if tag in ("style", "script") and not closing and not selfclose:
            skip_until = tag
            continue
        if closing:
            for i in range(len(stack) - 1, -1, -1):
                if stack[i]["tag"] == tag:
                    del stack[i:]
                    break
            continue
        d = computed(tag, attrs)
        if tag in SHAPES:
            k = _bg_kind(d.get("fill", "#000000") if tag != "path" or d.get("fill") else None)
            box = _shape_box(tag, attrs, d, canvas)
            if k and box:
                shapes.append((box, k))
            continue
        own_bg = _bg_kind(d.get("background-color") or d.get("background"))
        inherited_bg = next((e["bg"] for e in reversed(stack) if e["bg"]), None)
        under = None
        if tag in TEXT_TAGS:
            tx, ty = _num(attrs, "x"), _num(attrs, "y")
            if tx is None or ty is None:
                parent_text = next((e for e in reversed(stack) if e["tag"] == "text"), None)
                if parent_text:
                    tx, ty = parent_text["x"], parent_text["y"]
            under = shape_bg_at(tx, ty - 4 if ty is not None else None)
        bg = own_bg or inherited_bg or under
        in_text = tag in TEXT_TAGS or any(e["tag"] in TEXT_TAGS for e in stack)
        bad = False
        if in_text:
            fill = d.get("fill") or next((e["fill"] for e in reversed(stack) if e["fill"]), None)
            bad = _is_brand(fill) or _is_brand(d.get("color"))
        elif tag not in VOID:
            bad = _is_brand(d.get("color"))
        if bad and bg != "dark":
            findings.append(Finding(rel, line_of(m.start()), "gold-text",
                                    f"brand gold #EDAA4B as text on <{tag}> on a light background; use Antique gold #945D17"))
        if not selfclose and tag not in VOID:
            stack.append({"tag": tag, "bg": own_bg,
                          "fill": d.get("fill") if tag in TEXT_TAGS or tag in ("g", "svg") else None,
                          "x": _num(attrs, "x"), "y": _num(attrs, "y")})
    return findings


# ---------------------------------------------------------------- scorecard
LENSES = ["Voice & Clarity", "Reader and Audience Value", "Accuracy & Rule Compliance", "Visuals & Style"]
GRADES = {"A": 4, "B": 3, "C": 2, "D": 1, "F": 0}
SECTIONS = ["Must-Fix", "Optional", "Dropped Nitpicks"]


def _norm(s):
    return re.sub(r"\s+", " ", s.replace("*", "").replace(BT, "")).strip().lower()


def _headings(text):
    return [_norm(re.sub(r"^#+\s*", "", l)) for l in text.split("\n") if l.lstrip().startswith("#")]


def _lens_grade(lines, lens):
    for line in lines:
        if line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells and _norm(cells[0]) == _norm(lens):
                return cells[1] if len(cells) > 1 else ""
    for line in lines:
        m = re.match(r"^\s*(?:[-*]\s+)?\**\s*" + re.escape(lens) + r"\s*\**\s*:\s*\**\s*(.*?)\s*$", line, re.I)
        if m:
            return m.group(1)
    return None


def _field(lines, label):
    for n, line in enumerate(lines, 1):
        m = re.match(r"^\s*(?:[-*]\s+)?\**\s*" + re.escape(label) + r"\s*\**\s*:\s*\**\s*(.*?)\s*$", line, re.I)
        if m:
            return n, m.group(1).replace("*", "").strip()
    return None, None


def _grade(value):
    g = re.sub(r"[\s.]", "", value or "").upper()
    return g if g in GRADES else None


def check_scorecard(rel, text):
    findings = []
    lines = text.split("\n")
    grades = {}
    for lens in LENSES:
        found = _lens_grade(lines, lens)
        if found is None:
            findings.append(Finding(rel, 1, "scorecard", f"missing lens grade: {lens}"))
            continue
        g = _grade(found)
        if not g:
            findings.append(Finding(rel, 1, "scorecard", f"lens grade for {lens} must be A to F (got '{found.strip()}')"))
        else:
            grades[lens] = g

    n, overall = _field(lines, "Overall grade")
    og = None
    if n is None:
        findings.append(Finding(rel, 1, "scorecard", "missing field: Overall grade"))
    else:
        og = _grade(overall)
        if not og:
            findings.append(Finding(rel, n, "scorecard", f"Overall grade must be A to F (got '{overall}')"))

    n, verdict = _field(lines, "Verdict")
    v = None
    if n is None:
        findings.append(Finding(rel, 1, "scorecard", "missing field: Verdict"))
    else:
        v = verdict.strip().rstrip(".").lower()
        if v not in {"pass", "rework", "escalate"}:
            findings.append(Finding(rel, n, "scorecard", f"Verdict must be Pass, Rework or Escalate (got '{verdict}')"))
            v = None

    n, rework = _field(lines, "Rework count")
    rc = None
    if n is None:
        findings.append(Finding(rel, 1, "scorecard", "missing field: Rework count"))
    else:
        m = re.fullmatch(r"(\d+)", rework.strip())
        if not m:
            findings.append(Finding(rel, n, "scorecard", f"Rework count must be a number (got '{rework}')"))
        else:
            rc = int(m.group(1))
            if rc > 2:
                findings.append(Finding(rel, n, "scorecard", "Rework count is above the cap of 2; escalate to Mike"))

    heads = _headings(text)
    for section in SECTIONS:
        if not any(h.startswith(_norm(section)) for h in heads):
            findings.append(Finding(rel, 1, "scorecard", f"missing section: {section}"))
    if not any("b-floor" in _norm(l) or "b floor" in _norm(l) for l in lines):
        findings.append(Finding(rel, 1, "scorecard", "missing B-floor verdict"))

    if len(grades) == 4 and og:
        lowest = min(GRADES[g] for g in grades.values())
        if GRADES[og] > lowest:
            findings.append(Finding(rel, 1, "scorecard", "Overall grade is higher than the lowest lens grade"))
        below = lowest < GRADES["B"] or GRADES[og] < GRADES["B"]
        if v == "pass" and below:
            findings.append(Finding(rel, 1, "scorecard", "B floor: verdict is Pass but a grade is below B"))
        if v in {"rework", "escalate"} and not below:
            findings.append(Finding(rel, 1, "scorecard", f"verdict is {v.capitalize()} but every grade is B or better"))
        if v == "rework" and rc is not None and rc >= 2:
            findings.append(Finding(rel, 1, "scorecard", "still below B after 2 rework cycles; verdict must be Escalate"))
    return findings


def check_scorecard_template(rel, text):
    """The blank template must carry every required label and section."""
    findings = []
    low = _norm(text)
    for label in LENSES + ["Overall grade", "Verdict", "Rework count", "B-Floor"]:
        if _norm(label) not in low:
            findings.append(Finding(rel, 1, "scorecard", f"template missing: {label}"))
    heads = _headings(text)
    for section in SECTIONS:
        if not any(h.startswith(_norm(section)) for h in heads):
            findings.append(Finding(rel, 1, "scorecard", f"template missing section: {section}"))
    return findings


# ---------------------------------------------------------------- links
LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REF_RE = re.compile(r"^\s*\[[^\]]+\]:\s*<?([^\s>]+)>?", re.M)


def _slug(heading):
    s = re.sub(r"[*_]", "", heading.replace(BT, "")).strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"\s", "-", s)


def _anchors(path):
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return set()
    out, seen = set(), {}
    for line in strip_code(text).split("\n"):
        m = re.match(r"^#+\s+(.*?)\s*#*\s*$", line)
        if m:
            base = _slug(m.group(1))
            k = seen.get(base, 0)
            seen[base] = k + 1
            out.add(base if k == 0 else f"{base}-{k}")
    for m in re.finditer(r'\b(?:id|name)\s*=\s*["\']([^"\']+)["\']', text):
        out.add(m.group(1))
    return out


GUIDE_REF = re.compile(r"^(?:\./)?(?:\.\./)*(guides/.+)$")


def _outside_repo(path):
    try:
        pathlib.Path(path).resolve().relative_to(ROOT.resolve())
        return False
    except ValueError:
        return True


def check_links(rel, path, text):
    """Relative links resolve beside the file. A link that starts with "/" resolves against the
    repository root, so briefs can point at guides from anywhere. For a file outside the repository
    (for example a brief in an external run folder), a guide reference such as "guides/voice.md" or
    "../guides/voice.md" that does not exist beside the file is resolved against the repository root."""
    findings = []
    outside = _outside_repo(path)
    body = strip_code(text)
    targets = [(m.group(1), body.count("\n", 0, m.start()) + 1) for m in LINK_RE.finditer(body)]
    targets += [(m.group(1), body.count("\n", 0, m.start()) + 1) for m in REF_RE.finditer(body)]
    for target, n in targets:
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("//"):
            continue
        file_part, _, anchor = target.partition("#")
        file_part = urllib.parse.unquote(file_part)
        if file_part.startswith("/"):
            dest = ROOT / file_part.lstrip("/")
        else:
            dest = path if not file_part else path.parent / file_part
        if not dest.exists() and outside and file_part and not file_part.startswith("/"):
            m = GUIDE_REF.match(file_part)
            if m and (ROOT / m.group(1)).exists():
                dest = ROOT / m.group(1)
        if not dest.exists():
            findings.append(Finding(rel, n, "link", f"broken internal link: {target}"))
            continue
        if anchor and dest.is_file() and dest.suffix.lower() in {".md", ".markdown"}:
            if urllib.parse.unquote(anchor).lower() not in _anchors(dest):
                findings.append(Finding(rel, n, "link", f"broken anchor in link: {target}"))
    return findings


# ---------------------------------------------------------------- driver
def lint_file(path, root, strict=False):
    path = pathlib.Path(path)
    rel = rel_to_root(path, root)
    suffix = path.suffix.lower()
    if suffix not in TEXT_EXT:
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return [Finding(rel, 1, "encoding", "file is not valid UTF-8")]
    rule_def = is_rule_definition(rel) and not strict
    findings = check_forbidden(rel, text, strict_terms=not rule_def)
    if not rule_def:
        findings += check_dashes(rel, text)
    findings += check_gold_text(rel, text, suffix)
    if "scorecard" in path.name.lower() and suffix in {".md", ".markdown"}:
        if rel == "templates/review-scorecard.md" and not strict:
            findings += check_scorecard_template(rel, text)
        else:
            findings += check_scorecard(rel, text)
    if suffix in {".md", ".markdown"}:
        findings += check_links(rel, path, text)
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", help="files or folders to lint (default: repository root)")
    ap.add_argument("--strict", action="store_true", help="enforce every rule, even in rule-definition files")
    a = ap.parse_args(argv)
    paths = a.paths or [str(ROOT)]
    try:
        files = collect(paths)
    except FileNotFoundError as e:
        print(f"lint-content: path not found: {e}", file=sys.stderr)
        return 2
    findings = []
    for f in files:
        findings += lint_file(f, ROOT, a.strict)
    for f in findings:
        print(f)
    print(f"lint-content: {'FAIL' if findings else 'PASS'} ({len(files)} files checked, {len(findings)} findings)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
