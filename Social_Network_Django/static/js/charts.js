// Renders a Chart.js bar chart for every .sentiment-chart canvas.
// Counts come from data-counts='[positive, negative, neutral]' computed server-side from the stored comment labels.
document.addEventListener("DOMContentLoaded", function () {
  if (typeof Chart === "undefined") return;
  document.querySelectorAll("canvas.sentiment-chart").forEach(function (el) {
    var counts = JSON.parse(el.dataset.counts);
    new Chart(el, {
      type: "bar",
      data: { labels: ["Positive", "Negative", "Neutral"],
              datasets: [{ label: "Comments", data: counts, backgroundColor: ["#22c55e", "#ef4444", "#9ca3af"], borderRadius: 6 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false } },
                 scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
    });
  });
});
