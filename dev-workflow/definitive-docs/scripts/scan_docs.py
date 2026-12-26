#!/usr/bin/env python3
"""Find candidate non-definitive prose in docs and comments.

This is a heuristic candidate finder. It cannot distinguish durable rationale
("batch size is 500 because the API caps payloads at 1MB") from change
narration ("batch size should be 500 instead of 200"). Every hit requires
human or model judgment. Do not bulk-apply substitutions to its output.

Usage:
    python scan_docs.py docs/ CLAUDE.md
    python scan_docs.py . --category hedging,temporal_rot
    python scan_docs.py . --include-source --format json
"""

import argparse
import ast
import io
import json
import os
import re
import sys
import tokenize

DOC_EXTS = {".md", ".mdx", ".markdown", ".rst", ".txt", ".adoc"}

# Line-comment markers, by source extension. Used only when --include-source
# is set, to avoid flagging string literals and identifiers in code.
COMMENT_MARKERS = {
    ".py": ("#",), ".rb": ("#",), ".sh": ("#",), ".bash": ("#",), ".zsh": ("#",),
    ".yml": ("#",), ".yaml": ("#",), ".toml": ("#",), ".tf": ("#",), ".pl": ("#",),
    ".js": ("//", "*", "/*"), ".jsx": ("//", "*", "/*"), ".ts": ("//", "*", "/*"),
    ".tsx": ("//", "*", "/*"), ".go": ("//", "*", "/*"), ".java": ("//", "*", "/*"),
    ".c": ("//", "*", "/*"), ".h": ("//", "*", "/*"), ".cc": ("//", "*", "/*"),
    ".cpp": ("//", "*", "/*"), ".hpp": ("//", "*", "/*"), ".cs": ("//", "*", "/*"),
    ".rs": ("//", "*", "/*"), ".swift": ("//", "*", "/*"), ".kt": ("//", "*", "/*"),
    ".php": ("//", "#", "*", "/*"), ".scala": ("//", "*", "/*"), ".sql": ("--",),
    ".lua": ("--",), ".hs": ("--",), ".ex": ("#",), ".exs": ("#",),
}

# Files that exist to record history. Definitizing these destroys their point.
HISTORY_NAME = re.compile(
    r"(?:(?:CHANGELOG|CHANGES|HISTORY|NEWS|RELEASES?|RELEASE[ _-]NOTES|UPGRADING|"
    r"MIGRATING)(?:[ ._-]?v?[\d.]+)?|(?:.*[ ._-])?handoff|ADR[ _-]?\d+.*|"
    r".*(?:post-?mortem|retrospective|migration guide).*)$", re.IGNORECASE)
EXEMPT_DIR_PATTERNS = [
    ".git", "node_modules", "vendor", "dist", "build", "target", ".venv", "venv",
    "__pycache__", ".next", ".tox", "site-packages", ".mypy_cache", ".pytest_cache",
    "adr", "adrs", "decisions", "rfcs", "rfc", "migrations", "migration",
    "changelog", "changelogs", "postmortems", "retrospectives",
]
# Of these, the ones that never hold anybody's docs. The others are named when
# they are left out, because a "build" or "target" folder can hold some.
NOT_WORTH_NAMING = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", ".next", ".tox",
    "site-packages", ".mypy_cache", ".pytest_cache",
}

