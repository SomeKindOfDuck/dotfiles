#!/usr/bin/env bash
set -euo pipefail

# Requires installed editor build tools and network access for the locked plugins.
# All Neovim settings, plugins, parsers and caches live in a temporary directory.
repo_dir="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
test_root="$(mktemp -d "${TMPDIR:-/tmp}/dotfiles-nvim-bootstrap.XXXXXX")"
trap 'rm -rf -- "$test_root"' EXIT

export XDG_CONFIG_HOME="$test_root/config"
export XDG_DATA_HOME="$test_root/data"
export XDG_STATE_HOME="$test_root/state"
export XDG_CACHE_HOME="$test_root/cache"
export NVIM_APPNAME=nvim
export DOTFILES_NVIM_SETUP="$repo_dir/scripts/setup-nvim.lua"
export DOTFILES_NVIM_SMOKE="$repo_dir/tests/smoke-nvim.lua"

mkdir -p "$XDG_CONFIG_HOME/nvim"
cp -a "$repo_dir/private_dot_config/nvim/." "$XDG_CONFIG_HOME/nvim/"

# The first invocation starts without even lazy.nvim installed; the second checks retries.
for phase in fresh retry; do
    printf 'Neovim bootstrap: %s\n' "$phase"
    nvim --headless --cmd 'let g:dotfiles_bootstrap = 1' \
        '+lua dofile(vim.env.DOTFILES_NVIM_SETUP)'
done

# Normal startup must still load Tree-sitter eagerly and preserve editor behavior.
nvim --headless '+lua dofile(vim.env.DOTFILES_NVIM_SMOKE)'
