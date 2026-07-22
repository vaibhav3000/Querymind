from elasticsearch import Elasticsearch, helpers
import os
from dotenv import load_dotenv   # ← ADD THIS

from datetime import datetime, timedelta
import random
load_dotenv()
# === YOUR CREDENTIALS ===
ELASTIC_URL = os.getenv("ELASTIC_URL").rstrip('/')          # e.g. https://your-project.es.us-central1.gcp.elastic-cloud.com
ELASTIC_API_KEY = os.getenv("ELASTIC_API_KEY")
if not ELASTIC_URL or not ELASTIC_API_KEY:
    raise ValueError("❌ Set ELASTIC_URL and ELASTIC_API_KEY in .env")

print("Trying to connect to:", ELASTIC_URL)
es = Elasticsearch(
    hosts=[ELASTIC_URL],           # ← THIS WAS THE MISSING PART
    api_key=ELASTIC_API_KEY,
     request_timeout=60,
         verify_certs=True




)
print("Ping:", es.ping())
try:
    print(es.info())
except Exception as e:
    print("INFO FAILED:", e)
# 1. Create indices with mappings
indices = ["orders_index", "reviews_index", "products_index"]

for idx in indices:
    if not es.indices.exists(index=idx):
        mapping = {
            "mappings": {
                "properties": {
                    "@timestamp": {"type": "date"},
                    "date": {"type": "date"},
                    "total_price": {"type": "float"},
                    "rating": {"type": "float"},
                    "country": {"type": "keyword"},
                    "product_name": {"type": "keyword"},
                    "customer_id": {"type": "keyword"},
                    "quantity": {"type": "integer"},
                    "category": {"type": "keyword"}
                }
            }
        }
        es.indices.create(index=idx, body=mapping)
        print(f"Created {idx}")

# 2. Ingest sample data - 20 rows
base_time = datetime(2026, 6, 11, 2, 30)  # Using your current IST time as base

