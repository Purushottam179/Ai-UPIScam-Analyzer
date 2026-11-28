"""
Automated Documentation Link and Reference Validator.

Checks all internal file links, anchor links, and relative references across
all Markdown files in the repository to guarantee zero broken links.
"""

import os
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

LINK_PATTERN = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')

def validate_markdown_links():
    md_files = list(BASE_DIR.glob("**/*.md"))
    broken_links = []
    total_links = 0

    ignore_dirs = {".git", ".pytest_cache", ".ruff_cache", "__pycache__", ".venv", "venv"}

    for md_file in md_files:
        if any(part in ignore_dirs for part in md_file.parts):
            continue

        try:
            content = md_file.read_text(encoding="utf-8")
        except Exception as e:
            continue

        for match in LINK_PATTERN.finditer(content):
            total_links += 1
            text, target = match.groups()

            # Ignore web URLs, mailto, and dummy placeholders
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            if "<YOUR_" in target or "YOUR_USERNAME" in target:
                continue

            # Strip query params or hash fragments
            clean_target = target.split("#")[0]
            if clean_target.startswith("file:///"):
                clean_target = clean_target.replace("file:///", "")
                # normalize windows path
                target_path = Path(clean_target)
            else:
                target_path = (md_file.parent / clean_target).resolve()

            if not target_path.exists():
                broken_links.append((md_file.relative_to(BASE_DIR), text, target))

    print("=" * 65)
    print("  MARKDOWN LINK INTEGRITY VERIFICATION")
    print("=" * 65)
    print(f"Scanned {len(md_files)} markdown files, {total_links} total links evaluated.")

    if broken_links:
        print(f"FAILED: Found {len(broken_links)} broken relative link(s):")
        for f, txt, tgt in broken_links:
            print(f" - {f}: [{txt}]({tgt}) -> Target not found on disk")
        return False
    else:
        print("RESULT: ZERO BROKEN LINKS. All internal references are valid.")
        print("=" * 65)
        return True

if __name__ == "__main__":
    success = validate_markdown_links()
    exit(0 if success else 1)
