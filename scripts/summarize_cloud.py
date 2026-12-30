"""Summarize cloud-generated reports without tokens, source snippets or large artifacts."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
reports = {}
for path in sorted((ROOT / "evidence").glob("*.json")):
    reports[path.name] = json.loads(path.read_text())
dep = ROOT / "work/dependency-scan.json"
if dep.exists():
    data = json.loads(dep.read_text())
    packages = data.get("dependencies", data) if isinstance(data, dict) else data
    reports["dependency-scan-summary.json"] = {"scanner": "pip-audit 2.10.1", "packages": len(packages), "findings": [{"package": item["name"], "version": item["version"], "advisories": item.get("vulns", [])} for item in packages if item.get("vulns")], "scope": "Pinned Python dependency lock; scan execution status remains visible in workflow"}
secret = ROOT / "work/secret-scan.json"
if secret.exists():
    data = json.loads(secret.read_text()) or []
    reports["secret-scan-summary.json"] = {"scanner": "gitleaks v8.30.1", "finding_count": len(data), "locations": [{"file": item.get("File"), "line": item.get("StartLine"), "rule": item.get("RuleID")} for item in data], "scope": "Git history; raw secrets and source matches excluded"}
image = ROOT / "work/container-scan.json"
if image.exists():
    data = json.loads(image.read_text())
    findings = []
    for result in data.get("Results", []):
        for item in result.get("Vulnerabilities") or []:
            findings.append({key: item.get(key) for key in ("VulnerabilityID", "PkgName", "InstalledVersion", "FixedVersion", "Severity")})
    reports["container-scan-summary.json"] = {"scanner": "trivy 0.77.0", "image": "edxso-api:checkpoint1", "policy": "Fail on fixable HIGH/CRITICAL; this report is filtered to that gate and is not a complete all-severity inventory", "findings": findings, "image_metadata": data.get("Metadata", {}).get("ImageID")}
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
    for name, data in reports.items():
        summary.write("\n## " + name + "\n\n```json\n" + json.dumps(data, indent=2) + "\n```\n")
        print("REPORT_BEGIN " + name)
        print(json.dumps(data, separators=(",", ":")))
        print("REPORT_END")
