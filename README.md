# prompt

A terminal prompt and project teleport tool for bash. `prompt` renders a
colorful PS1 prompt with context about the current directory (git branch,
virtual environment, SSH session, time, and more) and lets you jump between
registered project directories.

- GitHub: <https://github.com/8cylinder/prompt-teleport>
- Requires Python 3.13 or newer.

## Download and build

`prompt` is managed with [uv](https://docs.astral.sh/uv/). Clone the
repository and use uv for development or installation:

```bash
git clone git@github.com:8cylinder/prompt-teleport.git
cd prompt-teleport
```

### Install as an editable tool

```bash
uv tool install --editable --force .
```

Re-run the same command after pulling changes to update the installed tool.

### Build and install a wheel

```bash
uv build
uv tool install dist/prompt-X.X.X-py3-none-any.whl
```

## Shell setup

### PS1 prompt

Add this to your `.bashrc` or `.bash_profile`:

```bash
function _prompt_command() {
    export PS1="$(prompt ps1)"
}
export PROMPT_COMMAND=_prompt_command
```

### Kitty tabs

When running inside Kitty, `prompt` sets the tab title and color from the
current project (and from the git worktree branch, when applicable).

To get the same behavior on a remote machine over SSH, connect with Kitty's
SSH kitten and forward its remote-control socket. Add this to
`~/.config/kitty/ssh.conf`:

```ini
hostname *
forward_remote_control yes
```

Then connect with `kitten ssh host` instead of `ssh host`. The ssh kitten
forwards `KITTY_WINDOW_ID` automatically, makes `kitten` available on the
remote host, and sets `KITTY_LISTEN_ON` when forwarding is enabled. `prompt`
uses those to update the local tab with the remote project's name and color.

Notes:

- The updated `prompt` must be installed on the remote host.
- `forward_remote_control` requires Kitty 0.30 or newer.
- `share_connections yes` is required for forwarding; it is the default.
- Local Kitty must have remote control enabled (`allow_remote_control` set to
  `yes` or `socket-only`) so that `KITTY_LISTEN_ON` exists.
- Forwarding remote control gives software on the remote host full access to
  your local Kitty. Prefer per-host `hostname` blocks and only enable it for
  trusted machines.
- Forwarding applies to the first hop only. A second plain `ssh` from the
  remote host will not update tabs.
- Plain `ssh` cannot update tab colors: Kitty has no escape-code interface for
  tab colors, so remote control is required.

### Bash completions

`prompt` generates a static bash completion script (bash 4.4 or newer):

```bash
prompt --completions
```

The script is written to
`$XDG_DATA_HOME/bash-completion/completions/prompt`, or to
`~/.local/share/bash-completion/completions/prompt` when `XDG_DATA_HOME` is
unset. The command prints the path and a `source` command for enabling
completions in the current terminal. The generated file covers the full
command tree and is static; it does not invoke `prompt` at completion time.

```bash
source ~/.local/share/bash-completion/completions/prompt
```

With bash-completion 2.x installed, the file is loaded automatically in new
shells. Versions of bash-completion before 2.18 expect the unsuffixed
`prompt` filename used here; newer versions also prefer `prompt.bash`.

> **Note:** the completion script requires bash 4.4+ and bash-completion 2.x.
> macOS ships bash 3.2 at `/bin/bash` and uses zsh by default, so install a
> newer bash (for example with `brew install bash`) and use it as your shell.
> zsh completions are not covered.

## Commands

```text
prompt [OPTIONS] COMMAND [ARGS]...
```

### Global options

| Option | Description |
| --- | --- |
| `-h`, `--help` | Show help and exit. |
| `--version` | Show the version and exit. The version comes from `pyproject.toml`. |
| `--config` | Print the path to the project config file and exit. |
| `--completions` | Write the static bash completion script and exit. |

### `prompt ps1`

```bash
prompt ps1
```

Print the PS1 prompt for the current directory. This command is intended to be
called from `PROMPT_COMMAND`.

### `prompt themes`

```bash
prompt themes
```

Show the available prompt themes and the colors used by each segment.

### `prompt project`

Commands for registering and teleporting to project directories. Projects are
stored as tab-separated values in `~/.prompt-projects` (run
`prompt --config` to confirm the path). Each line is
`NAME<TAB>PROJECT_ROOT<TAB>COLOR`.

#### `prompt project add NAME PROJECT_ROOT [-c|--color COLOR]`

Register a project directory. If `--color` is omitted, a random color is
generated. Colors may be named colors (`white`, `red`, `green`, `yellow`,
`blue`, `magenta`, `cyan`, `black`) or hex values such as `#2e004c`.

#### `prompt project cd PROJECT_NAME`

Print the shell command that changes to a project directory. Because a child
process cannot change its parent shell's directory, evaluate the output from a
shell function:

```bash
function cdd
{
    eval "$(prompt project cd "$1")"
}
# completion for cdd
function _cdd
{
    # the sed removes blank lines and lines starting with a comment (#)
    local cur=${COMP_WORDS[COMP_CWORD]}
    COMPREPLY=(
        $(compgen -W \
          "$(sed "/\(^$\|^#\)/d" < $HOME/.prompt-projects | cut -f1 | sort | xargs)" -- "$cur")
    )
}
complete -F _cdd cdd
```

`cdd` teleports to a project root, or to the current git worktree root when
run from a worktree subdirectory.

#### Fish wrapper

Create `~/.config/fish/functions/cdd.fish`:

```fish
function cdd
    set dest (prompt project cd $argv)
    eval "$dest"
end
# completions
set -l __cdd_commands (sed '/\(^$\|^#\)/d' < $HOME/.prompt-projects | cut -f1 | sort | xargs)
complete -f -c cdd -n "not __fish_seen_subcommand_from $__cdd_commands" -a $__cdd_commands
```

## Development

The Makefile wraps the common uv commands:

```bash
make sync     # uv sync
make fmt      # ruff format
make lint     # ruff check --fix
make type     # ty check
make test     # pytest
make check    # format check, lint, type check, and tests
make install  # uv tool install --editable --force .
```

Some optional desktop integrations use `pywebview` and are not part of the
base install. If you enable those integrations on Linux, install the system
libraries:

```bash
sudo apt-get install build-essential libgl1-mesa-dev
sudo apt install libcairo2-dev libxt-dev libgirepository1.0-dev
uv add pycairo PyGObject
```