CATEGORIES = {
    "change_narration": (
        "Describes a delta from a state the reader cannot see",
        r"\b(should (?:now )?be|should instead|instead of|rather than before|"
        r"changed (?:from|to)|change[ds] this|updated to|has been updated|"
        r"renamed to|was renamed|switched to|swapped (?:to|for)|"
        r"now (?:uses?|returns?|accepts?|requires?|supports?|defaults?|points?)|"
        r"no longer|used to (?:be|use|return)|previously|formerly|"
        r"has been (?:changed|moved|removed|replaced|renamed)|"
        r"we (?:changed|moved|removed|added|switched|replaced|renamed)|"
        r"replaced (?:with|by)|as opposed to before|"
        r"the (?:old|former|previous) (?:value|behavior|version|implementation))\b"
    ),
    "research_narration": (
        "Reports how the fact was established instead of the fact",
        r"\b(based on (?:a |the |my )?(?:search|grep|review|reading|inspection|"
        r"analysis|look)|after (?:checking|searching|reviewing|reading|inspecting|"
        r"looking)|upon (?:checking|review|inspection)|per (?:the user|"
        r"(?:the |your )?(?:request|clarification|instruction))|"
        r"according to my|from what I (?:can tell|found|see)|as established|"
        r"I (?:found|checked|searched|verified|confirmed|noticed)|having (?:checked|reviewed|read)|"
        r"(?:my|the) investigation)\b"
    ),
    "hedging": (
        "Transfers the writer's uncertainty to every future reader",
        r"\b(should probably|probably|might be|may be|seems? to|appears? to|"
        r"I (?:think|believe|assume|suspect|expect)|presumably|it looks like|"
        r"looks like it|not (?:entirely )?sure|unclear (?:whether|if|why|how)|"
        r"possibly|perhaps|apparently|in theory|I'm guessing|"
        r"(?:most )?likely (?:because|due|the))\b"
    ),
    "temporal_rot": (
        "True only at the instant of writing",
        r"\b(currently|at present|right now|for (?:the )?(?:now|time being|moment)|"
        r"at the moment|as of (?:now|today|this writing|the time)|recently|"
        r"newly|just added|the new\b|"
        r"new (?:implementation|approach|version|system|way)|latest|"
        r"nowadays|these days|going forward|from now on|temporar(?:y|ily)|"
        r"soon|shortly|in the (?:near )?future|upcoming|not yet implemented|"
        r"still (?:being|under) (?:worked|development|discussion))\b"
    ),
    "conversational": (
        "Addresses a reader who is not there",
        r"\b(note that you|you asked|you mentioned|you wanted|let me know|"
        r"as (?:you |we )?(?:asked|requested|discussed|mentioned|agreed)|feel free to|"
        r"the user (?:prefers|asked|wants|corrected|said)|we decided|"
        r"hope(?:fully)? this helps|"
        r"remember (?:that )?we|last time|in our (?:chat|conversation|discussion)|"
        r"to answer your|your question|as you can see|"
        r"(?:I|we)'ve (?:gone ahead and|now))\b"
    ),
    "self_reference": (
        "Document narrating its own maintenance",
        r"\b(this (?:section|document|doc|file|comment|note|paragraph) "
        r"(?:was|has been|is being) (?:added|updated|written|revised|expanded|"
        r"rewritten|corrected|clarified)|fixed a bug where|this fix(?:es)?|"
        r"corrected (?:the|this|an)|the (?:earlier|previous|old) version "
        r"(?:of )?(?:this )?(?:doc|file|section|said)|added for clarity|"
        r"expanded per|per (?:review|feedback)|clarif(?:ied|ying) that)\b"
    ),
    "deferred_uncertainty": (
        "Announces the doc may be lying, assigns it to nobody",
        r"(\bTODO\b(?!\s*\([^)\s][^)]*\)\s*:)|\bFIXME\b(?!\s*\([^)\s][^)]*\)\s*:)|\bXXX\b|\bTBD\b|"
        r"\bverify (?:this|that|whether)|\bneeds? (?:verification|confirmation|"
        r"checking)|\bdouble[- ]?check|\bconfirm (?:this|that|whether)|"
        r"\bnot sure if this is (?:still )?(?:true|accurate|correct))"
    ),
}


def is_exempt(path):
    """True for history files. Folders are pruned during the walk, below the
    target only, so a checkout under /srv/build/ is still scanned."""
    stem = os.path.splitext(os.path.basename(path))[0]
    return bool(HISTORY_NAME.match(stem))


