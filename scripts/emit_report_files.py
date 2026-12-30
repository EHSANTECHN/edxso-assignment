"""Emit small generated report files into cloud logs for in-memory retrieval."""
import base64
import hashlib
from pathlib import Path

root=Path(__file__).resolve().parents[1]
allowed=[root/"output/pdf/postmortem.pdf",root/"output/architecture.svg",root/"output/attack-surface.svg",root/"output/load-comparison.png",root/"output/load-comparison.svg"]
allowed.extend(sorted((root/"output/pdf").glob("postmortem-page-*.png")))
allowed.extend([root/"output/architecture-preview.png",root/"output/attack-surface-preview.png"])
for path in allowed:
    if not path.is_file():
        continue
    data=path.read_bytes()
    if len(data)>2000000:
        raise SystemExit("Report artifact unexpectedly large: "+path.name)
    name=path.relative_to(root).as_posix()
    print("GENERATED_FILE_BEGIN "+name+" "+hashlib.sha256(data).hexdigest(),flush=True)
    encoded=base64.b64encode(data).decode()
    for index in range(0,len(encoded),8192):print("GENERATED_FILE_CHUNK "+encoded[index:index+8192],flush=True)
    print("GENERATED_FILE_END",flush=True)
