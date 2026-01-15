from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for page_number, page_state in enumerate(self._saved_page_states, start=1):
            self.__dict__.update(page_state)
            self._draw_header_footer(page_number, total_pages)
            super().showPage()
        super().save()

    def _draw_header_footer(self, page_number, total_pages):
        width, height = self._pagesize
        header_y = height - 0.55 * inch
        footer_y = 0.45 * inch

        # Línea superior del header
        self.setStrokeColor(colors.HexColor("#1F4E79"))
        self.setLineWidth(1.2)
        self.line(0.7 * inch, header_y, width - 0.7 * inch, header_y)

        # Texto del header
        self.setFont("Helvetica-Bold", 10)
        self.setFillColor(colors.HexColor("#1F4E79"))
        self.drawString(0.75 * inch, header_y + 0.12 * inch, "REPORTE ESTADÍSTICO ANOVA")
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#555555"))
        self.drawRightString(width - 0.75 * inch, header_y + 0.12 * inch, "Documento Controlado | ISO 17025")

        # Línea del footer
        self.setStrokeColor(colors.HexColor("#CCCCCC"))
        self.setLineWidth(0.5)
        self.line(0.7 * inch, footer_y + 0.15 * inch, width - 0.7 * inch, footer_y + 0.15 * inch)
        
        # Texto del footer
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#666666"))
        self.drawString(0.75 * inch, footer_y, "Confidencial")
        self.drawCentredString(width / 2, footer_y, f"Página {page_number} de {total_pages}")
        self.drawRightString(width - 0.75 * inch, footer_y, "© 2026")


def _build_styles():
    styles = getSampleStyleSheet()
    
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontSize=22,
            leading=26,
            alignment=1,
            textColor=colors.HexColor("#1F4E79"),
            spaceAfter=12,
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportSubtitle",
            parent=styles["Heading2"],
            fontSize=13,
            leading=16,
            alignment=1,
            textColor=colors.HexColor("#555555"),
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#1F4E79"),
            spaceBefore=18,
            spaceAfter=10,
            fontName="Helvetica-Bold",
            borderWidth=0,
            borderColor=colors.HexColor("#1F4E79"),
            borderPadding=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SubsectionHeading",
            parent=styles["Heading3"],
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#0078D4"),
            spaceBefore=10,
            spaceAfter=6,
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodySmall",
            parent=styles["BodyText"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#333333"),
            alignment=4,  # Justificado
        )
    )
    styles.add(
        ParagraphStyle(
            name="MonoSmall",
            parent=styles["BodyText"],
            fontName="Courier",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#333333"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="Hypothesis",
            parent=styles["BodyText"],
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#444444"),
            leftIndent=20,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Conclusion",
            parent=styles["BodyText"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#1F4E79"),
            fontName="Helvetica-Bold",
            spaceBefore=8,
            spaceAfter=8,
            borderWidth=1,
            borderColor=colors.HexColor("#1F4E79"),
            borderPadding=8,
            backColor=colors.HexColor("#F0F4F8"),
        )
    )
    return styles


def _placeholder(value, fallback="No provisto"):
    if value is None:
        return fallback
    if isinstance(value, str) and not value.strip():
        return fallback
    return value


def _build_table(data, col_widths=None, header_background=colors.HexColor("#1F4E79")):
    if hasattr(data, "values") and hasattr(data, "columns"):
        formatted = data.copy()
        formatted = formatted.applymap(lambda val: f"{val:.4f}" if isinstance(val, float) else str(val))
        data_list = [formatted.columns.tolist()] + formatted.values.tolist()
    else:
        data_list = data

    if col_widths is None:
        col_widths = [None] * len(data_list[0])

    table = Table(data_list, colWidths=col_widths, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), header_background),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.75, colors.HexColor("#CCCCCC")),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def _metadata_table(metadata):
    data = [["Campo", "Valor"]]
    for label, value in metadata:
        data.append([label, _placeholder(value)])
    return _build_table(data, col_widths=[2.3 * inch, 4.2 * inch])


