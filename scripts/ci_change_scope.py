from __future__ import annotations

import re
import sys


DOCS_ONLY_PATH = re.compile(r"^(README\.md|CHANGELOG\.md|CITATION\.cff|LICENSE|assets/.*|docs/.*\.md)$")


def change_scope(paths: list[str]) -> str:
    changed = [path for path in paths if path]
    if changed and all(
        DOCS_ONLY_PATH.fullmatch(path) and not path.startswith("docs/preregistrations/") for path in changed
    ):
        return "docs-only"
    return "full"


if __name__ == "__main__":
    print(change_scope(sys.stdin.read().splitlines()))
