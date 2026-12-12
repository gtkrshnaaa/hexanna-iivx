#!/usr/bin/env bash
# Activates the repository-managed Git hooks.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "${REPO_ROOT}"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    printf '[ERROR] Not inside a Git worktree: %s\n' "${REPO_ROOT}" >&2
    exit 1
fi

HOOK_FILE="${REPO_ROOT}/.githooks/pre-push"
if [ ! -f "${HOOK_FILE}" ]; then
    printf '[ERROR] Missing hook: %s\n' "${HOOK_FILE}" >&2
    exit 1
fi

chmod +x "${HOOK_FILE}"
git config --local core.hooksPath .githooks

printf '[OK] Repository Git hooks enabled.\n'
printf '     core.hooksPath: %s\n' "$(git config --local --get core.hooksPath)"
printf '     Protected refs: devv, main\n'
