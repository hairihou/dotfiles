---
paths: ['**/*.{ts,tsx}']
---

# Vitest

- Name a test file `<name>.spec.ts` (`.spec.tsx` when it contains JSX), never `<name>.test.ts(x)`. Mixed suffixes split one suite across two file patterns, so a glob or search for one misses the other
  - A Vitest config whose `include` matches only `.test.*` is the exception: follow it, since a `.spec` file there never runs
- Declare a test case with `it()`, never `test()`
