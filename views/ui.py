import base64
from pathlib import Path
import streamlit as st

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets"


def image_data_uri(filename: str) -> str:
    data = (ASSET_DIR / filename).read_bytes()
    encoded = base64.b64encode(data).decode("ascii")
    suffix = Path(filename).suffix.lower()
    mime = "image/svg+xml" if suffix == ".svg" else "image/png"
    return f"data:{mime};base64,{encoded}"


def choice_illustration(name: str) -> str:
    drawings = {
        "Petrol car": '<path d="M12 37h56l-5-17H25l-13 17Z"/><path d="M23 20l5-9h27l8 9"/><circle cx="24" cy="40" r="6"/><circle cx="57" cy="40" r="6"/>',
        "Diesel car": '<path d="M12 37h56l-5-17H25l-13 17Z"/><path d="M23 20l5-9h27l8 9"/><circle cx="24" cy="40" r="6"/><circle cx="57" cy="40" r="6"/>',
        "Electric vehicle": '<path d="M12 37h56l-5-17H25l-13 17Z"/><path d="M23 20l5-9h27l8 9"/><path d="m43 19-5 9h7l-4 8 13-13h-8l4-4z"/><circle cx="24" cy="40" r="6"/><circle cx="57" cy="40" r="6"/>',
        "Bus": '<rect x="17" y="9" width="46" height="34" rx="6"/><path d="M22 16h12v11H22zm18 0h17v11H40zm-23 13h46"/><circle cx="27" cy="43" r="5"/><circle cx="53" cy="43" r="5"/>',
        "Train": '<path d="M25 8h30a7 7 0 0 1 7 7v25H18V15a7 7 0 0 1 7-7z"/><path d="M23 15h13v13H23zm19 0h14v13H42zm-23 16h43M27 40l-8 9m35-9 8 9"/><circle cx="31" cy="36" r="2"/><circle cx="49" cy="36" r="2"/>',
        "Motorcycle": '<circle cx="22" cy="39" r="8"/><circle cx="58" cy="39" r="8"/><path d="m22 39 12-17 10 17H22l9-12h18l9 12m-27-17h11m3 0 8 8"/>',
        "Bicycle": '<circle cx="20" cy="39" r="9"/><circle cx="60" cy="39" r="9"/><path d="m20 39 15-22 12 22H20l10-15h20l10 15m-27-22h9"/>',
        "Walking": '<circle cx="39" cy="12" r="6"/><path d="m37 20-7 14 11 5-6 14m2-30 12 10 9 1m-21 0-13 13m17-8 12 15"/>',
        "Beef": '<path d="M17 25c7-10 34-12 43 2l-5 13H24l-8-8z"/><path d="m19 25-7-7m8 7 2-9m35 8 9-6m-9 8 10 1M29 40v9m22-9v9"/><circle cx="51" cy="29" r="1"/>',
        "Chicken": '<path d="M22 30c2-10 20-16 31-7 9 7 8 19-2 23H30c-7-3-10-9-8-16z"/><circle cx="55" cy="22" r="7"/><path d="m62 21 8 3-8 3M51 18l-3-5m13 13 6 6M34 45v6m12-6v6"/>',
        "Fish": '<path d="M14 30c12-15 33-15 47 0-14 15-35 15-47 0z"/><path d="m60 30 12-10v20z"/><circle cx="27" cy="28" r="2"/><path d="M39 22c5 5 5 11 0 16"/>',
        "Dairy": '<path d="M29 12h23l-3 9 8 9v20H24V30l8-9z"/><path d="M29 12h23m-24 18h27m-23-9h15"/><path d="M36 39c4-5 9-5 13 0-4 7-9 7-13 0z"/>',
        "Vegetables": '<path d="M40 49V23"/><path d="M40 33C18 33 16 15 16 15s21-2 24 18zm0-5c0-20 21-23 21-23s4 19-21 28z"/><path d="m33 49 7-9 7 9"/>',
        "Rice": '<path d="M16 33h48l-6 16H22z"/><path d="M22 30c5-14 11-14 16 0m-2 0c5-20 12-20 16 0m-4 0c4-12 9-12 13 0"/><path d="M22 39h36"/>',
        "Plant-based alternatives": '<path d="M39 50V25"/><path d="M39 37C17 37 15 18 15 18s21-2 24 19zm0-7C40 11 62 9 62 9s3 19-23 25z"/><path d="M29 50h20"/>',
        "Grid electricity": '<path d="M25 49V27l15-13 15 13v22H25z"/><path d="M35 49V36h10v13M18 49h44"/><path d="M40 22v-8"/>',
        "Renewable electricity": '<circle cx="40" cy="21" r="9"/><path d="M40 5v5m0 22v5M24 21h-5m42 0h-5M29 10l4 4m14 14 4 4m0-22-4 4m-14 14-4 4"/><path d="m18 48 20-13 26 13H18z"/><path d="m28 48 7-9m4 9 7-9m4 9 7-9"/>',
    }
    drawing = drawings.get(name, drawings["Vegetables"])
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 60">'
        '<g fill="none" stroke="#174C3C" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
        f'{drawing}</g></svg>'
    )
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def section_heading(eyebrow: str, title: str, description: str = "") -> None:
    st.markdown(
        f'<div class="section-heading"><span class="eyebrow">{eyebrow}</span>'
        f'<h1>{title}</h1><p>{description}</p></div>',
        unsafe_allow_html=True,
    )


def stat_panel(label: str, value: str, detail: str = "", tone: str = "sage") -> None:
    st.markdown(
        f'<div class="stat-panel {tone}"><span>{label}</span>'
        f'<strong>{value}</strong><small>{detail}</small></div>',
        unsafe_allow_html=True,
    )


def set_page(page: str) -> None:
    st.session_state.page = page
    st.rerun()
