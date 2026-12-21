#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_DIR"

ENV_FILE="${HEXANNA_LIVE_ENV_FILE:-/tmp/opencode/opencode-go.env}"
IMAGE="${HEXANNA_IMAGE:-hexanna-dev:local}"

if [ ! -f "${ENV_FILE}" ]; then
    echo "[-] Live credential env file not found: ${ENV_FILE}" >&2
    exit 1
fi
if ! command -v docker >/dev/null 2>&1; then
    echo "[-] docker is required for the isolated live reliability run." >&2
    exit 1
fi

AVAILABLE_KB="$(awk '/MemAvailable:/ {print $2}' /proc/meminfo)"
FREE_MB="$((AVAILABLE_KB / 1024))"
HALF_FREE_MB="$((FREE_MB / 2))"
if [ "${HALF_FREE_MB}" -lt 4096 ]; then
    echo "[-] Insufficient free RAM headroom: free=${FREE_MB}MB, 50% cap=${HALF_FREE_MB}MB, required=4096MB." >&2
    exit 1
fi
HALF_CPUS="$(( $(nproc) / 2 ))"
if [ "${HALF_CPUS}" -lt 2 ]; then
    echo "[-] Insufficient CPU headroom for live reliability container." >&2
    exit 1
fi

if ! docker image inspect "${IMAGE}" >/dev/null 2>&1; then
    echo "[*] Building ${IMAGE} from Dockerfile"
    docker build -t "${IMAGE}" .
fi

mkdir -p benchmarks/results
echo "[*] Running live reliability study inside 4096 MB / 2 CPU container"
docker run --rm \
    --memory=4096m \
    --cpus=2 \
    --user "$(id -u):$(id -g)" \
    --env-file "${ENV_FILE}" \
    -e HOME=/tmp \
    -e PYTHONDONTWRITEBYTECODE=1 \
    -e PYTHONPATH=/app/src:/app \
    -v "${REPO_DIR}":/app \
    -w /app \
    --entrypoint python \
    "${IMAGE}" \
    benchmarks/reliability/live_runner.py \
        --output benchmarks/results/reliability_live_benchmarks.json \
        --scenarios-per-class 6 \
        --memory-limit 256MB "$@"
