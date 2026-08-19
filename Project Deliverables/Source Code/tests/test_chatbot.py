"""
ApBot - automated test suite.

Run with:
    python -m unittest discover -s tests -v
or:
    pytest tests/ -v

Covers the NLU engine, the trained model + REST API turn logic,
the product catalogue search, order-id extraction and conversation context.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np

from chatbot_engine import (
    bag_of_words,
    build_training_data,
    build_vocabulary,
    clean_text,
    extract_budget,
    extract_order_id,
    load_intents,
    load_products,
    product_lookup,
    tokenize_sentence,
)


class TestTextPreprocessing(unittest.TestCase):
    def test_clean_text(self):
        self.assertEqual(clean_text("  Hello, WORLD!!  "), "hello world")

    def test_tokenize_sentence(self):
        tokens = tokenize_sentence("The cats are running")
                                                  
        self.assertIn("cat", tokens)
        self.assertIn("running", tokens)
        self.assertNotIn("The", tokens)

    def test_bag_of_words_shape(self):
        words = ["hello", "world", "shop", "order"]
        bag = bag_of_words("hello shop", words)
        self.assertEqual(bag.shape, (4,))
        self.assertEqual(bag.tolist(), [1.0, 0.0, 1.0, 0.0])


class TestDataLoaders(unittest.TestCase):
    def test_intents_loaded(self):
        intents = load_intents()
        self.assertGreaterEqual(len(intents), 30)
        tags = [i["tag"] for i in intents]
        self.assertIn("greeting", tags)
        self.assertIn("track_order", tags)
        self.assertIn("recommend_product", tags)
                                                 
        for intent in intents:
            self.assertTrue(intent["patterns"], intent["tag"])
            self.assertTrue(intent["responses"], intent["tag"])

    def test_products_loaded(self):
        products = load_products()
        self.assertGreaterEqual(len(products), 10)
        for p in products:
            self.assertTrue(p["price"] > 0)
            self.assertIn("category", p)

    def test_vocabulary_build(self):
        intents = load_intents()
        words, classes, documents = build_vocabulary(intents)
        self.assertTrue(len(words) > 200)
        self.assertTrue(len(classes) >= 30)
        self.assertTrue(len(documents) > 300)

    def test_training_arrays(self):
        intents = load_intents()
        words, classes, _ = build_vocabulary(intents)
        X, y = build_training_data(intents, words, classes)
        self.assertEqual(X.shape[0], y.shape[0])
        self.assertEqual(X.shape[1], len(words))
        self.assertEqual(y.shape[1], len(classes))
        self.assertTrue((np.sum(y, axis=1) == 1).all())                  


class TestProductSearch(unittest.TestCase):
    def setUp(self):
        self.products = load_products()

    def test_budget_filter(self):
        self.assertAlmostEqual(extract_budget("recommend a laptop under 1000"), 1000.0)
        self.assertAlmostEqual(extract_budget("below $500 please"), 500.0)
        self.assertAlmostEqual(extract_budget("around 800"), 800.0)
        self.assertIsNone(extract_budget("tell me about laptops"))

    def test_laptop_search(self):
        results = product_lookup("recommend a laptop", self.products)
        self.assertTrue(results)
        self.assertTrue(all("laptop" in p["category"] or p["category"] == "laptop"
                            for p in results))

    def test_budget_relaxation(self):
                                                                                
        results = product_lookup("laptop under 1000", self.products)
        self.assertTrue(results)
        self.assertTrue(any("laptop" in p["category"] for p in results))

    def test_phone_within_budget(self):
        results = product_lookup("best phone under 1000", self.products)
        self.assertTrue(results)
        self.assertTrue(all(p["price"] <= 1000 for p in results))

    def test_airpods_search(self):
        results = product_lookup("price of airpods", self.products)
        self.assertTrue(results)
        self.assertTrue(any("AirPods" in p["name"] for p in results))


class TestOrderId(unittest.TestCase):
    def test_extraction(self):
        self.assertEqual(extract_order_id("my order APB-849120 please"), "APB-849120")
        self.assertEqual(extract_order_id("APB 123456"), "APB-123456")
        self.assertIsNone(extract_order_id("no order here"))


class TestModelAndAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import api
        cls.api = api
        cls.words = api.WORDS
        cls.classes = api.CLASSES
        cls.model = api.MODEL

    def test_model_predicts_known_intents(self):
        expectations = {
            "hi there": "greeting",
            "track my order": "track_order",
            "any discounts": "offers_deals",
            "what is the shipping cost": "shipping_cost",
            "i want a refund": "refund",
        }
        for message, expected in expectations.items():
            bow = bag_of_words(message, self.words)
            tag, prob, _ = self.model.predict_label(bow, self.classes)
            self.assertEqual(tag, expected, f"'{message}' predicted {tag}")
            self.assertGreater(prob, 0.5)

    def test_respond_greeting(self):
        r = self.api.respond("hello there", "unit-greeting")
        self.assertEqual(r["intent"], "greeting")
        self.assertTrue(r["response"])
        self.assertFalse(r["fallback"])

    def test_respond_fallback(self):
        r = self.api.respond("qwzxnm asdfjkl", "unit-fallback")
        self.assertTrue(r["fallback"])
        self.assertTrue(r["response"])

    def test_track_order_flow_with_context(self):
        sid = "unit-track"
        r1 = self.api.respond("where is my order", sid)
        self.assertEqual(r1["intent"], "track_order")
        self.assertEqual(r1["context"], "track_order")
        r2 = self.api.respond("APB-849120", sid)
        self.assertEqual(r2["intent"], "track_order_id")
        self.assertIn("APB-849120", r2["response"])

    def test_recommend_returns_products(self):
        r = self.api.respond("recommend headphones", "unit-rec")
        self.assertEqual(r["intent"], "recommend_product")
        self.assertTrue(r["products"])

    def test_confidence_healthy(self):
        r = self.api.respond("thanks a lot", "unit-thanks")
        self.assertGreater(r["confidence"], 0.6)

    def test_slang_normalization(self):
        self.assertEqual(self.api.respond("plz giv me a refnd", "unit-slang")["intent"], "refund")
        self.assertEqual(self.api.respond("thx a lot", "unit-slang")["intent"], "thanks")
        self.assertEqual(self.api.respond("ty so much", "unit-slang")["intent"], "thanks")
        self.assertEqual(self.api.respond("r u open now", "unit-slang")["intent"], "store_hours")

    def test_concatenated_words(self):
        self.assertEqual(self.api.respond("trackmyorder", "unit-concat")["intent"], "track_order")
        self.assertEqual(self.api.respond("orderstatus", "unit-concat")["intent"], "track_order")
        self.assertEqual(self.api.respond("buyalaptop", "unit-concat")["intent"], "recommend_product")
        self.assertEqual(self.api.respond("anydiscounts", "unit-concat")["intent"], "offers_deals")

    def test_product_budget_and_search(self):
        r = self.api.respond("recommend headphones under 300", "unit-budget")
        self.assertEqual(r["intent"], "recommend_product")
        self.assertTrue(r["products"])
        self.assertTrue(all(p["price"] <= 300 for p in r["products"]))

    def test_off_topic_goes_to_fallback(self):
        r = self.api.respond("llama banana spaceship", "unit-offtopic")
        self.assertTrue(r["fallback"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


