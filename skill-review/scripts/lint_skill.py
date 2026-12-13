#!/usr/bin/env python3
"""Mechanical lint for an agent skill directory. Standard library only.

Usage:
    python3 scripts/lint_skill.py <skill_dir> [--json]

Read-only: never modifies files. Exit code 1 if any ERROR finding, else 0.
Rule IDs match reference/rules.md.
"""
import argparse
import json
import re
import sys
from pathlib import Path

MAX_NAME = 64
MAX_DESC = 1024
MAX_BODY_LINES = 500
TOC_MIN_LINES = 100
MIN_EVALS = 3
VAGUE_NAMES = {"helper", "helpers", "utils", "util", "tools", "data", "files", "documents"}
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
TIME_RE = re.compile(
    r"(?i)\b(?:before|after|until|since)\s+"
    r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+)?(?:19|20)\d{2}\b"
)

CHECK_HEAD_RE = re.compile(r"(?i)check|verif|validat|acceptance|criteria|done")
VAGUE_RE = re.compile(
    r"(?i)\b(properly|appropriately|sufficient(?:ly)?|as needed|if necessary|nicely|good quality)\b"
    r"|(?<!as )\bwell\b"
)
PLACEHOLDER_RE = re.compile(r"<fill in[^>]*>|\bTBD\b", re.I)
CHECK_FILE_RE = re.compile(r"(?i)check|verif|criteria|qa")

SCRIPT_SUFFIXES = {".py", ".sh", ".bash"}
SCRIPT_RISKS = [
    (re.compile(r"\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r|shutil\.rmtree"), "destructive delete"),
    (re.compile(r"shell\s*=\s*True|\beval\s*\(|os\.system\s*\(|\bexec\s*\("), "dynamic shell/code execution"),
    (re.compile(r"\b(?:curl|wget)\s|\brequests\.(?:get|post|put|delete|request)|urllib\.request"), "network access"),
    (re.compile(r"\bpip3?\s+install|\bnpm\s+install"), "package install at run time"),
]

findings = []


def add(severity, rule, path, line, message):
    findings.append(
        {"severity": severity, "rule": rule, "file": str(path), "line": line, "message": message}
    )


def read_lines(path):
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def parse_kv(block):
    data = {}
    i = 0
    while i < len(block):
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", block[i])
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val in (">", "|", ">-", "|-"):
                parts = []
                i += 1
                while i < len(block) and (block[i].startswith((" ", "\t")) or not block[i].strip()):
                    parts.append(block[i].strip())
                    i += 1
                data[key] = " ".join(p for p in parts if p)
                continue
            if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            data[key] = val
        i += 1
    return data


def parse_frontmatter(lines):
    if not lines or lines[0].strip() != "---":
        return None, 0
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return parse_kv(lines[1:i]), i + 1
    return None, 0


def iter_lines(lines, start=0):
    """Yield (lineno, text, in_fence); fence markers count as in_fence."""
    fence = None
    for idx in range(start, len(lines)):
        text = lines[idx]
        stripped = text.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            marker = stripped[:3]
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            yield idx + 1, text, True
            continue
        yield idx + 1, text, fence is not None


def slugify(heading):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"[`*~]", "", text).strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"\s", "-", text)


_slug_cache = {}


def heading_slugs(path):
    key = path.resolve()
    if key not in _slug_cache:
        slugs = set()
        for _, text, in_fence in iter_lines(read_lines(path)):
            if in_fence:
                continue
            m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", text)
            if m:
                slugs.add(slugify(m.group(1)))
        _slug_cache[key] = slugs
    return _slug_cache[key]


def check_frontmatter(entry, fm):
    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not name:
        add("ERROR", "FM-NAME", entry, 1, "Missing `name`.")
    else:
        if len(name) > MAX_NAME:
            add("ERROR", "FM-NAME", entry, 1, f"`name` is {len(name)} chars (max {MAX_NAME}).")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
            add("ERROR", "FM-NAME", entry, 1, "`name` must be lowercase letters, digits, single hyphens.")
        if re.search(r"<[^>]+>", name):
            add("ERROR", "FM-NAME", entry, 1, "`name` contains XML tags.")
        if "anthropic" in name.lower() or "claude" in name.lower():
            add("ERROR", "FM-NAME", entry, 1, "`name` contains a reserved word (anthropic/claude).")
        if name in VAGUE_NAMES:
            add("WARN", "FM-NAME", entry, 1, f"`name` '{name}' is vague.")
        if name != entry.parent.name:
            add("WARN", "FM-NAME-DIR", entry, 1,
                f"`name` '{name}' differs from directory '{entry.parent.name}' (some platforms require a match).")
    if not desc.strip():
        add("ERROR", "FM-DESC", entry, 1, "Missing or empty `description`.")
        return
    if len(desc) > MAX_DESC:
        add("ERROR", "FM-DESC", entry, 1, f"`description` is {len(desc)} chars (max {MAX_DESC}).")
    if re.search(r"<[^>]+>", desc):
        add("ERROR", "FM-DESC", entry, 1, "`description` contains XML tags.")
    if re.search(r"(?i)^(i|you|we)\b|\b(i can|i will|i'll|you can|you will|you'll)\b", desc):
        add("WARN", "FM-DESC-POV", entry, 1, "`description` should be third person.")
    if not re.search(r"(?i)\buse (this )?(skill )?(when|whenever|if|for)\b|\bwhen\b|\bwhenever\b", desc):
        add("WARN", "FM-DESC-WHEN", entry, 1, "`description` should say when to use the skill.")


