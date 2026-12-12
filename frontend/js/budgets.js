import { api, showError, showToast, monthInputValue, parseMonthInput, currentYearMonth } from "./api.js";
import { initUserMenu, requireAuth } from "./auth.js";

requireAuth();

function setActiveNav() {
  // Подсветка пункта «Бюджет» в меню
  document.querySelectorAll(".nav a").forEach((a) => {
    a.classList.toggle("is-active", a.dataset.nav === "budgets");
  });
}

async function loadForm() {
  // Поля лимитов по категориям на выбранный месяц
  const value = document.getElementById("budget-month").value;
  const { year, month } = parseMonthInput(value);
  const [categories, budgets] = await Promise.all([
    api("/categories?kind=expense"),
    api(`/budgets?year=${year}&month=${month}`),
  ]);
  const limits = Object.fromEntries(budgets.map((b) => [b.category_id, b.limit_amount]));
  const root = document.getElementById("budget-fields");
  if (!categories.length) {
    root.innerHTML = '<p class="empty">Сначала добавьте категории расходов</p>';
    return;
  }
  root.innerHTML = categories
    .map(
      (c) => `<div class="form-row">
      <label for="lim-${c.id}"><span class="badge" style="background:${c.color}"></span>${c.name}, ₽</label>
      <input type="number" id="lim-${c.id}" data-id="${c.id}" min="0" step="0.01" placeholder="Без лимита"
        value="${limits[c.id] ?? ""}" />
    </div>`
    )
    .join("");
}

async function saveBudgets(e) {
  // Отправка лимитов бюджета на сервер
  e.preventDefault();
  const value = document.getElementById("budget-month").value;
  const { year, month } = parseMonthInput(value);
  const inputs = document.querySelectorAll("#budget-fields input[data-id]");
  const items = [];
  inputs.forEach((input) => {
    if (input.value === "") return;
    const amount = Number(input.value);
    if (amount > 0) items.push({ category_id: Number(input.dataset.id), limit_amount: amount });
  });
  try {
    await api("/budgets", { method: "PUT", body: { year, month, items } });
    await loadForm();
    showToast("Бюджет сохранён", "success");
  } catch (err) {
    showError(err.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  initUserMenu();
  setActiveNav();
  const { year, month } = currentYearMonth();
  const picker = document.getElementById("budget-month");
  picker.value = monthInputValue(year, month);
  picker.addEventListener("change", () => loadForm().catch((e) => showError(e.message)));
  document.getElementById("budget-form").addEventListener("submit", saveBudgets);
  loadForm().catch((e) => showError(e.message));
});