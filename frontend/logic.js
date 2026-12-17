// ClaimNyay frontend logic: send documents to the API and render the verdicts.
const form = document.getElementById("claim-form");
const statusEl = document.getElementById("status");
const results = document.getElementById("results");
const grievanceBox = document.getElementById("grievance-box");
const grievanceEl = document.getElementById("grievance");

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const button = form.querySelector("button");
  button.disabled = true;
  results.innerHTML = "";
  grievanceBox.hidden = true;
  statusEl.textContent = "Analysing… this calls the model and may take a few seconds.";
  try {
    const res = await fetch("/api/analyze", { method: "POST", body: new FormData(form) });
    if (!res.ok) throw new Error("Server error " + res.status);
        const data = await res.json();
    render(data);
    statusEl.textContent = data.cost_usd_this_request !== undefined
      ? `Done. This analysis cost $${data.cost_usd_this_request} (session total $${data.session_cost_usd}).`
      : "";
  } catch (err) {
    statusEl.textContent = "Something went wrong: " + err.message;
  } finally {
    button.disabled = false;
  }
});

function render(data) {
  const verdicts = data.verdicts || [];
  if (!verdicts.length) results.innerHTML = "<p>No deductions were found in the documents.</p>";
  for (const v of verdicts) {
    const label = (v.verdict || "need_more_info").toLowerCase();
    const cite = v.citation
      ? `<div class="cite ${v.citation_verified ? "ok" : ""}">${v.citation_verified ? "✓ verified" : "unverified"}: “${esc(v.citation)}”</div>`
      : "";
    const div = document.createElement("div");
    div.className = "verdict";
    div.innerHTML =
      `<h3>${esc(v.deduction || "Deduction")}</h3>` +
      `<span class="badge ${label}">${label.replace(/_/g, " ")}</span>` +
      `<p>${esc(v.reason || "")}</p>` + cite;
    results.appendChild(div);
  }
  if (data.grievance) { grievanceEl.textContent = data.grievance; grievanceBox.hidden = false; }
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "'" }[c]));
}
