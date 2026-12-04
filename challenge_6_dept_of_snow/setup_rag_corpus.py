#!/usr/bin/env python3
"""Optional helper to sync ADS policy docs to GCS and provision Vertex AI RAG Engine.

Usage:
    python3 challenge_6_dept_of_snow/setup_rag_corpus.py --dry-run
    python3 challenge_6_dept_of_snow/setup_rag_corpus.py --confirm
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("GOOGLE_GENAI_USE_ENTERPRISE", "1")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from rag.rag_store import (
    DEFAULT_CORPUS_DISPLAY_NAME,
    DOCS_DIR,
    load_policy_documents,
    provision_vertex_rag_corpus,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Provision GCS bucket + Vertex AI RAG Engine corpus for ADS policies."
    )
    parser.add_argument(
        "--bucket",
        type=str,
        default=None,
        help="GCS bucket name (defaults to <project>-ads-snow-policies).",
    )
    parser.add_argument(
        "--display-name",
        type=str,
        default=DEFAULT_CORPUS_DISPLAY_NAME,
        help=f"Vertex AI RAG corpus display name (default: {DEFAULT_CORPUS_DISPLAY_NAME}).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show local documents and target GCP settings without creating cloud resources.",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Actually upload docs to GCS and create/import the Vertex AI RAG corpus.",
    )
    args = parser.parse_args()

    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "<unset>")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    bucket = args.bucket or f"{project}-ads-snow-policies"
    docs = load_policy_documents(DOCS_DIR)

    print(f"Project:      {project}")
    print(f"Location:     {location}")
    print(f"GCS Bucket:   gs://{bucket}/ads_policies/")
    print(f"RAG Corpus:   {args.display_name}")
    print(f"Policy Docs:  {len(docs)} files")
    for doc in docs:
        print(f"  - [{doc['id']}] {doc['title']} ({doc['filename']})")

    if args.dry_run or not args.confirm:
        print("\nDry run / no --confirm flag: no cloud resources were created.")
        print("Run with --confirm to upload docs and populate Vertex AI RAG Engine.")
        return

    result = provision_vertex_rag_corpus(
        bucket_name=args.bucket,
        display_name=args.display_name,
    )
    print("\nProvisioned Vertex AI RAG corpus:")
    print(json.dumps(result, indent=2))
    print(f"\nTip: export ADS_RAG_CORPUS='{result['corpus_name']}'")


if __name__ == "__main__":
    main()
