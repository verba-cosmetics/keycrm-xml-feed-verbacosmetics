"""EVA-only attribute mapping from seller BTK category exports (December 2026).

Exports provide parameter IDs and enumerated TEXT values, but no value IDs.
Never invent valueid. Keep the editor's full source fields for other marketplaces.
"""
from copy import deepcopy

# Category export: "Догляд за руками.xls" (EVA 115053)
CREAM = {
    "Вид": ("100039", "Крем для рук"),
    "Об'єм": ("100050", "30"),
}

# Category export: "Блиск для губ.xls" (EVA 100528)
GLOSS = {
    "Вид": ("100039", "Блиск для губ"),
    "Ефект": ("100051", "Глянцевий"),
    "Призначення": ("100047", "Для макіяжу губ"),
    "Текстура": ("100071", "Рідка"),
    "Тип упаковки": ("100049", "Туба"),
}
SPECIAL = {
    "LGLECCPC": {"Особливості": ("100090", "З блискітками")},
}
VOLUME = {"BHCCD": "30", "LGC": "15", "LGLECCPC": "15"}


def adapt_eva_tree(root):
    """Return EVA feed copy containing only verified category characteristics.

    Preserve country of manufacture as EVA's documented general text parameter;
    on gloss products the 15ml volume remains in the name and description
    because the gloss export contains no volume attribute.
    """
    root = deepcopy(root)
    for offer in root.findall("./shop/offers/offer"):
        sku = offer.findtext("article")
        mapping = dict(CREAM if sku == "BHCCD" else GLOSS)
        mapping.update(SPECIAL.get(sku, {}))
        if sku == "BHCCD":
            # Current approved volume is 30ml; fail on catalog drift.
            assert offer.findtext("./param[@name=\"Об'єм\"]") == VOLUME[sku]
        for param in list(offer.findall("param")):
            name = param.get("name")
            if name in mapping:
                attr_id, value = mapping[name]
                param.set("paramid", attr_id)
                param.text = value
            elif name == "Країна виробництва" and sku == "BHCCD":
                # Documented EVA-wide parameter; no ID supplied in export.
                pass
            else:
                offer.remove(param)
        for name, (attr_id, value) in mapping.items():
            if offer.find(f"./param[@name={name!r}]") is None:
                import xml.etree.ElementTree as ET
                ET.SubElement(offer, "param", {"name": name, "paramid": attr_id}).text = value
    return root
