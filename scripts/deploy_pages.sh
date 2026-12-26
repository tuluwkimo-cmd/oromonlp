#!/bin/sh
# Build the demo and publish site/ to the gh-pages branch (GitHub Pages).
set -e
cd "$(dirname "$0")/.."
python scripts/build_site.py
cd site
rm -rf .git
git init -q -b gh-pages
git -c core.autocrlf=false add -A
git -c user.name="Tulu Wario Kimo" -c user.email="263893399+tuluwkimo-cmd@users.noreply.github.com" commit -qm "Publish demo"
git push -qf https://github.com/tuluwkimo-cmd/oromonlp.git gh-pages
rm -rf .git
