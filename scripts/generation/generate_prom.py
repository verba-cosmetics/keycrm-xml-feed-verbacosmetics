"""Prom.ua-specific YML adapter for Verba Cosmetics marketplace feed.

Read the generated EVA feed, preserving live KeyCRM price, stock, offers,
pictures, and editorial copy. Prom owns only its field mapping and keywords.
See https://support.prom.ua/hc/uk/articles/360004963538
"""
from copy import deepcopy
from pathlib import Path
from xml.dom import minidom
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

from marketplace_fields import format_description

SOURCE = Path("pricelists/eva.xml")
OUTPUT = Path("pricelists/prom.xml")

KEYWORDS_UA = {
    "BHCCD": (
        "крем для рук Verba Cosmetics, крем для рук Cashmere Dream, "
        "бар'єрний крем для рук, парфумований крем для рук, "
        "крем для рук з гіалуроновою кислотою, зволожувальний крем для рук, "
        "крем для сухої шкіри рук, крем для рук 30 мл, крем для рук Юлії Верби"
    ),
    "LGC": (
        "блиск для губ Verba Cosmetics, блиск для губ Coconut Paradise, "
        "блиск для губ з пептидами, блиск для губ з вітаміном C, "
        "глянцевий блиск для губ, доглядовий блиск для губ, "
        "блиск для губ 15 мл, блиск для губ Юлії Верби"
    ),
    "LGLECCPC": (
        "блиск для губ Verba Cosmetics, блиск для губ Crystal Caramel, "
        "блиск для губ з шиммером, блиск з пептидами, "
        "блиск для губ з вітаміном C, сяючий блиск для губ, "
        "мерехтливий блиск для губ, блиск для губ 15 мл, блиск для губ Юлії Верби"
    ),
}
MULTI_VALUE_PARAMS = {"Активний компонент", "Призначення", "Ефект"}
# Prom-specific category parameters observed on public cosmetic listings.
# Final portal-category filtering still requires the seller's category XML.
PROM_CATEGORY_PARAMS = {
    "BHCCD": {
        "Тип засобу": "Крем",
        "Область застосування": "Руки",
        "Тип крему": "Захисний",
    },
    "LGC": {
        "Тип відтінку та кольору": "Глянцевий",
    },
    "LGLECCPC": {
        "Тип відтінку та кольору": "Глянцевий",
    },
}
REQUIRED = ("price", "currencyId", "categoryId", "name", "name_ua",
            "description", "description_ua", "quantity_in_stock", "vendorCode")


