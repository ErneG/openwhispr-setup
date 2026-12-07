#!/usr/bin/env bash
# Print OpenWhispr's default cleanup prompt (the text in Prompt Studio → View).
# Usage: scripts/get_default_prompt.sh [ui-language] [path-to-app.asar]
# Defaults: language "en", macOS app path. Needs Node (npx) and Python 3.
set -euo pipefail
LANG_CODE="${1:-en}"
ASAR="${2:-/Applications/OpenWhispr.app/Contents/Resources/app.asar}"
[ -f "$ASAR" ] || { echo "app.asar not found: $ASAR (pass the path as the 2nd argument)" >&2; exit 1; }
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
npx --yes @electron/asar extract-file "$ASAR" "src/locales/$LANG_CODE/prompts.json" >/dev/null 2>&1 \
  && mv prompts.json "$TMP/prompts.json" 2>/dev/null \
  || { npx --yes @electron/asar extract "$ASAR" "$TMP/app" >/dev/null; cp "$TMP/app/src/locales/$LANG_CODE/prompts.json" "$TMP/prompts.json"; }
python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["cleanupPrompt"])' "$TMP/prompts.json"
