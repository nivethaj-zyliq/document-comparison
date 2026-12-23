"""Generate two fictional operations handbooks with controlled text edits."""
from pathlib import Path

from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

# A pipe separates the two versions of the highlighted policy.
sections = [
    ("Request intake", "Support desk", "Record the requester's name, site and preferred contact method. Check for an existing ticket before opening another one.",
     "Acknowledge new requests within four hours.|Acknowledge new requests within two hours.",
     "If the same issue arrives by phone and email, link both messages to the first ticket."),
    ("Priority levels", "Duty manager", "Assess the number of affected users and whether they can continue working. Give outages that stop an entire shift the highest priority.",
     "Review urgent cases every 60 minutes.|Review urgent cases every 30 minutes.",
     "A printer fault is urgent when it blocks all shipping labels and no backup is available."),
    ("Shift handover", "Shift lead", "Walk through unresolved tickets with the incoming lead. Identify the next decision, who will make it and when the customer expects an update.",
     "List pending callbacks in the shift log.|List pending callbacks in the shift log. Include the local time zone.",
     "For a promised call at noon in Denver, use the customer's local time in the handover."),
    ("Site access", "Facilities team", "Meet visitors at reception and check their appointment against the daily list. Issue a badge after the host confirms the visit.",
     "Return badges at the end of each visit.",
     "A contractor returning tomorrow signs in again and receives a new badge."),
    ("Equipment loans", "Asset coordinator", "Scan the asset tag and inspect the device with the borrower. Note any existing damage and list the accessories in the case.",
     "Loans last 14 days. Print a receipt.|Loans last 14 days.",
     "A missing charger should appear in the record before the borrower leaves the desk."),
    ("Stock checks", "Stores lead", "Compare the count on each shelf with the inventory register. Recount discrepancies before making a stock adjustment.",
     "Count spare devices monthly.|Count spare devices weekly.",
     "When a laptop is out on loan, match its serial number to the loan record before adjusting stock."),
    ("Supplier orders", "Purchasing team", "Check the stock level and the delivery lead time before ordering. Attach the quote and the destination site to the request.",
     "Orders above $500 require approval.|Orders above $750 require approval.",
     "Combine items for the same delivery into one request so the reviewer can see the total cost."),
    ("Delivery checks", "Receiving desk", "Match the packing slip to the order. Count cartons before signing and keep damaged packages separate from saleable stock.",
     "Photograph damaged cartons.|Photograph damaged cartons. Save the carrier reference.",
     "For a crushed box, capture the label and the damaged corner in separate photos."),
    ("Maintenance windows", "Service planner", "Choose a time outside the site's busiest period. Confirm that the technician has access and that the backup equipment is ready.",
     "Schedule routine work on Tuesday mornings.|Schedule routine work on Thursday evenings.",
     "Move a planned repair if it overlaps with the warehouse stock count."),
    ("Service notices", "Communications lead", "Describe the affected service and the expected impact in plain language. Give readers a contact point for questions.",
     "Send the notice before work begins.",
     "A network notice should name the affected floors and say whether guest access will work."),
    ("Incident response", "Incident lead", "Open a shared incident record when a disruption affects several teams. Assign one person to keep a timeline of decisions.",
     "Post updates every hour. Call each manager.|Post updates every hour.",
     "If the cause remains unknown, report the observed symptoms and the next planned check."),
    ("Temporary fixes", "Technical lead", "Test the workaround with one affected user. Record how to reverse the change and identify who will remove it.",
     "Temporary fixes expire after seven days.|Temporary fixes expire after three days.",
     "Review a temporary printer route when the original device returns to service."),
    ("Quality review", "Quality analyst", "Select closed cases from different teams and shifts. Check that the resolution addresses the issue described in the first message.",
     "Review 10 cases per team.|Review 15 cases per team.",
     "Include both simple requests and incidents that required several transfers."),
    ("Customer feedback", "Client services", "Invite the customer to comment on the outcome after closure. Keep the survey short and give customers a way to request a follow-up.",
     "Log each response.|Log each response. Flag requests for a callback.",
     "A low rating with a question about billing goes to the account team for follow-up."),
    ("Team training", "Training coordinator", "Pair new staff with an experienced colleague for their first shift. Demonstrate how to find procedures and ask for help.",
     "Complete the practice exercise before working alone.",
     "Use a fictional request for a replacement keyboard to practise the intake process."),
    ("Travel planning", "Field supervisor", "Confirm the appointment with the site contact before booking travel. Group visits by location and allow time for equipment checks.",
     "Submit travel plans five days ahead.|Submit travel plans ten days ahead.",
     "For two nearby branches, confirm the first visit will finish before the second begins."),
    ("Expense records", "Finance desk", "Match each receipt to a visit or purchase order. Record the business purpose and the amount in the currency shown on the receipt.",
     "Attach a receipt. Mail the paper copy.|Attach a receipt.",
     "For a shared taxi, list both travellers and submit the fare only once."),
    ("Monthly reporting", "Reporting analyst", "Summarize new cases, closures and outstanding work. Explain unusual changes in volume and record the dates used for the report.",
     "Send the draft by the fifth business day.|Send the draft by the third business day.",
     "A backlog increase after a site opening should include the number of new users."),
    ("Record review", "Records coordinator", "Check that closed records include a clear outcome and a named owner. Send incomplete entries back to the team that handled them.",
     "Check the archive index.|Check the archive index. Record any missing links.",
     "If a repair record points to a missing invoice, ask purchasing for the original reference."),
    ("Annual planning", "Operations director", "Collect proposed improvements from each site. Estimate the effort and expected benefit before selecting work for the coming year.",
     "Publish the annual plan in March.|Publish the annual plan in February.",
     "A proposal for extra weekend cover should include recent call volumes and estimated staffing costs."),
]

