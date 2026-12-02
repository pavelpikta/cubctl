---
applyTo: "src/**/*.py,tests/**/*.py,scripts/**/*.py"
---

See `AGENTS.md`. Use `register(sub, auth_parent, common_parent)` + `run(args)` for CLI groups, typed methods via `self._request(...)` in `client/methods/`, no client-side token checks, and tests with mocked sessions (no network).
