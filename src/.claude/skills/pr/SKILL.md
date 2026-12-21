---
name: pr
description: Open a GitHub pull request for the branch, ready for review unless the user asks for a draft, with the description left for the author, or update the title of the one that already exists. Invoke this before running `gh pr create` or `gh pr edit`, and before any push that lands commits a PR does or will cover, whether the user asks or you propose it after finishing work. Not for leaving inline review comments on an existing PR.
argument-hint: '[base-branch]'
allowed-tools: Bash
---

# PR

## Context

- Current branch: !`git rev-parse --abbrev-ref HEAD`
- Git status: !`git status -b --porcelain`
- Worktrees: !`git worktree list`
- Default branch: !`gh repo view --json defaultBranchRef --jq .defaultBranchRef.name`
- Compare ref: !`git rev-parse --abbrev-ref origin/HEAD`
- Commits ahead: !`git log --oneline origin/HEAD..HEAD`

## Skip Gate

Every probe above ran in the session's working directory, so each one describes `Current branch`. The branch holding the work the user asked to ship is `<branch>` throughout this document. When it is not `Current branch`, re-derive these before reading further and use the re-derived values everywhere below: its checkout path from `Worktrees`, `Commits ahead` from `git log --oneline origin/HEAD..<branch>`, and `Git status` from `git -C <path> status -b --porcelain`. Status is the one probe a branch name cannot stand in for.

Stop and tell the user, without working around it, when:

- `Default branch` or `Compare ref` is empty or errored: never guess a branch name or substitute another ref
- `Compare ref` is not `origin/<Default branch>`: they need `git remote set-head origin --auto`
- neither `Worktrees` nor `git branch --list <branch>` reports it: name the mismatch and stop rather than shipping whatever this directory happens to be on
- `Commits ahead` is empty: nothing to ship
- `<branch>` is `Default branch`: a PR needs a branch of its own
- a subject in `Commits ahead` starts with `wip`, `fixup!`, or `squash!`: they need `git rebase -i`; do not auto-rebase

If `Git status` lists an uncommitted change, name the files and ask whether to proceed.

Editing a PR the user named by number or URL ships nothing, so skip this gate and step 1, and pass that number where step 2 takes `<branch>`.

## Title

Follow `.gitmessage` / `CONTRIBUTING.md` when the repo has one, else Conventional Commits.

## Issue Link

Collect every issue number from both sources: the branch prefix `#<number>_...`, and `closes #N` / `fixes #N` / `refs #N` (case-insensitive) in commit bodies ahead of `Compare ref`. Write one `closes #N` line per distinct issue, the branch prefix's first. With none found, omit the line.

When `<branch>` is in a stack (`gh stack view --json` exits 0), only the top branch's PR gets `closes #N`; every lower layer gets `refs #N` instead. Each layer merges into `Default branch`, so a `closes` on a lower layer closes the issue before the rest lands. A layer that stops being the top because one was added above it has its `closes #N` rewritten to `refs #N`.

## Body

Never write the description, not even a draft, unless the user asks for one. An unrequested one hands the reviewer a restated diff instead of the author's context.

```markdown
closes #<number>

---

<body>
```

`<body>` is the repo's PR template (any of GitHub's conventional locations) verbatim and unfilled, else empty. Without an issue link, drop that line and the `---`; an empty body is still passed as `--body ""`.

## Steps

1. Push by name: `git push -u origin <branch>`. `gh pr create` only prompts for this (fails without a TTY) and `gh pr edit` never checks, so unpushed commits would be missing from the PR
2. Open PR exists (`gh pr view <branch> --json body`) -> `gh pr edit <branch> --title ...`. Pass `--body` only to prepend an issue link the body lacks or to rewrite a lower stack layer's `closes` to `refs`, keeping the author's text unchanged
3. Otherwise -> `gh pr create --title ... --body ... --base <base> --head <branch> --assignee @me`. Ready for review, stack layers included: marking ready is what starts review requests, and CI in a repository that skips it on drafts, so a draft leaves the author a manual step
   - `--draft`: only when the user asks for a draft
   - `<base>`: `$ARGUMENTS` when `git rev-parse --verify -q "$ARGUMENTS"` or `git rev-parse --verify -q "origin/$ARGUMENTS"` succeeds, else `Default branch`. Never an `origin/`-prefixed ref, since `--base` takes a branch name
   - `--head <branch>`: always explicit. Left out, `gh pr create` infers head from the session's working directory
