# Repository Agent Rules

## Mandatory Source Listing Gate

This repository treats `docs/listing/listing.txt` as a required, generated artifact.

1. Before staging any commit that changes source code, tests, benchmarks, scripts, configuration, documentation, or paper sources, run `./scripts/sh/list_sources.sh`.
2. Include `docs/listing/listing.txt` in the same commit as the source change. Never hand-edit the listing.
3. Before pushing to `devv` or `main`, run `./scripts/sh/list_sources.sh --check`. If it exits non-zero, regenerate, review, commit, and push again.
4. Install the local guard once per clone with `./scripts/sh/install_git_hooks.sh`.
5. Do not bypass the guard with `--no-verify`. The `Source Listing` CI workflow must pass.
6. `tasks/` and `task-helper.sh` are intentionally excluded from the listing. Generated data, benchmark results, local secrets, binaries, and the listing itself are also excluded.
7. Both `devv` and `main` must carry a current listing. Before merging or updating `main`, regenerate and verify the listing on the merge result.

See `CONTRIBUTING.md` for the human workflow and `scripts/sh/list_sources.sh` for inclusion rules.
