"""Generate Tier 3 portability tables and figures from measured JSON."""

import argparse
import json
import os
from typing import Any, Dict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_RESULTS = os.path.join(REPO_ROOT, "benchmarks", "results", "portability_benchmarks.json")
DEFAULT_OUT = os.path.join(REPO_ROOT, "paper", "tier3-ijseke")

WORKLOAD_LABELS = {
    "csv_aggregation": "W1 CSV aggregation",
    "parquet_aggregation": "W2 Parquet aggregation",
    "three_table_mixed_join": "W3 three-table join",
    "filtered_mixed_aggregation": "W4 filtered mixed join",
}


def latex_escape(text: Any) -> str:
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


def _write_tables(results: Dict[str, Any], output_dir: str) -> None:
    tables_dir = os.path.join(output_dir, "tables")
    os.makedirs(tables_dir, exist_ok=True)
    dataset = results["metadata"]["dataset"]

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Deterministic mixed-format dataset manifest recorded by the portability study.}",
        r"\label{tab:dataset_manifest}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}llrrl@{}}",
        r"\toprule",
        r"\textbf{File} & \textbf{Format} & \textbf{Rows} & \textbf{Size (MB)} & \textbf{SHA-256 prefix} \\ \midrule",
    ]
    for item in dataset["files"]:
        lines.append(
            f"\\texttt{{{latex_escape(item['name'])}}} & {item['format'].upper()} & "
            f"{item['rows']} & {item['size_mb']:.2f} & "
            f"\\texttt{{{latex_escape(item['sha256'][:12])}}} \\\\"
        )
    lines += [
        r"\bottomrule",
        r"\end{tabular}%",
        r"}%",
        r"\end{table}",
        "",
    ]
    with open(os.path.join(tables_dir, "table1_dataset_manifest.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Measured metadata-first protocol footprint per source file. Token counts are serialized byte length divided by four.}",
        r"\label{tab:metadata_footprint}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}llrrrrrr@{}}",
        r"\toprule",
        r"\textbf{File} & \textbf{Format} & \textbf{Inspect (ms)} & \textbf{Schema (B)} & \textbf{Schema tok.} & \textbf{Profile column} & \textbf{Profile (ms)} & \textbf{Profile tok.} \\ \midrule",
    ]
    for item in results["metadata_inspections"]:
        lines.append(
            f"\\texttt{{{latex_escape(item['file'])}}} & {item['format'].upper()} & "
            f"{item['inspect_wall_ms']:.2f} & {item['schema_bytes']} & {item['schema_token_estimate']} & "
            f"{latex_escape(item['profile_column'])} & {item['profile_wall_ms']:.2f} & "
            f"{item['profile_token_estimate']} \\\\"
        )
    lines += [
        r"\bottomrule",
        r"\end{tabular}%",
        r"}%",
        r"\end{table}",
        "",
    ]
    with open(os.path.join(tables_dir, "table2_metadata_footprint.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Portability results for four mixed-format workloads under a 4~GB container cap with baseline (256~MB) and tight (64~MB) DuckDB memory limits.}",
        r"\label{tab:portability_workloads}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}llcrrrrr@{}}",
        r"\toprule",
        r"\textbf{Workload} & \textbf{Memory} & \textbf{Status} & \textbf{Peak RSS (MB)} & \textbf{Wall (s)} & \textbf{Spill (MB)} & \textbf{Output rows} & \textbf{Verified} \\ \midrule",
    ]
    for index, item in enumerate(results["workloads"]):
        verified = "Yes" if item["verified"] else "No"
        memory_label = item.get("memory_limit", results["metadata"].get("memory_limit", ""))
        lines.append(
            f"{WORKLOAD_LABELS[item['workload_id']]} & {memory_label} & {item['status']} & "
            f"{item['peak_rss_mb']:.2f} & {item['wall_clock_sec']:.3f} & {item['disk_spill_mb']:.2f} & "
            f"{item['verification']['actual_row_count']} & {verified} \\\\"
        )
        if index == 3 and len(results["workloads"]) > 4:
            lines.append(r"\midrule")
    lines += [
        r"\bottomrule",
        r"\end{tabular}%",
        r"}%",
        r"\end{table}",
        "",
    ]
    with open(os.path.join(tables_dir, "table3_portability_workloads.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Failure recovery probes executed through the real dispatcher and SQL tool.}",
        r"\label{tab:failure_probes}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}lcccc@{}}",
        r"\toprule",
        r"\textbf{Probe} & \textbf{Error present} & \textbf{Error class} & \textbf{Hint present} & \textbf{Outcome} \\ \midrule",
    ]
    for probe in results["failure_probes"]:
        name = latex_escape(probe["probe"])
        if "status" in probe:
            lines.append(
                f"{name} & No & N/A & N/A & {probe['status']}, rows={probe.get('rows_written')} \\\\"
            )
        else:
            lines.append(
                f"{name} & {'Yes' if probe.get('error_present') else 'No'} & "
                f"{latex_escape(probe.get('error_class') or 'none')} & "
                f"{'Yes' if probe.get('recovery_hint_present') else 'No'} & "
                f"captured \\\\"
            )
    lines += [
        r"\bottomrule",
        r"\end{tabular}%",
        r"}%",
        r"\end{table}",
        "",
    ]
    with open(os.path.join(tables_dir, "table4_failure_probes.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def _write_figures(results: Dict[str, Any], output_dir: str) -> None:
    figures_dir = os.path.join(output_dir, "figures")
    os.makedirs(figures_dir, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    inspections = results["metadata_inspections"]
    labels = [item["file"].replace("_", " ") for item in inspections]
    x = np.arange(len(inspections))
    width = 0.36
    fig, ax = plt.subplots(figsize=(7.2, 4.0), dpi=300)
    schema_tokens = [item["schema_token_estimate"] for item in inspections]
    profile_tokens = [item["profile_token_estimate"] for item in inspections]
    bars_schema = ax.bar(
        x - width / 2,
        schema_tokens,
        width=width,
        color="#3b6ea5",
        edgecolor="#222222",
        linewidth=0.5,
        label="Schema payload",
    )
    bars_profile = ax.bar(
        x + width / 2,
        profile_tokens,
        width=width,
        color="#c46a2e",
        edgecolor="#222222",
        linewidth=0.5,
        label="Column profile payload",
    )
    for bars in (bars_schema, bars_profile):
        for bar in bars:
            ax.annotate(
                f"{int(bar.get_height())}",
                (bar.get_x() + bar.get_width() / 2.0, bar.get_height()),
                textcoords="offset points",
                xytext=(0, 4),
                ha="center",
                fontsize=8,
            )
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("Estimated wire tokens")
    ax.set_title("Metadata-first payload footprint per source file")
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(os.path.join(figures_dir, "metadata_token_footprint.pdf"), format="pdf")
    plt.close(fig)

    workloads = results["workloads"]
    memory_limits = results["metadata"].get("memory_limits") or [
        results["metadata"].get("memory_limit", "default")
    ]
    short_labels = [WORKLOAD_LABELS[item["workload_id"]].split(" ", 1)[0] for item in workloads[:4]]
    positions = np.arange(len(short_labels))
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.8), dpi=300)
    width = 0.8 / max(1, len(memory_limits))
    colors = ["#3b6ea5", "#c46a2e", "#5b7c5a"]
    for condition_index, condition in enumerate(memory_limits):
        subset = [item for item in workloads if item.get("memory_limit", memory_limits[0]) == condition]
        rss = [item["peak_rss_mb"] for item in subset[: len(short_labels)]]
        spill = [item["disk_spill_mb"] for item in subset[: len(short_labels)]]
        offset = (condition_index - (len(memory_limits) - 1) / 2.0) * width
        bars = axes[0].bar(
            positions + offset,
            rss,
            width=width,
            label=f"DuckDB {condition}",
            color=colors[condition_index % len(colors)],
            edgecolor="#222222",
            linewidth=0.5,
        )
        for bar in bars:
            axes[0].annotate(
                f"{bar.get_height():.0f}",
                (bar.get_x() + bar.get_width() / 2.0, bar.get_height()),
                textcoords="offset points",
                xytext=(0, 3),
                ha="center",
                fontsize=7.5,
            )
        bars = axes[1].bar(
            positions + offset,
            spill,
            width=width,
            label=f"DuckDB {condition}",
            color=colors[condition_index % len(colors)],
            edgecolor="#222222",
            linewidth=0.5,
        )
        for bar in bars:
            axes[1].annotate(
                f"{bar.get_height():.1f}",
                (bar.get_x() + bar.get_width() / 2.0, bar.get_height()),
                textcoords="offset points",
                xytext=(0, 3),
                ha="center",
                fontsize=7.5,
            )
    axes[0].set_xticks(positions)
    axes[0].set_xticklabels(short_labels)
    axes[0].set_ylabel("Peak RSS (MB)")
    axes[0].set_title("Peak memory")
    axes[0].axhline(4096, color="#a6403a", linewidth=0.9, linestyle="--")
    axes[0].annotate(
        "4 GB container cap",
        (0.02, 0.92),
        xycoords="axes fraction",
        fontsize=8,
        color="#a6403a",
    )
    axes[0].legend(frameon=False, fontsize=7.5, loc="upper left", bbox_to_anchor=(0.0, 0.86))
    axes[1].set_xticks(positions)
    axes[1].set_xticklabels(short_labels)
    axes[1].set_ylabel("Peak disk spill (MB)")
    axes[1].set_title("Out-of-core spill")
    axes[1].legend(frameon=False, fontsize=7.5, loc="upper right")
    fig.suptitle("Mixed-format portability under the 4 GB cap")
    fig.tight_layout()
    fig.savefig(os.path.join(figures_dir, "portability_resources.pdf"), format="pdf")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Tier 3 manuscript tables and figures.")
    parser.add_argument("--results", default=DEFAULT_RESULTS)
    parser.add_argument("--output", default=DEFAULT_OUT)
    args = parser.parse_args()
    with open(args.results, "r", encoding="utf-8") as handle:
        results = json.load(handle)
    _write_tables(results, args.output)
    _write_figures(results, args.output)
    print(f"[*] Generated Tier 3 assets in {args.output}")


if __name__ == "__main__":
    main()
