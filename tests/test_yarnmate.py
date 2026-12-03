import unittest
import tempfile
from pathlib import Path
from PIL import Image

import storage
from yarn import add_yarn, get_yarns, delete_yarn, update_yarn
from yarn import total_length, total_weight, total_skeins
from patterns import double_length, group_yarns, single_strand, double_strand, find_patterns
from colors import hex_to_rgb, hex_to_hls, hls_to_hex, generate_colors
from colors import make_palette, palette_image, get_color_name, hue_distance
from saved import add_saved, get_saved, delete_saved, pattern_shopping
from tutorials import load_tutorials, find_tutorials, search_links


# Тестовые характеристики пряжи
merino = {"name": "Merino", "color": "Brown", "hex": "#795044",
          "weight": 100, "length": 400, "material": "меринос", "skeins": 2}
mohair = {"name": "Mohair", "color": "Purple", "hex": "#58405F",
          "weight": 50, "length": 800, "material": "мохер", "skeins": 2}
rose = {"name": "Aquarelle", "color": "Dusty Rose", "hex": "#C28E9A",
        "weight": 150, "length": 200, "material": "шерсть", "skeins": 3}
mint = {"name": "Aquarelle", "color": "Mint", "hex": "#8EC2B6",
        "weight": 200, "length": 200, "material": "шерсть", "skeins": 4}
pattern = {"name": "Балаклава", "meters": 400, "min_length": 150, "max_length": 300}


