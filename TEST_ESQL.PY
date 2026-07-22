from elasticsearch import Elasticsearch
import os
from dotenv import load_dotenv

load_dotenv()

es = Elasticsearch(
    os.getenv("ELASTIC_URL"),
    api_key=os.getenv("ELASTIC_API_KEY")
)

resp = es.esql.query(
    query="""
    FROM orders_index
    | STATS revenue = SUM(total_price) BY category
    | SORT revenue DESC
    """
)

print(resp)

