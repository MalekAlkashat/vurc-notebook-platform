"use strict";
const reveal = document.getElementById("reveal");
reveal?.addEventListener("click", () => {
  const field = document.getElementById("password");
  const showing = field.type === "text";
  field.type = showing ? "password" : "text";
  reveal.setAttribute("aria-label", showing ? "Show password" : "Hide password");
});
document.getElementById("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = document.getElementById("login-error");
  const submit = event.currentTarget.querySelector('button[type="submit"]');
  if (submit.disabled) return;
  submit.disabled = true;
  error.textContent = "";
  try {
    const response = await fetch("/api/admin/login", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: document.getElementById("username").value, password: document.getElementById("password").value }) });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Sign-in failed.");
    location.assign("/");
  } catch (failure) {
    error.textContent = failure.message || "Could not reach the notebook.";
    submit.disabled = false;
  }
});
