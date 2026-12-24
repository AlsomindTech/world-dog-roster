#!/usr/bin/env bash
# Puts the page and the descriptions next to the data in site/. The same page serves every list: the dogs at /, the cats
# at /cat/, all other animals at /other/; each reads the data of its own folder. Used by the daily and the page workflow.
set -eu
cp docs/index.html site/index.html
cp README.md site/README.md  # shown on the sources page
for list in cat other; do
  mkdir -p "site/$list"
  cp docs/index.html "site/$list/index.html"
  cp "docs/README.$list.md" "site/$list/README.md"
done
touch site/.nojekyll
