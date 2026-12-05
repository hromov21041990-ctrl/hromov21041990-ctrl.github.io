import unittest
from catalog_identity import prepare_catalog
from pellet_calculator import models, page


class PublishedCalculatorTests(unittest.TestCase):
    def test_recommendations_use_live_catalogue_ranges_and_identities(self):
        products, _ = prepare_catalog()
        items = models(products)
        self.assertEqual(len(items), 22)
        self.assertEqual(len({item['id'] for item in items}), len(items))
        biotep18 = next(item for item in items if item['name'] == 'BIOTEP 18')
        self.assertEqual((biotep18['min'], biotep18['max']), (4, 17))
        self.assertEqual(biotep18['id'], next(p['id'] for p in products if p['sku'] == 'PG-000001'))
        for item in items:
            original = next(p for p in products if p['id'] == item['id'])
            self.assertEqual(item['url'], original['path'])
            self.assertEqual(item['image'], original['images'][0])

    def test_published_method_contains_company_norm_without_external_calculator_reference(self):
        body = page()
        self.assertIn('2 кг на 1 кВт', body)
        self.assertNotIn('калькулятор FACI', body)
        self.assertNotIn('kalkulyator-otopleniya-pelletami', body)
        self.assertNotIn('Прототип', body)


if __name__ == '__main__':
    unittest.main()