for version in ("original", "revised"):
    path = Path(__file__).with_name(f"handbook-{version}.pdf")
    pdf = Canvas(str(path), pagesize=(480, 620), invariant=True)
    pdf.setTitle("Northline operations handbook - " + version)

    def block(y, text, font="Times-Roman", size=15, color="#18313D"):
        pdf.setFillColor(color)
        pdf.setFont(font, size)
        for line in simpleSplit(text, font, size, 392):
            pdf.drawString(44, y, line)
            y -= size * 1.32
        return y

    def label(y, text):
        block(y, text, "Helvetica-Bold", 10, "#14655F")

    for i, (title, owner, process, policy, example) in enumerate(sections, 1):
        label(574, "NORTHLINE    /    OPERATIONS HANDBOOK")
        pdf.drawRightString(436, 574, f"{i:02}   /   {len(sections)}")
        pdf.setStrokeColor("#9CB8B5")
        pdf.line(44, 557, 436, 557)
        block(501, title, "Times-Bold", 30)
        block(472, "Responsible team   /   " + owner, "Helvetica", 12)
        label(416, "PROCEDURE")
        if i == 1 and version == "revised":
            process = process.replace("preferred contact", "preferred business contact").replace("existing ", "")
            example = example.replace("first ticket", "original ticket")
        bottom = block(390, process)
        assert bottom > 294
        pdf.setFillColor("#EDF5F3")
        pdf.rect(32, 208, 416, 93, fill=1, stroke=0)
        label(278, "TEAM STANDARD")
        rule = policy.split("|")[-1 if version == "revised" else 0]
        bottom = block(251, rule, "Times-Bold")
        assert bottom > 205
        label(167, "EXAMPLE")
        bottom = block(142, example)
        assert bottom > 55
        pdf.line(44, 53, 436, 53)
        label(30, "SAMPLE DOCUMENT     /     FICTIONAL COMPANY")
        pdf.showPage()
    pdf.save()
