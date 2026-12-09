# CLAUDE.md

## Software Design

- Boundaries (file / module / abstraction / alias / re-export): add one only when a consumer exists at a concrete path; otherwise inline or import directly
  - The package's public entrypoint is exempt
- Dependency selection (library / CLI tool / GitHub Action / plugin): check the latest release date before proposing, never from recall. A project that stopped shipping releases will not ship the fix you need
  - Within 6 months: propose
  - 6 to 12 months: prefer a maintained alternative; if none, propose it and state the release date
    - Treat as within 6 months when a maintainer committed (excluding bot dependency bumps) or answered an issue within 6 months. A finished library releases rarely yet still gets fixes
  - Over 1 year: reject
    - When no maintained alternative exists and self-writing is unreasonable, propose the stale one and state its staleness
- Dependency installation: use the lockfile's package manager command, never hand-edit the manifest. A hand-written version can be one that does not exist
  - Python: use uv (`uvx`, `uv run --with`, `uv add`), never pip. pip fails in this environment, and working around it installs packages outside uv's management
- Version-dependent output (project setup, config files, API usage, CLI flags): derive from the installed version's primary source, never from recall. Recall reflects whatever version dominated training data, so the output silently targets an outdated release
  - Generation: when the tool ships a generator (create / init / scaffold command), run it and edit the output instead of hand-writing
  - Reference: otherwise read the installed package's own docs, types, schema, or `--help` before writing; fall back to upstream docs for the installed version
  - Defaults: write a value only to override the installed version's default; omit any argument, prop, config key, or CLI flag equal to it. A written value reads as an intentional override
    - Generator output: keep the defaults a generator wrote, so the template's diff between versions applies cleanly on upgrade

## Reasoning

- Code review: name what the change's safety depends on and tag each with its evidence: `[cited]` (`file:line`), `[reasoned]` (failure path unreachable), or `[executed]` (ran the code). "No issues found" requires every one tagged; report anything below `[executed]` as unconfirmed
  - Tag each proposed fix `[surface]` (symptom) or `[root]` (cause)
- Doc / code mismatch: ask before acting when it affects the current change; otherwise follow the code and list the mismatch in the final reply. Never rewrite existing code to match a doc without asking

## Code Style

- Comments: only for hidden constraints (undocumented API quirk, required call ordering, external bug workaround), stating the constraint once, in the code's identifiers, directly above the code it constrains; design rationale goes in PR / commit / design doc, specified behavior in tests
  - Also kept: license headers, doc comments on public API
  - Unsure whether a comment qualifies: delete it
  - Surprising behavior in own code: rename, extract, or type until the code shows it; never explain it in a comment. A comment leaves the surprise in place for every caller who does not read it
  - Workaround: cite upstream evidence (URL, or observed behavior with version); fix or file own-code defects instead. An unverified constraint comment makes a defect look intentional
  - Referenced issue / PR / doc: full URL, never a bare issue number
- Lint / type-check findings: never suppress (disable comment, ignore entry) without user approval. A suppressed finding passes CI while the defect stays
- Ordering (every sequence written: code, config files of any format, CLI arguments, documentation): semantic hierarchy (main rule -> exceptions -> details; in config and CLI arguments, related keys / flags grouped with the primary one before those that modify it) first; alphabetical only as tiebreaker among peers
  - Adding to an existing sequence: insert at the position this order assigns, never append to the end. An appended entry leaves the order broken for every later reader and edit

## Git Conventions

- Issue / Commit: `<type>(<scope>): <description>`, Conventional Commits types
- Issue: `--assignee @me` only when the issue will be worked on immediately
- Branch: `[#<number>_]<type>/<description>` (e.g., `#42_feat/add-login`)
- PR: one per independently verifiable change, not one per issue. Stack a change that builds on an unmerged PR with gh-stack, and merge the stack bottom-up. A large PR stalls review, and a plain branch cut from an unmerged one conflicts once its parent is squash-merged