# Проверка хранения данных без изменения настоящей коллекции
class TestStorage(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.old_path = storage.file_path
        storage.file_path = str(Path(self.folder.name) / "users.json")

    def tearDown(self):
        storage.file_path = self.old_path
        self.folder.cleanup()

    def add_mint(self, user_id=1):
        add_yarn(user_id, "Aquarelle", "Mint", "#8EC2B6", 800, 200,
                 "шерсть", 4, "3-4 мм", "3.5-4.5 мм")

    def test_new_user(self):
        self.assertEqual(storage.get_user(1), {"yarns": [], "favorites": [], "shopping": []})

    def test_add_and_read(self):
        self.add_mint()
        self.assertEqual(get_yarns(1)[0]["color"], "Mint")
        self.assertEqual(total_length(get_yarns(1)[0]), 1600)

    def test_update(self):
        self.add_mint()
        self.assertTrue(update_yarn(1, 0, 200, 4))
        self.assertEqual(total_length(get_yarns(1)[0]), 400)
        self.assertFalse(update_yarn(1, 1, 100, 2))

    def test_delete(self):
        self.add_mint()
        self.assertFalse(delete_yarn(1, 0))
        self.assertTrue(delete_yarn(1, 1))
        self.assertEqual(get_yarns(1), [])

    def test_separate_users(self):
        self.add_mint()
        self.assertEqual(get_yarns(2), [])
        self.assertEqual(len(get_yarns(1)), 1)

    def test_saved_records(self):
        item = {"text": "Мятный", "colors": ["#8EC2B6"]}
        self.assertTrue(add_saved(1, "favorites", item))
        self.assertFalse(add_saved(1, "favorites", item))
        self.assertTrue(add_saved(1, "shopping", item))
        self.assertEqual(get_saved(1, "favorites"), [item])
        self.assertTrue(delete_saved(1, "shopping", item))
        self.assertFalse(delete_saved(1, "shopping", item))
        self.assertEqual(get_saved(1, "shopping"), [])
        self.assertEqual(get_saved(2, "favorites"), [])


# Проверка расчётов и подбора изделий
class TestPatterns(unittest.TestCase):
    def test_totals(self):
        self.assertEqual(total_weight([merino, mohair]), 150)
        self.assertEqual(total_skeins([merino, mohair]), 4)
        self.assertEqual(total_length(merino), 400)
        self.assertEqual(total_length(mohair), 400)

    def test_empty_collection(self):
        self.assertEqual(find_patterns([], "спицы", "любой"), [])

    def test_group_by_thickness(self):
        self.assertIn([rose, mint], group_yarns([rose, mint, merino]))
        self.assertNotIn([rose, mint, merino], group_yarns([rose, mint, merino]))

    def test_single_strand(self):
        variants = single_strand([rose, mint, merino], pattern)
        self.assertEqual(variants[0]["available"], 700)

    def test_double_length(self):
        self.assertAlmostEqual(double_length(400, 800), 266.6666667)

    def test_two_different_yarns(self):
        variants = double_strand([merino, mohair], pattern)
        pair = next(v for v in variants if len(v["yarns"]) == 2)
        self.assertEqual(pair["available"], 400)
        self.assertAlmostEqual(pair["combined_length"], 266.6666667)

    def test_same_yarn_twice(self):
        variants = double_strand([merino], pattern)
        self.assertEqual(variants[0]["available"], 200)
        self.assertEqual(variants[0]["combined_length"], 200)

    def test_catalog_filter_and_shortage(self):
        results = find_patterns([rose], "спицы", "продвинутый", 1)
        self.assertTrue(results)
        self.assertEqual(results[0]["pattern"]["name"], "Свитер из остатков пряжи")
        self.assertEqual(results[0]["missing"], 800)
        self.assertEqual(results[0]["remaining"], 0)
        self.assertIn("800 м", pattern_shopping(results[0]))

    def test_shopping_two_strands(self):
        result = {"pattern": {"name": "Тест", "meters": 500},
                  "yarns": [merino, mohair], "strands": 2, "missing": 100}
        self.assertEqual(pattern_shopping(result).count("100 м"), 2)
        result["yarns"] = [merino]
        self.assertIn("600 м", pattern_shopping(result))


# Проверка цветовых сочетаний и изображений
class TestColors(unittest.TestCase):
    def test_rgb(self):
        self.assertEqual(hex_to_rgb("#C28E9A"), (194, 142, 154))

    def test_hls_roundtrip(self):
        self.assertEqual(hls_to_hex(*hex_to_hls("#C28E9A")), "#C28E9A")

    def test_hue_distance(self):
        self.assertEqual(hue_distance(350, 10), 20)

    def test_schemes(self):
        for scheme, count in [("Монохромное", 2), ("Аналоговое", 2),
                              ("Комплементарное", 1), ("Триада", 2), ("Нейтральное", 2)]:
            with self.subTest(scheme=scheme):
                self.assertEqual(len(generate_colors("#C28E9A", scheme)), count)
        self.assertEqual(generate_colors("#C28E9A", "Комплементарное"), ["#8EC2B6"])

    def test_gray(self):
        with self.assertRaises(ValueError):
            generate_colors("#808080", "Триада")

    def test_color_name(self):
        self.assertEqual(get_color_name("#8EC2B6"), "Мятный")
        self.assertEqual(get_color_name("#C28E9A"), "Пыльная роза")

    def test_palette_missing(self):
        palette = make_palette(rose, [rose], "Комплементарное")
        self.assertIsNone(palette[1]["yarn"])

    def test_palette_matching(self):
        palette = make_palette(rose, [rose, mint], "Комплементарное")
        self.assertEqual(palette[1]["yarn"], mint)

    def test_image(self):
        with palette_image([{"hex": "#8EC2B6"}]) as result:
            with Image.open(result) as image:
                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.size, (900, 340))
                self.assertEqual(image.getpixel((100, 100)), (142, 194, 182))


# Проверка поиска по локальным каталогам без интернета
class TestTutorials(unittest.TestCase):
    def test_unique_urls(self):
        tutorials = load_tutorials()
        urls = [item["url"] for item in tutorials]
        self.assertTrue(urls)
        self.assertEqual(len(urls), len(set(urls)))

    def test_search_categories(self):
        for query in ["чепчик спицами", "шарф спицами", "косынка крючком", "капор спицами"]:
            with self.subTest(query=query):
                self.assertTrue(find_tutorials(query))
                self.assertLessEqual(len(find_tutorials(query)), 5)

    def test_english_synonyms(self):
        self.assertTrue(find_tutorials("bonnet knitting"))

    def test_no_match(self):
        self.assertEqual(find_tutorials("абракадабра987654"), [])

    def test_search_links(self):
        links = search_links("свитер спицами")
        self.assertEqual(set(links), {"YouTube", "VK Видео", "Rutube"})
        self.assertIn("%20", links["YouTube"])


if __name__ == "__main__":
    unittest.main()
