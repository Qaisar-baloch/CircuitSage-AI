from dataclasses import asdict
from datetime import datetime, timezone
from time import perf_counter
import re
from PIL import Image
from io import BytesIO
from .engine.diagnostics import diagnose
from .pilot import reference
from .rag.ingest import ingest_text, ingest_pdf
from .rag.retrieval import retrieve
from .rag.dense import semantic


def safety(case):
    findings = diagnose(case).safety_findings
    if findings:
        return " ".join(f.action for f in findings)
    text = " ".join(s.description for s in case.symptoms)
    if re.search(r"smok|burn|shock|spark|swoll|exposed|mains|wet|overheat|water ingress|liquid|damaged battery|fire|bypass|discharge|دھوا|کرنٹ|dhuan|jalne", text, re.I):
        return "Stop work. Keep clear and request qualified service."
    return ""


def identify(case, photo):
    source = reference(case.device_profile, case.model or "")
    note = "Matched catalog identifier" if source else "Unknown model. Confirm exact identifier."
    if photo:
        if len(photo) > 5 * 1024**2:
            raise ValueError("Image too large")
        with Image.open(BytesIO(photo), formats=["JPEG", "PNG"]) as image:
            if image.width * image.height > 20000000:
                raise ValueError("Image dimensions too large")
            image.verify()
            note += f" Image {image.width} × {image.height}. Markings require human review."
    return source, note


def research(case, source, manual):
    if not source:
        return "Abstained", []
    _, chunks = ingest_text(source.note, title=source.section, model=source.model, url=source.url)
    if manual:
        doc, extra, warnings = ingest_pdf(manual, title="User manual", model=source.model)
        pattern = r"(?<![\w-])" + re.escape(source.model) + r"(?![\w-])"
        if not any(re.search(pattern, c.text, re.I) for c in extra):
            return "Manual mismatch or unreadable model", []
        chunks += extra
    query = case.symptoms[0].description
    try:
        result = retrieve(query, chunks, model=source.model, semantic_retriever=semantic)
        mode = result.mode
    except Exception as error:
        result = retrieve(query, chunks, model=source.model)
        mode = "Keyword fallback • " + type(error).__name__
    return mode, [f"{c.chunk_id} | {c.document.title} | page {c.page if not c.document.url else 'see section'} | {c.document.url or c.document.sha256}\n{c.text[:550]}" for c in result.chunks]


def diagnostic(case, evidence):
    candidates = [h.title for h in diagnose(case).hypotheses]
    return "Unverified inference: " + (", ".join(candidates) or "unresolved") + (
        ". Review source matches below." if evidence else ". No matching passage. Confirm model and symptoms.")


def component(pairs):
    if any(a and b and a != b for a,b in pairs):
        return "Mismatch. Do not substitute."
    if len(pairs) != 7 or any(not a or not b for a,b in pairs):
        return "Unknown. Missing critical attributes."
    return "Reported attributes match. Engineering review required."


def economics(quote):
    total, delta = quote.compare()
    def money(value):
        return "Unknown" if value is None else f"PKR {value:,}"
    return (f"User quote | {quote.observed}\nParts: {quote.quantity} x {money(quote.parts)}   Labour: {money(quote.labour)}   Fees: {money(quote.fees)}\n"
            f"Repair: {money(total)}   Replacement: {money(quote.replacement)}\nReplacement minus repair: {money(delta)}")


def reporting(case, fields):
    return {"Case":case.case_id, "Generated UTC":datetime.now(timezone.utc).isoformat(),
            "Device":case.device_profile.value, "Model":case.model or "Unknown",
            "Mode":case.mode.value, "Symptoms":case.symptoms[0].description,
            **fields, "Limitations":"Preliminary assessment. No independent repair confirmation."}


def orchestrate(case, quote, manual=None, photo=None, pairs=(), observation="", outcome="Unresolved"):
    trace = []
    def run(name, fn, *args):
        start = perf_counter()
        value = fn(*args)
        trace.append(f"{name} • {round((perf_counter()-start)*1000, 2)} ms")
        return value
    route = run("A1 Orchestrator", lambda: case.mode.value == "professional")
    stop = run("A7 Safety", safety, case)
    fields = {"Safety":stop or "No flagged hazard. No clearance for physical work."}
    if not stop:
        source, fields["Identification"] = run("A2 Vision & Device", identify, case, photo)
        mode, evidence = run("A3 Research", research, case, source, manual)
        fields["Search"] = mode
        fields["Evidence"] = "\n".join(evidence) or "No matches"
        fields["Assessment"] = run("A4 Diagnostic", diagnostic, case, evidence)
        fields["Component"] = run("A5 Component", component, pairs if route else ())
        fields["Quote"] = run("A6 Economics", economics, quote)
        fields["Recorded observations"] = observation or "None"
        fields["Reported outcome"] = outcome
    report = run("A8 Reporting", reporting, case, fields)
    report["Trace"] = "\n".join(trace)
    return report
