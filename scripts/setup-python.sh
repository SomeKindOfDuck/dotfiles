#!/usr/bin/env bash
set -euo pipefail

# Run after chezmoi apply. uv and system R must already be installed.
repo_dir="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
uv_bin="${UV_BIN:-uv}"

command -v "$uv_bin" >/dev/null
command -v R >/dev/null

# Keep the tool runtimes; use the already-installed uv Python 3.11 patch release.
"$uv_bin" python install --no-bin 3.12.7
"$uv_bin" python install --default 3.11.15

# radian and the IPython wrapper/runtime are intentionally held at their current versions.
if [[ "$(Rscript --vanilla -e 'cat(getRversion() < "4.5")')" != "TRUE" ]]; then
    printf '%s\n' 'radian is deferred on R >= 4.5; Neovim uses R when radian is absent.'
elif ! radian --version 2>/dev/null | grep -q '0\.6\.6'; then
    "$uv_bin" python install --no-bin 3.10.12
    "$uv_bin" tool install --managed-python --python 3.10.12 \
        --constraints "$repo_dir/setup/python/radian.txt" radian==0.6.6
fi
"$uv_bin" tool install --upgrade --managed-python --python 3.12.7 Pygments==2.21.0
"$uv_bin" tool install --upgrade --managed-python --python 3.12.7 \
    --constraints "$repo_dir/setup/python/pynvim.txt" pynvim==0.6.0
"$uv_bin" tool install --upgrade --managed-python --python 3.11.15 isort==9.0.2

printf '%s\n' 'Python tools are ready. Open a new terminal to use the updated fish configuration.'
