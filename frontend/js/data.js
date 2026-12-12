import { api, showError, showToast } from "./api.js";
import { getToken, initUserMenu, requireAuth } from "./auth.js";

requireAuth();

function setActiveNav() {
  // Подсветка пункта «Данные» в меню
  document.querySelectorAll(".nav a").forEach((a) => {
    a.classList.toggle("is-active", a.dataset.nav === "data");
  });
}

async function exportJson() {
  // Скачивание файла бэкапа через API
  try {
    const res = await fetch("/api/backup/export", {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!res.ok) throw new Error("Не удалось сформировать экспорт");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "finance-backup.json";
    a.click();
    URL.revokeObjectURL(url);
    showToast("Файл сохранён", "success");
  } catch (e) {
    showError(e.message);
  }
}

function readFileAsText(file) {
  // Чтение выбранного файла как текст
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error("Не удалось прочитать файл"));
    reader.readAsText(file, "UTF-8");
  });
}

async function importJson() {
  // Замена всех данных из JSON-файла
  const input = document.getElementById("import-json");
  const file = input.files?.[0];
  if (!file) {
    showError("Выберите JSON-файл");
    return;
  }
  if (
    !confirm(
      "Все текущие категории, операции и бюджеты будут удалены и заменены данными из файла. Продолжить?"
    )
  ) {
    return;
  }
  try {
    const text = await readFileAsText(file);
    const payload = JSON.parse(text);
    const result = await api("/backup/import", { method: "POST", body: payload });
    showToast(
      `Импорт: ${result.categories} кат., ${result.transactions} опер., ${result.budgets} бюдж.`,
      "success"
    );
    input.value = "";
  } catch (e) {
    showError(e.message);
  }
}

async function importCsv() {
  // Загрузка операций из CSV на сервер
  const input = document.getElementById("import-csv");
  const file = input.files?.[0];
  const log = document.getElementById("csv-result");
  if (!file) {
    showError("Выберите CSV-файл");
    return;
  }
  try {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch("/api/import/csv", {
      method: "POST",
      headers: { Authorization: `Bearer ${getToken()}` },
      body: form,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Ошибка импорта");
    let text = `Импортировано: ${data.imported}. Пропущено: ${data.skipped}.`;
    if (data.errors?.length) {
      text += `\n\nОшибки:\n${data.errors.join("\n")}`;
    }
    log.textContent = text;
    log.hidden = false;
    showToast(`CSV: добавлено ${data.imported} операций`, "success");
    input.value = "";
  } catch (e) {
    showError(e.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  initUserMenu();
  setActiveNav();
  document.getElementById("btn-export").addEventListener("click", exportJson);
  document.getElementById("btn-import-json").addEventListener("click", importJson);
  document.getElementById("btn-import-csv").addEventListener("click", importCsv);
});