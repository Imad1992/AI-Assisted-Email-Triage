"""Shows that staff routing is configuration, not code.

Loads the normal directory, then a modified copy where Estimator A is on
leave (available: false) and a new Scotland based estimator has joined. Same triage functions,
different people.
"""
import json, sys, copy
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from triage import assign_staff
from standardise import normalise_terms

directory = yaml.safe_load((ROOT / "config/staff_directory.yaml").read_text())
glossary = yaml.safe_load((ROOT / "config/glossary.yaml").read_text())
rec = json.loads((ROOT / "outputs/heron_4.json").read_text())
ext = {"project": rec["project"], "summary": rec["summary"], "requirements": rec["requirements"]}
terms = rec["terminology_normalised"]

print("BEFORE:", assign_staff("estimating", ext, terms, directory))

changed = copy.deepcopy(directory)
for s in changed["staff"]:
    if s["name"].startswith("Estimator A"):
        s["available"] = False
changed["staff"].append({"name": "New Scotland Estimator (placeholder)", "team": "estimating",
                         "role": "Estimator", "responsibilities": ["quotations"],
                         "specialisms": ["external doorsets"], "office": "Glasgow"})
print("AFTER: ", assign_staff("estimating", ext, terms, changed))
