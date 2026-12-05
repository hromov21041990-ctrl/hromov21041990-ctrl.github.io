import unittest
from boiler_comparison import catalogue, eligible
from catalog_identity import prepare_catalog


class ComparisonCatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.products, _ = prepare_catalog()
        cls.catalogue = catalogue(cls.products)

    def test_only_boilers_are_comparable(self):
        self.assertEqual(len(self.catalogue), 95)
        self.assertFalse(any(eligible(p) for p in self.products if p.get('product_type') in ('biotep_spare', 'start_spare', 'vulkan_spare') or p['brand'] == 'ZOTA'))

    def test_biotep_actual_range_is_not_replaced_by_model_number(self):
        p = next(p for p in self.catalogue if p['name'].endswith('BIOTEP 18'))
        self.assertEqual(p['options'][0]['specs']['Мощность'], '4–17 кВт')
        self.assertEqual(p['options'][0]['specs']['КПД'], '92%')
        self.assertEqual(p['options'][0]['specs']['Бункер'], '55 / 100 л')
        biotep25 = next(p for p in self.catalogue if p['name'].endswith('BIOTEP 25'))
        self.assertEqual(biotep25['options'][0]['specs']['Бункер'], '130 кг')

    def test_faci_configuration_changes_price_features_and_bunker(self):
        p = next(p for p in self.catalogue if p['name'] == 'Пеллетный котел FACI 15')
        prices = {o['price'] for o in p['options']}
        self.assertIn(399600, prices)
        self.assertIn(656640, prices)
        advanced = next(o for o in p['options'] if o['price'] == 656640)
        self.assertEqual(advanced['specs']['Автоподжиг'], 'Входит в комплектацию')
        self.assertNotEqual(p['options'][0]['specs']['Бункер'], advanced['specs']['Бункер'])
        self.assertIn('Уточняется', advanced['specs']['Габариты (порядок производителя)'])

    def test_start_preserves_bunker_availability_warning(self):
        p = next(p for p in self.catalogue if p['name'] == 'Пеллетный котел СТАРТ-20-GR')
        large = next(o for o in p['options'] if o['specs']['Бункер'] == '600 л')
        self.assertIn('Временно недоступен', ' '.join(large['warnings']))
        self.assertEqual(large['price'], 316000)

    def test_biotep25_has_no_integrated_safety_group_but_biotep32_does(self):
        p25 = next(p for p in self.catalogue if p['name'].endswith('BIOTEP 25'))['options'][0]
        p32 = next(p for p in self.catalogue if p['name'].endswith('BIOTEP 32'))['options'][0]
        self.assertEqual(p25['specs']['Группа безопасности'], 'Не встроена')
        self.assertNotIn('Встроенная группа безопасности', p25['features'])
        self.assertEqual(p32['specs']['Группа безопасности'], 'Встроена')
        self.assertIn('Встроенные группа безопасности и циркуляционный насос', p32['features'])

    def test_descriptions_and_unique_offer_identifiers(self):
        for p in self.catalogue:
            self.assertEqual(len({o['sku'] for o in p['options']}), len(p['options']))
            self.assertTrue(all(o['description'] and o['specs'] for o in p['options']), p['name'])


if __name__ == '__main__':
    unittest.main()
