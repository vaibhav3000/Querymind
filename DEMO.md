# QueryMind — 2-Minute Hackathon Presentation Runbook

This script guides you through demonstrating the QueryMind dashboard to hackathon judges or stakeholders in exactly 2 minutes.

---

## Preparation (Before the presentation)
1. Ensure your `.env` has `MOCK_MODE=true` set (enables the offline Sandbox Demo Dataset).
2. Start the local server:
   ```bash
   uvicorn main:app --port 8000
   ```
3. Open `http://127.0.0.1:8000/` in your browser. Keep the input box clear.

---

## ⏱️ Presentation Script (0:00 - 2:00)

### **Part 1: The Elevator Pitch (0:00 - 0:30)**
* **Speaker:** "Hello judges! Today, we are presenting **QueryMind** — a 4-layer agentic intelligence pipeline that bridges the gap between natural language business questions and Elasticsearch data insights. Translating human questions to complex database queries usually suffers from column hallucination and silent semantic errors. QueryMind solves this by utilizing Google Gemini for translation and reasoning, combined with direct ES|QL validation."

### **Part 2: Running a Query (0:30 - 1:00)**
* **Speaker:** "Let's see it in action. I'm going to ask: *'Which products have declining reviews in EU Q1?'*"
* **Action:** Click the first example button: **"Which products have declining reviews in EU Q1?"**. Then click **"Execute Query"**.
* **Speaker:** "Immediately, you see our glassmorphic loading screen. Behind the scenes, the first layer is parsing intent and linking terms to our pre-cached schema. The second layer runs the query on our dataset. The third layer analyzes results to flag trends, and the fourth compiles the visualization."

### **Part 3: Exploring the Insights (1:00 - 1:30)**
* **Speaker:** "And here are the results! The query executed in **50ms** and returned **5 rows** from our index.
  Our reasoning agent generated the **Product Review Analysis**:
  - It correctly flags **SuperNova Wireless Headphones** with the lowest average rating of **2.1/5** in Germany.
  - It highlights that the **AeroDesk Ergonomic Mouse** is performing best with **3.2/5** in the Netherlands.
  On the right, Chart.js automatically generated a beautiful, responsive bar chart showing the comparison."

### **Part 4: Under the Hood & Resilience (1:30 - 2:00)**
* **Speaker:** "If we expand the **Raw JSON Pipeline Response** card at the bottom, we can audit exactly what happened.
  - You can see the precise ES|QL query that was drafted: `FROM reviews_index | WHERE rating < 3.5 | LIMIT 10`.
  - Notice the **Schema Mappings**: the translation agent correctly mapped the word *'reviews'* to the column `rating`, and *'EU'* to `country` without hallucinating columns that don't exist.
  Currently, we are running in **Demo Dataset Mode**, which is an offline sandbox ideal for testing and deployments. Toggle MOCK_MODE off in `.env` to connect live to Elasticsearch 9.2+ clusters.
  Thank you, and we are open for questions!"
