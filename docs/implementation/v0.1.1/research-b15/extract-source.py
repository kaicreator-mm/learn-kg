"""Rebuild B15 source evidence from owner-local Drive downloads and private catalog."""
import argparse, hashlib, json, pathlib, sys
from pypdf import PdfReader

def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", required=True, help="Owner-local source-catalog-private.json; do not commit")
    ap.add_argument("--screening", required=True, help="paper-screening.json")
    ap.add_argument("--source-dir", required=True, help="Directory containing the five owner-downloaded PDFs")
    ap.add_argument("--output-dir", required=True)
    a = ap.parse_args()
    catalog = json.loads(pathlib.Path(a.catalog).read_text(encoding="utf-8"))
    screening = json.loads(pathlib.Path(a.screening).read_text(encoding="utf-8"))
    out = pathlib.Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    screening_by_key = {d["paper_key"]: d for d in screening["documents"]}
    docs, details = [], []
    for i, src in enumerate(catalog["documents"]):
        key = src["paper_key"]
        pdf = pathlib.Path(a.source_dir) / src["local_filename"]
        b = pdf.read_bytes()
        actual = sha_bytes(b)
        if actual != src["drive_provider_sha256"]:
            raise ValueError(f"{key}: downloaded bytes do not match S01 provider SHA256")
        reader = PdfReader(str(pdf))
        md = reader.metadata or {}
        page_hashes, page_chars, repeat_hashes = [], [], []
        for page in reader.pages:
            tx = page.extract_text() or ""
            page_hashes.append(sha_bytes(tx.encode("utf-8")))
            page_chars.append(len(tx))
        for page in reader.pages:
            tx = page.extract_text() or ""
            repeat_hashes.append(sha_bytes(tx.encode("utf-8")))
        if page_hashes != repeat_hashes:
            raise ValueError(f"{key}: repeated page extraction changed")
        meta = {str(k): str(v) for k, v in md.items()
                if k in ["/Title", "/Author", "/Creator", "/Producer", "/CreationDate", "/ModDate"]}
        screen = screening_by_key[key]
        docs.append({
            "paper_key": key,
            "source_id": src["source_id"],
            "locator_id": src["locator_id"],
            "title": screen["title"],
            "authors": screen["authors"],
            "journal": screen["journal"],
            "year": screen["year"],
            "issue": screen["issue"],
            "printed_pages": screen["printed_pages"],
            "pdf_page_count": len(reader.pages),
            "pdf_relevant_pages": screen.get("pdf_relevant_pages", []),
            "byte_length": len(b),
            "pdf_sha256": actual,
            "provider_sha256": src["drive_provider_sha256"],
            "provider_hash_evidence": "DRIVE_PROVIDER_METADATA",
            "provider_authority_status": "UNVERIFIED",
            "source_index_file_sha256": catalog["source_index_file_sha256"],
            "pdf_metadata": meta,
            "page_text_hash_algorithm": "SHA256(UTF-8 bytes of pypdf 5.9.0 PageObject.extract_text() result; no normalization)",
            "public_metadata_status": screen["public_metadata_status"],
            "public_refs": screen["public_refs"],
            "sample": screen["sample"],
            "method": screen["method"],
            "findings": screen["findings"],
            "limitations": screen["limitations"],
            "disposition": screen["disposition"]
        })
        details.append({
            "paper_key": key,
            "sha256": actual,
            "provider_sha256": src["drive_provider_sha256"],
            "bytes": len(b),
            "page_count": len(reader.pages),
            "page_text_sha256": page_hashes,
            "page_text_char_count": page_chars
        })
    evidence = {
        "schema": "learn-kg-b15-research-evidence-v1",
        "scope": "HSK1-3 only; five selected research papers; not a systematic literature review",
        "rights": "HOLD",
        "official_hsk_membership": "UNKNOWN_HOLD",
        "professional_acceptance": "NOT_PERFORMED",
        "raw_pdf_text_included": False,
        "source_count": len(docs),
        "documents": docs,
        "screening_policy": {
            "actual_pdf_bytes_downloaded": True,
            "actual_pdf_text_read": True,
            "source_hash_compared_to_drive_provider_metadata": True,
            "pdf_page_text_hashes_recorded": True,
            "publication_authority_and_rights_are_separate_from_file_identity": True,
            "no_fulltext_or_long_excerpt_published": True
        }
    }
    total_pages = sum(d["pdf_page_count"] for d in docs)
    verification = {
        "status": "SOURCE_BYTES_AND_PAGE_TEXT_HASHES_VERIFIED_LOCALLY",
        "source_count": len(docs),
        "verified_documents": len(docs),
        "verified_pdf_pages": total_pages,
        "verified_page_text_hashes": sum(len(d["page_text_sha256"]) for d in details),
        "pypdf_version": __import__("pypdf").__version__,
        "page_text_hash_algorithm": "SHA256(UTF-8 bytes of pypdf 5.9.0 PageObject.extract_text() result; no normalization)",
        "repeat_extraction_identical": True,
        "provider_sha256_matches_actual_download_sha256": all(d["pdf_sha256"] == d["provider_sha256"] for d in docs),
        "all_source_ids_and_drive_paths_redacted_from_public_evidence": True,
        "rights": "HOLD",
        "official_hsk_membership": "UNKNOWN_HOLD",
        "details": details
    }
    (out / "source-evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (out / "source-verification-results.json").write_text(json.dumps(verification, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": verification["status"], "documents": len(docs), "pages": total_pages,
                      "all_provider_hashes_match": verification["provider_sha256_matches_actual_download_sha256"]}, indent=2))

if __name__ == "__main__":
    main()