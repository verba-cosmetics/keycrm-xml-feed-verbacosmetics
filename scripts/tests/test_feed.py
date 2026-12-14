import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generation"))
import generate_feed as g


class FeedTests(unittest.TestCase):
    def setUp(self):
        self.categories = [{"id": 1, "name": "Продукти"}, {"id": 2, "name": "Доставка"}]
        self.products = [
            {"id": 11, "category_id": 1, "attachments_data": ["https://example.com/cream.jpg"], "properties": [{"name": "Тип засобу", "value": "Крем для рук"}, {"name": "Призначення", "value": "Догляд"}], "custom_fields": [{"uuid": "P_VOL", "value": "50 мл"}]},
            {"id": 12, "category_id": 1, "thumbnail_url": "https://example.com/coconut.jpg", "properties": [{"name": "Тип засобу", "value": "Блиск"}, {"name": "Об'єм", "value": "15 мл"}]},
            {"id": 13, "category_id": 1, "attachments_data": [{"url": "https://example.com/caramel.jpg"}], "properties": [{"name": "Тип засобу", "value": "Блиск"}, {"name": "Об'єм", "value": "15 мл"}]},
            {"id": 14, "category_id": 2},
        ]
        for item, kind, volume in zip(self.products[:3], ("Крем для рук", "Блиск для губ", "Блиск для губ"), (30, 15, 15)):
            item["custom_fields"] = [{"uuid": "CT_1014", "value": True},
                                     {"uuid": "CT_1015", "value": [kind]},
                                     {"uuid": "CT_1016", "value": volume}]
        self.offers = [
            {"id": 4, "product_id": 11, "sku": "BHCCD", "price": 490},
            {"id": 3, "product_id": 12, "sku": "LGC", "price": 850},
            {"id": 1, "product_id": 13, "sku": "LGLECCPC", "price": 850},
            {"id": 9, "product_id": 14, "sku": "DELIVERY", "price": 50},
        ]
        self.stocks = [
            {"offer_id": 4, "quantity": 10, "in_reserve": 2},
            {"offer_id": 3, "quantity": 0},
            {"offer_id": 1, "quantity": 5},
        ]


    def test_keycrm_plain_list_response(self):
        from unittest.mock import Mock
        response = Mock()
        response.json.return_value = [{"uuid": "volume", "name": "Об'єм"}]
        response.raise_for_status.return_value = None
        session = Mock()
        session.get.return_value = response
        fields = g.get_all(session, "custom-fields")
        self.assertEqual(fields, [{"uuid": "volume", "name": "Об'єм"}])
        self.assertEqual(session.get.call_count, 1)

    def test_keycrm_paginated_data_response(self):
        from unittest.mock import Mock
        response = Mock()
        response.json.return_value = {"data": [{"id": 1}], "meta": {"last_page": 1}}
        session = Mock()
        session.get.return_value = response
        self.assertEqual(g.get_all(session, "products"), [{"id": 1}])

    def test_eva_structure_and_stock(self):
        root = g.render_feed(self.categories, self.products, self.offers, self.stocks, [{"uuid": "P_VOL", "name": "Об\u0027єм"}]).getroot()
        self.assertEqual(root.tag, "yml_catalog")
        nodes = root.findall("./shop/offers/offer")
        self.assertEqual([n.attrib["id"] for n in nodes], ["4", "3", "1"])
        self.assertEqual([n.findtext("stock_quantity") for n in nodes], ["8", "0", "5"])
        self.assertEqual([n.attrib["available"] for n in nodes], ["true", "false", "true"])
        for node in nodes:
            for field in ("price", "stock_quantity", "currencyId", "categoryId", "picture", "vendor", "name_ua", "description_ua"):
                self.assertIsNotNone(node.find(field))
            self.assertGreaterEqual(len(node.findall("param")), 2)
            self.assertGreaterEqual(len(node.findtext("description_ua")), 30)
        self.assertEqual(root.find("./shop/offers/offer/param[@name=\"Об'єм\"]").text, "30")
        ET.fromstring(ET.tostring(root, encoding="utf-8"))

    def test_missing_keycrm_characteristics_keeps_product(self):
        self.products[0].pop("properties")
        self.products[0].pop("custom_fields")
        root = g.render_feed(self.categories, self.products, self.offers, self.stocks).getroot()
        cream = root.find("./shop/offers/offer[@id='4']")
        self.assertIsNotNone(cream)
        params = {p.get("name"): p.text for p in cream.findall("param")}
        self.assertEqual(params["Країна виробництва"], "Україна")
        self.assertEqual(params["Об'єм"], "30")
        self.assertGreaterEqual(len(params), 9)
        self.assertEqual(cream.get("available"), "false")
        self.assertEqual(cream.findtext("stock_quantity"), "0")

    def test_direct_fields_and_plain_description(self):
        self.products[0]["description"] = "OLD CRM DESCRIPTION THAT MUST NOT LEAK"
        root = g.render_feed(self.categories, self.products, self.offers, self.stocks).getroot()
        cream = root.find("./shop/offers/offer[@id='4']")
        self.assertIn("Інтенсивне зволоження", cream.findtext("description_ua"))
        self.assertNotIn("OLD CRM DESCRIPTION", cream.findtext("description_ua"))
        self.assertIn("Гіалуронова кислота", cream.find("./param[@name='Активний компонент']").text)
        self.assertIsNone(cream.find("./param[@name='Склад']"))

    def test_disabled_marketplace_and_missing_toggle(self):
        for value in (False, 0, "false", None):
            self.products[0]["custom_fields"][0]["value"] = value
            root = g.render_feed(self.categories, self.products, self.offers, self.stocks).getroot()
            cream = root.find("./shop/offers/offer[@id='4']")
            self.assertEqual(cream.get("available"), "false")
            self.assertEqual(cream.findtext("stock_quantity"), "0")

    def test_eva_html_and_rozetka_html(self):
        from tempfile import TemporaryDirectory
        from generate_rozetka import convert
        tree = g.render_feed(self.categories, self.products, self.offers, self.stocks)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "eva.xml"
            g.write_eva_xml(tree, path)
            self.assertIn("<![CDATA[", path.read_text(encoding="utf-8"))
            eva = ET.parse(path).getroot()
            html = eva.findtext("./shop/offers/offer/description_ua")
            self.assertIn("<strong>Переваги продукту</strong>", html)
            self.assertIn("<strong>Активні компоненти</strong>", html)
            self.assertIn("<ul><li>", html)
            rz = convert(eva).getroot()
            self.assertEqual(rz.findtext("./shop/offers/offer/description_ua"), html)
            self.assertEqual(rz.findtext("./shop/offers/offer/description"), html)

    def test_eva_hand_care_catalog_parameters(self):
        root = g.render_feed(self.categories, self.products, self.offers, self.stocks).getroot()
        cream = root.find("./shop/offers/offer[@id='4']")
        self.assertEqual(cream.find("./param[@name='Вид']").text, "Крем для рук")
        self.assertEqual(cream.find("./param[@name=\"Об'єм\"]").text, "30")
        self.assertEqual(cream.find("./param[@name='Країна виробництва']").text, "Україна")
        for offer_id in ("3", "1"):
            gloss = root.find(f"./shop/offers/offer[@id='{offer_id}']")
            self.assertEqual(gloss.find("./param[@name=\"Об'єм\"]").text, "15")
            self.assertIsNone(gloss.find("./param[@name='Країна виробництва']"))

    def test_eva_attribute_ids_and_exported_values(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            destination = Path(tmp) / "eva.xml"
            g.write_eva_xml(g.render_feed(self.categories, self.products, self.offers, self.stocks), destination)
            root = ET.parse(destination).getroot()
            cream = root.find("./shop/offers/offer[@id='4']")
            self.assertEqual(
                [(p.get("name"), p.get("paramid"), p.text) for p in cream.findall("param") if p.get("paramid")],
                [("Вид", "100039", "Крем для рук"), ("Об'єм", "100050", "30")],
            )
            for offer_id in ("3", "1"):
                gloss = root.find(f"./shop/offers/offer[@id='{offer_id}']")
                params = {p.get("name"): p for p in gloss.findall("param")}
                self.assertEqual(params["Вид"].get("paramid"), "100039")
                self.assertEqual(params["Ефект"].get("paramid"), "100051")
                self.assertEqual(params["Ефект"].text, "Глянцевий")
                self.assertEqual(params["Призначення"].get("paramid"), "100047")
                self.assertEqual(params["Текстура"].get("paramid"), "100071")
                self.assertEqual(params["Тип упаковки"].get("paramid"), "100049")
                self.assertNotIn("Об'єм", params)  # Not defined for this category in the export.
                self.assertTrue(all(p.get("valueid") is None for p in params.values()))
                if offer_id == "1":
                    self.assertEqual(params["Особливості"].text, "З блискітками")
                    self.assertEqual(params["Особливості"].get("paramid"), "100090")
                else:
                    self.assertNotIn("Особливості", params)

    def test_eva_category_ids_from_uploaded_catalog(self):
        root = g.render_feed(self.categories, self.products, self.offers, self.stocks).getroot()
        categories = root.findall("./shop/categories/category")
        self.assertEqual(
            [(c.get("id"), c.get("eva_id")) for c in categories],
            [("101", "115053"), ("102", "100528")],
        )
        # Offer group IDs are intentionally stable.
        self.assertEqual(
            [n.findtext("categoryId") for n in root.findall("./shop/offers/offer")],
            ["101", "102", "102"],
        )

    def test_all_three_curated_cards_and_live_fields(self):
        root = g.render_feed(self.categories, self.products, self.offers, self.stocks).getroot()
        expected = {
            "4": ("Cashmere Dream", "490", "8", "true"),
            "3": ("Coconut Paradise", "850", "0", "false"),
            "1": ("Crystal Caramel", "850", "5", "true"),
        }
        for offer_id, (model, price, stock, availability) in expected.items():
            node = root.find(f"./shop/offers/offer[@id='{offer_id}']")
            self.assertIn(model, node.findtext("name_ua"))
            self.assertEqual(node.findtext("price"), price)
            self.assertEqual(node.findtext("stock_quantity"), stock)
            self.assertEqual(node.get("available"), availability)
            self.assertTrue(node.findall("picture"))
            self.assertGreaterEqual(len(node.findall("param")), 9)
            self.assertIn("Переваги продукту", node.findtext("description_ua"))
            self.assertIn("Спосіб застосування", node.findtext("description_ua"))
            self.assertLessEqual(len(node.findtext("name_ua")), 255)
            for param in node.findall("param"):
                self.assertLessEqual(len(param.text or ""), 255)

    def test_missing_images_prevent_publish(self):
        self.products[0].pop("attachments_data")
        with self.assertRaisesRegex(ValueError, "No public HTTPS image"):
            g.render_feed(self.categories, self.products, self.offers, self.stocks)

    def test_missing_sku_prevents_accidental_deletion(self):
        self.offers.pop()
        self.offers.pop()
        with self.assertRaisesRegex(ValueError, "Catalog mismatch"):
            g.render_feed(self.categories, self.products, self.offers, self.stocks)


if __name__ == "__main__":
    unittest.main()
