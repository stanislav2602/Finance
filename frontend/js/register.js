import { api, showError, showToast } from "./api.js";
import { getToken } from "./auth.js";

if (getToken()) {
  window.location.replace("/");
}

document.getElementById("register-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;
  const display_name = document.getElementById("display-name").value.trim() || null;
  try {
    await api("/auth/register", {
      method: "POST",
      body: { email, password, display_name },
    });
    showToast("Аккаунт создан. Войдите.", "success");
    setTimeout(() => {
      window.location.href = "/pages/login.html";
    }, 800);
  } catch (err) {
    showError(err.message);
  }
});