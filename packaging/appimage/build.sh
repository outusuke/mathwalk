#!/usr/bin/env bash
# Build MathWalk-x86_64.AppImage. Needs Python 3.9+ and internet. Run from anywhere.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

mkdir "$work/src"
cp -r "$root/mathwalk" "$work/src/mathwalk"
cat > "$work/src/pyproject.toml" <<'TOML'
[build-system]
requires = ["setuptools"]
build-backend = "setuptools.build_meta"
[project]
name = "mathwalk"
version = "1.0"
dependencies = ["sympy>=1.12"]
[tool.setuptools.packages.find]
include = ["mathwalk*"]
[tool.setuptools.package-data]
mathwalk = ["web/*", "web/vendor/katex/*", "web/vendor/katex/fonts/*", "web/vendor/html2canvas/*"]
TOML

cp -r "$here/recipe" "$work/recipe"
printf '%s\nPySide6-Essentials\nPySide6-Addons\n' "$work/src" > "$work/recipe/requirements.txt"

python3 -m venv "$work/venv"
"$work/venv/bin/pip" install -q python-appimage
(cd "$work" && "$work/venv/bin/python-appimage" build app -p "${PYTHON_VERSION:-3.12}" recipe)
mv "$work"/*.AppImage "$here/MathWalk-x86_64.AppImage"
echo "Built $here/MathWalk-x86_64.AppImage"
