"""Render authored synthetic policies. No evaluation files are inputs to this generator."""
import csv
from datetime import datetime
import json
from pathlib import Path
from textwrap import wrap
from zipfile import ZipFile, ZIP_DEFLATED

from docx import Document
from reportlab.pdfgen.canvas import Canvas

from app.rag.parse import digest, document_id, parse

BASE = Path("data/corpus")
MANIFEST = Path("reports/corpus_manifest.json")
DATE = "2026-01-01"
# File, owner, section, authoritative rule, practical scenario, local procedure.
POLICIES = [
 ("leave.pdf","HR","Annual leave entitlement",
  "The annual leave allowance for full-time staff is 20 working days per calendar year.",
  "A designer books a Monday through Friday break and records five working days against the annual balance.",
  "Confirm contracted hours and use the leave calendar to identify nonworking dates"),
 ("carry.docx","HR","Unused leave rollover",
  "Employees can carry forward unused annual leave of up to five days, expiring March 31 of the next year.",
  "An employee with six unused days rolls over five and books a February break against that balance.",
  "Tag the older balance separately so unused carryover is visible before expiry"),
 ("travel.csv","Finance","Domestic hotel expenses",
  "The domestic hotel limit is INR 4500 per night including taxes.",
  "A traveller compares the room rate and the final tax-inclusive invoice before submitting the hotel folio.",
  "Record the city, overnight dates and itemized taxes against the domestic travel authorization"),
 ("meals.txt","Finance","Meal expense receipts",
  "Only meals up to INR 300 qualify without a receipt.",
  "A field technician claims a small lunch from a stall and supplies the business purpose and purchase date.",
  "Check the amount of the entire meal rather than splitting a single purchase across claims"),
 ("expenses.pdf","Finance","Trip expense filing",
  "File trip expenses within 14 calendar days after return.",
  "A consultant returning from a client visit submits one expense packet covering rail tickets and lodging.",
  "Anchor the filing window to the recorded return date and match each attachment to the itinerary"),
 ("remote.docx","HR","Extra remote work",
  "An extra remote day must be approved by the employee's line manager.",
  "An analyst asks to work remotely beyond the agreed pattern and describes how service coverage will be maintained.",
  "Attach the proposed date and coverage plan to the flexible working request"),
 ("access.csv","IT","Separation access removal",
  "Remove employee access within four hours of the effective separation time.",
  "An administrator closes a departing contractor's application accounts and records the final revocation timestamp.",
  "Match the authoritative separation notice to identity groups and revoke existing application sessions"),
 ("incident.txt","IT","Suspected data leak",
  "For a suspected data leak, notify the security desk within 15 minutes.",
  "An analyst discovers a file in a shared folder visible to unintended colleagues and raises a confidential incident.",
  "Describe the affected location and preserve access logs without forwarding the exposed material"),
 ("refund.pdf","Support","Unopened item returns",
  "An unopened item is eligible for return within 30 calendar days of delivery.",
  "A customer requests a refund for a sealed accessory and the specialist confirms the carrier delivery timestamp.",
  "Check the original order and packaging declaration before issuing return instructions"),
 ("sla.docx","Support","Critical outage acknowledgement",
  "A critical outage must be acknowledged within 15 minutes, including weekends.",
  "A Saturday alarm interrupts checkout and the on-call specialist acknowledges the incident in the service console.",
  "Record the detection and acknowledgement timestamps separately on the incident timeline"),
 ("invoice.csv","Finance","Standard invoice payment",
  "Standard invoice payment terms are 30 days from invoice date.",
  "An accounts clerk matches a supplier invoice to the purchase order before scheduling the payable balance.",
  "Check the invoice issue date rather than the date it entered the processing queue"),
 ("purchase.txt","Finance","High value purchases",
  "A purchase above INR 50000 requires approval from both the department head and finance controller.",
  "A department proposes a new equipment purchase and attaches both approvals to the procurement record.",
  "Compare the full order value with the threshold before sending any purchase commitment"),
 ("retention.pdf","Support","Closed ticket attachment retention",
  "Closed ticket attachments are kept for 90 days after closure.",
  "A resolved delivery dispute contains an uploaded photograph and the retention clock begins when the ticket closes.",
  "Record the closure event and flag any legal hold before routine disposal"),
 ("backup.docx","IT","Backup restore drill",
  "A restore drill is required once per quarter.",
  "The recovery team restores a sample database in an isolated environment and compares the checksums against the backup inventory.",
  "Select a recovery point and document verification results without overwriting active services"),
 ("training.csv","HR","New hire privacy training",
  "New hires must complete privacy training within ten working days of joining.",
  "A new recruit completes the privacy module and the coordinator checks the learning record for completion.",
  "Use the employee start date and working calendar to calculate the training deadline"),
 ("equipment.txt","IT","Departing employee laptop return",
  "A departing employee must return a laptop to the IT asset desk.",
  "A departing analyst brings the issued notebook and its charger and receives a receipt listing the asset tag.",
  "Verify device ownership in inventory and note any damaged accessories during intake"),
 ("discount.pdf","Sales","Sales discount authority",
  "Without a manager, sales can approve a discount of up to 8 percent.",
  "An account executive checks the proposed reduction against delegated authority before releasing a revised quotation.",
  "Record the list price and net offer together so the effective discount can be reproduced"),
 ("escalation.docx","Support","Critical outage escalation",
  "An unresolved critical outage after one hour transfers to the duty incident manager.",
  "A service interruption remains open and the outgoing responder transfers the incident timeline to the new lead.",
  "Confirm incident ownership in the response channel and identify the next diagnostic action"),
 ("probation.csv","HR","Probation review",
  "The probation review is scheduled at the end of month three.",
  "A supervisor prepares a record of agreed goals and invites the employee to discuss progress and support needs.",
  "Compare the start date against the review calendar and document any scheduling exception"),
 ("vendor.txt","IT","Vendor customer data access",
  "Before a vendor receives customer data, a signed data processing agreement and security review are required.",
  "A supplier requests an export and the service owner checks both controls before preparing a restricted transfer.",
  "Verify that the review covers the requested data categories and intended processing purpose"),
]
TEAMS = {
 "IT":("service operations","configuration change","platform engineer","rollback plan","deployment logs"),
 "HR":("people services","workplace adjustment","people partner","coverage plan","staffing calendar"),
 "Finance":("accounts operations","ledger adjustment","accounts analyst","reconciliation sheet","journal entries"),
 "Support":("customer care","case reassignment","queue specialist","resolution plan","case notes"),
 "Sales":("commercial operations","proposal revision","account lead","forecast sheet","opportunity records"),
}
TOPICS = ["onboarding checklist","monthly review","role directory","handover guide",
          "quality checklist","operating glossary"]


