import hashlib
import json
import secrets
import sqlite3
from contextlib import closing
from html import escape
from pathlib import Path
import fitz


def owner(token):
    if not token or len(token) < 32:
        raise PermissionError
    return hashlib.sha256(token.encode()).hexdigest()


class History:
    def __init__(self, path="data/private/history.sqlite"):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS passports (owner TEXT, id TEXT PRIMARY KEY, body TEXT)")

    def save(self, token, report):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO passports VALUES (?,?,?)",
                       (owner(token), report["Case"], json.dumps(report, allow_nan=False)))

    def list(self, token):
        with closing(sqlite3.connect(self.path)) as db:
            return [json.loads(row[0]) for row in db.execute(
                "SELECT body FROM passports WHERE owner=? ORDER BY rowid DESC", (owner(token),))]

    def delete(self, token, case):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("DELETE FROM passports WHERE owner=? AND id=?", (owner(token), case)).rowcount


def passport(report):
    style = """body{font-family:sans-serif;font-size:10pt;line-height:1.2;max-width:740px;margin:auto;color:#183346;overflow-wrap:anywhere}
    header{background:#10334a;color:white;padding:11pt}h1{font-size:21pt;margin:5pt 0}
    h2{color:#096d63;font-size:13pt;border-bottom:1px solid #addbd2;padding-bottom:4pt;margin:9pt 0 3pt}
    p{margin:3pt 0 4pt}small{color:#506877}section{page-break-inside:avoid}
    .cost{background:#e6f5f0;padding:9pt}"""
    body = '<header>CIRCUITSAGE AI &nbsp; / &nbsp; PAKISTAN<h1>Digital Repair Passport</h1>'
    body += escape(str(report.get("Model",""))) + " &nbsp; | &nbsp; " + escape(str(report.get("Device","")).replace("_"," ").title()) + "</header>"
    body += "<p><small>Case " + escape(report["Case"]) + " · " + escape(report.get("Generated UTC","")[:16].replace("T"," ")) + " UTC</small></p>"
    for title, keys in [("01   Case summary",["Mode","Symptoms","Safety","Assessment"]),
                        ("02   Observation log",["Recorded observations","Reported outcome","Component"]),
                        ("03   Cost comparison",["Quote"]),("04   Supporting evidence",["Identification","Search","Evidence"]),
                        ("05   Review notes",["Limitations","Trace"])]:
        if not any(k in report for k in keys):
            continue
        body += f"<h2>{title}</h2>"
        for key in keys:
            if key in report:
                value = escape(str(report[key])).replace(chr(10), "<br>")
                if key == "Component" and report.get("Mode") == "consumer":
                    continue
                if key == "Trace":
                    value = " / ".join(escape(line.split("•")[0].strip()) for line in report[key].splitlines())
                css = "cost" if key == "Quote" else ""
                body += f'<p class="{css}" dir="auto"><b>{key}</b><br>{value}</p>'
    return '<!doctype html><meta charset="utf-8"><style>'+style+'</style>'+body


def pdf(report):
    import io
    buf = io.BytesIO()
    story = fitz.Story(html=passport(report))
    paper = fitz.paper_rect("a4")
    with fitz.DocumentWriter(buf) as writer:
        story.write(writer, lambda n, filled: (paper, paper + (40, 40, -40, -40), None))
    return buf.getvalue()
