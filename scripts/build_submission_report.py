"""Build and render a four-page fictional postmortem in a cloud runner."""
import base64
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from pypdf import PdfReader
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
PDF = OUT / "pdf"
PDF.mkdir(parents=True, exist_ok=True)
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="BodyReport", fontName="Helvetica", fontSize=9.6, leading=13.5, spaceAfter=8))
styles.add(ParagraphStyle(name="SectionReport", fontName="Helvetica-Bold", fontSize=15, leading=19, textColor=colors.HexColor("#10293D"), spaceBefore=5, spaceAfter=10))
styles.add(ParagraphStyle(name="TitleReport", fontName="Helvetica-Bold", fontSize=25, leading=29, textColor=colors.HexColor("#10293D"), spaceAfter=14))
styles.add(ParagraphStyle(name="CellReport", fontName="Helvetica", fontSize=8.0, leading=10.6))
styles.add(ParagraphStyle(name="KickerReport", fontName="Helvetica-Bold", fontSize=8, leading=11, textColor=colors.HexColor("#087E76"), spaceAfter=8))

def clean(text):
    for a,b in (("\u2014","-"),("\u2013","-"),("\u2011","-"),("\u2019","'"),("\u201c",'"'),("\u201d",'"')):
        text=text.replace(a,b)
    return html.escape(text.replace("`",""))

def content(lines):
    result=[]
    paragraph=[]
    def flush():
        if paragraph:
            result.append(Paragraph(clean(" ".join(paragraph)), styles["BodyReport"]))
            paragraph.clear()
    index=0
    while index<len(lines):
        line=lines[index].strip()
        if line.startswith("|"):
            flush()
            rows=[]
            while index<len(lines) and lines[index].strip().startswith("|"):
                cells=[cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"[-: ]+",cell or "-") for cell in cells):
                    rows.append([Paragraph(clean(cell), styles["CellReport"]) for cell in cells])
                index+=1
            if rows:
                width=A4[0]-84
                widths=[width*0.15,width*0.85] if len(rows[0])==2 else [width*0.13,width*0.16,width*0.31,width*0.40]
                table=Table(rows,colWidths=widths,repeatRows=1,hAlign="LEFT")
                table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#DDEDEA")),("VALIGN",(0,0),(-1,-1),"TOP"),("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#BACBD0")),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)]))
                result.extend([table,Spacer(1,10)])
            continue
        if not line:flush()
        elif not line.startswith("# "):paragraph.append(line)
        index+=1
    flush()
    return result

text=(ROOT/"docs/POSTMORTEM.md").read_text()
sections={}
current="_intro"
sections[current]=[]
for line in text.splitlines():
    if line.startswith("## "):
        current=line[3:].strip()
        sections[current]=[]
    else:sections[current].append(line)
groups=[["Impact and summary","Timeline, IST"],["Contributing conditions","Immediate mitigation and verification"],["Credit reconciliation and refund plan"],["Corrective actions","Learning and follow-up"]]
story=[]
for page,names in enumerate(groups):
    if page:story.append(PageBreak())
    story.append(Paragraph("EDXSO / FICTIONAL INCIDENT REVIEW",styles["KickerReport"]))
    if page==0:
        story.append(Paragraph("Frontend generation incident",styles["TitleReport"]))
        story.extend(content(sections["_intro"]))
    for name in names:
        assert name in sections,"Missing postmortem section: "+name
        story.append(Paragraph(clean(name),styles["SectionReport"]))
        story.extend(content(sections[name]))

def footer(canvas,doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#B8CDCF"))
    canvas.line(42,34,A4[0]-42,34)
    canvas.setFont("Helvetica",8)
    canvas.setFillColor(colors.HexColor("#526975"))
    canvas.drawString(42,22,"Fictional assignment scenario - no production incident or real refunds")
    canvas.drawRightString(A4[0]-42,22,str(doc.page)+" / 4")
    canvas.restoreState()

pdf=PDF/"postmortem.pdf"
SimpleDocTemplate(str(pdf),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=38,bottomMargin=48,title="EDXSO fictional frontend incident postmortem",author="EDXSO assignment").build(story,onFirstPage=footer,onLaterPages=footer)
reader=PdfReader(str(pdf))
assert len(reader.pages)==4,"Postmortem must be four pages; got "+str(len(reader.pages))
for page,names in zip(reader.pages,groups):
    extracted=page.extract_text()
    for name in names:assert name in extracted,"Missing section in rendered PDF: "+name
if shutil.which("pdftoppm"):
    subprocess.run(["pdftoppm","-r","80","-png",str(pdf),str(PDF/"postmortem-page")],check=True)
else:
    import fitz
    document=fitz.open(str(pdf))
    for index,page in enumerate(document):
        page.get_pixmap(matrix=fitz.Matrix(80/72,80/72)).save(str(PDF/("postmortem-page-"+str(index+1)+".png")))

load_files=sorted((ROOT/"evidence/cloud").glob("run-*/load-comparison.json"),key=lambda p:int(p.parent.name.split("-")[1]))
if load_files:
    data=json.loads(load_files[-1].read_text())
    trials=data["trials"]
    names=[str(t["workers"])+" worker"+("s" if t["workers"]!=1 else "") for t in trials]
    finished=[t["job_states_at_window_end"]["finished"] for t in trials]
    running=[t["job_states_at_window_end"]["running"] for t in trials]
    queued=[t["job_states_at_window_end"]["queued"] for t in trials]
    fig,ax=plt.subplots(figsize=(8,4.5),layout="constrained")
    ax.bar(names,finished,label="Finished",color="#16856B",width=0.5)
    ax.bar(names,running,bottom=finished,label="Running",color="#D59A24",width=0.5)
    ax.bar(names,queued,bottom=[a+b for a,b in zip(finished,running)],label="Queued",color="#7895AC",width=0.5)
    ax.set_title("Job states after 45 seconds / 50 concurrent users",loc="left",fontweight="bold")
    ax.set_ylabel("Jobs")
    ax.set_ylim(0,56)
    for x,f,r,q in zip(names,finished,running,queued):
        ax.text(x,51,str(f)+" finished; "+str(r)+" running; "+str(q)+" queued",ha="center",fontsize=9)
    ax.legend(loc="upper center",bbox_to_anchor=(0.5,-0.13),ncol=3,frameon=False)
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y",alpha=0.15);ax.set_axisbelow(True)
    fig.savefig(OUT/"load-comparison.png",dpi=150)
    fig.savefig(OUT/"load-comparison.svg")
    plt.close(fig)
print(json.dumps({"result":"PASS","pdf_pages":len(reader.pages),"text_sections_verified":sum(len(x) for x in groups),"rendered_pages":4,"load_source":str(load_files[-1].relative_to(ROOT)) if load_files else None}))
