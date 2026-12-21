"""Generate Tier 2 measurement tables and figures from reliability JSON."""

import argparse
import json
import os
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_RESULTS = os.path.join(REPO_ROOT, "benchmarks", "results", "reliability_benchmarks.json")
DEFAULT_LIVE_RESULTS = os.path.join(
    REPO_ROOT, "benchmarks", "results", "reliability_live_benchmarks.json"
)
DEFAULT_OUT = os.path.join(REPO_ROOT, "paper", "tier2-ase")

FAULT_ORDER = ("syntax", "schema", "type", "empty_result")
FAULT_LABELS = {
    "syntax": "Syntax",
    "schema": "Schema",
    "type": "Type",
    "empty_result": "Empty result",
}
PROFILE_COLORS = {
    "conservative_replay": "#3b6ea5",
    "optimistic_replay": "#c46a2e",
}
LIVE_MODEL_COLORS = {
    "deepseek_v4_1_flash": "#2f6f5e",
    "claude_haiku_5_5": "#8a4f7d",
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


def _profile_lookup(results: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {profile["key"]: profile for profile in results["metadata"]["profiles"]}


def generate_tables(results: Dict[str, Any], output_dir: str) -> None:
    tables_dir = os.path.join(output_dir, "tables")
    os.makedirs(tables_dir, exist_ok=True)
    profiles = results["metadata"]["profiles"]

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Deterministic replay profiles used in the 48-episode seeded fault-injection corpus.}",
        r"\label{tab:corpus_profiles}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}lcccc@{}}",
        r"\toprule",
        r"\textbf{Profile} & \textbf{Seed} & \textbf{One-retry} & \textbf{Two-retry} & \textbf{Episodes} \\ \midrule",
    ]
    for profile in profiles:
        lines.append(
            f"{latex_escape(profile['label'])} & {profile['seed']} & "
            f"{profile['one_retry_probability']:.2f} & {profile['two_retry_probability']:.2f} & "
            f"{sum(1 for ep in results['episodes'] if ep['profile_key'] == profile['key'])} \\\\"
        )
    lines += [
        r"\midrule",
        f"\\multicolumn{{5}}{{@{{}}l}}{{Total episodes: {len(results['episodes'])}}} \\\\",
        r"\bottomrule",
        r"\end{tabular}%",
        r"}%",
        r"\end{table}",
        "",
    ]
    with open(os.path.join(tables_dir, "table1_corpus_profiles.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Error taxonomy detection and recovery across replay profiles. Rate is the share of episodes that produced a non-empty output artifact.}",
        r"\label{tab:taxonomy_recovery}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}llccccc@{}}",
        r"\toprule",
        r"\textbf{Profile} & \textbf{Fault class} & \textbf{Episodes} & \textbf{Detected} & \textbf{Recovered} & \textbf{Rate (\%)} & \textbf{Mean retries} \\ \midrule",
    ]
    taxonomy = results["taxonomy"]
    for row in taxonomy:
        mean_retries = (
            f"{row['mean_retries_recovered']:.2f}"
            if row.get("mean_retries_recovered") is not None
            else "N/A"
        )
        lines.append(
            f"{latex_escape(row['profile'])} & {FAULT_LABELS[row['fault_class']]} & "
            f"{row['episodes']} & {row['fault_detected']} & {row['recovered']} & "
            f"{row['recovery_rate'] * 100:.1f} & {mean_retries} \\\\"
        )
    lines += [r"\bottomrule", r"\end{tabular}%", r"}", r"\end{table}", ""]
    with open(os.path.join(tables_dir, "table2_taxonomy_recovery.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Circuit-breaker trip matrix measured against the real runtime with default \texttt{ResourcePolicy}.}",
        r"\label{tab:circuit_breakers}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}lccccc@{}}",
        r"\toprule",
        r"\textbf{Trigger} & \textbf{Expected bound} & \textbf{Observed calls} & \textbf{Tripped} & \textbf{Exception} & \textbf{Wall (ms)} \\ \midrule",
    ]
    for row in results["circuit_breakers"]:
        name = latex_escape(row["trigger"].replace("_", " "))
        tripped = "Yes" if row["tripped"] else "No"
        lines.append(
            f"{name} & {row['expected_threshold']} & {row['api_calls_observed']} & {tripped} & "
            f"\\texttt{{{latex_escape(row['exception'] or 'None')}}} & {row['wall_clock_ms']:.1f} \\\\"
        )
    lines += [r"\bottomrule", r"\end{tabular}%", r"}", r"\end{table}", ""]
    with open(os.path.join(tables_dir, "table3_circuit_breaker_matrix.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    control = results["control"]["summary"]
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Control runs on a validated query with no injected fault.}",
        r"\label{tab:control_runs}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}lc@{}}",
        r"\toprule",
        r"\textbf{Metric} & \textbf{Measured value} \\ \midrule",
        f"Runs & {control['runs']} \\\\",
        f"Successful runs & {control['successful']} \\\\",
        f"False circuit-breaker trips & {control['false_trips']} \\\\",
        f"Mean direct execution (ms) & {control['mean_direct_ms']:.3f} \\\\",
        f"Mean runtime execution (ms) & {control['mean_runtime_ms']:.3f} \\\\",
        f"Mean harness overhead (ms) & {control['mean_overhead_ms']:.3f} \\\\",
        r"\bottomrule",
        r"\end{tabular}%",
        r"}%",
        r"\end{table}",
        "",
    ]
    with open(os.path.join(tables_dir, "table4_control_runs.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def generate_figures(results: Dict[str, Any], output_dir: str) -> None:
    figures_dir = os.path.join(output_dir, "figures")
    os.makedirs(figures_dir, exist_ok=True)
    profiles = results["metadata"]["profiles"]
    taxonomy = results["taxonomy"]

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    x = np.arange(len(FAULT_ORDER))
    width = 0.34
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=300)
    for index, profile in enumerate(profiles):
        rates = []
        for fault_class in FAULT_ORDER:
            match = [
                row
                for row in taxonomy
                if row["profile_key"] == profile["key"] and row["fault_class"] == fault_class
            ]
            rate = (match[0]["recovery_rate"] * 100.0) if match else 0.0
            rates.append(rate)
        offset = (index - (len(profiles) - 1) / 2.0) * width
        bars = ax.bar(
            x + offset,
            rates,
            width=width,
            label=profile["label"],
            color=PROFILE_COLORS.get(profile["key"], "#555555"),
            edgecolor="#222222",
            linewidth=0.5,
        )
        for bar in bars:
            ax.annotate(
                f"{bar.get_height():.1f}",
                (bar.get_x() + bar.get_width() / 2.0, bar.get_height()),
                textcoords="offset points",
                xytext=(0, 4),
                ha="center",
                fontsize=8,
            )
    ax.set_xticks(x)
    ax.set_xticklabels([FAULT_LABELS[item] for item in FAULT_ORDER])
    ax.set_ylabel("Recovery rate (%)")
    ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.axhline(100, color="#999999", linewidth=0.7, linestyle="--")
    ax.legend(frameon=False, loc="lower right", fontsize=8.5)
    ax.set_title("Recovery rate by injected fault class")
    fig.tight_layout()
    fig.savefig(os.path.join(figures_dir, "recovery_rates_by_class.pdf"), format="pdf")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=300)
    categories = []
    for profile in profiles:
        for fault_class in FAULT_ORDER:
            categories.append((profile["key"], fault_class))
    bar_x = np.arange(len(categories))
    bottom = np.zeros(len(categories))
    outcome_labels = [("1", "One retry"), ("2", "Two retries"), ("unrecovered", "Unrecovered")]
    outcome_colors = {"1": "#4f7cac", "2": "#d08c3c", "unrecovered": "#a6403a"}
    for key, label in outcome_labels:
        values = []
        for profile_key, fault_class in categories:
            match = [
                row
                for row in taxonomy
                if row["profile_key"] == profile_key and row["fault_class"] == fault_class
            ]
            distribution = match[0]["retry_distribution"] if match else {}
            values.append(distribution.get(key, 0))
        ax.bar(
            bar_x,
            values,
            bottom=bottom,
            color=outcome_colors[key],
            edgecolor="#222222",
            linewidth=0.5,
            label=label,
        )
        bottom += np.array(values)
    labels = [
        f"{FAULT_LABELS[fault_class]}\n{'Conservative' if profile_key.startswith('conservative') else 'Optimistic'}"
        for profile_key, fault_class in categories
    ]
    ax.set_xticks(bar_x)
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("Episodes")
    ax.set_ylim(0, 7.2)
    ax.set_title("Episode outcomes across fault classes and replay profiles")
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    fig.savefig(os.path.join(figures_dir, "episode_outcomes.pdf"), format="pdf")
    plt.close(fig)

    breakers = results["circuit_breakers"]
    fig, ax = plt.subplots(figsize=(6.8, 3.6), dpi=300)
    breaker_labels = [item["trigger"].replace("_", " ") for item in breakers]
    expected = [item["expected_threshold"] for item in breakers]
    observed = [item["api_calls_observed"] for item in breakers]
    positions = np.arange(len(breakers))
    height = 0.34
    bars_expected = ax.barh(
        positions + height / 2,
        expected,
        height=height,
        color="#9aa8b8",
        edgecolor="#222222",
        linewidth=0.5,
        label="Policy threshold",
    )
    bars_observed = ax.barh(
        positions - height / 2,
        observed,
        height=height,
        color="#3b6ea5",
        edgecolor="#222222",
        linewidth=0.5,
        label="Observed API calls",
    )
    for bars in (bars_expected, bars_observed):
        for bar in bars:
            ax.annotate(
                f"{int(bar.get_width())}",
                (bar.get_width(), bar.get_y() + bar.get_height() / 2.0),
                textcoords="offset points",
                xytext=(4, 0),
                va="center",
                fontsize=8,
            )
    ax.set_yticks(positions)
    ax.set_yticklabels(breaker_labels, fontsize=8.5)
    ax.set_xlim(0, 18)
    ax.set_xlabel("API calls or tool errors before termination")
    ax.set_title("Circuit-breaker thresholds versus observed termination points")
    ax.legend(frameon=False, loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(figures_dir, "circuit_breaker_bounds.pdf"), format="pdf")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Tier 2 manuscript tables and figures.")
    parser.add_argument("--results", default=DEFAULT_RESULTS)
    parser.add_argument("--live-results", default=DEFAULT_LIVE_RESULTS)
    parser.add_argument("--output", default=DEFAULT_OUT)
    args = parser.parse_args()
    with open(args.results, "r", encoding="utf-8") as handle:
        results = json.load(handle)
    generate_tables(results, args.output)
    generate_figures(results, args.output)
    if args.live_results and os.path.exists(args.live_results):
        from benchmarks.analysis.generate_tier2_live_assets import (
            generate_live_figures,
            generate_live_tables,
        )

        with open(args.live_results, "r", encoding="utf-8") as handle:
            live_results = json.load(handle)
        generate_live_tables(live_results, args.output)
        generate_live_figures(results, live_results, args.output)
        print(f"[*] Generated live Tier 2 assets from {args.live_results}")
    print(f"[*] Generated Tier 2 assets in {args.output}")


if __name__ == "__main__":
    main()
