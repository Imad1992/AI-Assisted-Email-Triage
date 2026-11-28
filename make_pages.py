"""Build the public dashboard for GitHub Pages (index.html at the top of the repository).

Uses the saved results in outputs/, so the supplied enquiry files are not needed.
Customer photographs are left out of the public page.

    python make_pages.py
"""
import json, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from report import render

records = json.loads((ROOT / "outputs" / "all_enquiries.json").read_text())
cfg = lambda n: yaml.safe_load((ROOT / "config" / n).read_text())
thumbs = {r["enquiry_id"]: {} for r in records}          # no photos in the public page
html = render(records, thumbs, cfg("routing_policy.yaml"), cfg("staff_directory.yaml"), public=True)
(ROOT / "index.html").write_text(html)
print("Wrote index.html")
