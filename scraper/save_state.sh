#!/usr/bin/env bash
# Saves the folder site/ to the state branch (one commit, replaced every time): the next run starts from it.
set -eu
cd site
rm -rf .git
git init -q -b state
git config user.name "dog-roster-bot"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -A
git commit -qm "data $(date -u +%F)"
git push -qf "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" state
rm -rf .git
