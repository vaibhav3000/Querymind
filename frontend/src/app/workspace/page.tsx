"use client";

import React, { Suspense, useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AnimatePresence, motion } from "motion/react";

type AnalysisProfile = {
  title: string;
  dataset: string;
  rows: string;
  freshness: string;
  confidence: string;
  latency: string;
  answer: string;
  summary: string[];
  evidence: string;
  esql: string;
  sources: string[];
};

const suggestions = [
  { q: "Revenue by region", desc: "Find regional movement and variance" },
  { q: "Customer Churn", desc: "Surface retention risk factors" },
  { q: "Declining reviews in EU", desc: "Verify sentiment and product issues" },
  { q: "Low inventory products", desc: "Inspect stock risk by warehouse" },
];

function getAnalysisProfile(query: string): AnalysisProfile {
  const lowerQ = query.toLowerCase();

  if (lowerQ.includes("declining") || lowerQ.includes("reviews")) {
    return {
      title: "Declining ratings in EU",
      dataset: "reviews_eu",
      rows: "1,248",
      freshness: "Q1 2025",
      confidence: "92%",
      latency: "14ms",
      answer:
        "12 products showed a significant EU ratings decline in Q1 2025. The drop is concentrated in electronics, with Germany and France accounting for the largest negative movement.",
      summary: [
        "Average rating declined by 0.42 points compared with the previous quarter.",
        "Electronics contributed 68% of the negative review movement.",
        "Germany and France are the two markets requiring immediate review.",
      ],
      evidence:
        "The answer was validated against review records grouped by product, category, market, and quarter.",
      esql:
        'FROM reviews_eu\n| WHERE timestamp >= "2025-01-01" AND timestamp <= "2025-03-31"\n| STATS avg_rating = AVG(rating), review_count = COUNT(*) BY product_id, category, region\n| SORT avg_rating ASC\n| LIMIT 100',
      sources: ["reviews_eu", "product_catalog", "region_reference"],
    };
  }

  if (lowerQ.includes("revenue") || lowerQ.includes("sales") || lowerQ.includes("region")) {
    return {
      title: "Revenue by region",
      dataset: "sales-prod",
      rows: "48K",
      freshness: "Real-Time",
      confidence: "98%",
      latency: "12ms",
      answer:
        "EMEA sales declined 12% this quarter, concentrated in mid-market renewals. North America and enterprise accounts remained inside normal variance.",
      summary: [
        "The decline is regional, not global.",
        "Mid-market renewals explain most of the revenue movement.",
        "Enterprise performance remains stable enough to treat this as a focused intervention.",
      ],
      evidence:
        "QueryMind compared current-quarter revenue by region and segment, then checked variance against the prior-quarter baseline.",
      esql:
        'FROM sales-prod\n| WHERE quarter == "current"\n| STATS revenue = SUM(amount), accounts = COUNT(*) BY region, segment\n| SORT revenue ASC',
      sources: ["sales-prod", "renewal_events", "account_segments"],
    };
  }

  if (lowerQ.includes("churn") || lowerQ.includes("retention")) {
    return {
      title: "Customer churn risk",
      dataset: "subscriptions_churn",
      rows: "4,320",
      freshness: "Last 90 days",
      confidence: "94%",
      latency: "16ms",
      answer:
        "Customer churn risk is improving overall, but mid-market accounts without collaboration usage remain the highest-risk segment over the next 30 days.",
      summary: [
        "Core retention improved by 12% for accounts using collaboration features.",
        "154 preventative renewal opportunities were flagged by high-risk alerts.",
        "Mid-market accounts remain elevated compared with enterprise cohorts.",
      ],
      evidence:
        "The model checked subscription state, usage intensity, renewal timing, and support signals across the last 90 days.",
      esql:
        'FROM subscriptions_churn\n| WHERE renewal_window <= 30\n| STATS risk = AVG(churn_score), accounts = COUNT(*) BY tier, usage_band\n| SORT risk DESC',
      sources: ["subscriptions_churn", "usage_events", "support_cases"],
    };
  }

  if (lowerQ.includes("inventory") || lowerQ.includes("stock")) {
    return {
      title: "Low inventory products",
      dataset: "inventory_eu",
      rows: "3,110",
      freshness: "Real-Time",
      confidence: "98%",
      latency: "12ms",
      answer:
        "15 SKUs are currently below safety stock levels in the Frankfurt hub. Most shortages are linked to supplier delays, affecting 90% of flagged inventory.",
      summary: [
        "Inventory shortages are concentrated in Frankfurt.",
        "Supplier delays account for most flagged SKUs.",
        "Replenishment should be prioritized within the next 6 business days.",
      ],
      evidence:
        "QueryMind matched current stock, safety thresholds, supplier status, and consumption rates for European warehouse inventory.",
      esql:
        'FROM inventory_eu\n| WHERE current_stock < safety_stock\n| STATS flagged_skus = COUNT(*), avg_delay = AVG(supplier_delay_days) BY warehouse\n| SORT flagged_skus DESC',
      sources: ["inventory_eu", "supplier_status", "warehouse_consumption"],
    };
  }

  return {
    title: "General analysis",
    dataset: "analytics_general",
    rows: "2,540",
    freshness: "Current",
    confidence: "95%",
    latency: "15ms",
    answer:
      "Query execution completed successfully. The analyzed records match expected baselines, with no critical anomalies detected in the selected period.",
    summary: [
      "Operational metrics remain inside expected variance.",
      "Processing latency stayed under 18ms.",
      "Data volume increased 4% week over week.",
    ],
    evidence:
      "QueryMind checked the relevant index, grouped current-period records, and compared results against baseline variance.",
    esql:
      'FROM analytics_general\n| WHERE timestamp >= NOW() - 30 days\n| STATS records = COUNT(*), avg_latency = AVG(latency_ms) BY service\n| SORT records DESC',
    sources: ["analytics_general", "service_health", "event_logs"],
  };
}

function WorkspacePageContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [activeQuery, setActiveQuery] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [showTechnical, setShowTechnical] = useState(false);

  const profile = useMemo(() => getAnalysisProfile(activeQuery || ""), [activeQuery]);

  const handleRunQuery = (text: string) => {
    if (!text.trim()) return;
    setActiveQuery(text);
    setLoading(true);
    setShowTechnical(false);
    window.setTimeout(() => setLoading(false), 850);
  };

  useEffect(() => {
    const q = searchParams.get("q");
    if (q) {
      setQuery(q);
      handleRunQuery(q);
    }
  }, [searchParams]);

  const handleReset = () => {
    setActiveQuery(null);
    setQuery("");
    setShowTechnical(false);
    router.push("/workspace");
  };

  return (
    <div className="mx-auto flex min-h-[calc(100vh-56px)] w-full max-w-6xl flex-col gap-8 px-5 py-10 md:px-8">
      <AnimatePresence mode="wait">
        {!activeQuery ? (
          <motion.div
            key="empty"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.2 }}
            className="mx-auto flex w-full max-w-3xl flex-1 flex-col justify-center gap-8 py-10"
          >
            <div className="text-center">
              <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.22em] text-zinc-400">
                QueryMind workspace
              </span>
              <h1 className="mt-4 text-4xl font-bold tracking-tight text-zinc-950 md:text-5xl">
                What do you need to know?
              </h1>
              <p className="mx-auto mt-3 max-w-xl text-[15px] leading-7 text-zinc-600">
                Ask a question. QueryMind returns the answer first, then keeps the evidence ready for inspection.
              </p>
            </div>

            <div className="rounded-[24px] border border-zinc-200 bg-white p-4 shadow-[0_18px_50px_rgba(0,0,0,0.035)]">
              <textarea
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ask a question about your connected Elasticsearch data..."
                className="h-[82px] w-full resize-none bg-transparent text-[16px] leading-7 text-zinc-900 outline-none placeholder:text-zinc-400"
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleRunQuery(query);
                  }
                }}
              />
              <div className="flex items-center justify-between border-t border-zinc-100 pt-3">
                <span className="text-xs font-medium text-zinc-400">Press Enter to analyze</span>
                <button
                  type="button"
                  onClick={() => handleRunQuery(query)}
                  disabled={!query.trim()}
                  className="rounded-full bg-zinc-950 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-zinc-800 disabled:bg-zinc-100 disabled:text-zinc-300"
                >
                  Analyze
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {suggestions.map((suggestion) => (
                <button
                  key={suggestion.q}
                  type="button"
                  onClick={() => {
                    setQuery(suggestion.q);
                    handleRunQuery(suggestion.q);
                  }}
                  className="rounded-2xl border border-zinc-200 bg-white p-4 text-left transition-colors hover:border-zinc-300 hover:bg-zinc-50"
                >
                  <span className="text-sm font-semibold text-zinc-950">{suggestion.q}</span>
                  <span className="mt-1 block text-xs leading-5 text-zinc-500">{suggestion.desc}</span>
                </button>
              ))}
            </div>
          </motion.div>
        ) : (
          <motion.div
            key="active"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.2 }}
            className="flex flex-col gap-6"
          >
            <div className="flex flex-col gap-4 border-b border-zinc-200 pb-5 md:flex-row md:items-end md:justify-between">
              <div>
                <div className="flex flex-wrap items-center gap-2 font-mono text-[10px] uppercase tracking-[0.18em] text-zinc-400">
                  <span className="font-semibold text-emerald-600">Verified insight</span>
                  <span>/</span>
                  <span>{profile.title}</span>
                </div>
                <h1 className="mt-3 text-3xl font-bold leading-tight tracking-tight text-zinc-950 md:text-5xl">
                  {activeQuery}
                </h1>
              </div>
              <button
                type="button"
                onClick={handleReset}
                className="w-fit rounded-xl border border-zinc-200 bg-white px-4 py-2 text-sm font-semibold text-zinc-700 transition-colors hover:bg-zinc-50 hover:text-zinc-950"
              >
                New analysis
              </button>
            </div>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_340px]">
              <main className="flex flex-col gap-6">
                <section className="rounded-[28px] border border-zinc-200 bg-white p-7 shadow-[0_16px_50px_rgba(0,0,0,0.03)] md:p-9">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.22em] text-zinc-400">
                    Answer
                  </span>
                  {loading ? (
                    <div className="mt-8 h-32 rounded-2xl bg-zinc-50 p-6 text-sm text-zinc-400">Reasoning over results...</div>
                  ) : (
                    <p className="mt-5 text-[22px] font-semibold leading-[1.45] text-zinc-950 md:text-2xl">
                      {profile.answer}
                    </p>
                  )}
                </section>

                <section className="rounded-[24px] border border-zinc-200 bg-white p-6 shadow-[0_10px_35px_rgba(0,0,0,0.025)]">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.22em] text-zinc-400">
                    Analyst Summary
                  </span>
                  <ul className="mt-5 space-y-4">
                    {profile.summary.map((item) => (
                      <li key={item} className="flex gap-3 text-[17px] leading-7 text-zinc-800">
                        <span className="mt-3 h-1.5 w-1.5 shrink-0 rounded-full bg-zinc-950" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </section>

                <section className="rounded-[24px] border border-zinc-200 bg-white p-6 shadow-[0_10px_35px_rgba(0,0,0,0.025)]">
                  <div className="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
                    <div>
                      <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.22em] text-zinc-400">
                        Evidence Summary
                      </span>
                      <p className="mt-3 max-w-2xl text-[15px] leading-7 text-zinc-600">{profile.evidence}</p>
                    </div>
                  </div>

                  <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4">
                    {[
                      { value: profile.confidence, label: "Confidence" },
                      { value: profile.rows, label: "Rows Analyzed" },
                      { value: profile.freshness, label: "Data Freshness" },
                      { value: profile.dataset, label: "Source Index" },
                    ].map((metric) => (
                      <div key={metric.label} className="rounded-2xl border border-zinc-200 bg-zinc-50 p-4">
                        <div className="truncate font-mono text-2xl font-semibold text-zinc-950">{metric.value}</div>
                        <div className="mt-2 text-[12px] font-semibold uppercase tracking-[0.14em] text-zinc-500">{metric.label}</div>
                      </div>
                    ))}
                  </div>
                </section>

                <section className="overflow-hidden rounded-[24px] border border-zinc-200 bg-white shadow-[0_10px_35px_rgba(0,0,0,0.025)]">
                  <button
                    type="button"
                    onClick={() => setShowTechnical(!showTechnical)}
                    className="flex w-full items-center justify-between px-6 py-5 text-left transition-colors hover:bg-zinc-50"
                  >
                    <span>
                      <span className="block text-sm font-semibold text-zinc-950">Technical details</span>
                      <span className="mt-1 block text-xs text-zinc-500">
                        Generated ES|QL, execution details, retrieved sources, and reasoning trace.
                      </span>
                    </span>
                    <span className="font-mono text-sm text-zinc-400">{showTechnical ? "-" : "+"}</span>
                  </button>
                  <AnimatePresence>
                    {showTechnical && (
                      <motion.div
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: "auto" }}
                        exit={{ opacity: 0, height: 0 }}
                        transition={{ duration: 0.2 }}
                        className="overflow-hidden border-t border-zinc-200"
                      >
                        <div className="grid grid-cols-1 gap-5 p-6 lg:grid-cols-[1.25fr_0.75fr]">
                          <pre className="overflow-x-auto rounded-2xl bg-zinc-950 p-5 font-mono text-[12px] leading-7 text-zinc-300">
                            <code>{profile.esql}</code>
                          </pre>
                          <div className="space-y-4">
                            <div>
                              <span className="font-mono text-[11px] uppercase tracking-[0.18em] text-zinc-400">Retrieved sources</span>
                              <div className="mt-3 flex flex-wrap gap-2">
                                {profile.sources.map((source) => (
                                  <span key={source} className="rounded-full border border-zinc-200 bg-zinc-50 px-3 py-1.5 font-mono text-xs text-zinc-700">
                                    {source}
                                  </span>
                                ))}
                              </div>
                            </div>
                            <div>
                              <span className="font-mono text-[11px] uppercase tracking-[0.18em] text-zinc-400">Reasoning trace</span>
                              <ol className="mt-3 space-y-2 text-sm leading-6 text-zinc-600">
                                <li>1. Parsed analytical intent.</li>
                                <li>2. Generated ES|QL against {profile.dataset}.</li>
                                <li>3. Validated result shape and source coverage.</li>
                                <li>4. Summarized answer with confidence signals.</li>
                              </ol>
                            </div>
                          </div>
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </section>
              </main>

              <aside className="flex flex-col gap-4">
                <div className="rounded-[24px] border border-zinc-200 bg-white p-5 shadow-[0_10px_35px_rgba(0,0,0,0.025)]">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.22em] text-zinc-400">
                    Verification
                  </span>
                  <div className="mt-5 space-y-4">
                    {[
                      ["Execution", "Query Generated"],
                      ["Validation", "Elasticsearch Executed"],
                      ["Reasoning", "Answer Verified"],
                    ].map(([label, value]) => (
                      <div key={label} className="flex items-start gap-3">
                        <span className="mt-1.5 h-2.5 w-2.5 rounded-full bg-emerald-500" />
                        <div>
                          <div className="text-[12px] font-semibold uppercase tracking-[0.14em] text-zinc-400">{label}</div>
                          <div className="text-sm font-semibold text-zinc-950">{value}</div>
                        </div>
                      </div>
                    ))}
                    <div className="rounded-2xl border border-zinc-200 bg-zinc-50 p-4">
                      <div className="font-mono text-3xl font-semibold text-zinc-950">{profile.latency}</div>
                      <div className="mt-1 text-[12px] font-semibold uppercase tracking-[0.14em] text-zinc-500">Latency</div>
                    </div>
                  </div>
                </div>
              </aside>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function WorkspacePage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-zinc-400">Loading workspace...</div>}>
      <WorkspacePageContent />
    </Suspense>
  );
}
