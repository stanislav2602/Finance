import { clearToken, getToken, isAuthPage } from "./auth.js";

const API_PREFIX = "/api";

export async function api(path, options = {}) {
  // HTTP-запрос к API с разбором ошибок
  const url = path.startsWith("/") ? `${API_PREFIX}${path}` : `${API_PREFIX}/${path}`;
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.body);
  }
  const res = await fetch(url, { ...options, headers });
  if (res.status === 401 && !isAuthPage()) {
    clearToken();
    window.location.replace("/pages/login.html");
    throw new Error("Требуется вход");
  }
  if (res.status === 204) return null;
  let data = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }
  if (!res.ok) {
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d.msg).join("; ")
          : "Ошибка запроса";
    throw new Error(message);
  }
  return data;
}

export function formatRub(value) {
  // Форматирование суммы в рублях
  const n = Number(value);
  return new Intl.NumberFormat("ru-RU", {
    style: "currency",
    currency: "RUB",
    maximumFractionDigits: 2,
  }).format(Number.isFinite(n) ? n : 0);
}

export function currentYearMonth() {
  // Текущий год и месяц
  const d = new Date();
  return { year: d.getFullYear(), month: d.getMonth() + 1 };
}

export function monthInputValue(year, month) {
  // Значение для input type="month"
  return `${year}-${String(month).padStart(2, "0")}`;
}

export function parseMonthInput(value) {
  // Разбор значения input type="month"
  const [y, m] = value.split("-").map(Number);
  return { year: y, month: m };
}

export function setTableLoading(tbody, colSpan, loading = true) {
  // Строка «Загрузка…» в таблице
  if (!tbody) return;
  tbody.innerHTML = loading
    ? `<tr><td colspan="${colSpan}" class="empty">Загрузка…</td></tr>`
    : "";
}

export function escapeHtml(text) {
  // Экранирование текста для вставки в HTML
  if (text == null || text === "") return "—";
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

let toastTimer;
export function showToast(message, variant = "error") {
  // Всплывающее уведомление
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    el.className = "toast";
    document.body.appendChild(el);
  }
  el.textContent = message;
  el.style.background = variant === "success" ? "var(--income)" : "var(--danger)";
  el.classList.add("is-visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("is-visible"), 4500);
}

export function showError(message) {
  // Уведомление об ошибке
  showToast(message, "error");
}