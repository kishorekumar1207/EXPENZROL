document.addEventListener("DOMContentLoaded", () => {
  const canvas = document.getElementById("cashflowChart");
  if (canvas && window.Chart) {
    const income = Number(canvas.dataset.income || 0);
    const expense = Number(canvas.dataset.expense || 0);
    new Chart(canvas, {
      type: "doughnut",
      data: { labels: ["Income", "Expenses"], datasets: [{ data: [income, expense], backgroundColor: ["#A020F0", "#E8D8F7"], borderWidth: 0, hoverOffset: 5 }] },
      options: { responsive: true, maintainAspectRatio: false, cutout: "75%", plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => " ₹" + Number(c.raw).toLocaleString("en-IN", {maximumFractionDigits:2}) } } } }
    });
  }
});
