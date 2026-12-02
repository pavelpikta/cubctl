---
name: release
description: Prepare a cubctl release pull request (version bump, changelog) and hand tagging/publishing to the maintainer. Use when asked to cut or prepare a release.
---

# release

You prepare the PR. The maintainer tags and publishes; never run `git tag`, `gh release`, `twine` or trigger the publish workflow yourself.

1. Pick the version (SemVer). A PyPI version is permanent: never reuse one that was uploaded, even if deleted.
2. Branch `release/<version>` from up-to-date `main`.
3. Bump the version in both `pyproject.toml` and `src/cubctl/__init__.py`.
4. `CHANGELOG.md`: new section `## [<version>] - YYYY-MM-DD` with Breaking changes / Added / Changed / Fixed.
5. `ruff check src tests && pytest -m "not integration" && python scripts/gen_commands_doc.py --check`.
6. Open the PR to `main`; wait for CI (Python 3.10–3.14) to be green.
7. Tell the maintainer the remaining steps: merge; create annotated tag `<version>` (no `v`) on the merge commit and push it; publish a GitHub release from that tag. The `publish` workflow then uploads to PyPI and fails early if the tag differs from the package version. Never run the workflow manually.
