#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_DIR"

IMAGE="${HEXANNA_TEX_IMAGE:-hexanna-latex:local}"
CACHE_DIR="${HEXANNA_TECTONIC_CACHE:-${TMPDIR:-/tmp}/hexanna-tectonic-cache}"
TIERS=(tier1-jss tier2-ase tier3-ijseke)

if ! command -v docker >/dev/null 2>&1; then
    echo "[-] docker is required for the containerized LaTeX build." >&2
    exit 1
fi

AVAILABLE_KB="$(awk '/MemAvailable:/ {print $2}' /proc/meminfo)"
FREE_MB="$((AVAILABLE_KB / 1024))"
HALF_FREE_MB="$((FREE_MB / 2))"
if [ "${HALF_FREE_MB}" -lt 1024 ]; then
    echo "[-] Insufficient free RAM headroom: free=${FREE_MB}MB, 50% cap=${HALF_FREE_MB}MB, required=1024MB." >&2
    exit 1
fi
MEM_CAP_MB=2048
if [ "${HALF_FREE_MB}" -lt "${MEM_CAP_MB}" ]; then
    MEM_CAP_MB="${HALF_FREE_MB}"
fi
HALF_CPUS="$(( $(nproc) / 2 ))"
if [ "${HALF_CPUS}" -lt 1 ]; then
    echo "[-] Insufficient CPU headroom for containerized LaTeX build." >&2
    exit 1
fi
CPUS=2
if [ "${HALF_CPUS}" -lt "${CPUS}" ]; then
    CPUS="${HALF_CPUS}"
fi

if ! docker image inspect "${IMAGE}" >/dev/null 2>&1; then
    echo "[*] Building ${IMAGE} from paper/Dockerfile.tectonic"
    docker build -t "${IMAGE}" -f paper/Dockerfile.tectonic paper
fi

mkdir -p "${CACHE_DIR}"
echo "[*] Host free RAM: ${FREE_MB} MB; container cap: ${MEM_CAP_MB} MB; CPUs: ${CPUS}"
for tier in "${TIERS[@]}"; do
    echo "[*] Compiling paper/${tier}/main.pdf"
    docker run --rm \
        --memory="${MEM_CAP_MB}m" \
        --cpus="${CPUS}" \
        -e HOME=/tmp \
        -e XDG_CACHE_HOME=/tmp/.cache \
        -v "${CACHE_DIR}":/tmp/.cache \
        -v "${REPO_DIR}/paper/${tier}":/work \
        -w /work \
        "${IMAGE}" \
        tectonic -X compile main.tex --keep-logs
    rm -f "paper/${tier}/main.log" "paper/${tier}/main.blg" "paper/${tier}/main.xdv"
    test -s "paper/${tier}/main.pdf"
    echo "[OK] paper/${tier}/main.pdf compiled"
done