orders_data = [
    {"@timestamp": (base_time - timedelta(days=1)).isoformat(), "date": "2026-06-10", "product_name": "SuperNova Wireless Headphones", "total_price": 95000.50, "country": "US", "customer_id": "C1001", "quantity": 1, "category": "Electronics"},
    {"@timestamp": (base_time - timedelta(days=2)).isoformat(), "date": "2026-06-09", "product_name": "EcoBrew Coffee Maker", "total_price": 12499.00, "country": "IN", "customer_id": "C1002", "quantity": 2, "category": "Appliances"},
    {"@timestamp": (base_time - timedelta(days=3)).isoformat(), "date": "2026-06-08", "product_name": "UltraFit Smartwatch Gen 5", "total_price": 22999.99, "country": "UK", "customer_id": "C1003", "quantity": 1, "category": "Electronics"},
    {"@timestamp": (base_time - timedelta(days=5)).isoformat(), "date": "2026-06-06", "product_name": "CloudStep Running Shoes", "total_price": 8999.00, "country": "IN", "customer_id": "C1004", "quantity": 1, "category": "Footwear"},
    {"@timestamp": (base_time - timedelta(days=7)).isoformat(), "date": "2026-06-04", "product_name": "ZenPad Pro 12.9 Tablet", "total_price": 112500.00, "country": "US", "customer_id": "C1005", "quantity": 1, "category": "Electronics"},
    {"@timestamp": (base_time - timedelta(days=8)).isoformat(), "date": "2026-06-03", "product_name": "AeroDesk Standing Desk", "total_price": 45999.00, "country": "CA", "customer_id": "C1006", "quantity": 1, "category": "Furniture"},
    {"@timestamp": (base_time - timedelta(days=10)).isoformat(), "date": "2026-06-01", "product_name": "Lumen 4K Projector", "total_price": 67999.00, "country": "DE", "customer_id": "C1007", "quantity": 1, "category": "Electronics"},
    {"@timestamp": (base_time - timedelta(days=12)).isoformat(), "date": "2026-05-30", "product_name": "PureAir HEPA Purifier", "total_price": 18999.00, "country": "IN", "customer_id": "C1008", "quantity": 1, "category": "Appliances"},
    {"@timestamp": (base_time - timedelta(days=14)).isoformat(), "date": "2026-05-28", "product_name": "Titan Gaming Laptop 16", "total_price": 175000.00, "country": "US", "customer_id": "C1009", "quantity": 1, "category": "Electronics"},
    {"@timestamp": (base_time - timedelta(days=15)).isoformat(), "date": "2026-05-27", "product_name": "SilkTouch Bamboo Sheets", "total_price": 5499.00, "country": "UK", "customer_id": "C1010", "quantity": 2, "category": "Home"},
    {"@timestamp": (base_time - timedelta(days=18)).isoformat(), "date": "2026-05-24", "product_name": "NovaBeats Earbuds Pro", "total_price": 16999.00, "country": "IN", "customer_id": "C1011", "quantity": 1, "category": "Electronics"},
    {"@timestamp": (base_time - timedelta(days=20)).isoformat(), "date": "2026-05-22", "product_name": "ChefMaster Knife Set", "total_price": 7999.00, "country": "AU", "customer_id": "C1012", "quantity": 1, "category": "Kitchen"},
    {"@timestamp": (base_time - timedelta(days=22)).isoformat(), "date": "2026-05-20", "product_name": "VoltCycle E-Bike X1", "total_price": 89500.00, "country": "DE", "customer_id": "C1013", "quantity": 1, "category": "Sports"},
    {"@timestamp": (base_time - timedelta(days=25)).isoformat(), "date": "2026-05-17", "product_name": "GlowSkin LED Face Mask", "total_price": 14499.00, "country": "US", "customer_id": "C1014", "quantity": 1, "category": "Beauty"},
    {"@timestamp": (base_time - timedelta(days=28)).isoformat(), "date": "2026-05-14", "product_name": "FlexiMount Monitor Arm", "total_price": 6999.00, "country": "CA", "customer_id": "C1015", "quantity": 2, "category": "Furniture"},
    {"@timestamp": (base_time - timedelta(days=30)).isoformat(), "date": "2026-05-12", "product_name": "PowerCore 20000mAh Bank", "total_price": 3499.00, "country": "IN", "customer_id": "C1016", "quantity": 3, "category": "Electronics"},
    {"@timestamp": (base_time - timedelta(days=35)).isoformat(), "date": "2026-05-07", "product_name": "ThermoBrew Insulated Bottle", "total_price": 1999.00, "country": "UK", "customer_id": "C1017", "quantity": 4, "category": "Kitchen"},
    {"@timestamp": (base_time - timedelta(days=40)).isoformat(), "date": "2026-05-02", "product_name": "SoundSphere Bluetooth Speaker", "total_price": 11500.00, "country": "US", "customer_id": "C1018", "quantity": 1, "category": "Electronics"},
    {"@timestamp": (base_time - timedelta(days=45)).isoformat(), "date": "2026-04-27", "product_name": "ErgoChair Mesh Pro", "total_price": 28999.00, "country": "IN", "customer_id": "C1019", "quantity": 1, "category": "Furniture"},
    {"@timestamp": (base_time - timedelta(days=50)).isoformat(), "date": "2026-04-22", "product_name": "NimbleDrone 4K Combo", "total_price": 64999.00, "country": "DE", "customer_id": "C1020", "quantity": 1, "category": "Electronics"},
]

helpers.bulk(es, [{"_index": "orders_index", "_source": doc} for doc in orders_data])

print(f"Ingested {len(orders_data)} orders into orders_index")
print(es.options(ignore_status=[404]).perform_request(
    "GET",
    "/_cluster/health"
))

print(es.options(ignore_status=[404]).perform_request(
    "GET",
    "/_cat/indices?v"
))
#