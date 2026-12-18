from io import BytesIO
from datetime import date
from math import ceil

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.graphics.shapes import Drawing, Rect, String, Circle
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.barcharts import VerticalBarChart
from xml.sax.saxutils import escape


GREEN = colors.HexColor("#174C3C")
SAGE = colors.HexColor("#A8C5A0")
MINT = colors.HexColor("#E5F2E5")
CREAM = colors.HexColor("#F5F3EA")
TERRACOTTA = colors.HexColor("#D98E62")
CHARCOAL = colors.HexColor("#26332D")
GRID = colors.HexColor("#C9D6C9")


def _money(value: float) -> str:
    return f"{value:.2f} currency units per year"


def _donut_chart(category_totals: dict) -> Drawing:
    labels = list(category_totals.keys())
    values = [max(float(value), 0.0) for value in category_totals.values()]
    drawing = Drawing(480, 210)
    pie = Pie()
    pie.x = 35
    pie.y = 18
    pie.width = 170
    pie.height = 170
    pie.data = values or [1]
    pie.labels = None
    pie.sideLabels = False
    pie.simpleLabels = False
    pie.slices.strokeWidth = 1
    palette = [GREEN, SAGE, TERRACOTTA, colors.HexColor("#7FA9A0"), colors.HexColor("#C5BFA6")]
    for index in range(len(values)):
        pie.slices[index].fillColor = palette[index % len(palette)]
        pie.slices[index].strokeColor = CREAM
    drawing.add(pie)
    drawing.add(Circle(120, 103, 55, fillColor=CREAM, strokeColor=CREAM))

    drawing.add(String(290, 185, "Category breakdown", fontName="Helvetica-Bold", fontSize=11, fillColor=GREEN))
    y = 158
    for index, (label, value) in enumerate(zip(labels, values)):
        drawing.add(Rect(290, y - 4, 10, 10, fillColor=palette[index % len(palette)], strokeColor=None))
        drawing.add(String(310, y - 3, f"{label}: {value:.1f} kg CO2e",
                           fontName="Helvetica", fontSize=9, fillColor=CHARCOAL))
        y -= 24
    return drawing


def _comparison_chart(scenario_result: dict) -> Drawing:
    drawing = Drawing(480, 190)
    chart = VerticalBarChart()
    chart.x = 60
    chart.y = 30
    chart.height = 130
    chart.width = 350
    original_tonnes = scenario_result["original"]["annual_kg"] / 1000
    simulated_tonnes = scenario_result["simulated"]["annual_kg"] / 1000
    chart.data = [[original_tonnes, 0], [0, simulated_tonnes]]
    chart.valueAxis.valueMin = 0
    chart.categoryAxis.categoryNames = ["Original estimate", "Selected changes"]
    chart.categoryAxis.labels.fontName = "Helvetica"
    chart.categoryAxis.labels.fontSize = 7
    chart.valueAxis.labels.fontName = "Helvetica"
    chart.valueAxis.labels.fontSize = 8
    chart.valueAxis.labelTextFormat = "%.1f"
    maximum = max(original_tonnes, simulated_tonnes)
    chart.valueAxis.valueStep = max(0.1, round(maximum / 4, 1))
    chart.valueAxis.valueMax = ceil(maximum / chart.valueAxis.valueStep) * chart.valueAxis.valueStep
    chart.bars[0].fillColor = SAGE
    chart.bars[1].fillColor = GREEN
    chart.barSpacing = 8
    chart.groupSpacing = 40
    drawing.add(chart)
    drawing.add(String(60, 178, "Annual emissions (tonnes CO2e)",
                       fontName="Helvetica-Bold", fontSize=9, fillColor=GREEN))
    return drawing


def _table(data: list[list], widths: list[float], header=True) -> Table:
    table = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.45, GRID),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands += [
            ("BACKGROUND", (0, 0), (-1, 0), GREEN),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ]
    for row in range(1, len(data)):
        if row % 2 == 0:
            commands.append(("BACKGROUND", (0, row), (-1, row), MINT))
    table.setStyle(TableStyle(commands))
    return table


