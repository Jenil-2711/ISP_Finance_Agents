"""Scan the repository's files for anything that looks like a secret. Exit 1 if any is found.

Scans every file Git tracks and every new file not yet added; ignored files (.env) are skipped on purpose.
Run: python scripts/secret_scan.py   (also run by tests/test_secret_scan.py)
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()
# Exact paths skipped: this scanner, and its own test, which holds fake secrets on purpose (never skip by file name alone);
# and the 3D website's pinned, unmodified copy of supabase-js 2.49.4, whose minified code (apikey:this.supabaseKey) looks like an assignment but holds no key.
EXEMPT = {SELF, (ROOT / "tests" / "test_secret_scan.py").resolve(), (ROOT / "3d-website" / "site" / "vendor" / "supabase.js").resolve()}

# Keys with a recognisable shape
PATTERNS = {
    "Anthropic key": re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}"),
    "OpenAI key": re.compile(r"\bsk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{32,}"),
    "Stripe key": re.compile(r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{16,}"),
    "AWS access key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "AWS secret key": re.compile(r"(?i)aws.{0,20}(?:secret|private).{0,20}[=:]\s*[\"']?[A-Za-z0-9/+=]{40}\b"),
    "GitHub token": re.compile(r"\b(?:ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"),
    "Hugging Face token": re.compile(r"\bhf_[A-Za-z0-9]{30,}"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "Slack webhook": re.compile(r"https://hooks\.slack\.com/services/[A-Za-z0-9/]{20,}"),
    "JSON web token": re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    "Private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY"),
    "Password in a URL": re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/:@]+:[^\s/:@]{3,}@[^\s/]+"),
}
# A name that says "secret" assigned a real-looking value: KEY=..., "api_key": "...", export TOKEN=..., password: ...
ASSIGNED = re.compile(r"(?i)\b[\w.-]*(?:api[_-]?key|secret|token(?!s)|passwd|password|pwd|private[_-]?key)[\w.-]*[\"']?\s*[:=]\s*[\"']?(?P<v>[^\s\"'#,;)]{10,})")
PLACEHOLDER = re.compile(r"(?i)(your|example|placeholder|changeme|change-me|replace|goes-here|dummy|sample|test|xxxx|\*{4}|<|>|\$\{|\{\{|\(|\[|\bnone\b|\bnull\b|os\.environ|getenv|get_)")
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".pdf", ".docx", ".pptx", ".xlsx", ".zip", ".gz", ".ico"}


def files() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    return [ROOT / f for f in out if f and (ROOT / f).suffix.lower() not in SKIP_SUFFIXES and (ROOT / f).is_file() and (ROOT / f).resolve() not in EXEMPT]


def read(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8", "utf-16", "latin-1"):  # a secret in another encoding is still a secret
        try:
            return raw.decode(enc)
        except UnicodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def scan_text(text: str) -> list[tuple[str, int]]:
    found = []
    for label, pat in PATTERNS.items():
        for m in pat.finditer(text):
            if re.search(r"(?i)x{6,}|\*{4}|<[^>]*>", m.group(0)):  # an obvious placeholder such as sk-ant-xxxxxxxx
                continue
            found.append((label, text.count("\n", 0, m.start()) + 1))
    for m in ASSIGNED.finditer(text):
        v = m.group("v")
        if not PLACEHOLDER.search(v) and len(set(v)) > 4 and not re.fullmatch(r"[A-Za-z_][A-Za-z_.]*", v):  # a code expression such as max_tokens is not a secret
            found.append(("Secret assigned a value", text.count("\n", 0, m.start()) + 1))
    return found


def scan() -> list[tuple[str, str, int]]:
    return [(str(f.relative_to(ROOT)), label, line) for f in files() for label, line in scan_text(read(f))]


if __name__ == "__main__":
    hits = scan()
    for path, label, line in hits:
        print(f"{path}:{line}: looks like a {label}")
    print("secret scan:", "FOUND SOMETHING" if hits else "clean")
    sys.exit(1 if hits else 0)
