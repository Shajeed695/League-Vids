"""Check staged or committed paths. Run from the repository root before pushing."""

import re
import subprocess

PUBLIC = re.compile(
    r"(?:(?:README|AGENTS|Design Decisions|Development Roadmap|Regression guide"
    r"|League Editing Guidelines|League Tools Guide)[.]md"
    r"|[.]gitignore|ruff[.]toml|League Edit[.]cmd|[.]github/workflows/public[.]yml"
    r"|LeagueTools/(?:[a-z_0-9]+[.]py|requirements(?:-ci)?[.]txt"
    r"|(?:digits|expectations)[.]json))"
)


if __name__ == "__main__":
    paths = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
    rejected = [p for p in paths if p and not PUBLIC.fullmatch(p)]
    if rejected:
        raise SystemExit(
            f"{len(rejected)} unapproved tracked paths. Review git ls-files locally."
        )
