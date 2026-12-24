#!/usr/bin/env bash
set -euo pipefail

REPO=aloki-alok/mctop.org
BOARD="${MCTOP_BOARD:-$HOME/mctop-runs/board.json}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

raw() { gh api "repos/$REPO/contents/$1" -H "Accept: application/vnd.github.raw"; }

raw data/refresh.py > "$work/refresh.py"
raw data/registry-servers.json.gz > "$work/registry-servers.json.gz"
gzip -c "$BOARD" > "$work/fresh.json.gz"
python3 "$work/refresh.py" "$work/fresh.json.gz" "$work"
gh release upload registry-scan "$work/registry-servers.json.gz" --repo "$REPO" --clobber
