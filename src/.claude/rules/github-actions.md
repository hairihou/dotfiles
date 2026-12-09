---
paths:
  ['**/.github/dependabot.{yml,yaml}', '**/.github/workflows/*.{yml,yaml}', '**/action.{yml,yaml}']
---

# GitHub Actions

- Lint and audit with the global `jactionlint` (`jactionlint --help`), which the PostToolUse hook already runs on each file changed with Edit or Write. For a file changed any other way (such as `sed`), run `jactionlint <file>` once before finishing. Never run `actionlint` or zizmor, and never fetch a linter for the task (`mise x`, `mise use`, `brew`, `npx`, `uvx`). jactionlint already covers actionlint's checks (`--profile correctness`) and the security audit, so a second linter repeats its findings under other rule IDs and leaves a tool the user did not choose
  - A repository that pins its own linter in its manifest or CI (`mise.toml`, `package.json`, a workflow step) is the exception: run that one as the repository does
- jactionlint's note that pyflakes was not found is not a request to install it. Report the skipped Python script checks in the final reply instead
