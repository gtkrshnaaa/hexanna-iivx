# Hexanna IIVX

A deterministic, metadata-driven agent harness engineered for out-of-core local data engineering on commodity workstations without context saturation or host memory exhaustion.

## Key Architectural Principles

1. Zero Raw-Payload Transmission: Remote reasoning models only receive statistical sketches, schemas, and null distributions. Raw records never traverse network boundaries.
2. Deterministic Sandboxed Tools: Arbitrary terminal shell execution is replaced by typed, functional operations mapped to schema contracts.
3. Hard Memory Caps and Disk Spills: Local embedded DuckDB instances clamp heap allocations (default 2GB) and stream directly to disk Parquet files.

## Project Structure

```text
hexanna-iivx/
├── config/
│   ├── default.toml                    # Default hardware memory limits and engine settings
│   └── logging.yaml                    # Structured telemetry logs
├── src/
│   └── hexanna/
│       ├── __main__.py                 # CLI interface
│       ├── domain/                     # Entities, exceptions, and resource policies
│       ├── ports/                      # Abstract protocols (IDataEngine, ILLMGateway, ITelemetry)
│       ├── adapters/                   # DuckDB engine, OpenAI client, psutil tracker
│       ├── harness/                    # ReAct runtime, context builder, dispatcher
│       └── tools/                      # Schema inspector, out-of-core SQL, profile sketcher
├── tests/
│   ├── unit/                           # Isolated unit tests
│   └── integration/                    # End-to-end pipeline execution tests
├── benchmarks/
│   ├── datasets/                       # TPC-H data generation scripts
│   ├── baselines/                      # In-memory pandas and shell agent baselines
│   ├── profiling/                      # C-level memory daemon tracker
│   ├── reliability/                    # Seeded fault-injection corpus and runner
│   └── analysis/                       # LaTeX vector plot generators
├── paper/                              # Three-tier manuscript workspace (tier1-jss, tier2-ase, tier3-ijseke, shared)
├── reference/                          # Downloaded Q1-Q3 reference corpus (q1, q2, q3)
├── pyproject.toml                      # Modern packaging configuration
└── Dockerfile                          # Containerized execution environment
```

## Quick Start

### Installation

Run the universal installer to build and register the `hexanna` command in your OS PATH, enabling execution from any directory:

```bash
./scripts/sh/install.sh
```

Installer options:
- `./scripts/sh/install.sh`: Automatically detects privileges and installs to `~/.local/bin/hexanna` (or `/usr/local/bin/hexanna` if root).
- `./scripts/sh/install.sh --user`: Force install to user directory (`~/.local/bin/hexanna`).
- `sudo ./scripts/sh/install.sh --system`: Force install to system binary directory (`/usr/local/bin/hexanna`).
- `./scripts/sh/install.sh --uninstall`: Remove the installed launcher.