def _seven_day_plan_table(plan: list[str], style: ParagraphStyle) -> Table:
    plan_rows = [["Day", "Action"]]
    for index, action in enumerate(plan, start=1):
        plan_rows.append([str(index), Paragraph(escape(str(action)), style)])
    return _table(plan_rows, [1.2 * cm, 12.4 * cm])


def generate_pdf(profile: dict, result: dict, scenario_result: dict | None,
                 recommendations: dict | None) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.5 * cm,
        title="EcoSense Sustainability Report",
        author="EcoSense",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="EcoTitle",
        parent=styles["Title"],
        textColor=GREEN,
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=28,
        spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="EcoHeading",
        parent=styles["Heading2"],
        textColor=GREEN,
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=17,
        spaceBefore=8,
        spaceAfter=6,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="EcoBody",
        parent=styles["BodyText"],
        textColor=CHARCOAL,
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="EcoSmall",
        parent=styles["BodyText"],
        textColor=CHARCOAL,
        fontName="Helvetica",
        fontSize=8,
        leading=10,
    ))

    def on_page(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(SAGE)
        canvas.setLineWidth(0.5)
        canvas.line(1.5 * cm, 1.05 * cm, A4[0] - 1.5 * cm, 1.05 * cm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GREEN)
        canvas.drawString(1.5 * cm, 0.65 * cm, "EcoSense  |  Personal sustainability report")
        canvas.drawRightString(A4[0] - 1.5 * cm, 0.65 * cm, f"Page {document.page}")
        canvas.restoreState()

    story = [
        Paragraph("EcoSense", styles["EcoTitle"]),
        Paragraph("Personal Sustainability Report", styles["EcoHeading"]),
        Paragraph(f"Generated {date.today().strftime('%d %B %Y')}", styles["EcoSmall"]),
        Spacer(1, 8),
        Paragraph("Carbon footprint summary", styles["EcoHeading"]),
    ]

    summary = [
        ["Period", "Estimated emissions"],
        ["Daily", f"{result['daily_kg']:.2f} kg CO2e"],
        ["Monthly", f"{result['monthly_kg']:.1f} kg CO2e"],
        ["Annual", f"{result['annual_tonnes']:.2f} tonnes CO2e"],
    ]
    story += [_table(summary, [5 * cm, 7 * cm]), Spacer(1, 8)]

    category_rows = [["Category", "Annual emissions", "Share"]]
    for category, emissions in result["category_totals"].items():
        share = emissions / result["annual_kg"] * 100 if result["annual_kg"] else 0
        category_rows.append([category, f"{emissions:.1f} kg CO2e", f"{share:.1f}%"])
    story += [
        Paragraph("Category breakdown", styles["EcoHeading"]),
        _donut_chart(result["category_totals"]),
        Spacer(1, 4),
        _table(category_rows, [5 * cm, 5.5 * cm, 2.5 * cm]),
    ]

    if scenario_result:
        story += [PageBreak(), Paragraph("Lifestyle scenario", styles["EcoHeading"])]
    else:
        story += [Paragraph("Lifestyle scenario", styles["EcoHeading"])]
    if scenario_result:
        original = scenario_result["original"]
        simulated = scenario_result["simulated"]
        scenario_rows = [
            ["Measure", "Emissions"],
            ["Original estimate", f"{original['annual_tonnes']:.2f} tonnes CO2e/year"],
            ["With selected changes", f"{simulated['annual_tonnes']:.2f} tonnes CO2e/year"],
            ["Estimated annual saving", f"{scenario_result['savings_kg']:.1f} kg CO2e/year"],
            ["Estimated reduction", f"{scenario_result['percentage_reduction']:.1f}%"],
            ["Estimated electricity bill saving", _money(scenario_result.get("electricity_cost_savings_year", 0.0))],
        ]
        story += [
            _table(scenario_rows, [7 * cm, 7 * cm]),
            Spacer(1, 8),
            _comparison_chart(scenario_result),
            Spacer(1, 6),
        ]
        changes = scenario_result.get("changes")
        if changes is not None and not changes.empty:
            story.append(Paragraph("Individual lifestyle changes", styles["EcoHeading"]))
            change_rows = [["Lifestyle change", "Estimated annual saving"]]
            for _, row in changes.iterrows():
                change_rows.append([
                    Paragraph(str(row["Lifestyle change"]), styles["EcoSmall"]),
                    f"{float(row['Estimated annual reduction kg CO2e']):.1f} kg CO2e",
                ])
            story.append(_table(change_rows, [9 * cm, 4.5 * cm]))
    else:
        story += [
            Paragraph(
                "No lifestyle scenario was applied. The footprint above is the original assessment estimate.",
                styles["EcoBody"],
            )
        ]

    story += [PageBreak(), Paragraph("Personalised sustainability roadmap", styles["EcoHeading"])]
    if recommendations:
        recommendation_rows = [["Priority", "Recommendation", "Next steps"]]
        for item in recommendations.get("recommendations", []):
            recommendation_rows.append([
                str(item.get("priority", "")).title(),
                Paragraph(
                    f"<b>{escape(str(item.get('title', '')))}</b><br/>"
                    f"{escape(str(item.get('explanation', '')))}",
                    styles["EcoSmall"],
                ),
                Paragraph(
                    f"<b>Try soon:</b> {escape(str(item.get('short_term', '')))}<br/>"
                    f"<b>Build over time:</b> {escape(str(item.get('long_term', '')))}",
                    styles["EcoSmall"],
                ),
            ])
        story.append(_table(recommendation_rows, [2 * cm, 5.8 * cm, 5.8 * cm]))

        plan = recommendations.get("seven_day_plan", [])
        if plan:
            story += [Spacer(1, 8), Paragraph("Seven-day action plan", styles["EcoHeading"])]
            story.append(_seven_day_plan_table(plan, styles["EcoSmall"]))
    else:
        story.append(Paragraph(
            "No generated recommendation set is available. Use the Action Plan for rule-based guidance.",
            styles["EcoBody"],
        ))

    story += [Spacer(1, 10), Paragraph("Methodology and limitations", styles["EcoHeading"])]
    story.append(Paragraph(
        "<b>Method:</b> Estimated emissions use activity data multiplied by compatible published emission factors. "
        "Weekly activities are annualised by 52 weeks and monthly energy data by 12 months. "
        "Shared household energy is divided by household members.",
        styles["EcoBody"],
    ))
    story.append(Paragraph("<b>Data sources</b>", styles["EcoHeading"]))
    source_rows = [
        ["Source", "Reference"],
        [Paragraph("UK DESNZ 2024 conversion factors", styles["EcoSmall"]),
         Paragraph("<link href='https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting' color='#174C3C'>Government conversion factors</link>", styles["EcoSmall"])],
        [Paragraph("Poore &amp; Nemecek (2018), Science", styles["EcoSmall"]),
         Paragraph("<link href='https://doi.org/10.1126/science.aaq0216' color='#174C3C'>doi.org/10.1126/science.aaq0216</link>", styles["EcoSmall"])],
        [Paragraph("Our World in Data", styles["EcoSmall"]),
         Paragraph("<link href='https://ourworldindata.org/grapher/electricity-mix.csv' color='#174C3C'>Electricity carbon-intensity dataset</link>", styles["EcoSmall"])],
    ]
    story.append(_table(source_rows, [6 * cm, 7.5 * cm]))
    story += [
        Spacer(1, 8),
        Paragraph("<b>Limitations:</b> Self-reported activity may be inaccurate; factors vary by geography, year and "
                  "emissions boundary; scenario savings are estimates rather than observed outcomes; and recommendations "
                  "are educational rather than guaranteed.", styles["EcoBody"]),
    ]

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return buffer.getvalue()
