import os
import json
import argparse
from typing import Any, Dict, List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

SYSTEM_ORDER = [
    "Hexanna IIVX",
    "Raw DuckDB (Zero-LLM)",
    "Polars Streaming",
    "Pandas (In-Memory)",
]

SYSTEM_COLORS = {
    "Hexanna IIVX": "#1f77b4",
    "Raw DuckDB (Zero-LLM)": "#2ca02c",
    "Polars Streaming": "#ff7f0e",
    "Pandas (In-Memory)": "#d62728",
}

SYSTEM_MARKERS = {
    "Hexanna IIVX": "s",
    "Raw DuckDB (Zero-LLM)": "o",
    "Polars Streaming": "d",
    "Pandas (In-Memory)": "^",
}

SYSTEM_LINESTYLES = {
    "Hexanna IIVX": "-",
    "Raw DuckDB (Zero-LLM)": "-",
    "Polars Streaming": "-.",
    "Pandas (In-Memory)": "--",
}


def load_results(results_path: str) -> Dict[str, Any]:
    with open(results_path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def latex_escape(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }
    return "".join(replacements.get(char, char) for char in str(text))


def ordered_systems(experiments: List[Dict[str, Any]]) -> List[str]:
    present = {exp["system"] for exp in experiments}
    ordered = [system for system in SYSTEM_ORDER if system in present]
    extras = sorted(present - set(ordered))
    return ordered + extras


def cell_records(
    experiments: List[Dict[str, Any]], system: str, scale: float
) -> List[Dict[str, Any]]:
    return [
        exp
        for exp in experiments
        if exp["system"] == system and float(exp["scale_factor"]) == float(scale)
    ]


def summarize_status(records: List[Dict[str, Any]]) -> str:
    statuses = [record.get("status", "unknown") for record in records]
    if statuses and all(status == "success" for status in statuses):
        return r"Success (100\%)"
    if "OOM_KILLED" in statuses:
        return r"OOM killed"
    unique = sorted(set(statuses))
    return latex_escape(", ".join(unique))


def mean_metric(records: List[Dict[str, Any]], key: str, include_failures: bool = False) -> Optional[float]:
    values = []
    for record in records:
        if not include_failures and record.get("status") != "success":
            continue
        value = record.get(key)
        if isinstance(value, (int, float)):
            values.append(float(value))
    if not values:
        return None
    return sum(values) / len(values)


def format_num(value: Optional[float], digits: int = 1, missing: str = "N/A") -> str:
    if value is None:
        return missing
    return f"{value:.{digits}f}"


def generate_figures(results: Dict[str, Any], output_figures_dir: str, scales: List[float]) -> None:
    os.makedirs(output_figures_dir, exist_ok=True)
    experiments = results.get("experiments", [])
    systems = ordered_systems(experiments)
    scale_ticks = [f"SF-{scale:g} ({scale:g} GB)" for scale in scales]

    # Figure 1: measured peak RSS
    plt.figure(figsize=(7.5, 4.8), dpi=300)
    for system in systems:
        rss_values = []
        for scale in scales:
            records = cell_records(experiments, system, scale)
            mean_value = mean_metric(records, "peak_rss_mb", include_failures=True)
            rss_values.append(mean_value)
        valid = [(scale, value) for scale, value in zip(scales, rss_values) if value is not None]
        if not valid:
            continue
        plt.plot(
            [item[0] for item in valid],
            [item[1] for item in valid],
            marker=SYSTEM_MARKERS.get(system, "o"),
            color=SYSTEM_COLORS.get(system, "#333333"),
            linestyle=SYSTEM_LINESTYLES.get(system, "-"),
            linewidth=2.0,
            label=system,
        )
        for scale, value in zip(scales, rss_values):
            records = cell_records(experiments, system, scale)
            if records and any(r.get("status") == "OOM_KILLED" for r in records) and value is not None:
                plt.scatter([scale], [value], color="red", s=90, zorder=5)
                plt.annotate(
                    "OOM kill",
                    (scale, value),
                    textcoords="offset points",
                    xytext=(-45, 12),
                    color="red",
                    fontsize=8,
                    fontweight="bold",
                )

    plt.title("Measured Peak RSS Across TPC-H Scale Factors", fontsize=12, fontweight="bold", pad=12)
    plt.xlabel("TPC-H Scale Factor (Dataset Size in GB)", fontsize=10, labelpad=8)
    plt.ylabel("Peak Process RSS (MB)", fontsize=10, labelpad=8)
    plt.xticks(scales, scale_ticks)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend(frameon=True, facecolor="white", framealpha=0.9, loc="upper left")
    plt.tight_layout()
    fig1_path = os.path.join(output_figures_dir, "memory_comparison_plot.pdf")
    plt.savefig(fig1_path, format="pdf", bbox_inches="tight")
    plt.close()
    print(f"[*] Generated: {fig1_path}")

    # Figure 2: measured wall-clock latency
    plt.figure(figsize=(7.5, 4.8), dpi=300)
    for system in systems:
        latency_values = []
        for scale in scales:
            records = cell_records(experiments, system, scale)
            latency_values.append(mean_metric(records, "wall_clock_sec"))
        valid = [(scale, value) for scale, value in zip(scales, latency_values) if value is not None]
        if not valid:
            continue
        plt.plot(
            [item[0] for item in valid],
            [item[1] for item in valid],
            marker=SYSTEM_MARKERS.get(system, "o"),
            color=SYSTEM_COLORS.get(system, "#333333"),
            linestyle=SYSTEM_LINESTYLES.get(system, "-"),
            linewidth=2.0,
            label=system,
        )

    plt.title("Measured End-to-End Wall-Clock Latency", fontsize=12, fontweight="bold", pad=12)
    plt.xlabel("TPC-H Scale Factor (Dataset Size in GB)", fontsize=10, labelpad=8)
    plt.ylabel("Mean Wall-Clock Latency (Seconds)", fontsize=10, labelpad=8)
    plt.xticks(scales, scale_ticks)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend(frameon=True, facecolor="white", framealpha=0.9, loc="upper left")
    plt.tight_layout()
    fig2_path = os.path.join(output_figures_dir, "latency_comparison_plot.pdf")
    plt.savefig(fig2_path, format="pdf", bbox_inches="tight")
    plt.close()
    print(f"[*] Generated: {fig2_path}")

    # Figure 3: measured prompt wire tokens for Hexanna across scales
    hexanna_tokens = []
    for scale in scales:
        records = cell_records(experiments, "Hexanna IIVX", scale)
        value = mean_metric(records, "prompt_tokens")
        hexanna_tokens.append(value)

    valid_tokens = [(scale, value) for scale, value in zip(scales, hexanna_tokens) if value is not None]
    plt.figure(figsize=(7.5, 4.8), dpi=300)
    if valid_tokens:
        plt.plot(
            [item[0] for item in valid_tokens],
            [item[1] for item in valid_tokens],
            color="#1f77b4",
            marker="s",
            linewidth=2.4,
            label="Hexanna IIVX measured prompt tokens",
        )
    plt.title("Measured Prompt Wire Tokens Across Scale Factors", fontsize=12, fontweight="bold", pad=12)
    plt.xlabel("TPC-H Scale Factor (Dataset Size in GB)", fontsize=10, labelpad=8)
    plt.ylabel("Prompt Tokens (estimated chars / 4)", fontsize=10, labelpad=8)
    plt.xticks(scales, scale_ticks)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend(frameon=True, facecolor="white", framealpha=0.9, loc="center right")
    plt.tight_layout()
    fig3_path = os.path.join(output_figures_dir, "token_invariance_plot.pdf")
    plt.savefig(fig3_path, format="pdf", bbox_inches="tight")
    plt.close()
    print(f"[*] Generated: {fig3_path}")


def generate_tables(results: Dict[str, Any], output_tables_dir: str, scales: List[float]) -> None:
    os.makedirs(output_tables_dir, exist_ok=True)
    experiments = results.get("experiments", [])
    systems = ordered_systems(experiments)

    # Table 1: per scale and system aggregate
    rows: List[str] = []
    for scale_index, scale in enumerate(scales):
        raw_records = cell_records(experiments, "Raw DuckDB (Zero-LLM)", scale)
        raw_latency = mean_metric(raw_records, "wall_clock_sec")
        scale_label = f"\\textbf{{SF-{scale:g}}} ({scale:g} GB)"
        for system_index, system in enumerate(systems):
            records = cell_records(experiments, system, scale)
            if not records:
                continue
            peak_rss = mean_metric(records, "peak_rss_mb", include_failures=True)
            latency = mean_metric(records, "wall_clock_sec")
            spill = mean_metric(records, "disk_spill_mb", include_failures=True)
            overhead = "N/A"
            if latency is not None and raw_latency is not None and system != "Raw DuckDB (Zero-LLM)":
                delta = latency - raw_latency
                pct = (delta / raw_latency * 100.0) if raw_latency > 0 else 0.0
                sign = "+" if delta >= 0 else ""
                overhead = f"{sign}{delta:.2f} s ({sign}{pct:.1f}\\%)"
            elif system == "Raw DuckDB (Zero-LLM)":
                overhead = "Baseline (0.00 s)"
            label = scale_label if system_index == 0 else ""
            rows.append(
                f"{label} & {latex_escape(system)} & {format_num(peak_rss)} & "
                f"{format_num(latency, 2)} & {overhead} & {format_num(spill)} & "
                f"{summarize_status(records)} \\\\"
            )
        if scale_index < len(scales) - 1:
            rows.append("\\midrule")

    table1_path = os.path.join(output_tables_dir, "table1_performance_matrix.tex")
    with open(table1_path, "w", encoding="utf-8") as handle:
        handle.write(
            "\\begin{table*}[t]\n\\centering\n\\small\n"
            "\\caption{Measured Evaluation Across TPC-H Scaling Factors.}\n"
            "\\label{tab:performance_matrix}\n"
            "\\resizebox{\\linewidth}{!}{%\n"
            "\\begin{tabular}{@{}llrrrrr@{}}\n\\toprule\n"
            "\\textbf{Workload Scale} & \\textbf{Evaluated System} & \\textbf{Peak RSS (MB)} & "
            "\\textbf{Latency (s)} & \\textbf{Overhead vs Raw} & \\textbf{Spill (MB)} & "
            "\\textbf{Task Status} \\\\ \\midrule\n"
            + "\n".join(rows)
            + "\n\\bottomrule\n\\end{tabular}%\n}\n\\end{table*}\n"
        )
    print(f"[*] Generated: {table1_path}")

    # Table 2: per-profile breakdown at the largest measured scale
    target_scale = max(scales)
    profile_order: List[str] = []
    for record in experiments:
        profile = record.get("profile")
        if profile and profile not in profile_order and float(record["scale_factor"]) == float(target_scale):
            profile_order.append(profile)

    table2_rows: List[str] = []
    for profile_index, profile in enumerate(profile_order):
        for system_index, system in enumerate(systems):
            records = [
                exp
                for exp in experiments
                if exp["system"] == system
                and exp.get("profile") == profile
                and float(exp["scale_factor"]) == float(target_scale)
            ]
            if not records:
                continue
            peak_rss = mean_metric(records, "peak_rss_mb", include_failures=True)
            latency = mean_metric(records, "wall_clock_sec")
            spill = mean_metric(records, "disk_spill_mb", include_failures=True)
            label = f"\\textbf{{{profile}}}" if system_index == 0 else ""
            table2_rows.append(
                f"{label} & {latex_escape(system)} & {format_num(peak_rss)} & "
                f"{format_num(latency, 2)} & {format_num(spill)} & "
                f"{summarize_status(records)} \\\\"
            )
        if profile_index < len(profile_order) - 1:
            table2_rows.append("\\midrule")

    table2_path = os.path.join(output_tables_dir, "table2_query_profiles.tex")
    with open(table2_path, "w", encoding="utf-8") as handle:
        handle.write(
            "\\begin{table*}[t]\n\\centering\n\\small\n"
            f"\\caption{{Measured Profile Breakdown at SF-{target_scale:g}.}}\n"
            "\\label{tab:query_profiles}\n"
            "\\resizebox{\\linewidth}{!}{%\n"
            "\\begin{tabular}{@{}llrrrr@{}}\n\\toprule\n"
            "\\textbf{Query Profile} & \\textbf{System Under Test} & \\textbf{Peak RSS (MB)} & "
            "\\textbf{Wall Latency (s)} & \\textbf{Disk Spill (MB)} & \\textbf{Execution Result} \\\\ \\midrule\n"
            + "\n".join(table2_rows)
            + "\n\\bottomrule\n\\end{tabular}%\n}\n\\end{table*}\n"
        )
    print(f"[*] Generated: {table2_path}")

    table3_path = os.path.join(output_tables_dir, "table3_ablation_and_errors.tex")
    ablation = results.get("ablation", {})
    if ablation.get("status") == "measured":
        # Reserved for the fault-injection harness output schema.
        raise NotImplementedError("Measured ablation table generation is not implemented yet.")
    reason = latex_escape(ablation.get("reason", "Not measured."))
    with open(table3_path, "w", encoding="utf-8") as handle:
        handle.write(
            "\\begin{table}[t]\n\\centering\n\\small\n"
            "\\caption{Offline Ablation Study Status.}\n"
            "\\label{tab:ablation_study}\n"
            "\\begin{tabular}{@{}p{0.86\\linewidth}@{}}\n\\toprule\n"
            "\\textbf{Measurement Status} \\\\ \\midrule\n"
            f"{reason} \\\\ \\bottomrule\n"
            "\\end{tabular}\n\\end{table}\n"
        )
    print(f"[*] Generated: {table3_path}")


def generate_publication_assets(
    results_path: str,
    output_figures_dir: str,
    output_tables_dir: str,
) -> None:
    results = load_results(results_path)
    scales = sorted({float(exp["scale_factor"]) for exp in results.get("experiments", [])})
    if not scales:
        raise ValueError(f"No measured experiments found in {results_path}")
    generate_figures(results, output_figures_dir, scales)
    generate_tables(results, output_tables_dir, scales)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate figures and tables from measured benchmark results.")
    parser.add_argument(
        "--results",
        default=os.path.join(REPO_ROOT, "benchmarks", "results", "comprehensive_benchmarks.json"),
    )
    parser.add_argument("--figures", default=os.path.join(REPO_ROOT, "paper", "tier1-jss", "figures"))
    parser.add_argument("--tables", default=os.path.join(REPO_ROOT, "paper", "tier1-jss", "tables"))
    args = parser.parse_args()
    generate_publication_assets(args.results, args.figures, args.tables)


if __name__ == "__main__":
    main()
