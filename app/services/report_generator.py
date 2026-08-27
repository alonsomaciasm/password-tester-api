"""
Servicio de Generación de Reportes PDF Administrativos con ReportLab.
Genera reportes ejecutivos en PDF sobre la salud, métricas y estado del sistema.
"""

import io
from typing import Dict, Any
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_admin_pdf_report(stats_data: Dict[str, Any]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    story = []

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=12
    )
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=20
    )

    story.append(Paragraph("Password Tester API - Reporte Ejecutivo de Estado", title_style))
    story.append(Paragraph("Informe administrativo de telemetría, rendimiento y configuración de privacidad", subtitle_style))
    story.append(Spacer(1, 10))

    table_data = [
        ["Parámetro de Sistema", "Valor Actual / Configuración"],
        ["Nombre del Proyecto", str(stats_data.get("project_name", "Password Tester API"))],
        ["Versión", str(stats_data.get("version", "1.0.0"))],
        ["Motor de Búsqueda Activo", str(stats_data.get("search_engine", "binary_mmap"))],
        ["Formato de Almacenamiento", str(stats_data.get("storage_format", "text"))],
        ["Motor de Filtrado in-memory", str(stats_data.get("filter_engine", "bloom"))],
        ["Motor de Logging", str(stats_data.get("log_engine", "structlog"))],
        ["Autenticación Requerida", str(stats_data.get("require_api_key_auth", False))],
        ["Cubetas de Indización Sharded", str(stats_data.get("total_sharded_buckets", 256))],
    ]

    t = Table(table_data, colWidths=[240, 280])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (1, 0), colors.HexColor('#0F172A')),
        ('TEXTCOLOR', (0, 0), (1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (1, 0), 8),
        ('TOPPADDING', (0, 0), (1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    story.append(t)
    story.append(Spacer(1, 20))
    story.append(Paragraph("Este informe ha sido generado automáticamente de forma Stateless respetando los principios de Privacy-by-Design y PII Zero.", styles['Italic']))

    doc.build(story)
    pdf_data = buffer.getvalue()
    buffer.close()
    return pdf_data
