"""Certificate verification and PDF download."""
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from .models import Certificate
from .services import render_certificate_pdf


def verify_certificate(request, certificate_id):
    """Public verification page (QR code target)."""
    certificate = get_object_or_404(
        Certificate.objects.select_related("student", "course", "course__instructor"),
        certificate_id=certificate_id,
    )
    return render(request, "certificates/verify.html", {"certificate": certificate})


@login_required
def download_certificate(request, certificate_id):
    certificate = get_object_or_404(Certificate, certificate_id=certificate_id)
    # Only the owner or staff may download.
    if certificate.student_id != request.user.id and not request.user.can_access_dashboard:
        return HttpResponse(status=403)

    verify_url = request.build_absolute_uri(certificate.get_absolute_url())
    pdf = render_certificate_pdf(certificate, verify_url)
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{certificate.certificate_id}.pdf"'
    return response