def collect_files(targets, include_source):
    """Returns the files to scan, what could not be scanned, and what was left
    out on purpose (history files, build and history folders)."""
    seen, out, skipped, left_out = set(), [], [], []
    pruned = {p.lower() for p in EXEMPT_DIR_PATTERNS}
    for target in targets:
        if os.path.isfile(target):
            candidates = [target]
        elif not os.path.isdir(target):
            skipped.append((target, "no such file or folder"))
            continue
        else:
            candidates = []
            for root, dirs, files in os.walk(
                    target, onerror=lambda e: skipped.append((e.filename, e.strerror))):
                left_out.extend(os.path.join(root, d) for d in dirs
                                if d.lower() in pruned and d.lower() not in NOT_WORTH_NAMING)
                dirs[:] = [
                    d for d in dirs
                    if (not d.startswith(".") or d in (".claude", ".github"))
                    and d.lower() not in pruned
                ]
                left_out.extend(os.path.join(root, d) for d in dirs
                                if os.path.islink(os.path.join(root, d)))
                candidates.extend(os.path.join(root, f) for f in files)
        for path in candidates:
            named = path == target
            ext = extension(path)
            wanted = ext in DOC_EXTS or (include_source and ext in COMMENT_MARKERS)
            if not wanted:
                if named:  # never skip silently what the caller asked for
                    skipped.append((path, "source file, needs --include-source"
                                    if ext in COMMENT_MARKERS else "not a doc type"))
                continue
            if is_exempt(path):
                if named:
                    skipped.append((path, "history file"))
                else:
                    left_out.append(path)
                continue
            if not os.path.isfile(path):  # a pipe, a socket or a dead link
                skipped.append((path, "not a readable file"))
                continue
            real = os.path.realpath(path)
            if real not in seen:
                seen.add(real)
                out.append(path)
    return sorted(out), skipped, sorted(left_out)


def extension(path):
    """The extension in lower case. A README without one is a doc."""
    stem, ext = os.path.splitext(os.path.basename(path))
    return ".md" if not ext and stem.upper() == "README" else ext.lower()


