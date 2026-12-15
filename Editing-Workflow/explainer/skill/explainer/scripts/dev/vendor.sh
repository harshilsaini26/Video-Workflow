#!/usr/bin/env bash
# vendor.sh <folder>: the free libraries the explainer's pages load, copied locally so renders and the browser checks
# work offline (the same steps as the explainer README § 2): GSAP, KaTeX, Lucide, three.js, Simple Icons.
# Use it as EXPLAINER_VENDOR for the tests, or as .claude/skills/explainer/assets/vendor for a project.
set -euo pipefail
V="${1:?give the folder to fill, e.g. .claude/skills/explainer/assets/vendor}"
mkdir -p "$V/katex" "$V/lucide" "$V/three" "$V/simple-icons"
cd "$V"
npm pack --silent gsap@3.14.2 katex@0.16.11 lucide-static@0.454.0 three@0.169.0 simple-icons@13.21.0 >/dev/null 2>&1
for f in *.tgz; do mkdir -p "x-$f" && tar -xzf "$f" -C "x-$f"; done
cp x-gsap-*/package/dist/gsap.min.js .
cp -R x-katex-*/package/dist/katex.min.js x-katex-*/package/dist/katex.min.css x-katex-*/package/dist/fonts katex/
cp x-lucide-static-*/package/icons/*.svg lucide/
cp x-three-*/package/build/three.module.min.js three/
cp -R x-simple-icons-*/package/icons x-simple-icons-*/package/_data simple-icons/
rm -rf x-* ./*.tgz
echo "vendor ready in $(pwd)"
