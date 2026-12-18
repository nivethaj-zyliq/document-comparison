from pathlib import Path
from reportlab.pdfgen.canvas import Canvas

for name, interval in [('original', 'monthly'), ('revised', 'weekly')]:
    pdf = Canvas(str(Path(__file__).with_name(name + '.pdf')), pagesize=(480, 575), invariant=True)
    pdf.setTitle('Service agreement')
    pdf.setFillColorRGB(.08, .36, .34)
    pdf.setFont('Helvetica-Bold', 11)
    pdf.drawString(42, 523, 'NORTHLINE   /   OPERATIONS')
    pdf.setFillColorRGB(.12, .17, .23)
    pdf.setFont('Times-Bold', 30)
    pdf.drawString(42, 464, 'Service agreement')
    pdf.setLineWidth(.5)
    pdf.line(42, 442, 438, 442)
    for i, (heading, body) in enumerate([
        ('01   Scope', 'The team will review open requests and track progress.'),
        ('02   Reporting', f'The team will send a {interval} report to the client.'),
        ('03   Review', 'Both parties will review the agreement each year.')]):
        pdf.setFont('Helvetica-Bold', 14)
        pdf.drawString(42, 398-i*105, heading)
        pdf.setFont('Times-Roman', 16)
        pdf.drawString(42, 368-i*105, body)
    pdf.line(42, 70, 438, 70)
    pdf.setFont('Helvetica', 10)
    pdf.drawString(42, 46, 'SAMPLE DOCUMENT')
    pdf.drawRightString(438, 46, '1 / 1')
    pdf.save()