def _text_block(text, style):
    text = _placeholder(text, "—")
    return Paragraph(text, style)


def _bonferroni_table(bonferroni_data, styles):
    """Crea una tabla profesional para los resultados de Bonferroni"""
    if bonferroni_data is None or len(bonferroni_data) <= 1:
        return _text_block("No se ejecutó la prueba de Bonferroni", styles["BodySmall"])
    
    # Crear tabla con formato profesional
    table = Table(bonferroni_data, colWidths=[1.1*inch, 1.1*inch, 1.0*inch, 1.0*inch, 1.1*inch, 1.0*inch])
    
    table.setStyle(
        TableStyle([
            # Header
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            
            # Data rows
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.75, colors.HexColor("#CCCCCC")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
            
            # Resaltar columna de decisión
            ('FONTNAME', (-1, 1), (-1, -1), 'Helvetica-Bold'),
            
            # Padding
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ])
    )
    
    # Colorear filas donde se rechaza H0
    for i in range(1, len(bonferroni_data)):
        if 'True' in str(bonferroni_data[i][-1]):
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, i), (-1, i), colors.HexColor("#FFF3CD")),
                ('TEXTCOLOR', (-1, i), (-1, i), colors.HexColor("#856404")),
            ]))
    
    return table


def generate_report_pdf(output_path, context):
    styles = _build_styles()
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=0.8 * inch,
        rightMargin=0.8 * inch,
        topMargin=1.0 * inch,
        bottomMargin=0.9 * inch,
    )

    story = []
    
    # ==================== PORTADA ====================
    story.append(Spacer(1, 1.5 * inch))
    story.append(Paragraph("REPORTE ESTADÍSTICO", styles["ReportTitle"]))
    story.append(Paragraph("ANÁLISIS ANOVA DE MEDIDAS REPETIDAS", styles["ReportTitle"]))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph(_placeholder(context.get("subtitle"), "Informe de Resultados"), styles["ReportSubtitle"]))
    story.append(Spacer(1, 0.4 * inch))
    story.append(_metadata_table(context.get("cover_metadata", [])))
    story.append(Spacer(1, 0.25 * inch))
    story.append(_text_block(context.get("cover_note"), styles["BodySmall"]))
    story.append(PageBreak())

    # ==================== 1. IDENTIFICACIÓN ====================
    story.append(Paragraph("1. IDENTIFICACIÓN DEL ENSAYO/REPORTE", styles["SectionHeading"]))
    story.append(_metadata_table(context.get("report_metadata", [])))
    story.append(Spacer(1, 0.15 * inch))

    # ==================== 2. RESUMEN EJECUTIVO ====================
    story.append(Paragraph("2. RESUMEN EJECUTIVO", styles["SectionHeading"]))
    story.append(_text_block(context.get("summary"), styles["BodySmall"]))
    story.append(Spacer(1, 0.15 * inch))

    # ==================== 3. ESTADÍSTICA DESCRIPTIVA ====================
    story.append(Paragraph("3. ESTADÍSTICA DESCRIPTIVA", styles["SectionHeading"]))
    if context.get("descriptive_table") is not None:
        story.append(KeepTogether([_build_table(context["descriptive_table"]), Spacer(1, 0.15 * inch)]))
    else:
        story.append(_text_block("No provisto", styles["BodySmall"]))

    # ==================== 4. RESULTADOS ANOVA ====================
    story.append(Paragraph("4. RESULTADOS ANOVA (MEDIDAS REPETIDAS)", styles["SectionHeading"]))
    
    # Hipótesis
    story.append(Paragraph("Hipótesis del Análisis:", styles["SubsectionHeading"]))
    story.append(Paragraph("H₀: No existen diferencias significativas entre los tratamientos", styles["Hypothesis"]))
    story.append(Paragraph("H₁: Al menos un tratamiento difiere significativamente de los demás", styles["Hypothesis"]))
    story.append(Paragraph("Nivel de significancia: α = 0.05", styles["Hypothesis"]))
    story.append(Spacer(1, 0.1 * inch))
    
    anova_tables = context.get("anova_tables", [])
    if anova_tables:
        for title, table in anova_tables:
            story.append(Paragraph(title, styles["SubsectionHeading"]))
            story.append(KeepTogether([_build_table(table), Spacer(1, 0.15 * inch)]))
        
        # Conclusión del ANOVA (extraer del p-value si está disponible)
        try:
            anova_table = anova_tables[0][1] if anova_tables else None
            if anova_table is not None and 'p' in anova_table.columns:
                p_value = float(anova_table['p'].iloc[0])
                if p_value < 0.05:
                    conclusion = f"<b>CONCLUSIÓN:</b> Se rechaza H₀ (p = {p_value:.5f} &lt; 0.05). Existe evidencia estadísticamente significativa de diferencias entre los tratamientos."
                else:
                    conclusion = f"<b>CONCLUSIÓN:</b> No se rechaza H₀ (p = {p_value:.5f} ≥ 0.05). No existe evidencia estadísticamente significativa de diferencias entre los tratamientos."
                story.append(Paragraph(conclusion, styles["Conclusion"]))
        except:
            pass
    else:
        story.append(_text_block("No provisto", styles["BodySmall"]))
    
    story.append(Spacer(1, 0.15 * inch))

    # ==================== 5. RESULTADOS BONFERRONI ====================
    story.append(Paragraph("5. RESULTADOS BONFERRONI (COMPARACIONES MÚLTIPLES)", styles["SectionHeading"]))
    
    # Hipótesis
    story.append(Paragraph("Hipótesis para cada comparación pareada:", styles["SubsectionHeading"]))
    story.append(Paragraph("H₀: No existe diferencia significativa entre los dos tratamientos comparados", styles["Hypothesis"]))
    story.append(Paragraph("H₁: Existe diferencia significativa entre los dos tratamientos comparados", styles["Hypothesis"]))
    story.append(Paragraph("Corrección de Bonferroni aplicada para controlar el error tipo I", styles["Hypothesis"]))
    story.append(Spacer(1, 0.1 * inch))
    
    bonf_data = context.get("bonferroni_data")
    if bonf_data:
        story.append(_bonferroni_table(bonf_data, styles))
        story.append(Spacer(1, 0.1 * inch))
        
        # Interpretación
        story.append(Paragraph("Interpretación de Resultados:", styles["SubsectionHeading"]))
        interpretation = []
        for i in range(1, len(bonf_data)):
            row = bonf_data[i]
            comparison = f"{row[0]} vs {row[1]}"
            if 'True' in str(row[-1]):
                interpretation.append(f"• <b>{comparison}</b>: Diferencia SIGNIFICATIVA detectada (se rechaza H₀)")
            else:
                interpretation.append(f"• <b>{comparison}</b>: No hay diferencia significativa (no se rechaza H₀)")
        
        for interp in interpretation:
            story.append(Paragraph(interp, styles["BodySmall"]))
            story.append(Spacer(1, 0.05 * inch))
        
        # Conclusión general Bonferroni
        num_significant = sum(1 for i in range(1, len(bonf_data)) if 'True' in str(bonf_data[i][-1]))
        total_comparisons = len(bonf_data) - 1
        
        bonf_conclusion = f"<b>CONCLUSIÓN GENERAL:</b> De {total_comparisons} comparaciones pareadas, {num_significant} mostraron diferencias estadísticamente significativas después de aplicar la corrección de Bonferroni."
        story.append(Spacer(1, 0.1 * inch))
        story.append(Paragraph(bonf_conclusion, styles["Conclusion"]))
    else:
        story.append(_text_block("No se ejecutó la prueba de Bonferroni", styles["BodySmall"]))
    
    story.append(Spacer(1, 0.15 * inch))

    # ==================== 6. NORMALIDAD ====================
    story.append(Paragraph("6. PRUEBA DE NORMALIDAD (SHAPIRO-WILK)", styles["SectionHeading"]))
    
    # Hipótesis
    story.append(Paragraph("Hipótesis de la prueba:", styles["SubsectionHeading"]))
    story.append(Paragraph("H₀: Los datos siguen una distribución normal", styles["Hypothesis"]))
    story.append(Paragraph("H₁: Los datos NO siguen una distribución normal", styles["Hypothesis"]))
    story.append(Paragraph("Nivel de significancia: α = 0.05", styles["Hypothesis"]))
    story.append(Spacer(1, 0.1 * inch))
    
    normality_rows = context.get("shapiro_rows", [])
    if normality_rows:
        normality_table = [["Tratamiento", "Estadístico W", "Valor p", "Interpretación"]]
        for row in normality_rows:
            normality_table.append(
                [
                    row.get("column"),
                    row.get("w", "—"),
                    row.get("p", "—"),
                    row.get("note", "—"),
                ]
            )
        story.append(KeepTogether([_build_table(normality_table), Spacer(1, 0.15 * inch)]))
    else:
        story.append(_text_block("No provisto", styles["BodySmall"]))
    
    story.append(Paragraph(f"<b>Conclusión:</b> {_placeholder(context.get('normality_conclusion'), '—')}", styles["Conclusion"]))
    story.append(Spacer(1, 0.15 * inch))

    # ==================== 7. VISUALIZACIÓN ====================
    story.append(Paragraph("7. VISUALIZACIÓN GRÁFICA", styles["SectionHeading"]))
    if context.get("boxplot_path"):
        story.append(Image(context["boxplot_path"], width=6.0 * inch, height=3.9 * inch))
        story.append(Spacer(1, 0.1 * inch))
        story.append(Paragraph(
            "<i>Figura 1: Diagrama de cajas mostrando la distribución de valores por tratamiento. "
            "Los puntos azules representan observaciones normales, naranjas indican valores atípicos, "
            "y las estrellas rojas señalan valores extremos.</i>",
            styles["BodySmall"]
        ))
    else:
        story.append(_text_block("No provisto", styles["BodySmall"]))

    # ==================== 8. METODOLOGÍA ====================
    story.append(PageBreak())
    story.append(Paragraph("8. METODOLOGÍA", styles["SectionHeading"]))
    story.append(_text_block(context.get("methodology"), styles["BodySmall"]))
    story.append(Spacer(1, 0.15 * inch))

    # ==================== 9. OBSERVACIONES ====================
    story.append(Paragraph("9. OBSERVACIONES Y RECOMENDACIONES", styles["SectionHeading"]))
    story.append(_text_block(context.get("observations"), styles["BodySmall"]))
    story.append(Spacer(1, 0.15 * inch))

    # ==================== 10. ANEXOS ====================
    story.append(Paragraph("10. ANEXOS", styles["SectionHeading"]))
    story.append(_text_block(context.get("annex"), styles["BodySmall"]))

    # ==================== 11. FIRMAS ====================
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph("11. FIRMAS Y APROBACIONES", styles["SectionHeading"]))
    signatures = [
        ["Rol", "Nombre", "Firma", "Fecha"],
        ["Responsable Técnico", _placeholder(context.get("signatory_tech")), "__________________", "____/____/______"],
        ["Revisor de Calidad", _placeholder(context.get("signatory_reviewer")), "__________________", "____/____/______"],
        ["Aprobador Final", _placeholder(context.get("signatory_approver")), "__________________", "____/____/______"],
    ]
    story.append(_build_table(signatures, col_widths=[1.8 * inch, 2.2 * inch, 1.5 * inch, 1.2 * inch]))

    # Generar PDF
    doc.build(story, canvasmaker=NumberedCanvas)