def documents():
    for name, owner, section, rule, example, process in POLICIES:
        body = (f"{rule} This policy applies to staff handling {section.lower()} requests for the "
                f"{TEAMS[owner][0]} team. {process}. Use the approved internal record to capture the "
                "decision, its effective date and the evidence that was checked. Keep unrelated personal "
                "details out of the record. The reviewer checks that the request falls inside the stated scope.")
        notes = (f"{example} For an exception, pause the request and refer the disputed facts to the "
                 f"{owner} policy owner. Record the reason for the exception, the responsible reviewer and "
                 "the written outcome. If the underlying facts change, reopen the same case and link the "
                 "revised evidence so that the original decision remains traceable.")
        yield name, owner, section, [(body, notes)]
    for i, (dept, (team, work, role, plan, source)) in enumerate(TEAMS.items()):
        for j, topic in enumerate(TOPICS):
            name = (dept + "-" + topic).lower().replace(" ", "-") + "." + ("pdf","docx","csv","txt")[(6*i+j)%4]
            code = f"{dept.upper()}-{topic[:3].upper()}-{100+i}"
            steps = [
                f"New members shadow the {role} and practice a {work} in the training workspace.",
                f"The monthly review compares open {team} work with the prior forecast and identifies bottlenecks.",
                f"The {role} owns the {plan}. The duty coordinator routes requests and the reviewer confirms closure.",
                f"The {team} handover code is {code}. Record open work and the next accountable shift.",
                f"Sample a completed {work} and check the {plan} against the recorded outcome.",
                f"In {team}, a pending item means a {work} awaiting evidence. A cleared item has a verified result.",
            ]
            rule = (steps[j] + f" Use control {code} when recording this activity. The {role} compares "
                    f"the latest {source} with the {plan}. Record missing entries in the {team} queue.")
            notes = (f"For example, if a {work} has two incompatible versions, mark both as under review "
                     f"and ask the {role} to confirm which copy supersedes the other.")
            if j == 3:
                for stage, action in [
                    ("Inventory", "count outstanding records and record any missing attachments"),
                    ("Dependency check", "confirm which tasks depend on an external response"),
                    ("Continuity check", "choose a pending case and walk through its last recorded action"),
                    ("Sign-off", "obtain acknowledgement from the receiving shift and record the transfer time"),
                ]:
                    notes += (f"\n\n{stage}. For the {team} shift, {action}. Compare the {source} with the "
                              f"current {plan} and annotate each difference. If the {work} cannot continue, "
                              f"the {role} assigns an interim owner and documents the blocking condition. "
                              "The receiving coordinator confirms the next action before the outgoing "
                              "coordinator closes the handover record. Retain the control reference.")
            yield name, dept, f"{dept} {topic}", [(rule, notes)]


