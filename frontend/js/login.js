import { getToken, setToken } from "./auth.js";
import { showError } from "./api.js";

if (getToken()) {
  window.location.replace("/");
}

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;
  const body = new URLSearchParams();
  body.set("username", email);
  body.set("password", password);
  try {
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Ошибка входа");
    setToken(data.access_token);
    window.location.replace("/");
  } catch (err) {
    showError(err.message);
  }
});