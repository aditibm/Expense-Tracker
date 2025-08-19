async function api(path, opts={}){
  const res = await fetch(path, opts);
  if(!res.ok){ const t = await res.text(); throw new Error(t); }
  return res.json();
}

function monthParam(){
  const m = document.getElementById("month").value;
  if(!m) return "";
  const [yyyy,mm] = m.split("-");
  return `${yyyy}-${mm}`;
}

async function loadExpenses(){
  const month = monthParam();
  const data = await api(`/api/expenses${month ? `?month=${month}` : ""}`);
  const tbody = document.querySelector("#expenseTable tbody");
  tbody.innerHTML = "";
  for(const e of data){
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${e.id}</td>
                    <td>${e.category}</td>
                    <td>${e.amount}</td>
                    <td>${e.date}</td>
                    <td>${e.description||""}</td>
                    <td>
                      <button class="action-btn delete" data-id="${e.id}">Delete</button>
                    </td>`;
    tbody.appendChild(tr);
  }
  document.querySelectorAll(".delete").forEach(btn=>{
    btn.onclick = async () => {
      await api(`/api/delete/${btn.dataset.id}`, {method: "DELETE"});
      await refreshAll();
    };
  });
}

let chart;
async function loadBreakdown(){
  const month = monthParam();
  const data = await api(`/api/breakdown${month ? `?month=${month}` : ""}`);
  const ctx = document.getElementById("breakdownChart").getContext("2d");
  const labels = data.map(d=>d.category);
  const values = data.map(d=>d.total);
  if(chart){ chart.destroy(); }
  chart = new Chart(ctx, {
    type: 'pie',
    data: { labels, datasets: [{ data: values }]},
    options: { responsive:true, plugins: { legend: { position: 'bottom'} } }
  });
}

async function loadSummary(){
  const month = monthParam();
  const sum = await api(`/api/summary${month ? `?month=${month}` : ""}`);
  const el = document.getElementById("summary");
  const hi = sum.highest ? `${sum.highest.category} - ${sum.highest.amount} on ${sum.highest.date}` : "—";
  const lo = sum.lowest ? `${sum.lowest.category} - ${sum.lowest.amount} on ${sum.lowest.date}` : "—";
  el.innerHTML = `<p>Total: <b>${sum.total}</b></p><p>Highest: ${hi}</p><p>Lowest: ${lo}</p>`;
}

async function refreshAll(){
  await Promise.all([loadExpenses(), loadBreakdown(), loadSummary()]);
}

document.getElementById("expenseForm").addEventListener("submit", async (e)=>{
  e.preventDefault();
  const payload = {
    category: document.getElementById("category").value,
    amount: parseFloat(document.getElementById("amount").value),
    date: document.getElementById("date").value,
    description: document.getElementById("description").value
  };
  await api("/api/add", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });
  e.target.reset();
  await refreshAll();
});

document.getElementById("applyFilter").onclick = refreshAll;
document.getElementById("clearFilter").onclick = () => { document.getElementById("month").value = ""; refreshAll(); };

refreshAll();
