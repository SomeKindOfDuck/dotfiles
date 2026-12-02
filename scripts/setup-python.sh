#!/usr/bin/env bash
set -euo pipefail

# Run after chezmoi apply. uv and system R must already be installed.
repo_dir="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
uv_bin="${UV_BIN:-uv}"

command -v "$uv_bin" >/dev/null
command -v R >/dev/null

# Keep the tool runtimes; use the already-installed uv Python 3.11 patch release.
"$uv_bin" python install --no-bin 3.10.12 3.12.7
"$uv_bin" python install --default 3.11.15

"$uv_bin" tool install --managed-python --python 3.10.12 \
    --constraints "$repo_dir/setup/python/radian.txt" radian==0.6.6
"$uv_bin" tool install --managed-python --python 3.10.12 Pygments==2.15.1
"$uv_bin" tool install --managed-python --python 3.12.7 \
    --constraints "$repo_dir/setup/python/pynvim.txt" pynvim==0.6.0
"$uv_bin" tool install --managed-python --python 3.11.15 isort==5.13.2

# Warm the REPL cache without discovering or modifying a project environment.
(cd / && "$uv_bin" run --no-project --managed-python --python 3.11.15 \
    --with 'ipython>=8.12,<9' python -m IPython --version)

printf '%s\n' 'Python tools are ready. Open a new terminal to use the updated fish configuration.'
