import json
from argparse import ArgumentParser

from elasticsearch import Elasticsearch
from flask import Flask, request

from ir_exercise import logger
from ir_exercise.constants import INDEX_NAME

HOST = "0.0.0.0"
PORT = 6000
app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

TEXT = "text"
SIZE = "size"
DOCS = "documents"
SEARCH_INDEX = INDEX_NAME


def create_query(query_str: str):
    # Todo:
    #  Make your query better by discovering search features, e.g.:
    #  - differences between 'should' and 'must'
    #  - boosting fields
    #  - ...
    #  More details
    #  - https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-bool-query.html
    #  - https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-boosting-query.html
    q = query_str
    q_l = q.lower()
    tokens = [t for t in q_l.split() if t.strip()]
    acronym_tokens = [t for t in tokens if t.isalpha() and t.upper() == t and 2 <= len(t) <= 6]
    year_tokens = [t for t in q_l.split() if t.isdigit() and len(t) == 4]
    should_clauses = []

    # minimum_should_match logic
    if len(tokens) <= 2:
        minimum_match_val = "100%"
    elif len(tokens) <= 5:
        minimum_match_val = "75%"
    else:
        minimum_match_val = "50%"

    genres = [
        "documentary", "comedy", "romance", "thriller", "drama", "action", "animated", "family", 
        "musical", "psychological", "science fiction", "biography", "biographical", "crime", "horror", 
        "adventure", "fantasy", "mystery", "historical", "war", "western", "superhero", "sports", "noir", 
        "teen", "political"
    ]

    # main multi_match
    should_clauses.append({
        "multi_match": {
            "query": q,
            "fields": [
                "title^3", "summary^11", "plot^7", "text^1",
                "cast^2", "links^5", "backlinks^4",
            ],
            "type": "most_fields",
            "fuzziness": "AUTO",
            "operator": "or",
            "minimum_should_match": minimum_match_val,
        }
    })

    # phrase match
    should_clauses.append({
        "multi_match": {
            "query": query_str,
            "fields": ["title^3", "summary^4", "plot^3"],
            "type": "phrase",
            "slop": 2,
        }
    })

    # phrase prefix
    should_clauses.append({
        "multi_match": {
            "query": query_str,
            "fields": ["title"],
            "type": "phrase_prefix",
            "boost": 20,
        }
    })

    # year boosting
    for year in year_tokens:
        should_clauses.append({
            "constant_score": {
                "filter": {"term": {"release_year": int(year)}},
                "boost": 150.0,
            }
        })

    # genre boosting
    should_clauses.extend([
        {
            "multi_match": {
                "query": genre,
                "type": "best_fields",
                "fields": ["summary^4", "plot^4", "page^0.5"],
                "operator": "or"
            }
        }
        for genre in genres if genre in q_l
    ])

    # acronym boosting
    should_clauses.extend([
        {
            "multi_match": {
                "query": token.lower(),
                "fields": ["summary^6", "plot^5", "links^5", "backlinks^3", "text^3"],
                "type": "best_fields",
            }
        }
        for token in acronym_tokens
    ])

    return {
        "function_score": {
            "query": {
                "bool": {
                    "should": should_clauses,
                    "minimum_should_match": 1
                }
            },
            "functions": [
                {
                    "field_value_factor": {
                        "field": "links_count",
                        "modifier": "log1p",
                        "factor": 0.1
                    }
                },
                {
                    "field_value_factor": {
                        "field": "backlinks_count",
                        "modifier": "log1p",
                        "factor": 0.1
                    }
                }
            ],
            "score_mode": "sum",
            "boost_mode": "sum"
        }
    }



class Searcher:
    def __init__(self):
        self.es_client = Elasticsearch(
            ["http://localhost:9200"],
        )
        self.default_size = 10

    def search(self, query_str: str, size: int = None):
        response = {DOCS: []}
        query = create_query(query_str)
        logger.info(f"Executing query:\n{json.dumps(query, indent=2)}\non index {SEARCH_INDEX}")
        result = self.es_client.search(index=SEARCH_INDEX, query=query)
        if size is None:
            size = self.default_size
        response[DOCS] = result["hits"]["hits"][:size]
        logger.info(
            f"Retrieving first {size} hits:\n{json.dumps([doc['_id'] for doc in response[DOCS]], indent=2)}"
        )
        return response


@app.route("/ir-search-service", methods=["GET"])
def search():
    data = request.json
    searcher = Searcher()
    size = data[SIZE] if SIZE in data else None
    return searcher.search(query_str=data[TEXT], size=size)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument(
        "-i",
        "--index",
        default=INDEX_NAME,
        help=f"Name of the index. If left empty it defaults to '{INDEX_NAME}'.",
    )
    args = parser.parse_args()
    SEARCH_INDEX = args.index
    logger.info(f"Index is set to {SEARCH_INDEX}")
    app.run(debug=True, host=HOST, port=PORT)
