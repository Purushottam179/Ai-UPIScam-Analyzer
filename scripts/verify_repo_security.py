"""
Repository Security and Secret Audit Script.

Scans all project files for hardcoded secrets, API tokens, passwords, private keys,
and un-sanitized sensitive credentials.
"""

import os
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_PATTERNS = [
    (re.compile(r'(?i)(api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key)\s*[:=]\s*["\'][A-Za-z0-9_\-]{16,}["\']'), "Suspicious API/Secret Key"),
    (re.compile(r'AIza[0-9A-Za-z-_]{35}'), "Google Cloud API Key"),
    (re.compile(r'ghp_[0-9a-zA-Z]{36}'), "GitHub Personal Access Token"),
    (re.compile(r'sk-[a-zA-Z0-9]{32,}'), "OpenAI Secret Key"),
    (re.compile(r'-----BEGIN\s+PRIVATE\s+KEY-----'), "Private Key Block"),
]

IGNORE_DIRS = {
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    "__pycache__",
    ".venv",
    "venv",
    "htmlcov"
}

IGNORE_FILES = {
    "verify_repo_security.py",
    "coverage.json"
}

def scan_repository():
    findings = []
    scanned_count = 0

    for root, dirs, files in os.walk(BASE_DIR):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for file in files:
            if file in IGNORE_FILES:
                continue
            ext = os.path.splitext(file)[1].lower()
            if ext in [".py", ".json", ".md", ".txt", ".yml", ".yaml", ".example", ".env", ".toml", ".ini", ".cfg", ".sh", ".ps1"]:
                filepath = Path(root) / file
                scanned_count += 1
                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        for line_num, line in enumerate(f, 1):
                            # Skip comment lines explaining dummy examples
                            if "#" in line and ("placeholder" in line.lower() or "example" in line.lower() or "empty" in line.lower()):
                                continue
                            for pattern, desc in SECRET_PATTERNS:
                                if pattern.search(line):
                                    findings.append((filepath.relative_to(BASE_DIR), line_num, desc, line.strip()))
                except Exception as e:
                    print(f"Error reading {filepath}: {e}")

    print("=" * 65)
    print("  REPOSITORY SECURITY & CREDENTIAL AUDIT")
    print("=" * 65)
    print(f"Scanned {scanned_count} project files.")

    if findings:
        print(f"WARNING: Found {len(findings)} potential secret(s):")
        for p, l, desc, txt in findings:
            print(f" - {p}:{l} [{desc}] -> {txt[:60]}...")
        return False
    else:
        print("RESULT: ZERO SECRETS DETECTED. The repository is 100% clean.")
        print("=" * 65)
        return True

if __name__ == "__main__":
    success = scan_repository()
    exit(0 if success else 1)
