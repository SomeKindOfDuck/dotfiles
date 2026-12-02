#!/usr/bin/env bash
# Keep existing sessions usable while an older distro tmux server is still running.
set -euo pipefail
managed="$HOME/.local/share/dotfiles/tools/tmux-@VERSION@/bin/tmux"
legacy=/usr/bin/tmux
args=("$@")
socket_args=()
for ((i = 0; i < ${#args[@]}; i++)); do
    case "${args[i]}" in
        -V) exec "$managed" "$@" ;;
        -L|-S)
            if ((i + 1 >= ${#args[@]})); then exec "$managed" "$@"; fi
            socket_args+=("${args[i]}" "${args[i+1]}")
            i=$((i + 1)) ;;
        -L*|-S*) socket_args+=("${args[i]}") ;;
        -f|-T|-c) i=$((i + 1)) ;;
        --) break ;;
        -*) ;;
        *) break ;;
    esac
done
if [[ -x "$legacy" ]]; then
    server_version=$("$managed" "${socket_args[@]}" display-message -p '#{version}' 2>/dev/null) || server_version=
    legacy_version=$("$legacy" -V 2>/dev/null) || legacy_version=
    if [[ -n "$server_version" && "$server_version" != '@VERSION@' && "$legacy_version" == "tmux $server_version" ]]; then
        exec "$legacy" "$@"
    fi
fi
exec "$managed" "$@"
