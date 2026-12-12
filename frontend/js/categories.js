import { api, showError, showToast, setTableLoading } from "./api.js";
import { initUserMenu, requireAuth } from "./auth.js";

requireAuth();

let editingId = null;

function setActiveNav() {
  // Подсветка пункта «Категории» в меню
  document.querySelectorAll(".nav a").forEach((a) => {
    a.classList.toggle("is-active", a.dataset.nav === "categories");
  });
}

async function loadCategories() {
  // Загрузка списка категорий в таблицу
  const tbody = document.getElementById("cat-table-body");
  setTableLoading(tbody, 3, true);
  const rows = await api("/categories");
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="3" class="empty">Нет категорий</td></tr>';
    return;
  }
  tbody.innerHTML = rows
    .map(
      (c) => `<tr>
      <td><span class="badge" style="background:${c.color}"></span>${c.name}</td>
      <td>${c.kind === "income" ? "Доход" : "Расход"}</td>
      <td>
        <button type="button" class="btn btn-edit" data-id="${c.id}">Изменить</button>
        <button type="button" class="btn btn-del" data-id="${c.id}">Удалить</button>
      </td>
    </tr>`
    )
    .join("");
}

function openEditModal(category) {
  // Открытие формы редактирования категории
  editingId = category.id;
  document.getElementById("edit-name").value = category.name;
  document.getElementById("edit-color").value = category.color;
  document.getElementById("edit-kind-label").textContent =
    category.kind === "income" ? "Доход" : "Расход";
  document.getElementById("cat-edit-modal").classList.add("is-open");
}

function closeEditModal() {
  // Закрытие формы редактирования
  document.getElementById("cat-edit-modal").classList.remove("is-open");
  editingId = null;
}

async function saveEdit(e) {
  // Сохранение изменений категории
  e.preventDefault();
  if (!editingId) return;
  const body = {
    name: document.getElementById("edit-name").value.trim(),
    color: document.getElementById("edit-color").value,
  };
  try {
    await api(`/categories/${editingId}`, { method: "PATCH", body });
    closeEditModal();
    showToast("Категория сохранена", "success");
    await loadCategories();
  } catch (err) {
    showError(err.message);
  }
}

async function addCategory(e) {
  // Создание новой категории
  e.preventDefault();
  const body = {
    name: document.getElementById("cat-name").value.trim(),
    kind: document.getElementById("cat-kind").value,
    color: document.getElementById("cat-color").value,
  };
  try {
    await api("/categories", { method: "POST", body });
    e.target.reset();
    document.getElementById("cat-color").value = "#6366f1";
    await loadCategories();
  } catch (err) {
    showError(err.message);
  }
}

function bindEditBackdrop() {
  // Закрытие модалки по клику на фон
  const backdrop = document.getElementById("cat-edit-modal");
  backdrop.addEventListener("click", (e) => {
    if (e.target === backdrop) closeEditModal();
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initUserMenu();
  setActiveNav();
  bindEditBackdrop();
  document.getElementById("cat-form").addEventListener("submit", addCategory);
  document.getElementById("edit-form").addEventListener("submit", saveEdit);
  document.getElementById("edit-cancel").addEventListener("click", closeEditModal);
  document.getElementById("cat-table-body").addEventListener("click", async (e) => {
    const id = e.target.dataset?.id;
    if (!id) return;
    if (e.target.classList.contains("btn-edit")) {
      const rows = await api("/categories");
      const cat = rows.find((c) => String(c.id) === id);
      if (cat) openEditModal(cat);
    }
    if (e.target.classList.contains("btn-del")) {
      if (!confirm("Удалить категорию?")) return;
      try {
        await api(`/categories/${id}`, { method: "DELETE" });
        await loadCategories();
      } catch (err) {
        showError(err.message);
      }
    }
  });
  loadCategories().catch((e) => showError(e.message));
});