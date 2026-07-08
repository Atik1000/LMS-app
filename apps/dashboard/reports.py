"""Report exports: CSV, Excel and PDF."""
import csv
import io

from django.http import HttpResponse
from django.utils import timezone

from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

from apps.orders.models import Order, OrderStatus
from apps.common.mixins import StaffAreaMixin
from django.views import View


def _orders_for(user):
    qs = Order.objects.filter(status=OrderStatus.PAID).select_related("student", "course")
    if not user.is_admin:
        qs = qs.filter(course__instructor=user)
    return qs.order_by("-created_at")


def _rows(user):
    header = ["Order #", "Student", "Course", "Price", "Discount", "Total", "Method", "Date"]
    data = [
        [
            o.order_number,
            o.student.display_name,
            o.course.title,
            f"{o.price}",
            f"{o.discount}",
            f"{o.total}",
            o.payment_method,
            o.created_at.strftime("%Y-%m-%d"),
        ]
        for o in _orders_for(user)
    ]
    return header, data


class ExportOrdersCSV(StaffAreaMixin, View):
    def get(self, request):
        header, data = _rows(request.user)
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="orders_report.csv"'
        writer = csv.writer(response)
        writer.writerow(header)
        writer.writerows(data)
        return response


class ExportOrdersExcel(StaffAreaMixin, View):
    def get(self, request):
        header, data = _rows(request.user)
        wb = Workbook()
        ws = wb.active
        ws.title = "Orders"
        ws.append(header)
        for row in data:
            ws.append(row)
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="orders_report.xlsx"'
        return response


class ExportOrdersPDF(StaffAreaMixin, View):
    def get(self, request):
        header, data = _rows(request.user)
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, title="Orders Report")
        styles = getSampleStyleSheet()
        elements = [
            Paragraph("Orders / Revenue Report", styles["Title"]),
            Paragraph(f"Generated: {timezone.now():%Y-%m-%d %H:%M}", styles["Normal"]),
            Spacer(1, 16),
        ]
        table_data = [header] + data
        table = Table(table_data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        elements.append(table)
        doc.build(elements)
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="orders_report.pdf"'
        return response
