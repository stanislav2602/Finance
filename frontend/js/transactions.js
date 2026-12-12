import {
  api,
  formatRub,
  showError,
  monthInputValue,
  parseMonthInput,
  currentYearMonth,
  setTableLoading,
  escapeHtml,
} from "./api.js";
import { initUserMenu, requireAuth } from "./auth.js";

requireAuth();

let categories = [];
let editingId = null;

function setActiveNav() {
  // Подсветка пункта «Операции» в меню
  document.querySelectorAll(".nav a").forEach((a) => {
    a.classList.toggle("is-active", a.dataset.nav === "transactions");
  });
}

function monthBounds(value) {
  // Диапазон дат ISO для выбранного месяца
  const { year, month } = parseMonthInput(value);
  const last = new Date(year, month, 0).getDate();
  const pad = (n) => String(n).padStart(2, "0");
  return {
    from: `${year}-${pad(month)}-01`,
    to: `${year}-${pad(month)}-${pad(last)}`,
  };
}

function fillCategorySelects() {
  // Заполнение списка категорий под тип операции
  const expense = categories.filter((c) => c.kind === "expense");
  const income = categories.filter((c) => c.kind === "income");
  const type = document.getElementById("tx-type").value;
  const select = document.getElementById("tx-category");
  const pool = type === "income" ? income : expense;
  select.innerHTML = pool.map((c) => `<option value="${c.id}">${c.name}</option>`).join("");
}

async function loadCategories() {
  // Загрузка всех категорий с сервера
  categories = await api("/categories");
  fillCategorySelects();
}

function buildTransactionsQuery() {
  // Параметры фильтра для списка операций
  const monthVal = document.getElementById("filter-month").value;
  const { from, to } = monthBounds(monthVal);
  const typeFilter = document.getElementById("filter-type").value;
  let q = `/transactions?from=${from}&to=${to}`;
  if (typeFilter) q += `&type=${typeFilter}`;
  return q;
}

async function loadTransactions() {
  // Загрузка и отрисовка таблицы операций
  const tbody = document.getElementById("tx-table-body");
  setTableLoading(tbody, 6, true);
  const rows = await api(buildTransactionsQuery());
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty">Нет операций за выбранный период</td></tr>';
    return;
  }
  tbody.innerHTML = rows
    .map(
      (tx) => `<tr>
      <td>${tx.date}</td>
      <td>${tx.type === "income" ? "Доход" : "Расход"}</td>
      <td>${escapeHtml(tx.category_name)}</td>
      <td>${formatRub(tx.amount)}</td>
      <td class="note-cell">${escapeHtml(tx.note)}</td>
      <td>
        <button type="button" class="btn btn-edit" data-id="${tx.id}">Изменить</button>
        <button type="button" class="btn btn-del" data-id="${tx.id}">Удалить</button>
      </td>
    </tr>`
    )
    .join("");
}

function openModal(tx = null) {
  // Открытие формы добавления или редактирования
  editingId = tx?.id ?? null;
  document.getElementById("modal-title").textContent = tx ? "Изменить операцию" : "Новая операция";
  document.getElementById("tx-amount").value = tx ? tx.amount : "";
  document.getElementById("tx-type").value = tx?.type || "expense";
  fillCategorySelects();
  if (tx) document.getElementById("tx-category").value = String(tx.category_id);
  document.getElementById("tx-date").value = tx?.date || new Date().toISOString().slice(0, 10);
  document.getElementById("tx-note").value = tx?.note || "";
  document.getElementById("tx-modal").classList.add("is-open");
}

function closeModal() {
  // Закрытие модального окна операции
  document.getElementById("tx-modal").classList.remove("is-open");
  editingId = null;
}

async function saveTransaction(e) {
  // Сохранение новой или изменённой операции
  e.preventDefault();
  const body = {
    amount: document.getElementById("tx-amount").value,
    type: document.getElementById("tx-type").value,
    category_id: Number(document.getElementById("tx-category").value),
    date: document.getElementById("tx-date").value,
    note: document.getElementById("tx-note").value || null,
  };
  try {
    if (editingId) {
      await api(`/transactions/${editingId}`, { method: "PATCH", body });
    } else {
      await api("/transactions", { method: "POST", body });
    }
    closeModal();
    await loadTransactions();
  } catch (err) {
    showError(err.message);
  }
}

function bindModalBackdrop() {
  // Закрытие модалки по клику на затемнённый фон
  const backdrop = document.getElementById("tx-modal");
  backdrop.addEventListener("click", (e) => {
    if (e.target === backdrop) closeModal();
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  initUserMenu();
  setActiveNav();
  bindModalBackdrop();
  const { year, month } = currentYearMonth();
  document.getElementById("filter-month").value = monthInputValue(year, month);
  const reload = () => loadTransactions().catch((e) => showError(e.message));
  document.getElementById("filter-month").addEventListener("change", reload);
  document.getElementById("filter-type").addEventListener("change", reload);
  document.getElementById("btn-add").addEventListener("click", () => openModal());
  document.getElementById("tx-type").addEventListener("change", fillCategorySelects);
  document.getElementById("tx-form").addEventListener("submit", saveTransaction);
  document.getElementById("tx-cancel").addEventListener("click", closeModal);
  document.getElementById("tx-table-body").addEventListener("click", async (e) => {
    const id = e.target.dataset?.id;
    if (!id) return;
    if (e.target.classList.contains("btn-edit")) {
      const rows = await api(buildTransactionsQuery());
      const tx = rows.find((r) => String(r.id) === id);
      if (tx) openModal(tx);
    }
    if (e.target.classList.contains("btn-del")) {
      if (!confirm("Удалить операцию?")) return;
      try {
        await api(`/transactions/${id}`, { method: "DELETE" });
        await loadTransactions();
      } catch (err) {
        showError(err.message);
      }
    }
  });
  try {
    await loadCategories();
    await loadTransactions();
  } catch (e) {
    showError(e.message);
  }
});