---
name: add-client-method
description: Add a typed method to CubClient in client/methods/<category>.py. Use when a typed Python API is wanted for an endpoint (call() already works for any endpoint).
---

# add-client-method

1. Open the matching mixin in `src/cubctl/client/methods/` (e.g. `notice.py`); create a new `<Category>Mixin` and register it in `client/methods/__init__.py` and in the `CubClient` bases in `client/base.py` if the category is new.
2. Method shape: `def category_action(self, ...) -> dict[str, Any]: return self._request("GET"|"POST", "path", query=..., body=...)`. `None` query values are dropped by the transport. Docstring: one line from the spec `title`.
3. Do not add token checks: the API decides.
4. Test with a mocked session (see `tests/test_hardening.py`): assert method, path, query/body, headers.
5. `ruff check src tests && pytest -m "not integration"`; mention the method in `CHANGELOG.md`.
