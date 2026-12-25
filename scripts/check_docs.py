"""Check Markdown relative file links and whitespace using only the standard library.

This checks file targets, not anchors, remote URLs, or rendered Mermaid diagrams.
"""

from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"!?\[[^\]\n]*\]\(<?([^\s)>]+)>?(?:\s+\"[^\"]*\")?\)")


def main():
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT, check=True, capture_output=True,
    )
    files = sorted({ROOT / name for name in result.stdout.decode("utf-8").split("\0")
                    if name.endswith(".md")})
    errors = []
    link_count = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        if text and not text.endswith("\n"):
            errors.append(f"{path.relative_to(ROOT)}: missing final newline")
        in_fence = False
        fence_char = ""
        fence_size = 0
        for number, line in enumerate(text.splitlines(), 1):
            location = f"{path.relative_to(ROOT)}:{number}"
            if line.rstrip() != line:
                errors.append(f"{location}: trailing whitespace")
            fence = re.match(r"^\s*(`{3,}|~{3,})", line)
            if fence:
                marker = fence.group(1)
                if not in_fence:
                    in_fence, fence_char, fence_size = True, marker[0], len(marker)
                elif marker[0] == fence_char and len(marker) >= fence_size:
                    in_fence = False
                continue
            if in_fence:
                continue
            for match in LINK.finditer(line):
                url = urlsplit(match.group(1))
                if url.scheme or url.netloc or not url.path:
                    continue
                link_count += 1
                target = (ROOT if url.path.startswith("/") else path.parent) / unquote(url.path).lstrip("/")
                if not target.exists():
                    errors.append(f"{location}: missing target {url.path}")
    if errors:
        print("\n".join(errors))
        return 1
    print(f"OK: {len(files)} Markdown files, {link_count} local file links. "
          "Anchors, remote URLs and diagram rendering are not checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
