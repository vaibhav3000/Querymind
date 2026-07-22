import requests
import time
import json

QUERIES = [
    "Show revenue by country",
    "Which category generated the most revenue?",
    "What are the top selling products?",
    "Average order value by country",
    "Show electronics revenue",
    "Top customers by spending",
    "Revenue trend over time",
    "Products with highest quantity sold",
    "Which country purchased the most?",
    "Show furniture sales"
]

def run_tests():
    url = "http://127.0.0.1:8000/query"
    
    print("🚀 Starting QueryMind Sequential Benchmark Test...\n" + "="*50)
    
    for i, q in enumerate(QUERIES, 1):
        print(f"\n[{i}/{len(QUERIES)}] Query: '{q}'")
        
        try:
            response = requests.post(
                url,
                json={"query": q, "include_raw": False},
                timeout=120
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Extract insights
                audit = data.get("audit_log", {})
                esql = audit.get("esql_generated", "N/A")
                insight = data.get("insight", {})
                title = insight.get("title", "No Insight Title")
                interpretation = insight.get("interpretation", "No interpretation generated")
                
                print(f"✅ SUCCESS")
                print(f"ES|QL: {esql}")
                print(f"Insight Title: {title}")
                print(f"Interpretation: {interpretation}")
                
                # Check if it hit the reasoning fallback
                if "unavailable" in interpretation.lower() or "summary only" in interpretation.lower():
                    print("⚠️ WARNING: Hit reasoning agent fallback!")
                    
            else:
                print(f"❌ FAILED (HTTP {response.status_code}): {response.text}")
                
        except Exception as e:
            print(f"❌ ERROR: {str(e)}")
            
        if i < len(QUERIES):
            print("Sleeping for 20 seconds to respect rate limits...")
            time.sleep(20)

if __name__ == "__main__":
    run_tests()
