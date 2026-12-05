"""Generate versioned maintenance knowledge and searchable PDF renditions."""
from io import BytesIO
from pathlib import PurePosixPath
from xml.sax.saxutils import escape

from dataset_common import DATE, ROLES, VERSION, checksum, emit, emit_json, parser, run, utc

DISCLAIMER = ("Synthetic demonstration document for Bhasha Manufacturing Pvt. Ltd. "
              "For retrieval and workflow demonstrations only. Use authorized site and manufacturer "
              "procedures for real equipment and follow the site's safety authority.")
EFFECTIVE_DATE = "2026-01-15"

# The authored paragraphs describe reporting and authorization, with no operating instructions.
DOCUMENTS = (
    ("sop", "Conveyor Overheating Response SOP", ("belt-conveyor", "roller-conveyor"),
     "Record the asset code, alarm label and approximate event time. Capture the operator's observations and recent maintenance ticket identifiers.",
     "Escalate repeated or unresolved alarms to the shift supervisor. Use the workplace safety policy and existing approved site procedures. Ask for clarification when sources disagree."),
    ("sop", "Conveyor Belt Inspection SOP", ("belt-conveyor",),
     "Record the conveyor code, observed tracking or wear symptoms, shift and recent work-order references.",
     "Route inspection to qualified maintenance personnel and record who reviewed the observations. Check the catalogue for the applicable belt before proposing material."),
    ("sop", "Electric Motor Maintenance SOP", ("electric-motor",),
     "Link the reported motor sound or enclosure issue to the asset, duty history and last maintenance record.",
     "Request an authorized assessment through an equipment work order. A catalogue match is evidence for part selection only."),
    ("sop", "Hydraulic Pump Inspection SOP", ("hydraulic-pump",),
     "Capture the hydraulic pump ID, filter indication, when it appeared and whether the issue was present at handover.",
     "Route the event for supervisor review when required. Use the approved parts catalogue and document unavailable filter stock explicitly."),
    ("sop", "Bearing Vibration Reporting SOP", ("bearing-assembly",),
     "Describe when vibration was observed, how the observation was collected and which asset it concerns.",
     "Attach the authorized report reference to the ticket. Escalate missing or conflicting history for review before presenting a diagnosis."),
    ("sop", "Gearbox Maintenance Reporting SOP", ("gearbox",),
     "Record the gearbox tag, shift and observations such as changed noise or visible condition reported by the operator.",
     "Link the event to the appropriate maintenance queue and record the reviewer and follow-up owner."),
    ("sop", "Equipment Fault Reporting SOP", (),
     "Capture the asset code, plant, fault description, start time and any associated alarms or reports.",
     "Read back the asset and issue before requesting a work order. Refresh context and evidence whenever the user corrects the asset."),
    ("sop", "Spare Parts Request SOP", (),
     "Record the confirmed equipment, requested part, quantity and preferred warehouse.",
     "Report per-warehouse availability and timestamp. Show the selected transfer route or uncovered quantity with the confirmation draft."),
    ("sop", "Work Order Management SOP", (),
     "Review the asset, scope, issue and cited history. Obtain an explicit requester confirmation.",
     "Track the order by its persisted receipt ID and route restricted cases to supervisor review. Record changed priorities in the authorized workflow."),
    ("sop", "Preventive Maintenance SOP", (),
     "Review due maintenance entries and prior work orders by plant. Document conflicting dates for the planner.",
     "Associate the scheduled work with the confirmed asset and retain the approved plan or policy as evidence."),
    ("policy", "Maintenance Authorization Policy", (),
     "Technicians can request and confirm their own plant-scoped work. The reviewer for a restricted action must be a distinct authorized supervisor.",
     "Require supervisor approval for critical work orders, transfers, procurement and substituted parts. Record reviewer, decision and reason."),
    ("policy", "Inventory Reservation Policy", (),
     "On-hand units include reserved units. Calculate availability from both counters and report unknown for missing or stale warehouse observations.",
     "Recheck availability when committing a confirmed reservation. A request or cancelled historical action does not hold stock."),
    ("policy", "Inter-Warehouse Stock Transfer Policy", (),
     "Review eligible warehouses and choose greater available quantity first. Break ties by warehouse ID. Record the destination and requested quantities by source.",
     "A confirmed transfer goes to supervisor review. The request tracks intent and leaves stock movements to the fulfillment process."),
    ("policy", "Procurement and Approval Policy", (),
     "Review the measured stock shortfall and any equipment-specific alternatives before proposing procurement.",
     "A scoped supervisor reviews the confirmed draft and its reason. Preserve the decision and provide a receipt after the request is recorded."),
    ("policy", "Workplace Safety and Escalation Policy", (),
     "Route critical events by the authorized site escalation process. Obtain supervisor direction for uncertain or conflicting evidence.",
     "Record the event and the authorized contact. Reference only approved instructions for physical work."),
    ("manual", "Belt Conveyor Reference Manual", ("belt-conveyor",),
     "The fictional catalogue identifies the drive, belt and monitoring components using an asset code and model printed on the nameplate.",
     "Link belt, sensor and guide part references to the individual asset catalogue. Use the Conveyor Overheating Response SOP for demonstration reporting."),
    ("manual", "Electric Motor Reference Manual", ("electric-motor",),
     "The fictional motor reference distinguishes the enclosure, cover and monitoring parts in the maintenance record.",
     "Use the unique plant-scoped asset tag to find the relevant catalogue. Record uncertainty or ambiguous labels for authorized follow-up."),
    ("manual", "Hydraulic Pump Reference Manual", ("hydraulic-pump",),
     "The fictional pump catalogue identifies the filter, seal set and strainer as separate maintenance items.",
     "Check the confirmed asset's compatibility record and cite the approved procurement policy when filter supply is unavailable."),
    ("manual", "Bearing Assembly Reference Manual", ("bearing-assembly",),
     "The fictional bearing reference tracks housing and cartridge identifiers by plant asset and model.",
     "Link vibration notes and previous work orders for review. Record the catalogue version when discussing spare-part fit."),
    ("manual", "Industrial Cooling System Reference Manual", ("cooling-system",),
     "The fictional cooling catalogue distinguishes flow indicators, filters and level-monitoring items.",
     "Record the affected asset and alert history so the responsible team can review the correct equipment reference."),
)
DIRECTORIES = {"sop": "sops", "policy": "policies", "manual": "manuals", "ticket": "tickets"}


