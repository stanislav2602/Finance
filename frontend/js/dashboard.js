import { api, formatRub, currentYearMonth, monthInputValue, parseMonthInput, showError } from "./api.js";
import { initUserMenu, requireAuth } from "./auth.js";

requireAuth();

let pieChart;
let trendChart;

function setActiveNav() {
  // Подсветка пункта «Обзор» в меню
  document.querySelectorAll(".nav a").forEach((a) => {
    a.classList.toggle("is-active", a.dataset.nav === "dashboard");
  });
}

async function loadDashboard() {
  // Загрузка сводки и графиков за выбранный месяц
  const input = document.getElementById("month-picker");
  const { year, month } = parseMonthInput(input.value);

  try {
    const [summary, byCategory, budgetStatus, trends] = await Promise.all([
      api(`/analytics/summary?year=${year}&month=${month}`),
      api(`/analytics/expenses-by-category?year=${year}&month=${month}`),
      api(`/analytics/budget-status?year=${year}&month=${month}`),
      api("/analytics/trends?months=6"),
    ]);

    document.getElementById("sum-income").textContent = formatRub(summary.total_income);
    document.getElementById("sum-expense").textContent = formatRub(summary.total_expense);
    document.getElementById("sum-balance").textContent = formatRub(summary.balance);
    const savingsEl = document.getElementById("sum-savings");
    if (summary.savings_rate == null) {
      savingsEl.textContent = "—";
      savingsEl.title = "Нет доходов за месяц";
    } else {
      savingsEl.textContent = `${summary.savings_rate.toFixed(1)} %`;
      savingsEl.title = "Доля дохода, оставшаяся после расходов";
    }

    renderPie(byCategory);
    renderTrends(trends);
    renderTopCategories(byCategory);
    renderBudgetStatus(budgetStatus);
  } catch (e) {
    showError(e.message);
  }
}

function renderPie(items) {
  // Круговая диаграмма расходов по категориям
  const canvas = document.getElementById("chart-expenses");
  const empty = document.getElementById("pie-empty");
  if (!items.length) {
    empty.hidden = false;
    canvas.hidden = true;
    if (pieChart) pieChart.destroy();
    return;
  }
  empty.hidden = true;
  canvas.hidden = false;
  if (pieChart) pieChart.destroy();
  pieChart = new Chart(canvas, {
    type: "doughnut",
    data: {
      labels: items.map((i) => i.name),
      datasets: [
        {
          data: items.map((i) => i.amount),
          backgroundColor: items.map((i) => i.color),
          borderWidth: 0,
        },
      ],
    },
    options: {
      plugins: {
        legend: { position: "bottom", labels: { color: "#aeaeb0" } },
        tooltip: {
          callbacks: {
            label(ctx) {
              return ` ${formatRub(ctx.raw)}`;
            },
          },
        },
      },
    },
  });
}

function renderTrends(points) {
  // Столбчатый график доходов и расходов по месяцам
  const canvas = document.getElementById("chart-trends");
  if (trendChart) trendChart.destroy();
  trendChart = new Chart(canvas, {
    type: "bar",
    data: {
      labels: points.map((p) => p.label),
      datasets: [
        {
          label: "Доходы",
          data: points.map((p) => p.total_income),
          backgroundColor: "#57c115",
        },
        {
          label: "Расходы",
          data: points.map((p) => p.total_expense),
          backgroundColor: "#e95420",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: "#aeaeb0" }, grid: { color: "rgba(255,255,255,0.08)" } },
        y: { ticks: { color: "#aeaeb0" }, grid: { color: "rgba(255,255,255,0.08)" } },
      },
      plugins: {
        legend: { labels: { color: "#aeaeb0" } },
        tooltip: {
          callbacks: {
            label(ctx) {
              return ` ${ctx.dataset.label}: ${formatRub(ctx.raw)}`;
            },
          },
        },
      },
    },
  });
}

function renderTopCategories(items) {
  // Список категорий с наибольшими расходами
  const list = document.getElementById("top-categories");
  const top = items.slice(0, 5);
  if (!top.length) {
    list.innerHTML = '<p class="empty">Нет расходов за выбранный месяц</p>';
    return;
  }
  list.innerHTML = `<ul class="top-list">${top
    .map(
      (i) =>
        `<li><span><span class="badge" style="background:${i.color}"></span>${i.name}</span><strong>${formatRub(i.amount)} · ${i.percent.toFixed(1)}%</strong></li>`
    )
    .join("")}</ul>`;
  list.querySelectorAll(".top-list").forEach((ul) => {
    ul.style.listStyle = "none";
    ul.style.margin = "0";
    ul.style.padding = "0";
  });
  list.querySelectorAll("li").forEach((li) => {
    li.style.display = "flex";
    li.style.justifyContent = "space-between";
    li.style.padding = "0.4rem 0";
    li.style.borderBottom = "1px solid var(--border)";
  });
}

function renderBudgetStatus(items) {
  // Прогресс-бары лимитов бюджета
  const root = document.getElementById("budget-status");
  const withLimits = items.filter((i) => i.limit_amount != null);
  if (!withLimits.length) {
    root.innerHTML =
      '<p class="empty">Лимиты не заданы. Откройте раздел <a href="/pages/budgets.html">«Бюджет»</a>.</p>';
    return;
  }
  const over = items.filter((i) => i.over_budget);
  let html = "";
  if (over.length) {
    html += `<p style="color:var(--danger);margin:0 0 0.75rem">Перерасход: ${over.map((o) => o.category_name).join(", ")}</p>`;
  }
  html += withLimits
    .slice(0, 6)
    .map((i) => {
      const pct = Math.min(i.percent_used || 0, 100);
      const barClass =
        i.over_budget ? "progress__bar--over" : pct >= 80 ? "progress__bar--warn" : "";
      return `<div class="budget-row">
        <div class="budget-row__head">
          <span><span class="badge" style="background:${i.color}"></span>${i.category_name}</span>
          <span>${formatRub(i.spent)} / ${formatRub(i.limit_amount)}</span>
        </div>
        <div class="progress"><div class="progress__bar ${barClass}" style="width:${pct}%"></div></div>
      </div>`;
    })
    .join("");
  root.innerHTML = html;
}

document.addEventListener("DOMContentLoaded", () => {
  initUserMenu();
  setActiveNav();
  const { year, month } = currentYearMonth();
  const picker = document.getElementById("month-picker");
  picker.value = monthInputValue(year, month);
  picker.addEventListener("change", loadDashboard);
  loadDashboard();
});