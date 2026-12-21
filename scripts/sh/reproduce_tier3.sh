#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_DIR"

IMAGE="${HEXANNA_IMAGE:-hexanna-dev:local}"
MEM_CAP_MB=4096
CPUS=2

if ! command -v docker >/dev/null 2>&1; then
    echo "[-] docker is required for the containerized 4 GB portability run." >&2
    exit 1
fi

AVAILABLE_KB="$(awk '/MemAvailable:/ {print $2}' /proc/meminfo)"
FREE_MB="$((AVAILABLE_KB / 1024))"
HALF_FREE_MB="$((FREE_MB / 2))"
if [ "${HALF_FREE_MB}" -lt "${MEM_CAP_MB}" ]; then
    echo "[-] Insufficient free RAM headroom: free=${FREE_MB}MB, 50% cap=${HALF_FREE_MB}MB, required=${MEM_CAP_MB}MB." >&2
    exit 1
fi

LOGICAL_CPUS="$(nproc)"
HALF_CPUS="$((LOGICAL_CPUS / 2))"
if [ "${HALF_CPUS}" -lt "${CPUS}" ]; then
    echo "[-] Insufficient CPU headroom: logical=${LOGICAL_CPUS}, 50%=${HALF_CPUS}, required=${CPUS}." >&2
    exit 1
fi

if ! docker image inspect "${IMAGE}" >/dev/null 2>&1; then
    echo "[*] Building ${IMAGE} from Dockerfile"
    docker build -t "${IMAGE}" .
fi

echo "[*] Host free RAM: ${FREE_MB} MB; 50% headroom: ${HALF_FREE_MB} MB; container cap: ${MEM_CAP_MB} MB; CPUs: ${CPUS}"
docker run --rm \
    --memory="${MEM_CAP_MB}m" \
    --cpus="${CPUS}" \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e PYTHONDONTWRITEBYTECODE=1 \
    -e PYTHONPATH=/app/src:/app \
    -v "${REPO_DIR}":/app \
    -w /app \
    --entrypoint bash \
    "${IMAGE}" \
    -c '
set -euo pipefail
python3 benchmarks/portability/runner.py \
    --output benchmarks/results/portability_benchmarks.json \
    --expected-output benchmarks/results/portability_expected_outputs.json \
    --orders-rows 480000 \
    --customers-rows 12000 \
    --items-per-order 4 \
    --memory-limit 256MB \
    --memory-limits 256MB,64MB \
    --process-cap-mb 4096 \
    --threads 2
python3 benchmarks/analysis/generate_tier3_assets.py \
    --results benchmarks/results/portability_benchmarks.json \
    --output paper/tier3-ijseke
python3 benchmarks/portability/verify_package.py
'

echo "[OK] Tier 3 portability reproduction package verified."
