import sys
from fastapi.testclient import TestClient
from main import app

# Define queries to test
QUERIES = [
    "Which products have declining reviews in EU Q1?",
    "Top 10 products by revenue last month",
    "Average order value by country",
    "Products with less than 3 star rating in Germany",
    "Most reviewed products in APAC this quarter"
]

def run_tests():
    print("Starting pipeline test...")
    success_count = 0
    failure_count = 0
    
    with TestClient(app) as client:
        for query in QUERIES:
            print(f"\n--- Testing Query: '{query}' ---")
            try:
                # Post request to /query endpoint with include_raw=True to inspect row count
                response = client.post("/query", json={"query": query, "include_raw": True})
                if response.status_code == 200:
                    data = response.json()
                    status = data.get("status")
                    insight = data.get("insight") or {}
                    title = insight.get("title", "N/A")
                    confidence = insight.get("confidence", 0)
                    row_count = len(data.get("raw_results", []))
                    
                    print(f"status: {status}")
                    print(f"row count: {row_count}")
                    print(f"insight title: {title}")
                    print(f"confidence: {confidence}")
                    success_count += 1
                else:
                    print(f"HTTP Error: {response.status_code}")
                    print(response.text)
                    failure_count += 1
            except Exception as e:
                print(f"Error during query execution: {e}")
                failure_count += 1

    print("\n==================================")
    print("        TEST SUMMARY")
    print("==================================")
    print(f"Total Queries Tested: {len(QUERIES)}")
    print(f"Successful Queries:   {success_count}")
    print(f"Failed Queries:       {failure_count}")
    print("==================================")

if __name__ == "__main__":
    run_tests()
