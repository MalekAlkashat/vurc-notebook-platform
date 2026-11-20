"use strict";

export function alertCenter({ openAdmin }) {
  const $ = id => document.getElementById(id);
  let admin = false, data = null, problem = null, timer = null, generation = 0, showIgnored = false, checked = false;
  const key = "notebook-ignored-notices:" + location.origin;
  let ignored = [];
  try { const saved = JSON.parse(localStorage.getItem(key) || "[]"); if (Array.isArray(saved)) ignored = saved.filter(item => typeof item === "string").slice(-100); } catch { /* Optional browser preference. */ }
  const fingerprint = item => JSON.stringify([item.id, item.title, item.message, item.action]);
  const isIgnored = item => item.severity !== "critical" && ignored.includes(fingerprint(item));
  const element = (tag, text, className) => {
    const result = document.createElement(tag);
    if (text !== undefined) result.textContent = text;
    if (className) result.className = className;
    return result;
  };
  function saveIgnored() { try { localStorage.setItem(key, JSON.stringify(ignored)); } catch { /* Ignore works in this tab. */ } }
  function list(target, items) {
    const signature = JSON.stringify([checked, items.map(item => [item, isIgnored(item)])]);
    if (target.dataset.signature === signature) return;
    target.dataset.signature = signature;
    target.replaceChildren();
    if (!items.length) { target.append(element("p", checked ? "No active alerts. Status checks continue automatically." : "Checking status…", "alert-empty")); return; }
    for (const item of items) {
      const card = element("article", undefined, "alert-card " + item.severity + (isIgnored(item) ? " ignored" : ""));
      card.append(element("p", item.severity === "critical" ? "Critical · Action needed" : isIgnored(item) ? "Notice · Ignored" : "Notice · Optional", "alert-severity"));
      card.append(element("h3", item.title), element("p", item.message), element("p", item.action, "alert-action"));
      if (item.severity !== "critical" && !isIgnored(item)) {
        const button = element("button", "Ignore notice", "quiet");
        button.type = "button";
        button.onclick = () => { ignored = [...ignored, fingerprint(item)].slice(-100); saveIgnored(); render(); };
        card.append(button);
      }
      target.append(card);
    }
  }
  function render() {
    const all = [...(problem ? [problem] : []), ...(data?.alerts || [])];
    const active = all.filter(item => !isIgnored(item));
    const critical = active.filter(item => item.severity === "critical").length;
    const notices = active.length - critical;
    const noticeLabel = notices === 1 ? "notice" : "notices";
    const button = $("alert-toggle");
    button.className = "alert-indicator " + (critical ? "critical" : active.length ? "warning" : "clear");
    button.textContent = !checked ? "Checking alerts…" : critical ? `! ${critical} critical${notices ? ` · ${notices} ${noticeLabel}` : ""}` : `Alerts · ${active.length}`;
    button.setAttribute("aria-label", checked ? `${critical} critical ${critical === 1 ? "alert" : "alerts"}, ${notices} ${noticeLabel}. Open alerts` : "Checking alerts. Open alerts");
    const announcement = active.filter(item => item.severity === "critical").map(item => item.title).join(". ");
    if ($("critical-announcement").textContent !== announcement) $("critical-announcement").textContent = announcement;
    list($("alert-popover-list"), active);
    list($("dashboard-alert-list"), showIgnored ? all : active);
    $("dashboard-alert-summary").textContent = checked ? `${critical} critical · ${notices} ${noticeLabel}` : "Checking alerts…";
    $("show-ignored").textContent = showIgnored ? "Hide ignored notices" : "Show ignored notices";
    $("restore-notices").hidden = !ignored.length;
    $("alerts-admin-link").hidden = !admin;
    $("alerts-sign-in").hidden = problem?.id !== "session-expired";
    $("dashboard-checked").textContent = data ? `Last checked ${new Date(data.checked_at).toLocaleString()}${problem ? " · status may be out of date" : " · refreshes every 15 seconds"}` : "Waiting for a successful status check.";
    $("dashboard-server").textContent = problem ? "Status unavailable" : checked ? "Responding" : "Checking";
    $("dashboard-storage").textContent = data ? data.checks.storage_ok ? "Readable" : "Needs attention" : "Not checked";
    $("dashboard-renderer").textContent = data ? data.checks.renderer_ready ? "Ready" : "Unavailable" : "Not checked";
    if (data) {
      const counts = data.checks.counts;
      $("notebook-count").textContent = `${counts.issues || 0} issues · ${counts.entries || 0} entries in the current notebook`;
      const backup = data.backup;
      $("backup-status").textContent = (backup.error || backup.message) + (backup.last_success ? ` Last verified: ${new Date(backup.last_success).toLocaleString()}.` : "");
      $("backup-status").classList.toggle("error", Boolean(backup.error));
      $("backup-now").disabled = Boolean(problem) || !backup.enabled || backup.busy;
      $("dashboard-backup").textContent = backup.error ? "Needs attention" : backup.busy ? "Preparing" : !backup.enabled ? "Not configured" : backup.last_success ? "Verified locally" : "Waiting";
    } else {
      $("backup-now").disabled = true;
      $("backup-status").textContent = "Backup status is unavailable until an administrator status check succeeds.";
      $("dashboard-backup").textContent = "Not checked";
    }
    $("dashboard-refresh").disabled = false;
  }
  async function refresh() {
    clearTimeout(timer);
    const current = ++generation;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 8000);
    try {
      const response = await fetch(admin ? "/api/alerts" : "/api/health", { signal: controller.signal, cache: "no-store" });
      if (current !== generation) return;
      if (response.status === 401 || response.status === 403) {
        data = null;
        problem = { id: "session-expired", severity: "critical", title: "Sign in again to continue", message: "Your session has ended. Keep any unsaved writing open before signing in again.", action: "Copy unsaved text somewhere safe, then sign in again." };
      } else {
        if (!response.ok) throw new Error("Status unavailable");
        const result = await response.json();
        if (current !== generation) return;
        if (admin) data = result;
        problem = null;
      }
    } catch {
      if (current !== generation) return;
      problem = { id: "connection-lost", severity: "critical", title: "Notebook status cannot be reached", message: "The connection or server may be unavailable. A successful save cannot be assumed.", action: "Keep unsaved writing open. Status will retry automatically; check the connection and server if this continues." };
    } finally {
      clearTimeout(timeout);
      if (current === generation) { checked = true; render(); timer = setTimeout(refresh, 15000); }
    }
  }
  $("alert-toggle").onclick = () => $("alert-popover").showModal();
  $("close-alerts").onclick = () => $("alert-popover").close();
  $("alerts-admin-link").onclick = () => { $("alert-popover").close(); openAdmin(); };
  $("show-ignored").onclick = () => { showIgnored = !showIgnored; render(); };
  $("restore-notices").onclick = () => { ignored = []; saveIgnored(); render(); };
  $("dashboard-refresh").onclick = () => { $("dashboard-refresh").disabled = true; refresh(); };
  window.addEventListener("online", refresh);
  window.addEventListener("offline", refresh);
  return {
    refresh,
    setRole(value) { if (admin !== Boolean(value)) { admin = Boolean(value); data = null; problem = null; checked = false; render(); refresh(); } },
  };
}
