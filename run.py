"""Heron Joinery enquiry triage: proof of concept.

    python run.py                 # replay recorded AI responses (offline, repeatable)
    HERON_LIVE=1 python run.py    # call the live vision model instead

Pipeline: Ingest -> Extract -> Understand -> Standardise -> Triage -> Staff
"""
import json, sys, time
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from ingest import ingest_enquiry
from llm import get_provider
from standardise import normalise_terms, validate_schedule
from triage import route, review, assign_staff
from report import render

cfg = lambda n: yaml.safe_load((ROOT / "config" / n).read_text())
GLOSSARY, POLICY, DIRECTORY = cfg("glossary.yaml"), cfg("routing_policy.yaml"), cfg("staff_directory.yaml")


def process(folder: Path, provider):
    t0 = time.time()
    ing = ingest_enquiry(folder)                                   # 1 ingest
    ext = provider.extract(folder.name, ing)                       # 2-3 extract + understand (AI)
    email = ing["email"]
    raw = " ".join([email.get("subject", ""), email.get("body", "")] +
                   [json.dumps(ext.get("requirements", []))])
    terms = normalise_terms(raw, GLOSSARY)                         # 4 standardise
    rows, checks = validate_schedule(ext.get("schedule", []), email.get("body", ""),
                                     ext.get("attachment_observations", []))
    routing = route(ext["intents"], POLICY)                        # 5 triage
    hr = review(ext, routing, checks, POLICY)
    routing["primary_staff"] = assign_staff(routing["primary_key"], ext, terms, DIRECTORY)
    routing["secondary_staff"] = assign_staff(routing["secondary_key"], ext, terms, DIRECTORY)

    kinds = {}
    for it in ing["items"]:
        kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
    record = {
        "enquiry_id": folder.name,
        "received": email.get("date"),
        "subject": email.get("subject"),
        "envelope": ext.get("envelope"),
        "customer": ext.get("customer"),
        "contact": ext.get("contact"),
        "project": ext.get("project"),
        "request_type": ext.get("request_type"),
        "intents": ext.get("intents"),
        "summary": ext.get("summary"),
        "requirements": ext.get("requirements"),
        "defects": ext.get("defects"),
        "required_action": ext.get("required_action"),
        "deadline": ext.get("deadline"),
        "door_schedule": rows,
        "validation_checks": checks,
        "terminology_normalised": terms,
        "missing_information": ext.get("missing_information"),
        "uncertainties": ext.get("uncertainties"),
        "routing": routing,
        "human_review": hr,
        "provenance": {
            "extraction_provider": provider.name,
            "ingest": {"pages_or_files": len(ing["items"]), "by_kind": kinds,
                       "sent_to_vision": sum(i["needs_vision"] for i in ing["items"]),
                       "ocr_pages": [{"file": i["file"], "page": i["page"], "kind": i["kind"],
                                      "ocr_confidence": i["ocr_confidence"], "text_preview": i["text"][:160]}
                                     for i in ing["items"] if i["text_source"] == "tesseract_ocr" and i["words"] > 5]},
            "processing_seconds": round(time.time() - t0, 1),
        },
    }
    thumbs = {(i["file"], i["page"]): i["thumb"] for i in ing["items"] if i.get("thumb")}
    return record, thumbs


def main():
    provider = get_provider()
    out = ROOT / "outputs"; out.mkdir(exist_ok=True)
    records, thumbs = [], {}
    for folder in sorted(p for p in (ROOT / "data" / "enquiries").iterdir() if p.is_dir()):
        rec, th = process(folder, provider)
        (out / f"{folder.name}.json").write_text(json.dumps(rec, indent=2))
        records.append(rec); thumbs[folder.name] = th
        r = rec["routing"]
        print(f"{folder.name}: {rec['request_type']:<20} -> {r['primary']} "
              f"(+{r['secondary']}) conf {r['confidence']} | review: {rec['human_review']['mode']}")
    (out / "all_enquiries.json").write_text(json.dumps(records, indent=2))
    (out / "triage_dashboard.html").write_text(render(records, thumbs, POLICY, DIRECTORY))
    print("Wrote outputs/*.json and outputs/triage_dashboard.html")


if __name__ == "__main__":
    main()
