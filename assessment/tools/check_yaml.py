"""Check configuration text before commit, including valid UTF-8 with mojibake."""
import sys
from pathlib import Path

import yaml


def main(paths):
    failed = False
    for path in paths:
        try:
            text = Path(path).read_text(encoding="utf-8-sig")
            yaml.safe_load(text)
            if any(marker in text for marker in ("\ufffd", "Ã¡", "áº", "á»", "â€“", "Ä‘")):
                raise ValueError("possible damaged text encoding")
        except (OSError, ValueError, yaml.YAMLError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
