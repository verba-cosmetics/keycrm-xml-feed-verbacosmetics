"""Prom.ua category-specific characteristics from seller XML exports.

Exported portal category dictionaries:
* 330618 — Засоби по догляду за шкірою рук (hand cream)
* 8210108 — Блиск для губ (lip gloss)

Unlike Rozetka, Prom's YML format matches param name, unit and value rather
than paramid/valueid. Exact Ukrainian spelling is kept, including Об`єм.

Do not add category classification/SPF/hypoallergenic claims without evidence.
"""

PROM_PORTAL_CATEGORY = {
    "BHCCD": "330618",
    "LGC": "8210108",
    "LGLECCPC": "8210108",
}

# (nameUK, literal value, unit or None) taken from the uploaded dictionary
PROM_STANDARD_PARAMS = {
    "BHCCD": [
        ("Об`єм", "30", "мл"),
        ("Тип засобу", "Крем", None),              # attribute 4414 / value 28026
        ("Тип крему", "Захисний", None),           # 5053 / 32197
        ("Час застосування", "Універсальний", None),  # 3152 / 21010
        ("Призначення і результат", "Зволоження | Живлення | Захист | Пом'якшення", None),
        ("Область застосування", "Руки", None),    # 3254 / 26722
        ("Проблема і стан шкіри", "Сухість | Стягнутість", None),
        ("Дія", "Зволожуюче | Пом'якшувальна", None),
    ],
    "LGC": [
        ("Об`єм", "15", "мл"),
        ("Тип відтінку та кольору", "Глянцевий", None),  # 8659 / 70271
        ("Додатковий ефект", "Блиск | Пом'якшення", None),  # 3258
    ],
    "LGLECCPC": [
        ("Об`єм", "15", "мл"),
        ("Тип відтінку та кольору", "Глянцевий", None),
        ("Колір та відтінок засобу для губ", "З блискітками", None),
        ("Додатковий ефект", "Блиск | Пом'якшення", None),
    ],
}

# Previously supplied generic attributes are not category dictionary attributes.
# Keep truthful cosmetic details as seller custom attributes where useful.
PROM_CUSTOM_PARAMS = {
    "BHCCD": {
        "Активний компонент",
        "Текстура",
        "Особливості",
        "Тип упаковки",
        "Кількість в упаковці",
        "Спосіб застосування",
    },
    "LGC": {
        "Активний компонент",
        "Текстура",
        "Особливості",
        "Тип упаковки",
        "Кількість в упаковці",
        "Спосіб застосування",
    },
    "LGLECCPC": {
        "Активний компонент",
        "Текстура",
        "Особливості",
        "Тип упаковки",
        "Кількість в упаковці",
        "Спосіб застосування",
    },
}


def apply_prom_category_attributes(offer):
    """Set explicit portal category and recognized standard attributes.

    Leave existing internal categoryId in place to preserve company grouping.
    All catalog keywords, prices, stock and photo fields stay untouched.
    """
    import xml.etree.ElementTree as ET

    sku = (offer.findtext("article") or "").strip()
    if sku not in PROM_STANDARD_PARAMS:
        raise ValueError(f"Unrecognized Prom SKU {sku!r}")

    ET.SubElement(offer, "portal_category_id").text = PROM_PORTAL_CATEGORY[sku]
    for param in offer.findall("param"):
        if param.get("name") not in PROM_CUSTOM_PARAMS[sku]:
            offer.remove(param)
        else:
            # Units only apply to numeric standard characteristics here.
            param.attrib.pop("unit", None)

    for name, value, unit in PROM_STANDARD_PARAMS[sku]:
        attrs = {"name": name}
        if unit:
            attrs["unit"] = unit
        ET.SubElement(offer, "param", attrs).text = value
