import hashlib
import json
import os

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MANIFEST_PATH = os.path.join(REPO_ROOT, "reference", "manifest.json")
REFERENCE_ROOT = os.path.join(REPO_ROOT, "reference")


def load_manifest():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as handle:
        return json.load(handle)


def test_manifest_declares_three_tiers_and_venue_anchors():
    manifest = load_manifest()
    papers = manifest["papers"]
    tiers = {paper["tier"] for paper in papers}
    assert tiers == {"q1", "q2", "q3"}
    counts = manifest["counts"]["by_tier"]
    assert counts["q1"] >= 30
    assert counts["q2"] >= 30
    assert counts["q3"] >= 15
    assert counts["q1"] + counts["q2"] + counts["q3"] == len(papers)


def test_every_manifest_record_maps_to_a_valid_pdf():
    manifest = load_manifest()
    seen_ids = set()
    seen_paths = set()
    for paper in manifest["papers"]:
        assert paper["id"] not in seen_ids
        seen_ids.add(paper["id"])
        assert paper["path"] not in seen_paths
        seen_paths.add(paper["path"])
        assert paper["tier"] in {"q1", "q2", "q3"}
        assert paper["path"].startswith(f"reference/{paper['tier']}/")
        absolute_path = os.path.join(REPO_ROOT, paper["path"])
        assert os.path.isfile(absolute_path)
        assert os.path.getsize(absolute_path) == paper["size_bytes"]
        with open(absolute_path, "rb") as handle:
            assert handle.read(5) == b"%PDF-"
        digest = hashlib.sha256()
        with open(absolute_path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        assert digest.hexdigest() == paper["sha256"]


def test_reference_directories_contain_only_manifested_pdfs():
    manifest = load_manifest()
    manifested = {paper["path"] for paper in manifest["papers"]}
    for tier in ("q1", "q2", "q3"):
        tier_dir = os.path.join(REFERENCE_ROOT, tier)
        assert os.path.isdir(tier_dir)
        for name in os.listdir(tier_dir):
            if name.endswith(".pdf"):
                relative = os.path.join("reference", tier, name)
                assert relative in manifested, relative
