"""Synchronize only existing CASHBRAIN menu and breadcrumb lists in a site copy."""
import argparse
from pathlib import Path
import re
import runpy

# The hyphenated checker is also the single source of routes and exceptions.
rules = runpy.run_path(str(Path(__file__).with_name("check-navigation.py")))
ROOT = rules["ROOT"]
MENU = re.compile(r'<details class="cb-menu">\s*<summary>Усі формати</summary>\s*'
                  r'<ul>(?P<items>.*?)</ul>\s*</details>', re.S)
TRAIL = re.compile(r'<nav class="cb-shell-width" aria-label="Хлібні крихти">\s*'
                   r'<ol>(?P<items>.*?)</ol>\s*</nav>', re.S)


def replace_list(source, pattern, items):
    matches = list(pattern.finditer(source))
    if len(matches) != 1:
        raise ValueError("missing or ambiguous navigation list")
    start, end = matches[0].span("items")
    old = source[start:end]
    if re.sub(r">\s+<", "><", old.strip()) == "".join(items):
        return source
    # Keep the original compact or indented format, including CRLF.
    leading = old[:len(old) - len(old.lstrip())]
    trailing = old[len(old.rstrip()):] if old.strip() else ""
    if "\n" in trailing:
        trailing = ("\r\n" if "\r\n" in trailing else "\n") + trailing.rsplit("\n", 1)[1]
    return source[:start] + leading + leading.join(items) + trailing + source[end:]


def synchronize(path, source):
    crumbs = rules["breadcrumb_items"](path, source)
    updated = replace_list(source, MENU, rules["menu_items"](path))
    if crumbs:
        updated = replace_list(updated, TRAIL, crumbs)
    issues = list(rules["check_layout"](path, updated, rules["Page"](updated)))
    if issues:
        raise ValueError(", ".join(issues))
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="apply changes in the isolated copy")
    args = parser.parse_args()
    changes = {}
    skipped = 0
    for file in sorted(ROOT.rglob("*.html")):
        path = file.relative_to(ROOT)
        if path in rules["AUTONOMOUS"]:
            skipped += 1
            continue
        source = file.read_bytes().decode("utf-8")
        try:
            updated = synchronize(path, source)
        except ValueError as exc:
            raise SystemExit(f"{path}: {exc}") from exc
        if source != updated:
            changes[file] = updated
    # Preflight all pages before the first write.
    for file, updated in changes.items():
        print(file.relative_to(ROOT))
        if args.write:
            file.write_bytes(updated.encode("utf-8"))
    print(f"mode={'write' if args.write else 'preview'} changes={len(changes)} skipped={skipped}")


if __name__ == "__main__":
    main()
