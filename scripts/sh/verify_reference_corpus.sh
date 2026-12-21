#!/usr/bin/env bash
# Verifies the downloaded reference corpus against reference/manifest.json.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "${REPO_ROOT}"

python3 - <<'PY'
import hashlib
import json
import os
import sys

manifest_path = "reference/manifest.json"
if not os.path.exists(manifest_path):
    print("[-] Missing reference/manifest.json", file=sys.stderr)
    sys.exit(1)

with open(manifest_path, "r", encoding="utf-8") as handle:
    manifest = json.load(handle)

papers = manifest.get("papers") or []
if not papers:
    print("[-] Manifest contains no papers", file=sys.stderr)
    sys.exit(1)

seen_ids = set()
seen_paths = set()
errors = []
total_bytes = 0

for paper in papers:
    paper_id = paper.get("id")
    tier = paper.get("tier")
    path = paper.get("path")
    if not paper_id or not tier or not path:
        errors.append(f"incomplete record: {paper_id!r}")
        continue
    if paper_id in seen_ids:
        errors.append(f"duplicate id: {paper_id}")
    seen_ids.add(paper_id)
    if path in seen_paths:
        errors.append(f"duplicate path: {path}")
    seen_paths.add(path)
    if tier not in {"q1", "q2", "q3"}:
        errors.append(f"invalid tier for {paper_id}: {tier}")
    if not path.startswith(f"reference/{tier}/"):
        errors.append(f"path/tier mismatch for {paper_id}: {path}")
    if not os.path.exists(path):
        errors.append(f"missing file for {paper_id}: {path}")
        continue
    size = os.path.getsize(path)
    if size != paper.get("size_bytes"):
        errors.append(f"size mismatch for {paper_id}: {size} != {paper.get('size_bytes')}")
    total_bytes += size
    with open(path, "rb") as handle:
        magic = handle.read(5)
    if magic != b"%PDF-":
        errors.append(f"not a PDF for {paper_id}: {path}")
        continue
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != paper.get("sha256"):
        errors.append(f"sha256 mismatch for {paper_id}: {path}")

disk_pdfs = []
for tier in ("q1", "q2", "q3"):
    tier_dir = os.path.join("reference", tier)
    if not os.path.isdir(tier_dir):
        errors.append(f"missing tier directory: {tier_dir}")
        continue
    disk_pdfs.extend(
        os.path.join("reference", tier, name)
        for name in os.listdir(tier_dir)
        if name.endswith(".pdf")
    )
if len(disk_pdfs) != len(papers):
    errors.append(f"disk PDF count {len(disk_pdfs)} != manifest count {len(papers)}")
for path in sorted(set(disk_pdfs) - seen_paths):
    errors.append(f"unmanifested PDF: {path}")

if errors:
    for error in errors:
        print(f"[-] {error}", file=sys.stderr)
    sys.exit(1)

print(f"[OK] Verified {len(papers)} PDFs ({total_bytes / (1024 * 1024):.1f} MB) across q1, q2, and q3.")
PY
