#!/usr/bin/env bash
set -euo pipefail

# Also works when downloaded on its own. Run as your normal login user.
repo_dir="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -f "$repo_dir/scripts/bootstrap.py" ]]; then
    repo_dir="$HOME/.local/share/chezmoi"
    case " ${*} " in
        *' --help '*|*' -h '*|*' --dry-run '*|*' --check '*)
            if [[ ! -f "$repo_dir/scripts/bootstrap.py" ]]; then
                printf '%s\n' 'Clone https://github.com/SomeKindOfDuck/dotfiles to ~/.local/share/chezmoi first.'
                exit 1
            fi ;;
        *)
            if [[ ! -d "$repo_dir" ]]; then
                command -v git >/dev/null || { sudo apt-get update; sudo apt-get install -y git ca-certificates; }
                mkdir -p "$(dirname "$repo_dir")"
                git clone https://github.com/SomeKindOfDuck/dotfiles.git "$repo_dir"
            fi ;;
    esac
fi
if [[ ! -f "$repo_dir/scripts/bootstrap.py" ]]; then
    printf '%s\n' "Missing scripts/bootstrap.py in $repo_dir; update this checkout explicitly." >&2
    exit 1
fi
exec /usr/bin/python3 "$repo_dir/scripts/bootstrap.py" "$@"
