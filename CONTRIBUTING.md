# Contributing to Hexanna IIVX

## Mandatory Source Listing Protocol

`docs/listing/listing.txt` is a generated catalogue of the source code and key documentation. It is a required artifact on both `devv` and `main`.

### Before committing

1. Run `./scripts/sh/list_sources.sh`.
2. Review the diff in `docs/listing/listing.txt`.
3. Stage and commit the listing with the source change. Do not hand-edit it.

### Before pushing

1. Run `./scripts/sh/list_sources.sh --check`.
2. Push only when the check exits 0.
3. If it fails, regenerate the listing, commit it, and run the check again.

### Enable the local guard

Run once per clone:

```bash
./scripts/sh/install_git_hooks.sh
```

The pre-push hook blocks pushes to `devv` and `main` when:

- the listing is stale or missing,
- the listing is not part of the pushed commit,
- the pushed commit's listing differs from the generated worktree copy.

### Remote enforcement

The `Source Listing` workflow runs on pushes and pull requests targeting `devv` and `main`. Configure branch protection for both branches and require the `Source Listing / Verify source listing` status check before merge. Do not bypass the guard with `--no-verify`.

### Scope

Included in the listing: source code, tests, benchmarks, shell scripts, configuration, README, contributor policy, docs, and paper sources.

Excluded from the listing: `tasks/`, `task-helper.sh`, generated benchmark data and results, local credential files, binary files, and the listing itself.

### Branch policy

Work on `devv`. `main` receives merges or explicitly authorized updates. The listing must be current on both branches before a push or merge. If a merge conflict touches the listing, resolve the conflict and regenerate it before committing.

### Troubleshooting

If the check fails, run:

```bash
./scripts/sh/list_sources.sh
git diff -- docs/listing/listing.txt
git add docs/listing/listing.txt
```

Then commit the listing and push again.
