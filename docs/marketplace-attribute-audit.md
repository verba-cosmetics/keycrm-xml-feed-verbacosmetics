# Marketplace category & attribute audit — 2026-12-09

This is a **source-verified partial audit**. Offline passing tests verify XML
structure and content, not acceptance into marketplace taxonomy or search
filters. **Do not assume every `param` will become a public filter.**

## Verified current public listings

- EVA Cashmere Dream: https://eva.ua/ua/pr6726468/ ; currently publicly shows
  `Вид = Крем для рук`, `Бренд = Verba Cosmetics`, and
  `Країна виробництва = Не вказана`. New export contains
  `Країна виробництва = Україна`, but the public page **does not prove
  that the category has recognized the value**. Needs seller-side mapping and
  moderation.
- Rozetka Cashmere Dream:
  https://rozetka.com.ua/ua/637601318/p637601318/ ;
  publicly shows `Вид = Крем` and `Об'єм = 30 мл`.
- Confirmed that products have marketplace storefront pages. This is **not**
  confirmation that the new editorial revision is live or that lip-gloss
  offers are already matched to storefront categories.

## EVA

Official source: https://sellersupport.eva.ua/article/pidhotovka-prays-listu-xml/
and https://sellersupport.eva.ua/article/parametry-tovaru

- `category id=101` and `category id=102` are **our internal** immutable
  feed IDs, **not verified EVA catalog IDs**.
- Optional `eva_id` and each `paramid` need the actual category-specific
  seller-cabinet attribute dictionary, including required `valueid` for
  ComboBox/List/Checkbox group attributes. DO NOT guess these IDs.
- For hand cream, the public listing proves only some fields display.
  The earlier conversational claim `Вид=100039` or `Об'єм=100050` is not
  supported by an accessible downloadable source in this audit; no IDs
  have been added to production code on that basis.
- For both glosses we do not have the EVA lip-gloss category attribute export.
  Additional descriptive params may be ignored or require moderator action.
- Names/description/characteristics may trigger content re-moderation:
  https://sellersupport.eva.ua/article/tehy-xml-i-povtorna-moderatsiia

## Rozetka

Official: https://sellerhelp.rozetka.com.ua/p398-product-characteristics-pricecreator.html

- External XML `param` entries first enter `Характеристики продавця`.
  They **do not become** `Доступні характеристики ROZETKA` until matched
  for the exact assigned category inside Pricecreator. XML alone does not
  replace this step.
- The same internal category IDs 101/102 are **not portal IDs**.
  Keep them unchanged to avoid breaking existing offer linkage.
- Verify categories and reconcile all parameters for products identified by
  stable offer IDs 4, 3, 1 in Pricecreator, without reassigning offer IDs.

## Prom.ua

Official:
https://support.prom.ua/hc/uk/articles/360004963538
https://support.prom.ua/hc/uk/articles/6627130357277

- `categoryId` 101/102 are seller-group IDs; `portal_category_id`
  or category `portal_id` must come from the actual Prom category catalog.
  The official category list is available in the seller cabinet.
- Automatic category matching may happen on import but is **not guaranteed**.
  Avoid inventing a portal ID. Set it after exporting/confirming exact categories.
- A `param` is a true marketplace filter only on exact match of attribute
  name, type, value and units in the target catalog category. Otherwise it
  is a custom characteristic and does not contribute to portal filters.
- Prom adapter exports both curated descriptive fields and conservative
  category-relevant aliases, and a separate `country` tag for verified
  Ukraine-made Cashmere Dream. The aliases are **candidates**, not proof
  of exact dictionary matching.
- The Prom seller cabinet lets you export category characteristic definitions:
  Товари та послуги → Категорії → Експорт характеристик. This file is
  needed for a complete offline mapping.

## Final acceptance checklist after PR merge

1. Check GitHub Actions `Validate marketplace feeds`: all tests green.
2. Run `Update KeyCRM XML feed`; verify published eva.xml, rozetka.xml,
   and prom.xml contain all three offers. Check available and stock against CRM.
3. EVA: download category-specific attributes for both hand cream and lip
   gloss, match exact `paramid`/`valueid`, inspect seller moderation/status
   and the public product page after re-indexing.
4. Rozetka: in Pricecreator, confirm product categories; compare
   `Характеристики продавця` against `Доступні характеристики ROZETKA`
   and check actual public page.
5. Prom: export specific cream/gloss category dictionaries, apply
   `portal_category_id` and exact param names/units/values, perform a test
   import, then verify category and filter placement in Prom UI.

**Hard limit:** Without the authenticated marketplace dictionaries and a
real seller-side test import, a 100% recognition claim would be unsupported.