For local Python virtual environment development:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[all]"
```

### Interactive TUI REPL

Launch the interactive REPL from any directory in your terminal:

```bash
hexanna
# or explicitly:
hexanna repl
```

Available REPL commands:
- `/inspect <path>`: View structural metadata and relational schema tables.
- `/profile <path> <column>`: Compute statistical sketches and null distributions.
- `/sql <query> [-> out.parquet]`: Preview analytical SQL in terminal or stream out-of-core to disk.
- `/run <objective>`: Launch the autonomous ReAct agent loop for a goal.
- `/sessions`: List historical chat sessions stored in the SQLite database.
- `/history [limit]`: Display recent interactive command history from SQLite.
- `/history-chat [session_id]`: Display message turns for a chat session from SQLite.
- `/clear-history`: Purge all historical chat sessions and commands in SQLite.
- `/artifacts [limit]`: List generated out-of-core dataset artifacts in SQLite.
- `/memory`: Inspect process RSS, VMS, CPU, and DuckDB disk spill metrics.
- `/config`: Inspect or update model, base URL, and memory ceilings stored in SQLite.
- `/help`: Display the commands reference table.

### CLI Commands

Inspect recent interactive command history from SQLite:

```bash
hexanna history --limit 20
```

List historical sessions from SQLite:

```bash
hexanna sessions --limit 20
```

List persisted artifacts from SQLite:

```bash
hexanna artifacts --limit 20
```

Inspect a dataset schema without loading records into memory (Parquet, CSV, TSV, or JSON):

```bash
hexanna inspect "data/sample.parquet"
hexanna inspect "data/sample.csv" --max-memory 1GB
```

Check runtime, DuckDB, hardware, memory ceiling, temporary-directory readiness, and credential presence (secrets are never printed):

```bash
hexanna doctor
hexanna doctor --json
```

Calculate statistical sketches for a column:

```bash
hexanna profile "data/sample.parquet" "column_name"
```

Execute an out-of-core analytical transformation directly to disk:

```bash
hexanna query "SELECT category, SUM(price) FROM 'data/sales.parquet' GROUP BY category" "output/summary.parquet"
```

Replay a deterministic JSON tool-call trace through the real runtime and tools (useful for reproducible reliability tests):

```bash
hexanna replay path/to/trace.json --max-memory 256MB --json
```

Run an autonomous goal:

```bash
export LLM_API_KEY="your-api-key"
export LLM_BASE_URL="https://api.groq.com/openai/v1"
hexanna run "Aggregate all lineitems grouped by return flag and save to output/flag_summary.parquet"
```

## Running Tests

Execute the automated test suite inside an isolated container or native pytest:

```bash
./tests/scripts/sh/test.sh
```

## Manuscript Portfolio Build

Compile all three tier manuscripts to PDF with the containerized Tectonic 0.17.0 toolchain:

```bash
./scripts/sh/build_manuscripts.sh
```

The script applies 50 percent free host resource caps, reuses a temporary Tectonic cache, and writes `main.pdf` in `paper/tier1-jss/`, `paper/tier2-ase/`, and `paper/tier3-ijseke/`.

## Live Model Providers (OpenCode Go)

Hexanna routes Claude models through the Anthropic Messages gateway and other models through the OpenAI-compatible gateway. Configure credentials only in an ignored local file such as `/tmp/opencode/opencode-go.env` and pass it to the container at runtime:

```bash
export LLM_BASE_URL="https://opencode.ai/inference/go/openai/v1"
export LLM_API_KEY="your-key"
export LLM_MODEL="deepseek-v4.1-flash"
hexanna run "Inspect data/sample.parquet and summarize its fields"
```

For Claude models, set `ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`, and `ANTHROPIC_MODEL` (for example `claude-haiku-5-5`). Never commit credentials.

Run the live fault-injection reliability benchmark for both OpenCode Go models:

```bash
HEXANNA_LIVE_ENV_FILE=/tmp/opencode/opencode-go.env ./scripts/sh/run_live_reliability.sh
```

## Replication Package (Tier 3 Portability Study)

Run the containerized 4 GB mixed-format portability study and verify all expected outputs:

```bash
./scripts/sh/reproduce_tier3.sh
```

The script checks 50 percent free host memory and CPU headroom before launching Docker, regenerates `benchmarks/results/portability_benchmarks.json`, expected-output digests, and Tier 3 tables/figures, then exits non-zero if any verification check fails. See `paper/tier3-ijseke/OPERATOR_WALKTHROUGH.md` for setup and failure recovery notes.

## Source Listing and Developer Gate

`docs/listing/listing.txt` is a generated, committed catalogue of the source code and key documentation. Keep it current before committing and before pushing to `devv` or `main`:

```bash
./scripts/sh/list_sources.sh          # regenerate
./scripts/sh/list_sources.sh --check  # verify without modifying
./scripts/sh/install_git_hooks.sh     # enable the pre-push guard once per clone
```

The pre-push hook blocks `devv` and `main` pushes when the listing is stale, missing, or not included in the pushed commit. The entire gate runs locally. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full policy.

## Running Benchmarks

```bash
bash benchmarks/run_benchmarks.sh
```

The benchmark suite executes every system/profile/scale/repetition cell in an isolated child process and records measured peak RSS, wall-clock latency, DuckDB temp-directory spill, token counts, and exit status into `benchmarks/results/comprehensive_benchmarks.json`. Per-cell aggregates report run counts, status counts, RSS mean and standard deviation, latency mean and 95% t-based confidence interval, and spill maximum. Plots and LaTeX tables are generated only from that measured JSON file.

Configuration through environment variables:

- `HEXANNA_BENCH_SCALES`: comma-separated TPC-H scale factors (default `1`).
- `HEXANNA_BENCH_MEMORY_CAP_MB`: per-process RSS ceiling before a cell is classified as OOM killed (default `4096`).
- `HEXANNA_BENCH_REPETITIONS`: repeated trials per cell (default `1`; the Tier 1 manuscript uses `3`).
- `HEXANNA_BENCH_DATA` and `HEXANNA_BENCH_OUTPUT`: override data and result paths.

For the repeated-trial matrix reported in the Tier 1 manuscript:

```bash
HEXANNA_BENCH_SCALES=1,5,10 HEXANNA_BENCH_REPETITIONS=3 bash benchmarks/run_benchmarks.sh
```

## Research Publication and Citation

This research manuscript is submitted to the **Journal of Systems and Software** (Elsevier). The preprint manuscript is available at [paper/tier1-jss/main.pdf](paper/tier1-jss/main.pdf).

If you use Hexanna IIVX or its benchmark harnesses in your scientific work, please cite:

```bibtex
@article{krishna2026hexanna,
  title={A Deterministic, Metadata-Driven Agent Harness for Out-of-Core Local Data Engineering},
  author={Krishna, I Putu Gede Gilang Teja and Redjeki, Sri},
  journal={Journal of Systems and Software},
  publisher={Elsevier},
  year={2026},
  note={Under review}
}
```

## License

MIT
