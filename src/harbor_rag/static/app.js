const form = document.getElementById("ask-form");
const statusEl = document.getElementById("status");
const answerPanel = document.getElementById("answer-panel");
const evalBtn = document.getElementById("eval-btn");

function setStatus(message, isError = false) {
  statusEl.hidden = !message;
  statusEl.textContent = message || "";
  statusEl.style.color = isError ? "#8a4b08" : "";
}

function renderAsk(payload) {
  answerPanel.hidden = false;
  document.getElementById("answer").textContent = payload.answer;
  const citations = document.getElementById("citations");
  citations.innerHTML = "";
  (payload.citations || []).forEach((item) => {
    const li = document.createElement("li");
    li.textContent = `[${item.label}] ${item.doc_id} · ${item.heading}`;
    citations.appendChild(li);
  });
  const chunks = document.getElementById("chunks");
  chunks.innerHTML = "";
  (payload.retrieved || []).forEach((item) => {
    const div = document.createElement("div");
    div.className = "chunk";
    div.innerHTML = `<strong>${item.rank}. ${item.doc_id} · ${item.heading} · score ${item.score}</strong>`;
    const p = document.createElement("p");
    p.textContent = item.text;
    div.appendChild(p);
    chunks.appendChild(div);
  });
  document.getElementById("meta").textContent =
    `mode=${payload.mode} · model=${payload.chat_model} · ${payload.latency_ms.total} ms · ` +
    `tokens in/out ${payload.usage.input_tokens}/${payload.usage.output_tokens}`;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = document.getElementById("question").value.trim();
  setStatus("Retrieving and generating…");
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Ask failed");
    renderAsk(payload);
    setStatus("");
  } catch (error) {
    setStatus(error.message, true);
  }
});

function renderEval(summary, markdown) {
  const rows = [
    ["Hit rate@k", summary.hit_rate, "score"],
    ["Recall@k", summary.recall_at_k, "score"],
    ["MRR", summary.mrr, "score"],
    ["Faithfulness", summary.faithfulness, "score"],
    ["Answer relevance", summary.answer_relevance, "score"],
    ["Must-include pass rate", summary.must_include_pass_rate, "score"],
    ["Latency p50 (ms)", summary.latency_p50_ms, "latency"],
    ["Latency p95 (ms)", summary.latency_p95_ms, "latency"],
    ["Input tokens", summary.input_tokens, "int"],
    ["Output tokens", summary.output_tokens, "int"],
    ["Embed tokens", summary.embed_tokens, "int"],
  ];
  const table = document.createElement("table");
  table.className = "metrics";
  table.innerHTML = "<thead><tr><th>Metric</th><th>Value</th></tr></thead>";
  const body = document.createElement("tbody");
  rows.forEach(([label, value, kind]) => {
    const tr = document.createElement("tr");
    const metric = document.createElement("td");
    const amount = document.createElement("td");
    metric.textContent = label;
    if (kind === "int") amount.textContent = String(value);
    else if (kind === "latency") amount.textContent = Number(value).toFixed(1);
    else amount.textContent = Number(value).toFixed(3);
    tr.appendChild(metric);
    tr.appendChild(amount);
    body.appendChild(tr);
  });
  table.appendChild(body);
  const host = document.getElementById("eval-summary");
  host.innerHTML = "";
  host.appendChild(table);
  document.getElementById("report").textContent = markdown || "";
  document.getElementById("report-details").hidden = false;
}

evalBtn.addEventListener("click", async () => {
  evalBtn.disabled = true;
  setStatus("Running the golden question set…");
  try {
    const response = await fetch("/api/eval", { method: "POST" });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Eval failed");
    renderEval(payload.summary, payload.markdown);
    setStatus("Evaluation complete.");
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    evalBtn.disabled = false;
  }
});
