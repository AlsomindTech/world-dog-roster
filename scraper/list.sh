#!/usr/bin/env bash
# One of the lists that come after the dogs (SPECIES=cat or other): read its sources, compare, translate new text.
# It writes only in site/<list>, so it cannot stop or change the dog list. When the reading fails or takes too long,
# yesterday's files are put back (the page hides a list that is too old). Used by .github/workflows/daily.yml.
set -u
dir="${SITE_DIR:-site}/$SPECIES"
keep="/tmp/before-$SPECIES"
mkdir -p "$dir"
rm -rf "$keep"
cp -a "$dir" "$keep"

only="${ONLY_INPUT:-}"
if [ -z "$only" ]; then only="${RETRY:-}"; fi
if [ "${EVENT:-}" = "push" ]; then only=$(grep -v '^#' run_now.txt | tr -d ' \n'); fi
echo "$SPECIES - sources this run: ${only:-all}"
if [ -n "$only" ]; then export TRANSLATE_SECONDS=300; fi  # a run of a few sources is published soon; the rest is translated by the daily run
if ! ONLY_SOURCES="$only" timeout "${READ_MINUTES:-100}m" python scraper/run.py; then
  echo "::error::$SPECIES: the reading failed; yesterday's list is put back"
  rm -rf "$dir"
  cp -a "$keep" "$dir"
  exit 1
fi

if ! timeout "${TRANSLATE_MINUTES:-45}m" python scraper/translate.py; then
  echo "::warning::$SPECIES: the translation stopped early; the rest is translated tomorrow"
fi
new="$HOME/.cache/quickmt-models/.new"  # written when a translation model was downloaded: the workflow then saves the models
if [ -f "$new" ]; then rm "$new"; echo "new=1" >> "${GITHUB_OUTPUT:-/dev/null}"; fi
