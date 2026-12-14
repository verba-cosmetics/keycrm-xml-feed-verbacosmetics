"""Offline regression tests for Prom.ua YML adapter."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generation"))
import generate_feed
import generate_prom
import test_feed


class PromTests(unittest.TestCase):
    def setUp(self):
        fixture = test_feed.FeedTests(methodName="test_eva_structure_and_stock")
        fixture.setUp()
        self.source = generate_feed.render_feed(
            fixture.categories, fixture.products, fixture.offers, fixture.stocks
        )
        self.fixture = fixture

    def test_all_offers_names_categories_and_live_values(self):
        source_root = self.source.getroot()
        converted = generate_prom.convert(source_root).getroot()
        products = converted.findall("./shop/offers/offer")
        self.assertEqual(len(products), 3)
        self.assertEqual(
            [x.findtext("vendorCode") for x in products],
            ["BHCCD", "LGC", "LGLECCPC"],
        )
        for original, prom in zip(
            source_root.findall("./shop/offers/offer"), products
        ):
            self.assertEqual(prom.get("id"), original.get("id"))
            self.assertEqual(prom.get("available"), original.get("available"))
            self.assertEqual(prom.findtext("quantity_in_stock"), original.findtext("stock_quantity"))
            self.assertEqual(prom.findtext("price"), original.findtext("price"))
            self.assertEqual(prom.findtext("categoryId"), original.findtext("categoryId"))
            self.assertEqual(prom.findtext("name"), original.findtext("name_ua"))
            self.assertEqual(prom.findtext("description"), prom.findtext("description_ua"))
            self.assertIn("<strong>Переваги продукту</strong>", prom.findtext("description"))
            self.assertTrue(prom.findall("picture"))
            self.assertGreaterEqual(len(prom.findall("param")), 8)
            self.assertIn("Verba Cosmetics", prom.findtext("keywords_ua"))
            volume = next(p for p in prom.findall("param") if p.get("name") == "Об`єм")
            self.assertEqual(volume.get("unit"), "мл")
            self.assertIn(volume.text, {"15", "30"})
        self.assertIsNone(source_root.find("./shop/offers/offer/name"))
        self.assertIsNone(source_root.find("./shop/offers/offer/quantity_in_stock"))

    def test_prom_category_dictionary_matches_uploaded_exports(self):
        from prom_category_attributes import PROM_STANDARD_PARAMS, PROM_PORTAL_CATEGORY
        converted = generate_prom.convert(self.source.getroot()).getroot()
        for offer in converted.findall("./shop/offers/offer"):
            sku = offer.findtext("vendorCode")
            self.assertEqual(offer.findtext("portal_category_id"), PROM_PORTAL_CATEGORY[sku])
            params = offer.findall("param")
            for name, value, unit in PROM_STANDARD_PARAMS[sku]:
                matching = [p for p in params if p.get("name") == name]
                self.assertEqual(len(matching), 1, (sku, name))
                self.assertEqual(matching[0].text, value)
                self.assertEqual(matching[0].get("unit"), unit)
            # These names do not exist in either Prom category dictionary.
            for name in ("Вид", "Об'єм", "Призначення", "Ефект", "Зона застосування"):
                self.assertFalse(any(p.get("name") == name for p in params))
        cream = converted.find("./shop/offers/offer[@id='4']")
        self.assertEqual(cream.findtext("country"), "Україна")
        self.assertEqual(cream.find("./param[@name='Тип засобу']").text, "Крем")
        self.assertEqual(cream.find("./param[@name='Область застосування']").text, "Руки")
        self.assertEqual(cream.find("./param[@name='Тип крему']").text, "Захисний")
        self.assertIn(" | ", cream.find("./param[@name='Призначення і результат']").text)
        self.assertIn(" | ", cream.find("./param[@name='Активний компонент']").text)
        coconut = converted.find("./shop/offers/offer[@id='3']")
        self.assertEqual(coconut.find("./param[@name='Тип відтінку та кольору']").text, "Глянцевий")
        self.assertIsNone(coconut.find("country"))
        caramel = converted.find("./shop/offers/offer[@id='1']")
        self.assertEqual(caramel.find("./param[@name='Колір та відтінок засобу для губ']").text, "З блискітками")

    def test_disabled_stock_never_reappears(self):
        self.fixture.products[0]["custom_fields"][0]["value"] = False
        root = generate_feed.render_feed(
            self.fixture.categories, self.fixture.products,
            self.fixture.offers, self.fixture.stocks,
        ).getroot()
        cream = generate_prom.convert(root).getroot().find("./shop/offers/offer[@id='4']")
        self.assertEqual(cream.get("available"), "false")
        self.assertEqual(cream.findtext("quantity_in_stock"), "0")

    def test_cdata_serialization_and_xml_parse(self):
        with TemporaryDirectory() as folder:
            eva_path = Path(folder) / "eva.xml"
            prom_path = Path(folder) / "prom.xml"
            generate_feed.write_eva_xml(self.source, eva_path)
            parsed_eva = ET.parse(eva_path).getroot()
            tree = generate_prom.convert(parsed_eva)
            generate_prom.write_prom_xml(tree, prom_path)
            raw = prom_path.read_text(encoding="utf-8")
            self.assertEqual(raw.count("<description><![CDATA["), 3)
            self.assertEqual(raw.count("<description_ua><![CDATA["), 3)
            self.assertEqual(len(ET.parse(prom_path).findall("./shop/offers/offer")), 3)

    def test_missing_sku_is_rejected(self):
        self.source.getroot().find("./shop/offers").remove(
            self.source.getroot().find("./shop/offers/offer")
        )
        with self.assertRaises(ValueError):
            generate_prom.convert(self.source.getroot())

    def test_more_than_ten_images_truncated_for_prom_only(self):
        offer = self.source.getroot().find("./shop/offers/offer")
        for n in range(12):
            ET.SubElement(offer, "picture").text = f"https://example.com/{n}.png"
        converted = generate_prom.convert(self.source.getroot()).getroot()
        self.assertEqual(len(converted.findall("./shop/offers/offer[@id='4']/picture")), 10)
        self.assertEqual(len(self.source.getroot().findall("./shop/offers/offer[@id='4']/picture")), 13)


if __name__ == "__main__":
    unittest.main()
