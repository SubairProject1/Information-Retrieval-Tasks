import unittest

from ir_exercise.test.utils import send_request


def make_test_class(class_name, query, expected_results):
    """
    Dynamically create a unittest.TestCase subclass for a given query and expected results.
    """
    top_k = 3 if len(expected_results) <= 2 else 5

    def setUp(self):
        self.text = query
        self.gold = expected_results
        self.top_k = top_k

    def test_top_k(self):
        docs = send_request(self.text, self.top_k)
        for gold_doc in self.gold:
            self.assertIn(
                gold_doc, docs,
                f"'{gold_doc}' not found in top {self.top_k} for query '{self.text}'"
            )

    return type(class_name, (unittest.TestCase,), {
        'setUp': setUp,
        f'test_top_{top_k}': test_top_k,
    })


# Milestone 1 queries
milestone_1 = [
    {
        "query":  "animated superhero family in red suits",
        "expected_result": ["The Incredibles", "Incredibles 2"]
    },
    {
        "query": "Moran Sprlock fast food documentary",
        "expected_result": ["Super Size Me", "Super Size Me 2: Holy Chicken!"]
    },
    {
        "query": "mamm greek island musical",
        "expected_result": ["Mamma Mia! (film)","Mamma Mia! Here We Go Again"]
    },
    {
        "query": "2019 psychological thriller with Joaquin Phoenix",
        "expected_result": ["Joker (2019 film)"]
    },
    {
        "query": "thieves entering dreams dreaming",
        "expected_result": ["Inception"]
    }
]


# Dynamically create test classes for milestone 1
for i, item in enumerate(milestone_1, start=1):
    globals()[f"Milestone1Test_{i}"] = make_test_class(
        f"Milestone1Test_{i}",
        item["query"],
        item["expected_result"]
    )


if __name__ == "__main__":
    unittest.main()
