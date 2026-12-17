typeset -U PATH
export CLICOLOR=1
export EDITOR='nvim'
export FNOX_SHELL_OUTPUT='none'
export LANG='en_US.UTF-8'
export LSCOLORS='exGxFxDxcxDxDxhbadacec'

export ANDROID_HOME="$HOME/Library/Android/sdk"
export JAVA_HOME='/Applications/Android Studio.app/Contents/jbr/Contents/Home'
export PATH="$PATH:$ANDROID_HOME/tools:$ANDROID_HOME/tools/bin:$ANDROID_HOME/platform-tools"
export PATH="/opt/homebrew/bin:$PATH"
export FPATH="/opt/homebrew/share/zsh/site-functions:$FPATH"
export PATH="$HOME/dotfiles/bin:$PATH"

setopt AUTO_CD
setopt AUTO_PUSHD
setopt EXTENDED_HISTORY
setopt HIST_IGNORE_ALL_DUPS
setopt HIST_IGNORE_SPACE
setopt HIST_NO_FUNCTIONS
setopt HIST_REDUCE_BLANKS
setopt HIST_VERIFY
setopt IGNOREEOF
setopt PROMPT_SUBST
setopt PUSHD_IGNORE_DUPS
setopt SHARE_HISTORY

autoload -U compinit
zcd=(~/.zcompdump(N.mh+24))
if (( $#zcd )); then
  compinit
else
  compinit -C
fi
unset zcd
LISTMAX=0

autoload -U add-zsh-hook
zmodload zsh/datetime
zmodload -F zsh/stat b:zstat
typeset prompt_path="" prompt_git="" prompt_git_tracking=""
typeset prompt_fetch_fd="" prompt_fetch_pid=""
_update_prompt_git() {
  local output header branch staged="" unstaged="" arrows="" line
  prompt_git_tracking=""
  output=$(git status --porcelain -b 2>/dev/null) || { prompt_git=""; return }
  header="${output%%$'\n'*}"
  branch="${header#\#\# }"
  branch="${branch%%...*}"
  [[ "$branch" == "No commits yet on "* ]] && branch="${branch#No commits yet on }"
  [[ "$branch" == "HEAD (no branch)" ]] && branch="detached"
  for line in ${(f)output}; do
    [[ "$line" == "##"* ]] && continue
    [[ -n "$staged" && -n "$unstaged" ]] && break
    [[ "${line[1]}" != " " && "${line[1]}" != "?" ]] && staged="%F{2}+%f"
    [[ "${line[2]}" != " " && "${line[1]}" != "?" ]] && unstaged="%F{3}*%f"
  done
  [[ "$header" == *"behind "* ]] && arrows+="%F{1}⇣%f"
  [[ "$header" == *"ahead "* ]] && arrows+="%F{6}⇡%f"
  [[ "$header" == *"..."* ]] && prompt_git_tracking=1
  prompt_git="%F{5}${branch}%f${staged}${unstaged}${arrows:+ ${arrows}}"
}
_prompt_fetch_job() {
  local -a paths mtime
  local f fetch_head stamp last=0 ref remote remote_ref ssh_command
  paths=("${(@f)$(git rev-parse --git-path FETCH_HEAD --git-path prompt-fetch 2>/dev/null)}")
  (( ${#paths} == 2 )) || return
  fetch_head=$paths[1] stamp=$paths[2]
  for f in $fetch_head $stamp; do
    zstat -A mtime +mtime -- $f 2>/dev/null && (( mtime[1] > last )) && last=$mtime[1]
  done
  (( EPOCHSECONDS - last < 300 )) && return
  : >| $stamp
  ref=$(git symbolic-ref -q HEAD) || return
  IFS=$'\t' read -r remote remote_ref <<< "$(git for-each-ref --format='%(upstream:remotename)%09%(upstream:remoteref)' -- $ref)"
  [[ -n $remote && $remote != . && -n $remote_ref ]] || return
  ssh_command=${GIT_SSH_COMMAND:-$(git config core.sshCommand)}
  [[ -n $ssh_command || -z $GIT_SSH ]] && export GIT_SSH_COMMAND="${ssh_command:-ssh} -o BatchMode=yes"
  export GIT_TERMINAL_PROMPT=0 GPG_TTY=
  git fetch --quiet --no-tags --no-prune --no-prune-tags --no-recurse-submodules --no-auto-maintenance --no-write-fetch-head \
    -- $remote $remote_ref </dev/null &>/dev/null &
  print -r -- "pid:$!"
  wait $! && print fetched
}
_prompt_fetch_done() {
  local line
  if read -r -u $1 line && [[ $line == pid:* ]]; then
    prompt_fetch_pid=${line#pid:}
    return
  fi
  zle -F $prompt_fetch_fd
  exec {prompt_fetch_fd}<&-
  prompt_fetch_fd="" prompt_fetch_pid=""
  if [[ $line == fetched ]]; then
    _update_prompt_git
    zle reset-prompt
  fi
}
_prompt_fetch_start() {
  [[ -n $prompt_git_tracking && -z $prompt_fetch_fd ]] || return
  exec {prompt_fetch_fd}< <(_prompt_fetch_job)
  zle -F $prompt_fetch_fd _prompt_fetch_done
}
_prompt_fetch_cancel() {
  [[ -n $prompt_fetch_pid && $3 == *git*(fetch|pull|push)* ]] || return
  local i
  kill $prompt_fetch_pid 2>/dev/null
  for i in {1..20}; do
    kill -0 $prompt_fetch_pid 2>/dev/null || break
    sleep 0.05
  done
}
_update_prompt() {
  local p="${PWD/#$HOME/~}" i
  local -a parts
  if [[ "$p" == "/" ]]; then
    prompt_path="/"
  else
    parts=("${(@s:/:)p}")
    prompt_path=""
    for ((i=1; i<${#parts[@]}; i++)); do
      prompt_path+="${parts[i]:0:1}/"
    done
    prompt_path+="${parts[-1]}"
  fi
  _update_prompt_git
  _prompt_fetch_start
}
add-zsh-hook precmd _update_prompt
add-zsh-hook preexec _prompt_fetch_cancel
PROMPT='%F{12}${prompt_path}%f${prompt_git:+ ${prompt_git}} %F{8}❯%f '

fzf-ghq() {
  TRAPINT() { :; }
  local repo=$(ghq list --full-path | fzf --layout=reverse)
  if [[ -n "$repo" ]]; then
    BUFFER="cd ${(q)repo}"
    zle accept-line
  fi
  zle reset-prompt
}
zle -N fzf-ghq
bindkey '^\]' fzf-ghq

fzf-history() {
  TRAPINT() { :; }
  local selected=$(fc -lrn 1 | fzf --layout=reverse --no-sort --query "$LBUFFER")
  if [[ -n "$selected" ]]; then
    print -s "$selected"
    BUFFER="$selected"
    CURSOR=$#BUFFER
  fi
  zle reset-prompt
}
zle -N fzf-history
bindkey '^r' fzf-history

eval "$(~/.local/bin/mise activate zsh)"
eval "$(fnox activate zsh)"
eval "$(zoxide init zsh)"

export CARAPACE_BRIDGES='zsh,bash'
zstyle ':completion:*' format $'\e[2mCompleting %d\e[m'
zstyle ':completion:*' menu select
source <(carapace _carapace)

[[ -f "$HOME/.zshrc.local" ]] && source "$HOME/.zshrc.local"
