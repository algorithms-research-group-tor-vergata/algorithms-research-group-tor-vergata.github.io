#!/usr/bin/env python3
"""Build ARGV's static website. Source paths are relative to this file."""

import argparse
import sys
from pathlib import Path

from generator.build import build_site
from generator.content import ContentError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Output directory (default: project dist/)")
    parser.add_argument("--base-path", help="URL prefix, e.g. /group/")
    parser.add_argument("--site-url", help="Public origin for canonical URLs, e.g. https://username.github.io")
    parser.add_argument("--include-drafts", action="store_true", help="Include draft news for review")
    parser.add_argument("--check", action="store_true", help="Validate without replacing output")
    args = parser.parse_args()
    try:
        result = build_site(Path(__file__).resolve().parent, **vars(args))
    except (ContentError, OSError) as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1
    if result.output is None:
        print(f"Check passed: {result.page_count} pages; all internal links and assets resolve.")
    else:
        print(f"Built {result.page_count} pages and {result.asset_count} assets in {result.output}")
    if args.include_drafts:
        print("Draft news included. Use the default build for publication.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
