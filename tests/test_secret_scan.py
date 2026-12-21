"""Plan item 0.8: no secret in the repository's files, and the scanner really catches secrets and ignores harmless text."""

import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("secret_scan", ROOT / "scripts" / "secret_scan.py")
secret_scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(secret_scan)


def hit(text: str) -> bool:
    return bool(secret_scan.scan_text(text))


def test_the_repository_has_no_secrets():
    assert secret_scan.scan() == []


# Test strings are assembled from pieces so this file does not contain a real-looking secret itself.
SECRETS = {
    "Anthropic key": "sk-ant-" + "api03-" + "a" * 30,
    "OpenAI project key": "sk-" + "proj-" + "A1b2C3d4" * 6,
    "Stripe live key": "sk_" + "live_" + "a1B2c3D4e5F6g7H8",
    "AWS access key": "AKIA" + "A" * 16,
    "AWS temporary key": "ASIA" + "B" * 16,
    "GitHub token": "ghp_" + "b" * 30,
    "Hugging Face token": "hf_" + "c" * 34,
    "Slack webhook": "https://hooks.slack.com/" + "services/T000/B000/" + "AbCdEfGhIjKlMnOpQrStUvWx",
    "JWT": "eyJ" + "hbGciOiJIUzI1" + "." + "eyJ" + "zdWIiOiIxMjM0" + "." + "abcDEF123456",
    "Private key": "-----BEGIN RSA " + "PRIVATE KEY-----",
    "Database URL with password": "post" + "gres://admin:Sup3rSecret@db.example.com/prod",
    "export prefix": "export ANTHROPIC_API" + "_KEY=abcdEFGH1234567890zzzz",
    "yaml style": "api_" + "key: abcd1234EFGH5678ijkl",
    "json style": '"api_' + 'key": "abcd1234EFGH5678ijkl"',
    "token name": "AUTH_" + "TOKEN=abcd1234EFGH5678ijkl",
    "password with symbols": "PASS" + "WORD=Sup3r$ecret!pass",
    "aws secret": "aws_secret_" + "access_key = " + "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
}


@pytest.mark.parametrize("label", sorted(SECRETS))
def test_the_scanner_catches_each_kind_of_secret(label):
    assert hit(SECRETS[label]), label


HARMLESS = [
    "ANTHROPIC_API" + "_KEY=",  # a blank value, as in .env.example
    "API_" + "KEY=your-key-goes-here-please",
    "PASS" + "WORD=changeme123456789",
    "ANTHROPIC_API" + "_KEY=sk-ant-" + "x" * 12,  # an obvious placeholder
    "api_key = os.environ.get('K')",
    "max_tokens=max_tokens, system=system",
    "output_tokens=resp.usage.output_tokens, cost=cost",
    "password = get_password_value_from_config",
    "The loan token amount is 5500000 rupees",
    "key: str | None = None",
]


@pytest.mark.parametrize("text", HARMLESS)
def test_the_scanner_ignores_harmless_text(text):
    assert not hit(text), text


def test_a_secret_in_another_encoding_is_still_found(tmp_path):
    f = tmp_path / "x.txt"
    f.write_bytes(("token_" + "value = " + "abcd1234EFGH5678ijkl").encode("utf-16"))
    assert hit(secret_scan.read(f))
    g = tmp_path / "y.txt"
    g.write_bytes(("ANTHROPIC_API" + "_KEY=abcdEFGH1234567890zzzz caf\xe9").encode("latin-1"))
    assert hit(secret_scan.read(g))


def test_only_three_exact_paths_are_skipped_not_any_file_with_a_similar_name(tmp_path):
    # the scanner, its own test (fake secrets on purpose), and the 3D website's pinned, unmodified supabase-js, whose minified code looks like an assignment
    listed = {f.resolve() for f in secret_scan.files()}
    vendored = (ROOT / "3d-website" / "site" / "vendor" / "supabase.js").resolve()
    assert not (listed & secret_scan.EXEMPT) and len(secret_scan.EXEMPT) == 3
    assert all(p.parent in (ROOT / "scripts", ROOT / "tests") for p in secret_scan.EXEMPT - {vendored})
    assert vendored in secret_scan.EXEMPT
    assert (ROOT / "3d-website" / "site" / "js" / "config.js").resolve() in listed  # where the Supabase keys go: always scanned
    assert (ROOT / "src" / "loanpilot" / "llm.py").resolve() in listed  # an ordinary file is scanned


def test_env_example_lists_names_only_and_is_not_ignored_but_env_is():
    example = (ROOT / ".env.example").read_text()
    assert "ANTHROPIC_API_KEY=\n" in example  # the key's value is blank
    ignored = lambda name: subprocess.run(["git", "check-ignore", "-q", name], cwd=ROOT).returncode == 0  # noqa: E731
    assert ignored(".env") and not ignored(".env.example")
