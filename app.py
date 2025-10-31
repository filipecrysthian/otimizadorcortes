from flask import Flask, render_template, request, jsonify, send_file
from backend.cut_optimizer import optimize_cuts
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, KeepInFrame
from datetime import datetime
import io

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/optimize", methods=["POST"])
def optimize():
    try:
        data = request.get_json()
        material_length = data["material_length"]
        pieces = data["pieces"]
        kerf = data.get("kerf", 0)
        result = optimize_cuts(material_length, pieces, kerf)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


# ========================
# EXPORTAR PDF (CORRIGIDO)
# ========================
@app.route("/export", methods=["POST"])
def export_pdf():
    data = request.get_json()
    buffer = io.BytesIO()

    # Margens corretas
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=25 * mm,
        bottomMargin=20 * mm,
        leftMargin=18 * mm,
        rightMargin=18 * mm
    )
    elements = []
    styles = getSampleStyleSheet()

    # === ESTILOS ===
    title_style = ParagraphStyle(
        'Title', parent=styles['Heading1'], fontSize=18, spaceAfter=15,
        alignment=TA_CENTER, textColor=colors.HexColor('#0d6efd'), fontName='Helvetica-Bold'
    )
    subtitle_style = ParagraphStyle(
        'Subtitle', parent=styles['Heading3'], fontSize=12, spaceAfter=8,
        textColor=colors.HexColor('#212529'), fontName='Helvetica-Bold'
    )
    normal_style = styles['Normal']
    normal_style.fontSize = 10
    normal_style.leading = 12

    # === TÍTULO ===
    elements.append(Paragraph("Relatório de Otimização de Corte", title_style))
    elements.append(Spacer(1, 10))

    # === RESUMO ===
    elements.append(Paragraph("Resumo dos Materiais:", subtitle_style))

    # Usar Paragraph para cor
    waste_text = Paragraph(f"<font color='#dc3545'>{data['total_waste']:,.0f} mm</font>", normal_style)

    summary_data = [
        ["Material total", "Material utilizado", "Desperdício", "Total de cortes", "Eficiência"],
        [
            f"{data['material_total']:,.0f} mm".replace(",", "."),
            f"{data['material_used']:,.0f} mm".replace(",", "."),
            waste_text,
            str(data['total_cuts']),
            f"{data['efficiency']:.1f}%".replace(".", ",")
        ]
    ]

    summary_table = Table(summary_data, colWidths=[52 * mm, 52 * mm, 42 * mm, 32 * mm, 28 * mm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#0d6efd')),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 15))

    # === DETALHAMENTO POR BARRA ===
    elements.append(Paragraph("Detalhamento por barra:", subtitle_style))

    for bar in data['bars']:
        # Cabeçalho da barra
        header_text = f"Barra {bar['barra']} - Repetição (x{bar['repeticao']})"
        waste_paragraph = Paragraph(
            f"<font color='#dc3545'><b>Desperdício:</b> {bar['desperdicio']} mm</font>", normal_style
        )

        header_data = [[Paragraph(header_text, normal_style), waste_paragraph]]
        header_table = Table(header_data, colWidths=[130 * mm, 65 * mm])
        header_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e3f2fd')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('ALIGN', (0, 0), (0, 0), 'LEFT'),
            ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#bbdefb')),
        ]))
        elements.append(header_table)
        elements.append(Spacer(1, 4))

        # Tabela de segmentos
        seg_data = [["Segmento", "Comprimento", "Quantidade"]]
        for i, seg in enumerate(bar['segmentos'], 1):
            seg_data.append([
                f"Segmento {i}",
                f"{seg['comprimento']} mm",
                str(seg['quantidade'])
            ])

        seg_table = Table(seg_data, colWidths=[50 * mm, 60 * mm, 50 * mm])
        seg_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9.5),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 1), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
        ]))
        elements.append(seg_table)
        elements.append(Spacer(1, 12))

    # === RODAPÉ ===
    def add_footer(canvas, doc):
        page_num = canvas.getPageNumber()
        text = f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Página {page_num}"
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#6c757d'))
        canvas.drawRightString(A4[0] - 18 * mm, 12 * mm, text)
        canvas.restoreState()

    # === GERAR PDF ===
    doc.build(elements, onFirstPage=add_footer, onLaterPages=add_footer)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="relatorio_otimizacao.pdf",
        mimetype="application/pdf"
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0",debug=True)