def check_links(md_path, is_entry):
    linked = set()
    for lineno, text, in_fence in iter_lines(read_lines(md_path)):
        if in_fence:
            continue
        for m in LINK_RE.finditer(text):
            target = m.group(1)
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue
            path_part, _, anchor = target.partition("#")
            if path_part:
                resolved = (md_path.parent / path_part).resolve()
                if not resolved.exists():
                    add("ERROR", "LINK-BROKEN", md_path, lineno, f"Linked file not found: {path_part}")
                    continue
                linked.add(resolved)
                if not is_entry and resolved.suffix == ".md":
                    add("WARN", "LINK-NESTED", md_path, lineno,
                        f"Reference links to another file ({path_part}); keep references one level deep.")
            else:
                resolved = md_path.resolve()
            if anchor and resolved.suffix == ".md" and resolved.is_file():
                if anchor.lower() not in heading_slugs(resolved):
                    add("WARN", "LINK-ANCHOR", md_path, lineno,
                        f"Anchor #{anchor} not found in {resolved.name}.")
    return linked


def check_orphans(skill_dir, entry, linked):
    entry_text = entry.read_text(encoding="utf-8", errors="replace")
    for p in sorted(skill_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(skill_dir)
        if p.resolve() == entry.resolve():
            continue
        if any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
            continue
        if rel.parts[0] == "evals":
            continue
        if p.resolve() in linked or rel.as_posix() in entry_text:
            continue
        add("WARN", "FILE-ORPHAN", rel, None, "File is not linked or mentioned from SKILL.md.")


def check_markdown_files(skill_dir, entry, body_start):
    for md in sorted(skill_dir.rglob("*.md")):
        rel = md.relative_to(skill_dir)
        if any(part.startswith(".") for part in rel.parts) or rel.parts[0] == "evals":
            continue
        lines = read_lines(md)
        for lineno, text, _ in iter_lines(lines):
            if re.search(r"\b[\w.-]+\\[\w.-]+\.[A-Za-z0-9]+", text) and not re.search(
                r"(?i)windows|avoid|wrong|bad|don't", text
            ):
                add("WARN", "PATH-BACKSLASH", rel, lineno, "Backslash path; use forward slashes.")
        if md.resolve() != entry.resolve() and len(lines) > TOC_MIN_LINES:
            if not any(re.search(r"(?i)contents|table of contents", l) for l in lines[:60]):
                add("WARN", "REF-TOC", rel, 1, f"{len(lines)} lines without a contents list near the top.")


def check_entry_body(entry, lines, body_start):
    body_len = len(lines) - body_start
    if body_len > MAX_BODY_LINES:
        add("ERROR", "BODY-LEN", entry, None, f"Body is {body_len} lines (max {MAX_BODY_LINES}).")
    for lineno, text, in_fence in iter_lines(lines, body_start):
        if not in_fence and TIME_RE.search(text):
            add("WARN", "TIME-SENS", entry, lineno, "Possible time-sensitive statement.")


def is_skipped(skill_dir, md):
    rel = md.relative_to(skill_dir)
    return any(part.startswith(".") for part in rel.parts) or rel.parts[0] == "evals"


def check_placeholders(skill_dir):
    for md in sorted(skill_dir.rglob("*.md")):
        if is_skipped(skill_dir, md):
            continue
        for lineno, text, in_fence in iter_lines(read_lines(md)):
            if not in_fence and PLACEHOLDER_RE.search(text):
                add("WARN", "PLACEHOLDER", md.relative_to(skill_dir), lineno,
                    "Unfilled placeholder; complete it before sharing.")


def check_vague_criteria(skill_dir, entry):
    """Flag vague wording inside sections about checks, acceptance, completion."""
    for md in sorted(skill_dir.rglob("*.md")):
        if is_skipped(skill_dir, md):
            continue
        if md.resolve() != entry.resolve() and not CHECK_FILE_RE.search(md.name):
            continue
        in_check, level = False, 0
        for lineno, text, in_fence in iter_lines(read_lines(md)):
            if in_fence:
                continue
            m = re.match(r"^(#{1,6})\s+(.*)$", text)
            if m:
                lvl = len(m.group(1))
                if in_check and lvl <= level:
                    in_check = False
                if not in_check and CHECK_HEAD_RE.search(m.group(2)):
                    in_check, level = True, lvl
                continue
            if in_check and VAGUE_RE.search(text):
                add("WARN", "VAGUE-CRITERIA", md.relative_to(skill_dir), lineno,
                    "Vague wording in a check/completion section; use a measurable condition.")


def check_script_risks(skill_dir):
    for p in sorted(skill_dir.rglob("*")):
        if not p.is_file() or p.suffix not in SCRIPT_SUFFIXES or is_skipped(skill_dir, p):
            continue
        rel = p.relative_to(skill_dir)
        seen = set()
        for idx, text in enumerate(read_lines(p), 1):
            if text.lstrip().startswith("#"):
                continue
            for regex, label in SCRIPT_RISKS:
                if label not in seen and regex.search(text):
                    seen.add(label)
                    add("WARN", "SCRIPT-RISK", rel, idx,
                        f"{label}; confirm it is intended, documented, and allowed in the target environment.")


def check_evals(skill_dir):
    total, files = 0, 0
    for p in sorted(skill_dir.rglob("*.json")):
        rel_posix = p.relative_to(skill_dir).as_posix().lower()
        if "eval" not in rel_posix or "fixtures" in rel_posix:
            continue
        files += 1
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            add("WARN", "EVAL-COUNT", p.relative_to(skill_dir), None, f"Unreadable eval file: {exc}")
            continue
        if isinstance(data, list):
            total += len(data)
        elif isinstance(data, dict):
            lists = [data[k] for k in ("evals", "cases", "tests") if isinstance(data.get(k), list)]
            total += sum(len(x) for x in lists) if lists else 1
    if files == 0:
        add("WARN", "EVAL-COUNT", "evals/", None, f"No eval files found (expected at least {MIN_EVALS} scenarios).")
    elif total < MIN_EVALS:
        add("WARN", "EVAL-COUNT", "evals/", None, f"{total} eval scenario(s) found (expected at least {MIN_EVALS}).")


def main():
    parser = argparse.ArgumentParser(description="Lint an agent skill directory.")
    parser.add_argument("skill_dir")
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    args = parser.parse_args()

    skill_dir = Path(args.skill_dir).resolve()
    entry = skill_dir / "SKILL.md"
    if not entry.is_file():
        print(f"ERROR: {entry} not found", file=sys.stderr)
        return 2

    lines = read_lines(entry)
    fm, body_start = parse_frontmatter(lines)
    if fm is None:
        add("ERROR", "FM-NAME", entry.name, 1, "Missing or unterminated YAML frontmatter.")
        body_start = 0
    else:
        check_frontmatter(entry, fm)
    check_entry_body(entry, lines, body_start)
    linked = check_links(entry, True)
    for md in sorted(skill_dir.rglob("*.md")):
        if md.resolve() != entry.resolve() and not is_skipped(skill_dir, md):
            check_links(md, False)
    check_orphans(skill_dir, entry, linked)
    check_markdown_files(skill_dir, entry, body_start)
    check_placeholders(skill_dir)
    check_vague_criteria(skill_dir, entry)
    check_script_risks(skill_dir)
    check_evals(skill_dir)

    for f in findings:
        fp = Path(f["file"])
        if fp.is_absolute():
            try:
                fp = fp.relative_to(skill_dir)
            except ValueError:
                pass
        f["file"] = fp.as_posix()
    errors = sum(f["severity"] == "ERROR" for f in findings)
    warns = sum(f["severity"] == "WARN" for f in findings)
    if args.json:
        print(json.dumps({"skill": skill_dir.name, "errors": errors, "warnings": warns,
                          "findings": findings}, ensure_ascii=False, indent=2))
    else:
        print(f"lint_skill: {skill_dir.name}")
        for f in findings:
            loc = f["file"] + (f":{f['line']}" if f["line"] else "")
            print(f"[{f['severity']}] {f['rule']} {loc} - {f['message']}")
        print(f"Summary: {errors} error(s), {warns} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
