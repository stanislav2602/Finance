const TOKEN_KEY = "finance_access_token";

export function getToken() {
  // JWT из sessionStorage
  return sessionStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  // Сохранение JWT после входа
  sessionStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  // Выход — удаление токена
  sessionStorage.removeItem(TOKEN_KEY);
}

export function isAuthPage() {
  // Страницы входа и регистрации
  const path = window.location.pathname;
  return path.includes("login.html") || path.includes("register.html");
}

export function requireAuth() {
  // Редирект на логин без токена
  if (isAuthPage()) return;
  if (!getToken()) {
    window.location.replace("/pages/login.html");
  }
}

export async function initUserMenu() {
  // Имя пользователя и кнопка выхода в шапке
  if (isAuthPage()) return;
  const label = document.getElementById("user-label");
  const logoutBtn = document.getElementById("btn-logout");
  if (!label) return;
  try {
    const res = await fetch("/api/auth/me", {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!res.ok) throw new Error("unauthorized");
    const user = await res.json();
    label.textContent = user.display_name;
  } catch {
    clearToken();
    window.location.replace("/pages/login.html");
    return;
  }
  if (logoutBtn) {
    logoutBtn.addEventListener("click", (e) => {
      e.preventDefault();
      clearToken();
      window.location.replace("/pages/login.html");
    });
  }
}