def document(document_id, kind, title, equipment_ids, plant_ids, part_ids, sections, *, source_ticket=None):
    revision = "r1"
    key = f"{document_id}~{revision}"
    relative = PurePosixPath("knowledge", DIRECTORIES[kind], f"{document_id}-{revision}.md")
    date = EFFECTIVE_DATE if source_ticket is None else source_ticket["opened_at"][:10]
    policies = [] if kind == "policy" else [f"doc-{number:03d}~r1" for number in (11, 12, 13, 14, 15)]
    metadata = {
        "Document ID": document_id, "Version": revision, "Effective date": date,
        "Department": "Maintenance Operations", "Plants": ", ".join(plant_ids),
        "Equipment": ", ".join(equipment_ids) or "Plant-wide", "Parts": ", ".join(part_ids) or "Plant-wide",
        "Policy references": ", ".join(policies) or "Policy register",
        "Source": source_ticket["ticket_code"] if source_ticket else "Original synthetic fixture authored for BhashaKarya",
    }
    markdown = [f"# {title}", "", f"> {DISCLAIMER}", ""]
    markdown += [f"- **{name}** {value}" for name, value in metadata.items()]
    locator_index = []
    for number, (heading, text) in enumerate(sections, 1):
        section = f"{number}. {heading}"
        markdown += ["", f"## {section}", "", text]
        locator_index.append({"section": section, **({"page": 1} if kind != "ticket" else {})})
    content = "\n".join(markdown) + "\n"
    digest = checksum(content.encode("utf-8"))
    roles = ["supervisor", "administrator"] if document_id == "doc-014" else list(ROLES)
    fields = {"document_id": document_id, "title": title, "plant_ids": plant_ids,
              "equipment_ids": equipment_ids, "part_ids": part_ids, "checksum": digest}
    row = dict(fields, revision=revision, kind=kind, allowed_roles=roles, storage_key=relative.as_posix(),
               status="published", locator_index=locator_index, data_origin="synthetic", schema_version=VERSION,
               department=metadata["Department"], effective_date=date, policy_document_ids=policies,
               created_at=utc(DATE), updated_at=utc(DATE), version=0)
    entry = dict(fields, document_type=kind, source_type="synthetic_ticket" if source_ticket else "synthetic_authored",
                 local_path=relative.as_posix(), version=revision, access_roles=roles, indexing_status="LOCAL_AVAILABLE",
                 source_url=None, synthetic=True)
    return key, row, entry, content, metadata, sections


