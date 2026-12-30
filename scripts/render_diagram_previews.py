"""Render committed Mermaid SVGs using cloud Chrome without local tools."""
import math
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

root=Path(__file__).resolve().parents[1]
chrome=shutil.which("google-chrome") or shutil.which("chromium")
if not chrome:
    raise SystemExit("Cloud Chrome not available")
for name in ("architecture","attack-surface"):
    source=root/"output"/(name+".svg")
    view=[float(x) for x in ET.parse(source).getroot().attrib["viewBox"].split()]
    width=max(800,min(1600,math.ceil(view[2])))
    height=max(400,min(2400,math.ceil(view[3]*width/view[2])+80))
    target=root/"output"/(name+"-preview.png")
    subprocess.run([chrome,"--headless","--no-sandbox","--disable-gpu","--hide-scrollbars","--screenshot="+str(target),"--window-size="+str(width)+","+str(height),source.as_uri()],check=True)
    print(name+" preview generated")
