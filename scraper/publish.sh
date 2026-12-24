#!/usr/bin/env bash
# Starts the workflow deploy-page, which publishes what the state branch holds. The daily workflow does not publish by itself:
# a second artifact of one run is not always found by the publishing step (2026-12-24: "No artifacts named github-pages").
#   publish.sh        always
#   publish.sh check  only when the page on the web does not show the data in site/ (each run checks this, so a failed
#                     publication is made up for at the next back-up time)
set -eu
PAGE="${PAGE:-https://alsomindtech.github.io/world-dog-roster}"
updated() { python3 -c "import json, sys; print(json.load(sys.stdin)['updated'])" 2>/dev/null || true; }
if [ "${1:-}" = check ]; then
  need=0
  for list in "" cat/ other/; do
    [ -f "site/${list}data/summary.json" ] || continue
    here=$(updated < "site/${list}data/summary.json")
    web=$(curl -sf --max-time 60 "$PAGE/${list}data/summary.json?run=${GITHUB_RUN_ID:-0}" | updated || true)
    if [ "$here" != "$web" ]; then need=1; echo "/$list: saved $here, on the web ${web:-nothing}"; fi
  done
  if [ $need = 0 ]; then echo "the page shows the saved data"; exit 0; fi
fi
gh workflow run deploy-page.yml --ref main
echo "publishing started"
