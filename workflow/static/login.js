"use strict";
document.getElementById("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = document.getElementById("login-error");
  error.textContent = "";
  try {
    const response = await fetch("/api/admin/login", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: document.getElementById("username").value, password: document.getElementById("password").value }) });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Sign-in failed.");
    location.assign("/");
  } catch (failure) { error.textContent = failure.message || "Could not reach the notebook."; }
});
