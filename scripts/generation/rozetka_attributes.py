"""Exact Rozetka category parameter and value IDs, verified against seller exports.

Source (uploaded 2026-12-14):
 - category_report_2324702.xls, tab "Догляд за руками (2048752)"
 - category_report_2236222.xls, tab "Блиск для губ (4658522)"
These category IDs belong to Rozetka's directory; they are NOT our feed
category IDs 101/102 and must not replace those existing identifiers.
The mappings apply only to the Rozetka adapter, never EVA/Prom.
"""

# (paramid, valueid, exact dictionary value)
ROZETKA_ATTRIBUTES = {
    "BHCCD": [
        ("Вид", "201883", "2371837", "Крем"),
        ("Об'єм", "199674", "2189058", "30 мл"),
        ("Особливості", "201889", "5312251", "Парфумований"),
        ("Призначення", "201901", "2372077", "Зволожувальний"),
        ("Країна-виробник товару", "98900", "544338", "Україна"),
        ("Кількість в упаковці", "92802", "475520", "1"),
    ],
    "LGC": [
        ("Вид", "216729", "2846565", "Глянцева"),
        ("Об'єм", "199674", "2189034", "15 мл"),
        ("Формат", "216757", "2846418", "Тюбик"),
        ("Кількість в упаковці", "92802", "475520", "1"),
    ],
    "LGLECCPC": [
        ("Вид", "216729", "2846565", "Глянцева"),
        ("Об'єм", "199674", "2189034", "15 мл"),
        ("Формат", "216757", "2846418", "Тюбик"),
        ("Особливості", "56062", "2846894", "З блискітками"),
        ("Домішки", "200732", "5320015", "Жожоба"),
        ("Кількість в упаковці", "92802", "475520", "1"),
    ],
}

# Rozetka text-area parameters are category-specific, not list values.
TEXT_AREA_IDS = {
    "BHCCD": {"Спосіб застосування": "69438", "Додаткові характеристики": "126763"},
    "LGC": {"Додаткові характеристики": "218128"},
    "LGLECCPC": {"Додаткові характеристики": "218128"},
}


def apply_rozetka_attributes(offer):
    """Replace arbitrary EVA params with real Rozetka category dictionary IDs.

    Unsupported editorial fields remain in the full HTML product description.
    For recognized text-area fields, pass text with paramid (no valueid).
    """
    import xml.etree.ElementTree as ET

    sku = (offer.findtext("article") or "").strip()
    if sku not in ROZETKA_ATTRIBUTES:
        return  # Tests and non-catalog fixtures remain backwards compatible.

    original = {
        p.get("name"): (p.text or "").strip()
        for p in offer.findall("param")
    }
    for param in offer.findall("param"):
        offer.remove(param)

    for name, paramid, valueid, value in ROZETKA_ATTRIBUTES[sku]:
        ET.SubElement(
            offer, "param", {"name": name, "paramid": paramid, "valueid": valueid}
        ).text = value

    # The hand cream has a confirmed Rozetka text field. Don't invent one
    # for lip glosses, which have a different category attribute dictionary.
    if sku == "BHCCD":
        use = original.get("Спосіб застосування")
        if use:
            ET.SubElement(
                offer, "param",
                {"name": "Спосіб застосування", "paramid": "69438"},
            ).text = use

    # Unrecognized attributes are intentionally not exported as orphan params.
    # They remain available in the editorial rich description and can be
    # added here when category-specific IDs/values are verified.
