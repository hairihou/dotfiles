# dotfiles

> [!IMPORTANT]
> This dotfiles repository is designed for macOS only.
>
> Install the Xcode Command Line Tools with `xcode-select --install` and [mise](https://mise.jdx.dev) with `curl -fsSL https://mise.run | sh` first.

## Setup

```sh
curl -fsSL https://raw.githubusercontent.com/hairihou/dotfiles/main/install.sh | bash
```

## Overview

### Scripts (`/bin`)

Available globally after setup:

- `dprune` - Remove git-ignored `.DS_Store` files and empty directories under the current directory; fails outside a git repository
- `ghreposetup [--dry-run] [OWNER/REPO]` - Apply GitHub repository settings: disable forking (organization repositories only), projects, and wiki; allow squash merge only, titled by the PR title; delete head branches on merge; set Actions workflow permissions to read-only
- `npm-github-token` - Print the GitHub Packages token from gh; `~/.npmrc` sets it as pnpm's `tokenHelper`
- `nocturne-palette.py [--check | --json | --apply BASELINE]` - Nocturne theme palette generator: print slot contrast, verify theme files use only palette colors, or remap them after editing the parameters
- `xdgclean [--dry-run]` - Remove broken symlinks (`$HOME` top level, XDG config/data/state, `~/.claude`) and the directories they leave empty
- `zhistprune` - Remove `.zsh_history` entries older than 90 days and duplicate commands (keeps the newest)

### Owner Variants

`install.sh` symlinks the gitconfig per machine, chosen by git email: owner machines get `.gitconfig.owner`, other machines get the base `.gitconfig`. The base reads the git identity (`[user]`) from `~/.gitconfig.local`; `.gitconfig.owner` includes the base and bakes in the owner identity.

### GUI Apps and Fonts

`[bootstrap.packages]` in `src/.config/mise/config.toml` declares the GUI apps and fonts as Homebrew casks, which mise installs without Homebrew. Entries marked `env = "owner"` or `env = "work"` apply only on a machine that saved that environment, once per machine:

```sh
mise -E owner bootstrap --only packages --save-env    # or -E work
```

Once Rex is installed, install its terminfo entry (`xterm-rex`) and the ssh guard that keeps the name from hosts lacking it, once per machine:

```sh
rex terminfo setup
```

Then install Rex's agent skill, once per machine. Its Claude Code hook is already committed in `src/.claude/settings.json`, so only the skill directories (`~/.claude/skills/rex`, `~/.agents/skills/rex`) and the Codex hook are created; approve the Codex hook with `/hooks` in Codex:

```sh
rex skill setup
```

### Syncing

Re-apply after editing `src/` (or re-run `install.sh`):

```sh
mise dotfiles apply --prune            # re-create symlinks, remove stale ones
mise dotfiles status                   # show drift between src/ and $HOME
mise bootstrap packages apply          # install missing apps
mise bootstrap packages upgrade        # update apps that do not update themselves
mise bootstrap macos defaults apply    # write macOS defaults (log out to fully apply)
```

## Philosophy

Principles guiding tool selection and environment management in this repository:

- **Detect, don't assume:** detect host environment at runtime, never hardcode a product
- **Explicit over implicit:** modify shared global state via deliberate commands, not in-place edits
- **Isolation by default:** run third-party packages in ephemeral environments
- **Registry first, upstream as source of truth:** curated registry for tools it covers, otherwise direct upstream

## Machine-Local Configuration

Machine-specific values live in `*.local` files, which are git-ignored. Keep them in `src/`; `install.sh` symlinks each present `src/*.local` into `$HOME`, and the content is never committed.

- `~/.zshrc.local`: sourced at the end of `.zshrc` for environment variables
- `~/.gitconfig.local`: included by `.gitconfig` to provide the git identity (`[user]`)
