document.addEventListener("DOMContentLoaded", () => {
  console.log("QueryMind frontend initialized");

  const queryInput = document.getElementById("queryInput");
  const submitBtn = document.getElementById("submitBtn");
  const loadingIndicator = document.getElementById("loadingIndicator");
  const resultsDashboard = document.getElementById("resultsDashboard");
  const exampleButtons = document.querySelectorAll(".btn-example");

  // Response Elements
  const statusBadge = document.getElementById("statusBadge");
  const confidenceBadge = document.getElementById("confidenceBadge");
  const factBadge = document.getElementById("factBadge");
  const metaTime = document.getElementById("metaTime");
  const metaRows = document.getElementById("metaRows");
  const metaIndices = document.getElementById("metaIndices");
  const insightTitle = document.getElementById("insightTitle");
  const findingsList = document.getElementById("findingsList");
  const interpretationContent = document.getElementById("interpretationContent");
  const warningContainer = document.getElementById("warningContainer");
  const warningContent = document.getElementById("warningContent");
  const jsonViewer = document.getElementById("jsonViewer");

  // Trace elements
  const traceQueryType = document.getElementById("traceQueryType");
  const traceEsql = document.getElementById("traceEsql");
  const traceFallback = document.getElementById("traceFallback");
  const traceRetries = document.getElementById("traceRetries");


  // Chart Elements
  const chartCanvas = document.getElementById("myChart");
  const chartFallback = document.getElementById("chartFallback");

  let myChartInstance = null;

  // Handle Example buttons click
  exampleButtons.forEach(button => {
    button.addEventListener("click", () => {
      console.log("Example clicked");
      queryInput.value = button.textContent.trim();
    });
  });

  // Handle Submit button click
  submitBtn.addEventListener("click", async () => {
    console.log("Execute clicked");
    const query = queryInput.value.trim();
    if (!query) {
      alert("Please enter a query.");
      return;
    }

    // Reset view
    resultsDashboard.style.display = "none";
    loadingIndicator.style.display = "block";
    submitBtn.disabled = true;

    try {
      const response = await fetch("/query", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          query: query,
          include_raw: true
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      renderResults(data);

    } catch (error) {
      alert(`Query failed: ${error.message}`);
      console.error(error);
    } finally {
      loadingIndicator.style.display = "none";
      submitBtn.disabled = false;
    }
  });

  function renderResults(data) {
    resultsDashboard.style.display = "grid";

    // Set Status
    statusBadge.textContent = data.status || "unknown";
    statusBadge.className = "badge";
    if (data.status === "success") {
      statusBadge.classList.add("badge-status-success");
    } else {
      statusBadge.classList.add("badge-status-error");
    }

    // Set Fact Verification Badge
    factBadge.textContent = data.fact_status || "✓ Findings verified";
    factBadge.className = "badge";
    if (data.fact_status && data.fact_status.includes("Warning")) {
      factBadge.classList.add("badge-fact-warning");
    } else {
      factBadge.classList.add("badge-fact-verified");
    }

    // Set Confidence & Title
    const insight = data.insight || {};
    const confidence = insight.confidence !== undefined ? insight.confidence : 0;
    confidenceBadge.textContent = `${confidence}% Confidence`;
    
    // Set Metadata
    const auditLog = data.audit_log || {};
    metaTime.textContent = auditLog.execution_time_ms !== undefined ? auditLog.execution_time_ms : 0;
    metaRows.textContent = data.raw_results ? data.raw_results.length : 0;
    metaIndices.textContent = (auditLog.indices_searched && auditLog.indices_searched.length > 0)
      ? auditLog.indices_searched.join(", ")
      : "N/A";

    insightTitle.textContent = insight.title || "No Insight Title Available";

    // Set Key Findings
    findingsList.innerHTML = "";
    if (insight.key_findings && insight.key_findings.length > 0) {
      insight.key_findings.forEach(finding => {
        const li = document.createElement("li");
        li.textContent = finding;
        findingsList.appendChild(li);
      });
    } else {
      const li = document.createElement("li");
      li.textContent = "No key findings provided.";
      findingsList.appendChild(li);
    }

    // Set Interpretation
    interpretationContent.textContent = insight.interpretation || "No interpretation details available.";

    // Set Pipeline Trace Panel
    traceQueryType.textContent = data.query_type || "unknown";
    traceEsql.textContent = auditLog.esql_generated || "N/A";
    traceFallback.textContent = auditLog.fallback_applied
      ? `Applied: ${auditLog.fallback_description} (Level ${data.fallback_distance || 0})`
      : `None (Direct query match)`;
    
    let retriesText = `${data.retries_used || 0} retries used`;
    if (auditLog.retry_history && auditLog.retry_history.length > 0) {
      const details = auditLog.retry_history.map(r => `Attempt ${r.attempt_number + 1}: ${r.error} -> ${r.action_taken}`).join("\n");
      retriesText += `\n\nRetry Details:\n${details}`;
    }
    traceRetries.textContent = retriesText;

    // Warnings Box
    const warnings = data.warnings || (auditLog.warnings) || (insight.caveats) || [];
    if (warnings.length > 0) {
      warningContainer.style.display = "block";
      warningContent.innerHTML = warnings.map(w => `<div>• ${w}</div>`).join("");
    } else {
      warningContainer.style.display = "none";
    }

    // Raw JSON details viewer
    jsonViewer.textContent = JSON.stringify(data, null, 2);


    // Render Chart
    renderChart(data.visualization);
  }

  function renderChart(visualization) {
    // Destroy existing chart instance if it exists
    if (myChartInstance) {
      myChartInstance.destroy();
      myChartInstance = null;
    }

    if (!visualization || !visualization.datasets || visualization.datasets.length === 0) {
      chartCanvas.style.display = "none";
      chartFallback.style.display = "block";
      return;
    }

    chartCanvas.style.display = "block";
    chartFallback.style.display = "none";

    const ctx = chartCanvas.getContext("2d");

    // Format datasets for Chart.js
    const datasets = visualization.datasets.map(ds => ({
      label: ds.label || "Dataset",
      data: ds.data || [],
      backgroundColor: ds.backgroundColor || "rgba(0, 242, 254, 0.2)",
      borderColor: ds.borderColor || "#00f2fe",
      borderWidth: 2,
      fill: visualization.type === "line" ? false : true
    }));

    myChartInstance = new Chart(ctx, {
      type: visualization.type || "bar",
      data: {
        labels: visualization.labels || [],
        datasets: datasets
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            labels: {
              color: "#f3f4f6"
            }
          },
          title: {
            display: !!visualization.title,
            text: visualization.title || "",
            color: "#f3f4f6",
            font: {
              size: 14,
              family: "'Outfit', sans-serif"
            }
          }
        },
        scales: visualization.type !== "pie" ? {
          x: {
            grid: {
              color: "rgba(255, 255, 255, 0.05)"
            },
            ticks: {
              color: "#9ca3af"
            }
          },
          y: {
            grid: {
              color: "rgba(255, 255, 255, 0.05)"
            },
            ticks: {
              color: "#9ca3af"
            }
          }
        } : {}
      }
    });
  }
});
