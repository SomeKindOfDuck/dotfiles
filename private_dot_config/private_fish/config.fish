if status is-interactive
    # Commands to run in interactive sessions can go here
end

# User tools, including uv-managed Python and Python tools.
fish_add_path --global --move $HOME/.local/npm/bin $HOME/.local/bin $HOME/.cargo/bin
if test -x $HOME/.local/bin/fish
    set -gx SHELL $HOME/.local/bin/fish
end
starship init fish | source

alias v "nvim"
alias e "eza"
alias el "eza -l"
alias ea "eza -a"
alias eal "eza -la"
alias tree "e -T"
alias fcd "cd (fd --type d --hidden . $HOME | fzf --height 40% --border)"
alias opj "cd (fd --type d --hidden . $HOME | fzf --height 40% --border) && v"

# List the directory and activate its project environment after cd.
function cd
  builtin cd $argv; and eza -l
  venv_exists (pwd)
end

# if `.venv` exists in current directory, activate it
function venv_exists
  set dir $argv[1]
  if test $dir != /
    if test -d $dir/.venv
      set -gx PYTHON_VIRTUAL_ENV $dir/.venv/bin/activate.fish
      source $PYTHON_VIRTUAL_ENV
    else
      venv_exists (dirname $dir)
    end
  else
    if test -n "$PYTHON_VIRTUAL_ENV"
      deactivate
      set -e PYTHON_VIRTUAL_ENV
    end
  end
end

set -x QT_QPA_PLATFORM xcb
direnv hook fish | source