def read_lines(path):
    """The lines of a text file. Raises ValueError when it is not text."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw.startswith((b"\xff\xfe\0\0", b"\0\0\xfe\xff")):
        text = raw.decode("utf-32")
    elif raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    elif b"\0" in raw:
        raise ValueError("not UTF-8 text")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:  # an old Windows or Latin-1 file
            text = raw.decode("cp1252", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def doc_lines(lines):
    """Prose lines. Fenced code is skipped, because sample output is noise.
    Indented lines are kept, because most are nested list items."""
    fence = None  # (character, length) of the open fence
    held = []     # its lines, given back if it never closes
    fence_re = re.compile(r"^[\s>]*(`{3,}|~{3,})(.*)$")
    item_re = re.compile(r"^([\s>]*)(?:(?:[-*+]|\d+[.)])\s+)+(?=`{3}|~{3})")
    quoted = False
    for i, line in enumerate(lines, 1):
        f = fence_re.match(line if fence else item_re.sub(r"\1", line))
        if fence and quoted and not line.lstrip().startswith(">"):
            fence, held = None, []  # the quote ended, and its code with it
            f = fence_re.match(item_re.sub(r"\1", line))
        if fence is None:
            if f and not (f[1][0] == "`" and "`" in f[2]):
                fence, held = (f[1][0], len(f[1])), []
                quoted = line.lstrip().startswith(">")
            else:
                yield i, line
        elif f and f[1][0] == fence[0] and len(f[1]) >= fence[1] and not f[2].strip():
            fence, held = None, []
        else:
            held.append((i, line))
    yield from held


def python_lines(lines):
    """Comments and docstrings of a Python file. Raises when it does not parse."""
    source = "\n".join(lines) + "\n"
    found = {}
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                and ast.get_docstring(node, clean=False) is not None):
            doc = node.body[0]
            for n in range(doc.lineno, doc.end_lineno + 1):
                found[n] = lines[n - 1].strip()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            n = token.start[0]
            found[n] = found.get(n, token.string)  # a docstring holds its line already
    return sorted(found.items())


def comment_lines(lines, markers):
    """Comments by their markers. A marker in the middle of a line counts only
    after a space or a bracket, so that "https://..." is not one. Strings can still slip in."""
    line_markers = [m for m in markers if m not in ("*", "/*")]
    in_block = False
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if in_block:
            yield i, stripped
            in_block = "*/" not in stripped
            continue
        starts = [m.start() for mark in line_markers
                  for m in re.finditer(r"(?:^|(?<=[\s;{}),]))" + re.escape(mark), line)]
        if "/*" in markers:
            starts += [m.start() for m in re.finditer(r"(?:^|(?<=[\s{;,(]))/\*", line)]
        if starts:
            comment = line[min(starts):]
            yield i, comment
            in_block = comment.startswith("/*") and "*/" not in comment


def scannable_lines(path, skipped):
    """(lineno, text) for each line worth scanning."""
    ext = extension(path)
    try:
        lines = read_lines(path)
        if ext in DOC_EXTS:
            return list(doc_lines(lines))
        if ext == ".py":
            try:
                return python_lines(lines)
            except (SyntaxError, ValueError, RecursionError, MemoryError, tokenize.TokenError):
                skipped.append((path, "cannot be parsed as Python here: read # comments only, no docstrings"))
        return list(comment_lines(lines, COMMENT_MARKERS[ext]))
    except (OSError, ValueError) as exc:
        skipped.append((path, getattr(exc, "strerror", None) or str(exc)))
        return []


def plain(text):
    """The same text with straight apostrophes and without _emphasis_ marks."""
    return re.sub(r"(?<!\w)_+(?=\w)|(?<=\w)_+(?!\w)", " ", text.replace("\u2019", "'"))


def scan(paths, categories, include_source):
    patterns = {
        name: re.compile(spec[1], re.IGNORECASE)
        for name, spec in CATEGORIES.items()
        if name in categories
    }
    results = {}
    files, skipped, left_out = collect_files(paths, include_source)
    for path in files:
        hits = []
        for lineno, text in scannable_lines(path, skipped):
            for name, rx in patterns.items():
                for m in rx.finditer(plain(text)):
                    hits.append({
                        "line": lineno,
                        "category": name,
                        "match": m.group(0),
                        "text": text.strip()[:160],
                    })
        if hits:
            results[path] = hits
    unread = {path for path, _ in skipped}
    return results, len([f for f in files if f not in unread]), skipped, left_out


def main():
    ap = argparse.ArgumentParser(
        description="Find candidate non-definitive prose in docs and comments.",
        epilog="Heuristic only. Every hit needs judgment; never bulk-substitute.",
    )
    ap.add_argument("paths", nargs="*", default=["."],
                    help="files or directories to scan (default: .)")
    ap.add_argument("--category", default="all",
                    help="comma-separated subset: " + ",".join(CATEGORIES))
    ap.add_argument("--include-source", action="store_true",
                    help="also scan comments and Python docstrings in source files")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--list-categories", action="store_true")
    args = ap.parse_args()

    if args.list_categories:
        for name, (desc, _) in CATEGORIES.items():
            print(f"{name:22} {desc}")
        return 0

    if args.category == "all":
        cats = set(CATEGORIES)
    else:
        cats = {c.strip() for c in args.category.split(",") if c.strip()}
        if not cats:
            ap.error("--category is empty")
        unknown = cats - set(CATEGORIES)
        if unknown:
            ap.error(f"unknown categor{'y' if len(unknown) == 1 else 'ies'}: "
                     f"{', '.join(sorted(unknown))}")

    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    results, scanned, skipped, left_out = scan(
        args.paths or ["."], cats, args.include_source)
    for path, why in skipped:
        print(f"NOT SCANNED: {path}: {why}", file=sys.stderr)
    for path in left_out:
        print(f"Left out (history, build or linked): {path}", file=sys.stderr)
    if not scanned:
        print("NOT SCANNED: no file was scanned", file=sys.stderr)
    incomplete = bool(skipped) or not scanned

    if args.format == "json":
        print(json.dumps(results, indent=2))
        return 2 if incomplete else (1 if results else 0)

    if not results:
        print(f"No candidates in {scanned} scanned file(s)." +
              (" The scan is incomplete." if incomplete else ""))
        return 2 if incomplete else 0

    total = 0
    by_cat = {}
    for path, hits in results.items():
        print(f"\n{path}")
        for h in sorted(hits, key=lambda x: x["line"]):
            print(f"  {h['line']:>5}  [{h['category']}] \"{h['match']}\"")
            print(f"         {h['text']}")
            total += 1
            by_cat[h["category"]] = by_cat.get(h["category"], 0) + 1

    print(f"\n{'-' * 60}")
    print(f"{total} candidate(s) across {len(results)} file(s)")
    for name, count in sorted(by_cat.items(), key=lambda kv: -kv[1]):
        print(f"  {count:>4}  {name} - {CATEGORIES[name][0]}")
    print("\nCandidates, not verdicts. Apply the fresh-reader, twelve-month")
    print("and loss tests to each. Most legitimate prose stays as it is.")
    return 2 if incomplete else 1


if __name__ == "__main__":
    try:
        code = main()
        sys.stdout.flush()
    except BrokenPipeError:  # piped into head
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        code = 2
    sys.exit(code)
