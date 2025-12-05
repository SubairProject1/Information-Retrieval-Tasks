import json
from argparse import ArgumentParser
from typing import Callable, Generator

from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from ir_exercise import logger
from ir_exercise.constants import INDEX_NAME, DATA_PATH


class Indexer:
    def __init__(self):
        self.es_client = Elasticsearch(
            ["http://localhost:9200"],
        )
        self.es_client.ping()

    def _create_mappings(self):

        # Todo:
        #  Improve mapping by defining separate analyzers for separate fields
        #  See an example mapping provided for the title field, with a keyword analyzer
        #  More details:
        #  - https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping.html

        custom_mapping = {
            "type": "text",
            "analyzer": "custom_analyzer",
        }

        properties = {
             "title": {
                "type": "text",
                "analyzer": "custom_analyzer",
                "fields": {
                    "keyword": {
                        "type": "keyword",
                    }
                },
            },
            "cast": custom_mapping,
            "page": custom_mapping,
            "summary": custom_mapping,
            "plot": custom_mapping,
            "release_year": { "type": "integer" },
            "links": custom_mapping,
            "backlinks": custom_mapping,
            "links_count": { "type": "integer" },
            "backlinks_count": { "type": "integer" }
        }

        return {"properties": properties}

    def _create_settings(self):

        # Todo:
        #  Define your own tokenizers, filters and analyzers here
        #  More details:
        #   - https://www.elastic.co/guide/en/elasticsearch/reference/current/analysis-tokenizers.html
        #   - https://www.elastic.co/guide/en/elasticsearch/reference/current/analysis-tokenfilters.html
        #   - https://www.elastic.co/guide/en/elasticsearch/reference/current/analysis-analyzers.html

        settings = {
            "index": {
                "similarity": {
                    "default": {
                        "type": "BM25",
                        "b": 0.75,
                        "k1": 1.05
                    }
                }
            },
            "analysis": {
                "analyzer": {
                    "custom_analyzer": {
                        "type": "custom",
                        "tokenizer": "standard",
                        "filter": [
                            "lowercase",
                            "asciifolding",
                            "apostrophe",
                            "stopwords_remover",
                            "stemmer",
                            "synonyms"
                        ]
                    }
                },
                "filter": {
                    "stopwords_remover": {
                        "type": "stop",
                        "stopwords": "_english_"
                    },
                    "stemmer": {
                        "type": "stemmer",
                        "language": "english"
                    },
                    "synonyms": {
                        "type": "synonym",
                        "synonyms": [
                            "ii, 2, two, second",
                            "iii, 3, three, third",
                            "iv, 4, four, fourth",
                            "v, 5, five, fifth"
                        ]
                    }
                }
            }
        }

        return settings

    def create_index(self, index_name: str, recreate: bool = False) -> None:
        if self.es_client.indices.exists(index=index_name):
            if recreate:
                logger.info("Index will be deleted and recreated.")
                self.es_client.indices.delete(index=index_name)
            else:
                logger.info("Index already exists nothing to be done.")
                return
        mappings = self._create_mappings()
        settings = self._create_settings()
        logger.info(
            f"Creating index {index_name} with the following settings:\n{json.dumps(settings, indent=2)}\n"
            f"and with following mapping:{json.dumps(mappings, indent=2)}"
        )
        self.es_client.indices.create(index=index_name, mappings=mappings, settings=settings)

    def populate_index(
            self, index_name: str, data_path: str, generate: Callable[[str, str], Generator]
    ) -> None:
        logger.info(f"Populating index {index_name}...")
        bulk(self.es_client, generate(index_name, data_path), refresh=True)
        result = self.es_client.search(index=index_name, query={"match_all": {}}, scroll="1m")
        nr_docs = result["hits"]["total"]["value"]
        logger.info(f"Index populated with {nr_docs} documents.")


def generate_data(index_name: str, data_path: str):
    logger.info(f"Loading data from {data_path}.")
    with open(data_path) as f:
        lines = f.readlines()
    logger.info(f"Start indexing {len(lines)} number of docs from {data_path}.")
    for i, line in enumerate(lines):
        doc = json.loads(line)
        if i > 0 and i % 1000 == 0:
            logger.info(f"Generated {i} number of documents.")

        # Todo:
        #  Include more fields if necessary, e.g.:
        #   - fields that already exist in the data
        #   - complete new fields that you come up with, e.g. a separate field with partial data

        title = doc["title"]
        cast = doc["cast"]
        page = doc["text"]
        links = doc["links"]
        backlinks = doc["backlinks"]

        char_count = len(page)
        word_count = len(page.split())
        links_count = len(links)
        backlinks_count = len(backlinks)

        release_year = 0

        # Scan page for first valid 4-digit year (often written in brackets in the title))
        for i in range(len(title) - 5):
            if title[i] == "(" and title[i+1:i+5].isdigit():
                year = int(title[i+1:i+5])
                if 2000 <= year <= 2025:
                    release_year = year
                    break

        # If not found in title, scan page for first valid 4-digit year
        if release_year == 0:
            digits = ""
            for ch in page:
                if ch.isdigit():
                    digits += ch
                    if len(digits) == 4:
                        year = int(digits)
                        if 2000 <= year <= 2025:
                            release_year = year
                            break
                        digits = digits[1:]
                else:
                    digits = ""
        
        yield {
            "title": title,
            "cast": cast,
            "page": page,
            "summary": doc["summary"],
            "plot": doc["plot"],
            "release_year": release_year,
            "links": links,
            "backlinks": backlinks,
            #"char_count": char_count,
            #"word_count": word_count,
            "links_count": links_count,
            "backlinks_count": backlinks_count,
            "_index": index_name,
            "_id": title,
        }

def get_args():
    parser = ArgumentParser()
    parser.add_argument(
        "-r",
        "--recreate",
        action="store_true",
        help="If set, already existing index will be deleted and recreated. "
             "If not set, the index will be kept and documents with the same id will be overwritten.",
    )
    parser.add_argument(
        "-i",
        "--index",
        default=INDEX_NAME,
        help=f"Name of the index. If left empty it defaults to '{INDEX_NAME}.",
    )
    parser.add_argument(
        "-d",
        "--data-path",
        default=DATA_PATH,
        help=f"Path to the data. If left empty it defaults to '{DATA_PATH}.",
    )
    return parser.parse_args()


def main():
    args = get_args()
    indexer = Indexer()
    indexer.create_index(args.index, recreate=args.recreate)
    indexer.populate_index(args.index, args.data_path, generate_data)


if __name__ == "__main__":
    main()
