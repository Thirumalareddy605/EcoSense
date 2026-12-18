from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas

from src.report_generator import _seven_day_plan_table


def test_long_action_wraps_inside_seven_day_plan_table():
    long_action = (
        "Inspect the vegetable drawer and prepare produce that is nearing its limit "
        "into a quick meal, while keeping ingredients for the next few days organized. "
    ) * 3
    table = _seven_day_plan_table(
        [long_action, "Walk one short trip."],
        ParagraphStyle("TestAction", fontName="Helvetica", fontSize=8, leading=10),
    )
    table.wrapOn(Canvas(BytesIO()), A4[0], A4[1])

    assert table._rowHeights[1] > table._rowHeights[2]