def build_knowledge(records):
    documents = []
    assets = records["equipment"]
    for index, (kind, title, categories, first, second) in enumerate(DOCUMENTS, 1):
        selected = sorted(key for key, asset in assets.items()
                          if asset["type"] in categories or (kind == "sop" and not categories))
        scope = [assets[key] for key in selected]
        sections = (("Scope and evidence", first), ("Workflow and escalation", second))
        docs = document(f"doc-{index:03d}", kind, title, selected,
                        sorted({a["plant_id"] for a in scope}) or sorted(records["plants"]),
                        sorted({p for a in scope for p in a["part_ids"]}), sections)
        documents.append(docs)
        if kind != "policy":
            for asset in selected:
                assets[asset]["knowledge_document_ids"].append(docs[0])
    for ticket in records["maintenance_tickets"].values():
        asset = assets[ticket["equipment_id"]]
        ticket["related_document_ids"] = asset["knowledge_document_ids"].copy()
        sections = (
            ("Reported observation", ticket["description"]),
            ("Outcome and follow-up", ticket.get("resolution", "Open. Follow-up owner assigned and outcome pending.")),
        )
        documents.append(document(ticket["document_id"].split("~")[0], "ticket",
            f"{ticket['ticket_code']} maintenance ticket for {asset['asset_code']}",
            [ticket["equipment_id"]], [ticket["plant_id"]], ticket["part_ids"], sections,
            source_ticket=ticket))
    records["knowledge_documents"].update({item[0]: item[1] for item in documents})
    return documents


def render_pdf(title, metadata, sections):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph

    stream = BytesIO()
    page = Canvas(stream, pagesize=A4, invariant=1, pageCompression=1)
    width, height = A4
    margin = 48
    page.setTitle(title)
    page.setAuthor("BhashaKarya")
    page.setFillColor(colors.HexColor("#233B62"))
    page.rect(0, height-12, width, 12, fill=1, stroke=0)
    page.setFont("Helvetica-Bold", 10)
    page.drawString(margin, height-51, "BHASHAKARYA  /  SYNTHETIC KNOWLEDGE BASE")
    y = height-75

    def draw(text, size, font, color, gap):
        nonlocal y
        style = ParagraphStyle("doc", fontName=font, fontSize=size, leading=size*1.36,
                               alignment=TA_LEFT, textColor=colors.HexColor(color))
        block = Paragraph(text, style)
        _, measured = block.wrap(width-2*margin, height)
        if y-measured < 66:
            raise ValueError(f"PDF content exceeds one page: {title}")
        block.drawOn(page, margin, y-measured)
        y -= measured+gap

    draw(escape(title), 22, "Helvetica-Bold", "#142845", 14)
    draw(escape(DISCLAIMER), 9, "Helvetica-Oblique", "#465569", 17)
    for label, value in metadata.items():
        draw(f"<b>{escape(label)}</b> &nbsp; {escape(value)}", 9, "Helvetica", "#293B51", 4)
    y -= 17
    for number, (heading, text) in enumerate(sections, 1):
        draw(f"{number}. {escape(heading)}", 13, "Helvetica-Bold", "#233B62", 5)
        draw(escape(text), 11, "Helvetica", "#253345", 14)
    page.setStrokeColor(colors.HexColor("#B4C2D3"))
    page.line(margin, 57, width-margin, 57)
    page.setFont("Helvetica", 9)
    page.drawString(margin, 41, f"{metadata['Document ID'].upper()}  /  {metadata['Version']}")
    page.drawRightString(width-margin, 41, "Page 1 of 1")
    page.showPage()
    page.save()
    return stream.getvalue()


def write_knowledge(root, content, overwrite=False):
    manifest = []
    for _, _, entry, markdown, metadata, sections in content:
        entry = entry.copy()
        emit(root, entry["local_path"], markdown, overwrite)
        if entry["document_type"] != "ticket":
            pdf_path = str(PurePosixPath(entry["local_path"]).with_suffix(".pdf"))
            pdf = render_pdf(entry["title"], metadata, sections)
            emit(root, pdf_path, pdf, overwrite)
            entry.update(pdf_path=pdf_path, pdf_checksum=checksum(pdf))
        manifest.append(entry)
    emit_json(root, "manifests/knowledge.json", {"schema_version": VERSION, "documents": manifest}, overwrite)


def main():
    from generate_dataset import build_dataset

    args = parser(__doc__, writable=True).parse_args()
    _, documents = build_dataset()
    write_knowledge(args.output, documents, args.overwrite)
    print(f"Wrote {len(documents)} synthetic knowledge sources and {len(DOCUMENTS)} searchable PDFs.")


if __name__ == "__main__":
    run(main)
