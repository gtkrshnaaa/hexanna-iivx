import os
import re

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PAPER_ROOT = os.path.join(REPO_ROOT, "paper")
TIER1_ROOT = os.path.join(PAPER_ROOT, "tier1-jss")
TIER2_ROOT = os.path.join(PAPER_ROOT, "tier2-ase")
TIER3_ROOT = os.path.join(PAPER_ROOT, "tier3-ijseke")


def test_tier_directories_and_docs_exist():
    for relative in (
        "README.md",
        "shared/README.md",
        "tier1-jss/main.tex",
        "tier1-jss/main.pdf",
        "tier2-ase/README.md",
        "tier2-ase/main.tex",
        "tier2-ase/main.pdf",
        "tier3-ijseke/README.md",
        "tier3-ijseke/main.tex",
        "tier3-ijseke/main.pdf",
        "tier3-ijseke/OPERATOR_WALKTHROUGH.md",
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


def _assert_latex_assets_resolve(root, main_tex):
    content = open(main_tex, "r", encoding="utf-8").read()
    inputs = re.findall(r"\\input\{([^}]+)\}", content)
    assert inputs, f"expected at least one input in {main_tex}"
    for relative in inputs:
        candidate = relative if relative.endswith(".tex") else relative + ".tex"
        assert os.path.exists(os.path.join(root, candidate)), candidate
    for section_name in os.listdir(os.path.join(root, "sections")):
        section_path = os.path.join(root, "sections", section_name)
        section_content = open(section_path, "r", encoding="utf-8").read()
        for table_ref in re.findall(r"\\input\{(tables/[^}]+)\}", section_content):
            candidate = table_ref if table_ref.endswith(".tex") else table_ref + ".tex"
            assert os.path.exists(os.path.join(root, candidate)), candidate
        for figure_ref in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", section_content):
            assert os.path.exists(os.path.join(root, figure_ref)), figure_ref


def _assert_bib_keys_resolve(root):
    bib_path = os.path.join(root, "references.bib")
    keys = set(re.findall(r"@\w+\{([^,]+),", open(bib_path, "r", encoding="utf-8").read()))
    for section_name in os.listdir(os.path.join(root, "sections")):
        content = open(os.path.join(root, "sections", section_name), "r", encoding="utf-8").read()
        for cite_block in re.findall(r"\\cite\{([^}]+)\}", content):
            for key in cite_block.split(","):
                assert key.strip() in keys, (section_name, key.strip())


def test_tier2_latex_inputs_figures_and_citations_resolve():
    main_tex = os.path.join(TIER2_ROOT, "main.tex")
    _assert_latex_assets_resolve(TIER2_ROOT, main_tex)
    _assert_bib_keys_resolve(TIER2_ROOT)
    assert os.path.getsize(os.path.join(TIER2_ROOT, "main.pdf")) > 10000


def test_tier3_latex_inputs_figures_and_citations_resolve():
    main_tex = os.path.join(TIER3_ROOT, "main.tex")
    _assert_latex_assets_resolve(TIER3_ROOT, main_tex)
    _assert_bib_keys_resolve(TIER3_ROOT)
    assert os.path.getsize(os.path.join(TIER3_ROOT, "main.pdf")) > 10000

def _abstract_words(root):
    content = open(os.path.join(root, "sections", "00_abstract.tex"), "r", encoding="utf-8").read()
    content = re.sub(r"\\begin\{abstract\}|\\end\{abstract\}", "", content)
    content = re.sub(r"\\[a-zA-Z]+(\[[^\]]*\])?\{([^}]*)\}", r"\2", content)
    return len(content.split())


def _bib_entries(root):
    content = open(os.path.join(root, "references.bib"), "r", encoding="utf-8").read()
    return re.findall(r"@(\w+)\{([^,]+),\n(.*?)\n\}", content, re.S)


def test_abstracts_keywords_and_declarations_are_submission_ready():
    for root in (TIER1_ROOT, TIER2_ROOT, TIER3_ROOT):
        words = _abstract_words(root)
        assert 150 <= words <= 250, (root, words)
        main_tex = open(os.path.join(root, "main.tex"), "r", encoding="utf-8").read()
        assert "\\input{sections/00_keywords}" in main_tex
        assert "\\input{sections/07_declarations}" in main_tex
        for relative in ("sections/00_keywords.tex", "sections/07_declarations.tex"):
            assert os.path.exists(os.path.join(root, relative)), (root, relative)
        declarations = open(os.path.join(root, "sections", "07_declarations.tex"), "r", encoding="utf-8").read()
        for heading in ("Data Availability", "Code Availability", "Funding", "Competing Interests", "Author Contributions"):
            assert heading in declarations, (root, heading)


def test_bibliography_entries_are_unique_and_reference_backed():
    for root in (TIER1_ROOT, TIER2_ROOT, TIER3_ROOT):
        entries = _bib_entries(root)
        keys = [key.strip() for _type, key, _body in entries]
        assert len(keys) == len(set(keys)), root
        for entry_type, key, body in entries:
            if entry_type in ("article", "inproceedings"):
                assert re.search(r"\bdoi\s*=\s*\{[^}]+\}", body), (root, key)
            elif entry_type == "misc":
                assert (
                    re.search(r"\b(howpublished|url)\s*=\s*\{[^}]+\}", body)
                    or key.strip().startswith("krishna2026")
                ), (root, key)
