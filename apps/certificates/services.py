"""Certificate PDF generation with a verification QR code."""
import io

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader


def _qr_image(data: str) -> ImageReader:
    qr = qrcode.make(data)
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def render_certificate_pdf(certificate, verify_absolute_url: str) -> bytes:
    """Render a landscape A4 certificate PDF and return the raw bytes."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=landscape(A4))
    width, height = landscape(A4)

    # Border
    c.setStrokeColor(colors.HexColor("#4f46e5"))
    c.setLineWidth(6)
    c.rect(15 * mm, 15 * mm, width - 30 * mm, height - 30 * mm)
    c.setStrokeColor(colors.HexColor("#c7d2fe"))
    c.setLineWidth(1.5)
    c.rect(20 * mm, 20 * mm, width - 40 * mm, height - 40 * mm)

    # Heading
    c.setFillColor(colors.HexColor("#4f46e5"))
    c.setFont("Helvetica-Bold", 34)
    c.drawCentredString(width / 2, height - 55 * mm, "Certificate of Completion")

    c.setFillColor(colors.HexColor("#6b7280"))
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, height - 68 * mm, "This is proudly presented to")

    # Student name
    c.setFillColor(colors.HexColor("#111827"))
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(width / 2, height - 88 * mm, certificate.student.display_name)

    # Course line
    c.setFillColor(colors.HexColor("#374151"))
    c.setFont("Helvetica", 15)
    c.drawCentredString(
        width / 2, height - 105 * mm,
        f'for successfully completing the course "{certificate.course.title}"',
    )

    # Instructor + date
    c.setFont("Helvetica", 12)
    instructor = certificate.course.instructor.display_name
    c.drawString(45 * mm, 45 * mm, f"Instructor: {instructor}")
    c.drawString(45 * mm, 37 * mm, f"Date: {certificate.issued_on:%B %d, %Y}")
    c.drawString(45 * mm, 29 * mm, f"Certificate ID: {certificate.certificate_id}")

    # QR code (verification)
    qr = _qr_image(verify_absolute_url)
    c.drawImage(qr, width - 75 * mm, 27 * mm, 35 * mm, 35 * mm)
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.HexColor("#6b7280"))
    c.drawCentredString(width - 57.5 * mm, 24 * mm, "Scan to verify")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.getvalue()
