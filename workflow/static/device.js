"use strict";
async function join() {
  const token = location.hash.slice(1);
  history.replaceState(null, "", "/");
  if (!token) return;
  const status = document.getElementById("device-status");
  status.textContent = "Opening Pitboard...";
  try {
    const response = await fetch("/api/devices/enroll", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({token})
    });
    if (!response.ok) throw new Error((await response.json()).error);
    location.replace("/");
  } catch (error) {
    status.textContent = error.message || "Ask for a fresh device link.";
  }
}
if (location.pathname === "/join") join();
