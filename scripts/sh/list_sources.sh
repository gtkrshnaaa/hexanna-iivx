#!/usr/bin/env bash
# Generates a deterministic listing of project source code and key documentation.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUTPUT_DIR="${REPO_ROOT}/docs/listing"
OUTPUT_FILE="${OUTPUT_DIR}/listing.txt"
CHECK_ONLY=0

usage() {
    printf 'Usage: %s [--check]\n' "$(basename "$0")"
    printf '  --check  Verify docs/listing/listing.txt without modifying it.\n'
}

case "${1:-}" in
    --check) CHECK_ONLY=1 ;;
    -h|--help)
        usage
        exit 0
        ;;
    "")
        ;;
    *)
        usage >&2
        exit 2
        ;;
esac

cd "${REPO_ROOT}"
mkdir -p "${OUTPUT_DIR}"

MANIFEST="$(mktemp)"
TMP_OUTPUT="$(mktemp "${OUTPUT_DIR}/.listing.XXXXXX")"
trap 'rm -f "${MANIFEST}" "${TMP_OUTPUT}"' EXIT

collect_file() {
    local file="$1"

    [ -f "${file}" ] || return 0

    case "${file}" in
        docs/listing/*) return 0 ;;
    esac

    # Keep empty files and files that grep identifies as text.
    if [ ! -s "${file}" ] || LC_ALL=C grep -Iq . "${file}" 2>/dev/null; then
        printf '%s\n' "${file}"
    fi
}

append_find() {
    local root="$1"
    shift

    [ -d "${root}" ] || return 0
    find "${root}" "$@"
}

{
    printf '%s\n' \
        README.md \
        AGENTS.md \
        CONTRIBUTING.md \
        LICENSE \
        pyproject.toml \
        Dockerfile \
        docker-compose.yml \
        .gitignore

    append_find .githooks -type f
    append_find .github -type f
    append_find docs -type f ! -path 'docs/listing/*'
    append_find config -type f
    append_find src -type f \( -name '*.py' -o -name '*.pyi' \)
    append_find tests -type f \( -name '*.py' -o -name '*.sh' \)
    append_find benchmarks \
        \( -path 'benchmarks/data' -o -path 'benchmarks/results' -o -path 'benchmarks/local' \) -prune -o \
        -type f \( -name '*.py' -o -name '*.sh' \) -print
    append_find scripts -type f -name '*.sh'
    append_find paper -type f \( -name '*.tex' -o -name '*.bib' -o -name '*.md' -o -name 'Makefile' \)
} | while IFS= read -r file; do
    collect_file "${file}"
done | LC_ALL=C sort -u > "${MANIFEST}"

FILE_COUNT="$(awk 'END { print NR }' "${MANIFEST}")"

{
    printf 'HEXANNA IIVX SOURCE LISTING\n'
    printf 'Repository: %s\n' "$(basename "${REPO_ROOT}")"
    printf 'Files: %s\n' "${FILE_COUNT}"
    printf 'Excluded: tasks/, task-helper.sh, benchmarks/data/, benchmarks/results/, benchmarks/local/, docs/listing/, binary files\n'
    printf '\n'
} > "${TMP_OUTPUT}"

while IFS= read -r file; do
    printf '\n%s\n' '===============================================================================' >> "${TMP_OUTPUT}"
    printf 'FILE: %s\n' "${file}" >> "${TMP_OUTPUT}"
    printf '%s\n\n' '===============================================================================' >> "${TMP_OUTPUT}"
    cat "${file}" >> "${TMP_OUTPUT}"
    printf '\n' >> "${TMP_OUTPUT}"
done < "${MANIFEST}"

if [ "${CHECK_ONLY}" -eq 1 ]; then
    if [ -f "${OUTPUT_FILE}" ] && cmp -s "${TMP_OUTPUT}" "${OUTPUT_FILE}"; then
        printf '[OK] %s is current (%s files).\n' "${OUTPUT_FILE}" "${FILE_COUNT}"
        exit 0
    fi

    printf '[STALE] %s is missing or out of date.\n' "${OUTPUT_FILE}" >&2
    printf '        Run ./scripts/sh/list_sources.sh, review the diff, and commit the listing.\n' >&2
    exit 1
fi

mv "${TMP_OUTPUT}" "${OUTPUT_FILE}"
chmod 0644 "${OUTPUT_FILE}"

printf '[OK] Wrote %s files to %s\n' "${FILE_COUNT}" "${OUTPUT_FILE}"
