"""Stops a coding agent from opening a file that holds keys (.env and its kin). Claude Code runs it before every tool call (.claude/settings.json).

The deny rules in the settings cover the reading tools and commands such as cat and head; they do not cover `python -c "open('.env')"` or `grep -r`
(code.claude.com/docs/en/permissions). This looks for the file's name anywhere in the call. .env.example holds names only and stays readable.

It is a guard, not a wall: a command that hides the name (joining the letters at run time, or `cat .e*`) still gets past it. So the real keys stay
in Render's settings, and a laptop's .env holds a free key that can be replaced in a minute (docs/security/keys-and-leaks.md).
"""

import json
import re
import sys

SECRET_FILE = re.compile(r"(?<![\w.])\.env(?!\.example\b)(?:\.[\w-]+)*(?![\w-])|\.env\*|(?<![\w.-])(?:id_rsa|id_ed25519)\b|(?<![\w/])secrets/", re.I)
FIELDS = ("command", "file_path", "path", "pattern", "glob", "notebook_path")
MESSAGE = "Blocked: this touches a file that holds keys (.env or similar). Ask the person to do it. Use .env.example for the names of the settings."


def names_a_secret_file(tool_input: dict) -> bool:
    return any(SECRET_FILE.search(str(tool_input.get(f) or "")) for f in FIELDS)


def main() -> int:
    try:
        tool_input = json.load(sys.stdin).get("tool_input") or {}
    except (ValueError, AttributeError):
        return 0  # not a call we can read: the deny rules still apply
    if names_a_secret_file(tool_input):
        print(MESSAGE, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
