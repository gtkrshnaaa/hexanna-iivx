"""Generate Tier 2 live-model tables and figures from measured JSON."""

import os
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FAULT_ORDER = ("syntax", "schema", "type", "empty_result")
FAULT_LABELS = {
    "syntax": "Syntax",
    "schema": "Schema",
    "type": "Type",
    "empty_result": "Empty result",
}
LIVE_MODEL_COLORS = {
    "deepseek_v4_1_flash": "#2f6f5e",
    "claude_haiku_5_5": "#8a4f7d",
}
PROFILE_COLORS = {
    "conservative_replay": "#3b6ea5",
    "optimistic_replay": "#c46a2e",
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


def generate_live_tables(live_results: Dict[str, Any], output_dir: str) -> None:
    tables_dir = os.path.join(output_dir, "tables")
    os.makedirs(tables_dir, exist_ok=True)
    overall = live_results["overall"]

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Live OpenCode Go model recovery across 48 real fault episodes (24 per model). Semantic counts require exact per-status counts and totals.}",
        r"\label{tab:live_model_overall}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}llcccccc@{}}",
        r"\toprule",
        r"\textbf{Model} & \textbf{Protocol} & \textbf{Episodes} & \textbf{Detected} & \textbf{Recovered} & \textbf{Semantic} & \textbf{Rate (\%)} & \textbf{Mean retries} \\ \midrule",
    ]
    for row in overall:
        mean_retries = (
            f"{row['mean_retries_recovered']:.2f}"
            if row.get("mean_retries_recovered") is not None
            else "N/A"
        )
        lines.append(
            f"{latex_escape(row['model'])} & {latex_escape(row['protocol'])} & "
            f"{row['episodes']} & {row['fault_detected']} & {row['recovered']} & "
            f"{row['semantic_verified']} & {row['recovery_rate'] * 100:.1f} & {mean_retries} \\\\"
        )
    lines += [
        r"\bottomrule",
        r"\end{tabular}%",
        r"}%",
        r"\end{table}",
        "",
    ]
    with open(os.path.join(tables_dir, "table5_live_model_overall.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Measured token usage, estimated cost, and mean episode wall-clock time for live models. Costs use OpenCode Go list prices at run time.}",
        r"\label{tab:live_model_cost}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}lrrrrr@{}}",
        r"\toprule",
        r"\textbf{Model} & \textbf{Prompt tokens} & \textbf{Completion tokens} & \textbf{Total tokens} & \textbf{Est. cost (USD)} & \textbf{Mean wall (ms)} \\ \midrule",
    ]
    for row in overall:
        lines.append(
            f"{latex_escape(row['model'])} & {row['prompt_tokens']} & "
            f"{row['completion_tokens']} & {row['total_tokens']} & "
            f"{row['total_estimated_cost_usd']:.4f} & {row['mean_episode_wall_clock_ms']:.1f} \\\\"
        )
    lines += [
        r"\bottomrule",
        r"\end{tabular}%",
        r"}%",
        r"\end{table}",
        "",
    ]
    with open(os.path.join(tables_dir, "table6_live_model_cost.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\caption{Live model detection and recovery by injected fault class.}",
        r"\label{tab:live_taxonomy}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{@{}llcccccc@{}}",
        r"\toprule",
        r"\textbf{Model} & \textbf{Fault class} & \textbf{Episodes} & \textbf{Detected} & \textbf{Recovered} & \textbf{Rate (\%)} & \textbf{Semantic (\%)} & \textbf{Mean retries} \\ \midrule",
    ]
    for row in live_results["taxonomy"]:
        mean_retries = (
            f"{row['mean_retries_recovered']:.2f}"
            if row.get("mean_retries_recovered") is not None
            else "N/A"
        )
        lines.append(
            f"{latex_escape(row['model'])} & {FAULT_LABELS[row['fault_class']]} & "
            f"{row['episodes']} & {row['fault_detected']} & {row['recovered']} & "
            f"{row['recovery_rate'] * 100:.1f} & {row['semantic_rate'] * 100:.1f} & {mean_retries} \\\\"
        )
    lines += [
        r"\bottomrule",
        r"\end{tabular}%",
        r"}%",
        r"\end{table}",
        "",
    ]
    with open(os.path.join(tables_dir, "table7_live_taxonomy.tex"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def generate_live_figures(
    replay_results: Dict[str, Any],
    live_results: Dict[str, Any],
    output_dir: str,
) -> None:
    figures_dir = os.path.join(output_dir, "figures")
    os.makedirs(figures_dir, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    labels: List[str] = []
    values: List[float] = []
    colors: List[str] = []
    for row in replay_results["overall"]:
        labels.append(row["profile"])
        values.append(row["recovery_rate"] * 100.0)
        colors.append(PROFILE_COLORS.get(row["profile_key"], "#777777"))
    for row in live_results["overall"]:
        labels.append(row["model"])
        values.append(row["recovery_rate"] * 100.0)
        colors.append(LIVE_MODEL_COLORS.get(row["model_key"], "#333333"))
    fig, ax = plt.subplots(figsize=(7.4, 4.0), dpi=300)
    positions = np.arange(len(labels))
    bars = ax.bar(positions, values, color=colors, edgecolor="#222222", linewidth=0.5, width=0.6)
    for bar in bars:
        ax.annotate(
            f"{bar.get_height():.1f}",
            (bar.get_x() + bar.get_width() / 2.0, bar.get_height()),
            textcoords="offset points",
            xytext=(0, 4),
            ha="center",
            fontsize=8,
        )
    ax.set_xticks(positions)
    ax.set_xticklabels(labels, fontsize=8.5, rotation=12)
    ax.set_ylabel("Recovery rate (%)")
    ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.axhline(100, color="#999999", linewidth=0.7, linestyle="--")
    ax.set_title("Overall recovery: replay baselines and live OpenCode Go models")
    fig.tight_layout()
    fig.savefig(os.path.join(figures_dir, "overall_recovery_comparison.pdf"), format="pdf")
    plt.close(fig)

    models = live_results["metadata"]["models"]
    taxonomy = live_results["taxonomy"]
    x = np.arange(len(FAULT_ORDER))
    width = 0.34
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=300)
    for index, model in enumerate(models):
        rates = []
        for fault_class in FAULT_ORDER:
            match = [
                row
                for row in taxonomy
                if row["model_key"] == model["key"] and row["fault_class"] == fault_class
            ]
            rates.append((match[0]["recovery_rate"] * 100.0) if match else 0.0)
        offset = (index - (len(models) - 1) / 2.0) * width
        bars = ax.bar(
            x + offset,
            rates,
            width=width,
            label=model["label"],
            color=LIVE_MODEL_COLORS.get(model["key"], "#555555"),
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
    ax.set_title("Live model recovery rate by injected fault class")
    fig.tight_layout()
    fig.savefig(os.path.join(figures_dir, "live_recovery_rates_by_class.pdf"), format="pdf")
    plt.close(fig)
