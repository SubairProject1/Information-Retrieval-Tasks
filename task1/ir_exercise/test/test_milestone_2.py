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


# Milestone 2 queries
milestone_2 = [
    {
        "query":  "Cafe Society",
        "expected_result":  ["Café Society (2016 film)"]
    },
    {
        "query": "sixth beethoven family comedy",
        "expected_result": ["Beethoven's Big Break"]
    },
    {
        "query": "Dr do little vet",
        "expected_result": [
            "Dr. Dolittle 2",
            "Dr. Dolittle: Tail to the Chief",
            "Dr. Dolittle: Million Dollar Mutts",
            "Dolittle (film)"
        ]
    },
    {
        "query": "documentary about women in STEM",
        "expected_result": ["Picture a Scientist"]
    },
    {
        "query": "2014 american coming-of-age romance based on a novel",
        "expected_result": ["The Fault in Our Stars (film)"]
    }
]

for i, item in enumerate(milestone_2, start=1):
    globals()[f"Milestone2Test_{i}"] = make_test_class(
        f"Milestone2Test_{i}",
        item["query"],
        item["expected_result"]
    )


if __name__ == "__main__":
    unittest.main()
