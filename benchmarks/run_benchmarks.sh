#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

echo "=========================================================="
echo "Hexanna IIVX: Measured Benchmarking Suite"
echo "=========================================================="

DATA_DIR="${HEXANNA_BENCH_DATA:-benchmarks/data}"
OUTPUT_FILE="${HEXANNA_BENCH_OUTPUT:-benchmarks/results/comprehensive_benchmarks.json}"
SCALES="${HEXANNA_BENCH_SCALES:-1}"
MEMORY_CAP_MB="${HEXANNA_BENCH_MEMORY_CAP_MB:-4096}"
REPETITIONS="${HEXANNA_BENCH_REPETITIONS:-1}"

mkdir -p "${DATA_DIR}" "$(dirname "${OUTPUT_FILE}")"

if python3 -c "import duckdb, polars, matplotlib, psutil" >/dev/null 2>&1; then
    echo "[*] Executing measured matrix for scales: ${SCALES}"
    python3 benchmarks/orchestrator.py \
        --data-dir "${DATA_DIR}" \
        --output "${OUTPUT_FILE}" \
        --scales "${SCALES}" \
        --memory-cap-mb "${MEMORY_CAP_MB}" \
        --repetitions "${REPETITIONS}"

    echo "[*] Generating publication plots and LaTeX tables from measured JSON..."
    python3 benchmarks/analysis/generate_latex_plots.py \
        --results "${OUTPUT_FILE}" \
        --figures paper/tier1-jss/figures \
        --tables paper/tier1-jss/tables
elif command -v docker >/dev/null 2>&1; then
    echo "[*] Host benchmark dependencies not detected. Executing inside isolated container..."
    docker run --rm \
        --memory="4g" \
        --cpus="4" \
        -e PYTHONDONTWRITEBYTECODE=1 \
        -e HEXANNA_BENCH_SCALES="${SCALES}" \
        -e HEXANNA_BENCH_MEMORY_CAP_MB="${MEMORY_CAP_MB}" \
        -e HEXANNA_BENCH_REPETITIONS="${REPETITIONS}" \
        -v "$REPO_DIR":/app \
        -w /app \
        python:3.11-slim \
        bash -c "pip install --no-cache-dir -e '.[all]' >/dev/null && bash benchmarks/run_benchmarks.sh"
else
    echo "[-] Neither python dependencies nor docker is available to run benchmarks."
    exit 1
fi

echo "[OK] Measurement complete. Artifacts written to $(dirname "${OUTPUT_FILE}"), paper/tier1-jss/figures, and paper/tier1-jss/tables."