def convert(root):
    if root.tag != "yml_catalog":
        raise ValueError("Expected generated EVA YML")
    result = deepcopy(root)
    shop = result.find("shop")
    if shop is None:
        raise ValueError("Missing shop")
    category_ids = {node.get("id") for node in shop.findall("./categories/category")}
    offers = shop.findall("./offers/offer")
    if len(offers) != len(KEYWORDS_UA):
        raise ValueError(f"Expected {len(KEYWORDS_UA)} Verba products, got {len(offers)}")
    seen = set()
    for offer in offers:
        identifier = offer.get("id")
        sku = (offer.findtext("article") or "").strip()
        if not identifier or identifier in seen or sku not in KEYWORDS_UA:
            raise ValueError(f"Unexpected/duplicate Prom offer: {identifier!r} SKU={sku!r}")
        seen.add(identifier)
        if offer.findtext("categoryId") not in category_ids:
            raise ValueError(f"Unknown category for SKU={sku}")

        name = (offer.findtext("name_ua") or "").strip()
        description = (offer.findtext("description_ua") or "").strip()
        if not name or not description:
            raise ValueError(f"Missing Ukrainian content for SKU={sku}")
        # EVA CDATA is parsed into an HTML string. The converter also accepts
        # unformatted descriptions when invoked directly on a generated tree.
        if not description.startswith(("<p>", "<ul>")):
            description = format_description(description)
        offer.find("description_ua").text = description
        ET.SubElement(offer, "name").text = name
        ET.SubElement(offer, "description").text = description

        stock = (offer.findtext("stock_quantity") or "").strip()
        try:
            stock_num = int(stock)
            price = float(offer.findtext("price"))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid stock/price for SKU={sku}") from exc
        if stock_num < 0 or price <= 0 or offer.get("available") != str(stock_num > 0).lower():
            raise ValueError(f"Invalid price/availability for SKU={sku}")
        ET.SubElement(offer, "quantity_in_stock").text = str(stock_num)
        ET.SubElement(offer, "vendorCode").text = sku
        ET.SubElement(offer, "keywords_ua").text = KEYWORDS_UA[sku]

        # The Prom catalog uses units as an attribute, unlike EVA's numeric
        # value or Rozetka's display value with a suffix.
        for param in offer.findall("param"):
            if param.get("name") == "Об'єм":
                amount = (param.text or "").strip()
                if not amount.isdigit() or int(amount) <= 0:
                    raise ValueError(f"Prom requires numerical volume for SKU={sku}")
                param.set("unit", "мл")
                param.text = amount
            elif param.get("name") in MULTI_VALUE_PARAMS and param.text:
                param.text = " | ".join(p.strip() for p in param.text.split(",") if p.strip())
        # These additional aliases improve category matching versus generic
        # "Вид"/"Ефект" labels, while leaving descriptive params intact.
        for field_name, field_value in PROM_CATEGORY_PARAMS[sku].items():
            if not any(p.get("name") == field_name for p in offer.findall("param")):
                ET.SubElement(offer, "param", {"name": field_name}).text = field_value
        if sku == "BHCCD":
            ET.SubElement(offer, "country").text = "Україна"
        if len(offer.findall("param")) > 100:
            raise ValueError(f"Too many characteristics for SKU={sku}")

        pictures = offer.findall("picture")
        if not 1 <= len(pictures) <= 15:
            raise ValueError(f"Missing/too many pictures for SKU={sku}")
        # Prom accepts up to ten pictures. Do not modify the EVA/Rozetka source.
        for picture in pictures[10:]:
            offer.remove(picture)
        for picture in offer.findall("picture"):
            address = (picture.text or "").strip()
            url = urlsplit(address)
            if url.scheme != "https" or not url.netloc:
                raise ValueError(f"Invalid picture for SKU={sku}")
        for tag in REQUIRED:
            if not (offer.findtext(tag) or "").strip():
                raise ValueError(f"Prom required field absent: {tag}, SKU={sku}")
        if len(KEYWORDS_UA[sku]) > 1024:
            raise ValueError(f"Prom keywords exceed 1024 chars for SKU={sku}")
    ET.indent(result, space="  ")
    return ET.ElementTree(result)


def write_prom_xml(tree, path):
    """Descriptions are rich HTML enclosed in actual CDATA sections."""
    doc = minidom.parseString(ET.tostring(tree.getroot(), encoding="utf-8"))
    for tag in ("description", "description_ua"):
        for node in doc.getElementsByTagName(tag):
            value = "".join(x.data for x in node.childNodes
                            if x.nodeType in (x.TEXT_NODE, x.CDATA_SECTION_NODE))
            while node.firstChild:
                node.removeChild(node.firstChild)
            # XML CDATA must not contain a literal close marker.
            if "]]>" in value:
                raise ValueError("Invalid CDATA close sequence in product description")
            node.appendChild(doc.createCDATASection(value))
    path.write_bytes(doc.toxml(encoding="utf-8"))


def main():
    tree = convert(ET.parse(SOURCE).getroot())
    tmp = OUTPUT.with_suffix(".xml.tmp")
    write_prom_xml(tree, tmp)
    tmp.replace(OUTPUT)
    print(f"Prom YML generated: {OUTPUT}; offers: {len(tree.findall('./shop/offers/offer'))}")


if __name__ == "__main__":
    main()
