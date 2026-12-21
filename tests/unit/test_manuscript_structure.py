import os
import re

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PAPER_ROOT = os.path.join(REPO_ROOT, "paper")
TIER1_ROOT = os.path.join(PAPER_ROOT, "tier1-jss")


def test_tier_directories_and_docs_exist():
    for relative in (
        "README.md",
        "shared/README.md",
        "tier1-jss/main.tex",
        "tier1-jss/main.pdf",
        "tier2-ase/README.md",
        "tier3-ijseke/README.md",
    ):
        assert os.path.exists(os.path.join(PAPER_ROOT, relative)), relative


def test_tier1_latex_inputs_and_figures_resolve():
    main_tex_path = os.path.join(TIER1_ROOT, "main.tex")
    content = open(main_tex_path, "r", encoding="utf-8").read()

    inputs = re.findall(r"\\input\{([^}]+)\}", content)
    assert inputs, "expected at least one \\input in main.tex"
    for relative in inputs:
        candidate = relative if relative.endswith(".tex") else relative + ".tex"
        assert os.path.exists(os.path.join(TIER1_ROOT, candidate)), candidate

    for section_name in os.listdir(os.path.join(TIER1_ROOT, "sections")):
        section_path = os.path.join(TIER1_ROOT, "sections", section_name)
        section_content = open(section_path, "r", encoding="utf-8").read()
        for table_ref in re.findall(r"\\input\{(tables/[^}]+)\}", section_content):
            candidate = table_ref if table_ref.endswith(".tex") else table_ref + ".tex"
            assert os.path.exists(os.path.join(TIER1_ROOT, candidate)), candidate
        for figure_ref in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", section_content):
            assert os.path.exists(os.path.join(TIER1_ROOT, figure_ref)), figure_ref