def render(path, owner, title, records):
    rule, notes = records[0]
    text = f"Section: {title}\nOwner: {owner}\nEffective: {DATE}\nSynthetic staff policy\n\n{rule}\n\nExample: {notes}"
    if path.suffix == ".pdf":
        canvas = Canvas(str(path), invariant=1)
        canvas.setTitle(title)
        y = 800
        for line in text.splitlines():
            for part in wrap(line, 89) or [""]:
                if y < 46:
                    canvas.showPage()
                    y = 800
                canvas.setFont("Helvetica-Bold" if line.startswith("Section:") else "Helvetica", 10)
                canvas.drawString(44, y, part)
                y -= 13
        canvas.save()
    elif path.suffix == ".docx":
        doc = Document()
        doc.core_properties.created = doc.core_properties.modified = datetime(2026, 1, 1)
        for line in text.splitlines():
            doc.add_paragraph(line)
        doc.save(path)
        with ZipFile(path) as z:
            members = [(n, z.read(n)) for n in z.namelist()]
        from zipfile import ZipInfo
        with ZipFile(path, "w") as z:
            for key, value in members:
                z.writestr(ZipInfo(key, (2026, 1, 1, 0, 0, 0)), value, compress_type=ZIP_DEFLATED)
    elif path.suffix == ".csv":
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["section","owner","effective_date","rule","example"])
            writer.writerow([title,owner,DATE,rule,"Synthetic example: " + notes])
    else:
        path.write_text(text, encoding="utf-8", newline="\n")


def build(folder=BASE):
    folder.mkdir(parents=True, exist_ok=True)
    rows, texts = [], set()
    for name, owner, section, records in documents():
        path = folder / name
        render(path, owner, section, records)
        blob = path.read_bytes()
        pages = parse(name, blob, section, DATE)
        body = "\n".join(p.text for p in pages)
        texts.add(body)
        rows.append(dict(document_id=document_id(blob), filename=name, format=path.suffix[1:],
                         department=owner, section=section, date=DATE, pages=len(pages),
                         words=len(body.split()), bytes=len(blob), sha256=digest(blob), synthetic=True))
    assert len(rows) == len(texts) == len({r["sha256"] for r in rows}) == 50
    assert all(120 <= r["words"] <= 180 for r in rows[:20])
    return rows


if __name__ == "__main__":
    rows = build()
    MANIFEST.write_text(json.dumps(rows, indent=2) + "\n")
    print("Verified", len(rows), "documents and", sum(r["pages"] for r in rows), "pages")
