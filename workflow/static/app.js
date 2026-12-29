"use strict";
import { renderEntryWriting, renderGallery } from "./presentation.js";
import { captureView } from "./capture.js";
import { synthesisView } from "./synthesis.js";
import { alertCenter } from "./alerts.js";
import { deviceDrafts } from "./drafts.js";

const $ = (id) => document.getElementById(id);
$("platform-logout").onclick = async () => {
  try { await request("/api/admin/logout", {}); location.assign("/"); }
  catch (error) { status(error.message, true); }
};
const detailFields = {
  test_question: "Question being tested", test_method: "Method",
  test_configuration: "Configuration", test_results: "Results",
  decision_choice: "Chosen action", decision_basis: "Reasons and supporting evidence"
};
let notebook = { members: [], issues: [], entries: [], assets: [], editions: [], jobs: [], syntheses: [] };
let selectedIssue = null;
let selectedEntry = null;
let correctingEntry = null;
let attachedAssets = [];
let editorDirty = false;
let uploading = false;
let pendingAssetFile = null;
let uploadedDraftFiles = [];
let activeJobId = null;
let jobTimer = null;
const alerts = alertCenter({ openAdmin: () => publicationView(true) });
const writerCookie = "notebook_writer_" + (location.port || "default");
const writerPreference = "notebook-test-member";
let selectedMember = readWriter();
const synthesis = synthesisView({ notebook: () => notebook, issue: () => selectedIssue,
  member: () => selectedMember, request, refresh: refreshState, status, chooseEntry, clearDraft:()=>drafts.clear("synthesis") });

const capture = captureView({state: () => notebook, issue: () => selectedIssue, member: () => selectedMember,
  request, refresh: refreshState, status, open: chooseEntry, chooseIssue, createIssue: openIssueForm, base64: fileBase64,
  clearDraft:()=>drafts.clear("capture"),cacheDraft:()=>drafts.flush(),clearDrawingDraft:()=>drafts.clear("drawing")});

const drafts = deviceDrafts({scope:()=>notebook.draft_scope, member:()=>selectedMember,
  memberName:()=>notebook.members.find(item=>item.member_id===selectedMember)?.display_name || "Name not chosen"});
function recoveryContext(member, issue) {
  editorDirty = false; pendingAssetFile=null; uploadedDraftFiles=[]; synthesis.close(true); capture.discard();
  selectedMember = notebook.members.some(item=>item.member_id===member) ? member : "";
  rememberWriter(selectedMember); renderMembers();
  chooseIssue(notebook.issues.some(item=>item.issue_id===issue) ? issue : null);
}
drafts.register("capture", {snapshot:()=>capture.draft(), restore:(value,files,member)=>{
  recoveryContext(member,value.issueId); capture.restore(value,files);
}, discard:()=>capture.discard()});
drafts.register("drawing", {snapshot:()=>capture.drawing.draft(),restore:(value,files,member)=>{
  recoveryContext(member,value.issueId);capture.drawing.restore(value);
},discard:()=>capture.drawing.discard()});
drafts.register("entry", {snapshot:()=>{
  if (!editorDirty && !pendingAssetFile) return null;
  const fields = Object.fromEntries([...$("entry-form").elements].filter(input=>input.id && !["file","submit","button"].includes(input.type))
    .map(input=>[input.id,input.type==="checkbox" ? input.checked : input.value]));
  return {value:{issueId:selectedIssue, fields, body:$("entry-body").value, assets:[...attachedAssets],
    correction:correctingEntry ? {entry_id:correctingEntry.entry_id,source_revision:correctingEntry.source_revision} : null},
    files:[...uploadedDraftFiles.filter(item=>attachedAssets.includes(item.asset.asset_id)),
      ...(pendingAssetFile ? [{file:pendingAssetFile,caption:$("asset-caption").value}] : [])]};
}, restore:(value,files,member)=>{
  if (value.correction && !notebook.entries.some(item=>item.entry_id===value.correction.entry_id)) throw new Error("The original entry is unavailable. This correction draft was retained.");
  if (!notebook.issues.some(item=>item.issue_id===value.issueId)) throw new Error("This entry's issue is unavailable. The device draft was retained.");
  if (!notebook.members.some(item=>item.member_id===member)) throw new Error("This draft's writer is unavailable. The device draft was retained.");
  recoveryContext(member,value.issueId);
  openEditor(value.correction ? notebook.entries.find(item=>item.entry_id===value.correction.entry_id) : null);
  correctingEntry = value.correction;
  for (const [id,value] of Object.entries(value.fields)) { const input=$(id); if (!input || !$("entry-form").contains(input)) continue; if (input.type==="checkbox") input.checked=value; else input.value=value; }
  attachedAssets=[...value.assets]; pendingAssetFile=files.find(item=>!item.asset)?.file || null;
  uploadedDraftFiles=files.filter(item=>item.asset);
  renderAssetList($("pending-assets"),attachedAssets,true); dateMode(); editorType(); editorDirty=true;
  feedback($("upload-feedback"),pendingAssetFile ? `Recovered file: ${pendingAssetFile.name}. Choose Upload to attach it.` : "");
  feedback($("entry-feedback"),"Recovered from this device. Corrections retain their original revision checks.");
}, discard:()=>{editorDirty=false; pendingAssetFile=null; uploadedDraftFiles=[]; $("entry-form").hidden=true;}});
drafts.register("synthesis", {snapshot:()=>synthesis.draft(), restore:(value,files,member)=>{
  if (!notebook.issues.some(item=>item.issue_id===value.issueId)) throw new Error("This synthesis issue is unavailable. The device draft was retained.");
  if (!notebook.members.some(item=>item.member_id===member)) throw new Error("This draft's writer is unavailable. The device draft was retained.");
  recoveryContext(member,value.issueId); capture.leave(); synthesis.restore(value);
}, discard:()=>synthesis.close(true)});

function readWriter() {
  try {
    const cookie = document.cookie.split("; ").find(part => part.startsWith(writerCookie + "="));
    if (cookie) return decodeURIComponent(cookie.slice(writerCookie.length + 1));
  } catch { /* Cookie access can be blocked by the browser. */ }
  try { return localStorage.getItem(writerPreference) || ""; } catch { return ""; }
}

function rememberWriter(value) {
  try {
    document.cookie = writerCookie + "=" + encodeURIComponent(value)
      + "; Path=/; SameSite=Strict; Max-Age=" + (value ? 15552000 : 0)
      + (location.protocol === "https:" ? "; Secure" : "");
  } catch { /* Keep the in-memory selection when cookies are unavailable. */ }
  try {
    if (value) localStorage.setItem(writerPreference, value);
    else localStorage.removeItem(writerPreference);
  } catch { /* Storage is optional. */ }
}

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

async function request(path, payload) {
  let response;
  try {
    response = await fetch(path, payload === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
    });
  } catch { throw new Error("The local server could not be reached. Check that it is running, then retry."); }
  let result;
  try { result = await response.json(); } catch { throw new Error("The server returned an unreadable response."); }
  if (!response.ok) throw new Error(result.error || `The request failed (${response.status}).`);
  return result;
}

function status(message, error = false) {
  $("global-status").textContent = message;
  $("global-status").classList.toggle("error", error);
}

function feedback(element, message, error = false) {
  element.textContent = message;
  element.classList.toggle("error", error);
}

function formBusy(form, busy) {
  for (const control of form.querySelectorAll("button,input,select,textarea")) control.disabled = busy;
  form.setAttribute("aria-busy", String(busy));
}

function memberRequired() {
  if (selectedMember) return true;
  status("Choose the student who is writing before saving or building a notebook.", true);
  $("member-select").focus();
  return false;
}

function discardEditor() {
  if (editorDirty && !window.confirm("Discard the unsaved changes in this entry form?")) return false;
  if (!synthesis.close()) return false;
  if (!capture.leave()) return false;
  editorDirty = false;
  return true;
}

function authorNames(record) {
  return (record.authors || []).map((id) => notebook.members.find((member) => member.member_id === id)?.display_name || id).join(", ");
}

function workDate(record) { return record.work_time?.start || record.work_date || ""; }
function timeLabel(record) { return record.work_time?.reported_label || record.time_label || ""; }
function entryDate(record) { return workDate(record) || timeLabel(record) || "Work date unknown"; }
function receivedDate(value) {
  if (!value) return "Not supplied";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function updateAvailability() {
  const writerReady = Boolean(selectedMember);
  const canBuild = notebook.admin && notebook.entries.length > 0 && notebook.runtime_ready;
  $("new-entry").disabled = !writerReady || !selectedIssue;
  $("preview-notebook").disabled = !canBuild;
  $("create-edition").disabled = !canBuild;
  $("save-entry").disabled = uploading;
  $("upload-asset").disabled = uploading;
}

async function refreshState(initial = false) {
  const refresh = $("refresh-state");
  refresh.disabled = true;
  refresh.textContent = "Refreshing…";
  try {
    notebook = await request("/api/state");
    document.title = `${notebook.team?.name || "Engineering"} notebook`;
    for (const key of ["members", "issues", "entries", "assets", "editions", "jobs", "syntheses", "inbox"]) notebook[key] ||= [];
    if (!notebook.members.some((member) => member.member_id === selectedMember)) selectedMember = "";
    if (selectedIssue && !notebook.issues.some((issue) => issue.issue_id === selectedIssue)) selectedIssue = null;
    if (initial) rememberWriter(selectedMember);
    if (selectedEntry && !notebook.entries.some((entry) => entry.entry_id === selectedEntry)) selectedEntry = null;
    renderMembers(); renderIndexes(); renderEditions(); updateAvailability();
    alerts.setRole(notebook.admin);
    drafts.enable();
    if (!notebook.admin && !$("publication").hidden) publicationView(false);
    $("notebook-count").textContent = `${notebook.issues.length} ${notebook.issues.length === 1 ? "issue" : "issues"} · ${notebook.entries.length} ${notebook.entries.length === 1 ? "entry" : "entries"} in the current notebook`;
    if (!notebook.runtime_ready) status("Writing and saving are available. PDF building needs the local renderer runtime to be set up.");
    if (initial) {
      selectedIssue = null;
      chooseIssue(selectedIssue);
      if (notebook.admin) publicationView(true);
      else if (!document.querySelector("dialog[open]")) setBrowse(true);
      const unfinished = notebook.jobs.find((job) => ["queued", "running"].includes(job.status));
      if (unfinished) watchJob(unfinished);
    }
    $("inbox").textContent = notebook.inbox.length ? "Inbox · " + notebook.inbox.length : "Inbox";
    if (!$("capture-panel").hidden) capture.render();
    else if (selectedEntry && $("entry-form").hidden) renderEntry();
    else if (selectedIssue && $("entry-form").hidden && !synthesis.isEditing()) showSynthesis();
    return true;
  } catch (error) {
    status(error.message, true);
    if (initial) {
      for (const list of ["issue-list", "entry-list", "edition-list"]) $(list).replaceChildren(node("li", "Could not load. Use Refresh to retry.", "empty"));
      $("notebook-count").textContent = "Notebook unavailable";
    }
    return false;
  } finally {
    refresh.disabled = false;
    refresh.textContent = "Refresh";
  }
}

function renderMembers() {
  const select = $("member-select");
  select.replaceChildren(new Option("Choose your name", ""));
  for (const member of notebook.members) select.add(new Option(member.display_name, member.member_id));
  select.value = selectedMember;
}

function indexRow(title, metadata, selected, action) {
  const item = node("li");
  const button = node("button", undefined, "row-button");
  button.type = "button";
  button.setAttribute("aria-pressed", String(selected));
  button.append(node("span", title, "row-title"), node("span", metadata, "row-meta"));
  button.addEventListener("click", action);
  item.append(button);
  return item;
}

function renderIndexes() {
  const issues = $("issue-list");
  issues.replaceChildren();
  if (!notebook.issues.length) issues.append(node("li", "No issues yet. Create one when you have a question to investigate.", "empty"));
  const issueQuery = $("directory-search").value.trim().toLocaleLowerCase();
  const visibleIssues = notebook.issues.filter(issue => (issue.title + " " + issue.purpose).toLocaleLowerCase().includes(issueQuery));
  if (notebook.issues.length && !visibleIssues.length) issues.append(node("li", "No matching issues.", "empty"));
  for (const issue of visibleIssues) {
    const count = issue.entry_count ?? notebook.entries.filter((entry) => entry.primary_issue === issue.issue_id).length;
    issues.append(indexRow(issue.title, `${issue.state || "open"} · ${count} ${count === 1 ? "entry" : "entries"}`, issue.issue_id === selectedIssue, () => {
      chooseIssue(issue.issue_id);
      if (window.matchMedia("(max-width: 650px)").matches && !$("capture-panel").hidden) $("workspace").focus();
    }));
  }
  const query = $("entry-search").value.toLocaleLowerCase();
  const entries = notebook.entries.filter((entry) => (!selectedIssue || entry.primary_issue === selectedIssue) && `${entry.title}\n${entry.body}`.toLocaleLowerCase().includes(query));
  const list = $("entry-list");
  list.replaceChildren();
  if (!entries.length) list.append(node("li", query ? "No entries match this filter." : selectedIssue ? "No entries for this issue. Use Write entry to record the work." : "Choose an issue to begin writing.", "empty"));
  for (const entry of entries) list.append(indexRow(entry.title, `${entry.entry_type} · ${entryDate(entry)}`, entry.entry_id === selectedEntry, () => chooseEntry(entry.entry_id)));
  renderIssueContext();
}

function renderIssueContext() {
  const issue = notebook.issues.find((record) => record.issue_id === selectedIssue);
  $("issue-context").hidden = !issue || (!selectedEntry && $("entry-form").hidden);
  if (issue) {
    $("context-title").textContent = issue.title;
    $("context-purpose").textContent = issue.purpose;
  }
}

function chooseIssue(id) {
  if (capture.busy()) return;
  if ($("capture-panel").hidden && !discardEditor()) return;
  publicationView(false);
  selectedIssue = id; selectedEntry = null; correctingEntry = null;
  $("entry-form").hidden = true;
  $("entry-detail").hidden = true;
  $("workspace-empty").hidden = true;
  $("evidence-feedback").hidden = true;
  renderIndexes(); updateAvailability();
  $("issue-context").hidden = true;
  $("inbox").setAttribute("aria-pressed", String(!id));
  capture.render();
  setBrowse(false);
}

function showSynthesis() {
  $("workspace-empty").hidden = true;
  $("entry-detail").hidden = true;
  $("issue-context").hidden = true;
  $("synthesis-purpose").textContent = notebook.issues.find((issue) => issue.issue_id === selectedIssue)?.purpose || "";
  synthesis.render();
}

function chooseEntry(id) {
  if (!discardEditor()) return;
  setBrowse(false);
  publicationView(false);
  selectedEntry = id;
  const entry = notebook.entries.find((record) => record.entry_id === id);
  if (entry) selectedIssue = entry.primary_issue;
  correctingEntry = null;
  $("entry-form").hidden = true;
  $("workspace-empty").hidden = true;
  $("evidence-feedback").hidden = true;
  renderIndexes(); renderEntry(); updateAvailability();
}

function metadataPair(list, label, value) {
  list.append(node("dt", label), node("dd", value));
}

function renderEntry() {
  const entry = notebook.entries.find((record) => record.entry_id === selectedEntry);
  $("entry-detail").hidden = !entry;
  if (!entry) return;
  $("detail-title").textContent = entry.title;
  $("detail-kind").textContent = `${entry.entry_type} · saved source`;
  const metadata = $("detail-metadata"); metadata.replaceChildren();
  metadataPair(metadata, "Writer", authorNames(entry));
  metadataPair(metadata, "Work date", entryDate(entry));
  const technical = $("detail-technical"); technical.replaceChildren();
  metadataPair(technical, "First received", receivedDate(entry.submitted_at));
  metadataPair(technical, "Revision received", receivedDate(entry.revision_received_at));
  metadataPair(technical, "Source revision", entry.source_revision);
  $("record-details").open = false;
  $("detail-assets").open = false;
  renderEntryWriting($("detail-body"), entry.body);
  const draft = notebook.syntheses.find((item) => item.issue_id === entry.primary_issue);
  renderGallery($("detail-gallery"), (entry.assets || []).map((id) => ({ asset_id: id,
    caption: draft?.figures.find((figure) => figure.asset_id === id)?.caption || notebook.assets.find((asset) => asset.asset_id === id)?.caption })), notebook.assets);
  const extra = $("detail-extra"); extra.replaceChildren();
  for (const [key, label] of Object.entries(detailFields)) {
    if (entry[key] === undefined || entry[key] === "") continue;
    const section = node("section", undefined, "detail-field");
    section.append(node("h3", label), node("p", entry[key], "source-text"));
    extra.append(section);
  }
  $("correct-entry").disabled = !selectedMember;
  $("detail-assets").hidden = !(entry.assets || []).length;
  renderAssetList($("detail-asset-list"), entry.assets || [], false);
  $("history-panel").open = false;
  $("revision-list").replaceChildren(node("p", "Open history to load the saved revisions.", "empty"));
  $("history-panel").dataset.entryId = entry.entry_id;
  $("history-panel").dataset.loaded = "false";
}

function artifactLink(label, url) {
  const link = node("a", label);
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener";
  return link;
}

function renderAssetList(list, ids, removable) {
  list.replaceChildren();
  for (const id of ids) {
    const asset = notebook.assets.find((record) => record.asset_id === id);
    const item = node("li");
    const info = node("div", undefined, "asset-info");
    info.append(asset ? artifactLink(asset.filename || id, asset.url || `/assets/${encodeURIComponent(id)}`) : node("span", id));
    if (asset?.caption) info.append(node("span", asset.caption, "asset-caption"));
    if (asset?.sha256) info.append(node("span", `SHA-256 ${asset.sha256}`, "asset-hash"));
    item.append(info);
    if (removable) {
      const remove = node("button", "Detach", "quiet"); remove.type = "button";
      remove.setAttribute("aria-label", `Detach ${asset?.filename || id} from this entry`);
      remove.addEventListener("click", () => {
        attachedAssets = attachedAssets.filter((assetId) => assetId !== id);
        editorDirty = true; renderAssetList(list, attachedAssets, true);
      });
      item.append(remove);
    }
    list.append(item);
  }
}

function renderEditions() {
  const list = $("edition-list"); list.replaceChildren();
  if (!notebook.editions.length) list.append(node("li", "No fixed editions yet. Preview the current PDF first, then create an edition when you want a retained snapshot.", "empty"));
  for (const edition of notebook.editions) {
    const item = node("li");
    const description = node("div");
    description.append(node("div", edition.label || "Fixed edition", "edition-label"));
    description.append(node("div", `${receivedDate(edition.created_at)} · ${edition.status}${edition.entry_count !== undefined ? ` · ${edition.entry_count} ${edition.entry_count === 1 ? "entry" : "entries"}` : ""}`, "edition-meta"));
    if (edition.status === "failed") description.append(node("div", edition.error || "Build failed. Create a new edition to retry.", "edition-meta"));
    item.append(description);
    const links = node("div", undefined, "artifact-links");
    if (edition.status === "complete") addArtifactLinks(links, edition);
    if (["queued", "running"].includes(edition.status)) {
      const progress = node("button", "View progress", "quiet"); progress.type = "button";
      progress.addEventListener("click", () => watchJob(edition));
      links.append(progress);
    }
    item.append(links); list.append(item);
  }
}

function addArtifactLinks(container, job) {
  container.append(artifactLink(job.reading_url ? "Read PDF" : "Original-entry PDF", job.reading_url || job.pdf_url));
  const details = node("details", undefined, "artifact-details"); details.append(node("summary", "Files and sources"));
  const links = node("div", undefined, "artifact-links");
  for (const [label, key] of [["Original-entry PDF", "pdf_url"], ["LaTeX", "tex_url"], ["Manifest", "manifest_url"], ["Source snapshot", "bundle_url"], ["Synthesis snapshot", "synthesis_url"]]) {
    if (job[key]) links.append(artifactLink(label, job[key]));
  }
  details.append(links); container.append(details);
}

function editorType() {
  $("test-fields").hidden = $("entry-type").value !== "test";
  $("decision-fields").hidden = $("entry-type").value !== "decision";
}

function dateMode() {
  const unknown = $("unknown-date").checked;
  $("work-date").disabled = unknown;
  $("work-date").required = !unknown;
  $("time-label").required = unknown;
}

function openEditor(entry = null) {
  if (!memberRequired() || !selectedIssue || !discardEditor()) return;
  setBrowse(false);
  publicationView(false);
  const form = $("entry-form"); form.reset();
  correctingEntry = entry;
  pendingAssetFile = null;
  uploadedDraftFiles = [];
  attachedAssets = [...(entry?.assets || [])];
  $("editor-title").textContent = entry ? "Correct this entry" : "New entry";
  $("editor-kind").textContent = entry ? "Correction to a saved entry" : "Student writing";
  $("correction-notice").hidden = !entry;
  $("correction-reason-field").hidden = !entry;
  $("correction-reason").required = Boolean(entry);
  $("save-entry").textContent = entry ? "Save correction" : "Save entry";
  for (const key of ["title", "body", "entry_type", ...Object.keys(detailFields)]) {
    if (form.elements[key]) form.elements[key].value = entry?.[key] ?? (key === "entry_type" ? "update" : "");
  }
  $("work-date").value = entry ? workDate(entry) : "";
  $("unknown-date").checked = entry ? !workDate(entry) : false;
  $("time-label").value = entry ? timeLabel(entry) : "";
  dateMode(); editorType();
  feedback($("entry-feedback"), ""); feedback($("upload-feedback"), "");
  renderAssetList($("pending-assets"), attachedAssets, true);
  form.hidden = false;
  renderIssueContext();
  $("entry-detail").hidden = true;
  $("workspace-empty").hidden = true;
  $("evidence-feedback").hidden = true;
  editorDirty = false;
  $("entry-title").focus();
}

function entryPayload() {
  const form = $("entry-form");
  const payload = {
    member_id: selectedMember, primary_issue: selectedIssue,
    title: form.elements.title.value, entry_type: form.elements.entry_type.value,
    body: form.elements.body.value, work_date: $("unknown-date").checked ? null : $("work-date").value,
    time_label: $("time-label").value || $("work-date").value, assets: [...attachedAssets]
  };
  for (const key of Object.keys(detailFields)) payload[key] = form.elements[key].value;
  if (correctingEntry) {
    delete payload.primary_issue;
    payload.expected_revision = correctingEntry.source_revision;
    payload.reason = $("correction-reason").value;
  }
  return payload;
}

function evidenceQuestion(finding) {
  const questions = {
    "VE-time": "Work date is unknown. Add a date only if you can verify it.",
    "VE-late": "Timing compared with submission has not been confirmed.",
    "VE-caption": "This attachment has no student caption."
  };
  if (questions[finding.code]) return questions[finding.code];
  if (finding.code === "VE-evidence") {
    const fields = {
      test_question: "Test question has not been recorded.",
      test_method: "Test method has not been recorded.",
      test_configuration: "Test configuration has not been recorded.",
      test_results: "Test results have not been recorded.",
      decision_choice: "The chosen action has not been recorded.",
      decision_basis: "Reasons and supporting evidence for the decision have not been recorded."
    };
    const field = /^Source ([a-z_]+) is unreported;/.exec(finding.message || "")?.[1];
    if (fields[field]) return fields[field];
  }
  return finding.message || String(finding);
}

function showEvidence(validation) {
  const findings = validation?.evidence_gaps || [];
  $("evidence-feedback").hidden = !findings.length;
  $("evidence-list").replaceChildren(...findings.map((finding) => node("li", evidenceQuestion(finding))));
}

async function saveEntry(event) {
  event.preventDefault();
  if (!memberRequired() || uploading) return;
  const form = $("entry-form");
  const payload = entryPayload();
  const path = correctingEntry ? `/api/entries/${encodeURIComponent(correctingEntry.entry_id)}/corrections` : "/api/entries";
  const isCorrection = Boolean(correctingEntry);
  formBusy(form, true); feedback($("entry-feedback"), "Saving the source revision…");
  try {
    const result = await request(path, payload);
    editorDirty = false;
    pendingAssetFile = null;
    uploadedDraftFiles = [];
    await drafts.clear("entry").catch(()=>status("Entry saved. Its device draft could not be cleared.",true));
    selectedEntry = result.entry.entry_id;
    await refreshState();
    correctingEntry = null; form.hidden = true; renderIndexes(); renderEntry();
    showEvidence(result.validation);
    status(isCorrection ? "Correction saved as a new source revision. Earlier revisions and fixed editions are retained." : "Entry saved. Preview the PDF to see the current notebook.");
    $("detail-title").tabIndex = -1; $("detail-title").focus();
  } catch (error) { feedback($("entry-feedback"), error.message, true); }
  finally { formBusy(form, false); dateMode(); updateAvailability(); }
}

function fileBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",", 2)[1]);
    reader.onerror = () => reject(new Error("The file could not be read. Choose it again and retry."));
    reader.readAsDataURL(file);
  });
}

async function uploadAsset() {
  if (!memberRequired()) return;
  const file = pendingAssetFile || $("asset-file").files[0];
  if (!file) { feedback($("upload-feedback"), "Choose an original file before uploading.", true); $("asset-file").focus(); return; }
  if (file.size > 10 * 1024 * 1024) { feedback($("upload-feedback"), "The file exceeds the 10 MiB limit.", true); return; }
  uploading = true; updateAvailability();
  feedback($("upload-feedback"), `Uploading ${file.name}…`);
  try {
    const caption = $("asset-caption").value;
    const content_base64 = await fileBase64(file);
    const asset = await request("/api/assets", { member_id: selectedMember, filename: file.name, content_base64, caption });
    uploadedDraftFiles.push({file,caption,asset});
    notebook.assets.push(asset); attachedAssets.push(asset.asset_id); editorDirty = true;
    renderAssetList($("pending-assets"), attachedAssets, true);
    $("asset-file").value = ""; $("asset-caption").value = "";
    pendingAssetFile = null;
    feedback($("upload-feedback"), "Original uploaded and attached. Save the entry to include it in the notebook.");
  } catch (error) { feedback($("upload-feedback"), error.message, true); }
  finally { uploading = false; updateAvailability(); }
}

async function loadHistory() {
  const panel = $("history-panel");
  if (!panel.open || panel.dataset.loaded === "true") return;
  const id = panel.dataset.entryId;
  const list = $("revision-list"); list.replaceChildren(node("p", "Loading source history…", "empty"));
  try {
    const history = await request(`/api/entries/${encodeURIComponent(id)}/history`);
    if (panel.dataset.entryId !== id) return;
    list.replaceChildren();
    for (const revision of history.revisions) {
      const record = node("article", undefined, "revision-record");
      record.append(node("h3", revision.source_revision));
      record.append(node("p", `${authorNames(revision)} · received ${receivedDate(revision.revision_received_at)}`, "revision-meta"));
      record.append(node("p", revision.title));
      record.append(node("p", revision.body, "revision-source"));
      for (const [key, label] of Object.entries(detailFields)) if (revision[key]) record.append(node("p", `${label}: ${revision[key]}`, "source-text"));
      for (const relation of revision.relationships || []) if (relation.type === "corrects") record.append(node("p", `Corrects ${relation.target_revision || relation.target_id}: ${relation.basis || ""}`, "source-text"));
      const attachments = node("ul", undefined, "attachment-list");
      renderAssetList(attachments, revision.assets || [], false); record.append(attachments);
      list.append(record);
    }
    panel.dataset.loaded = "true";
  } catch (error) { list.replaceChildren(node("p", `${error.message} Close and reopen history to retry.`, "form-feedback error")); }
}

function watchJob(job) {
  clearTimeout(jobTimer);
  activeJobId = job.job_id;
  showJob(job);
  if (["queued", "running"].includes(job.status)) jobTimer = setTimeout(() => pollJob(job.job_id), 1000);
}

function showJob(job) {
  $("job-panel").hidden = false;
  $("job-title").textContent = job.kind === "preview" ? "Current PDF preview" : "Fixed edition build";
  $("job-links").replaceChildren();
  if (job.status === "complete") {
    $("job-message").textContent = job.kind === "preview" ? "Preview ready. This draft is not a fixed edition." : `Edition ready: ${job.label || "fixed edition"}. Its source revisions are pinned.`;
    addArtifactLinks($("job-links"), job);
  } else if (job.status === "failed") {
    $("job-message").textContent = job.error || "The PDF build failed. Check the entry evidence, then request a new build.";
  } else $("job-message").textContent = job.status === "queued" ? "Queued. Source revisions have been captured for this build." : "Generating LaTeX and compiling the PDF…";
}

async function pollJob(id) {
  if (activeJobId !== id) return;
  try {
    const job = await request(`/api/jobs/${encodeURIComponent(id)}`);
    if (activeJobId !== id) return;
    showJob(job);
    if (["queued", "running"].includes(job.status)) jobTimer = setTimeout(() => pollJob(id), 1000);
    else await refreshState();
  } catch (error) {
    $("job-message").textContent = `${error.message} Use Refresh to recover the build status.`;
  }
}

async function requestPreview() {
  $("preview-notebook").disabled = true; status("Requesting a preview of the current source revisions…");
  try { const job = await request("/api/previews", {}); watchJob(job); status(""); }
  catch (error) { status(error.message, true); }
  finally { updateAvailability(); }
}

async function createEdition(event) {
  event.preventDefault();
  const form = $("edition-form"); const label = $("edition-label").value;
  formBusy(form, true); feedback(form.querySelector(".form-feedback"), "Capturing source revisions…");
  try {
    const job = await request("/api/editions", { label });
    $("edition-dialog").close(); watchJob(job); await refreshState(); status("");
  } catch (error) { feedback(form.querySelector(".form-feedback"), error.message, true); }
  finally { formBusy(form, false); }
}

async function addStudent(event) {
  event.preventDefault();
  const form = $("student-form"); const display_name = $("student-name").value;
  formBusy(form, true); feedback(form.querySelector(".form-feedback"), "Saving student name…");
  try {
    await request("/api/members", { display_name });
    $("student-dialog").close(); await refreshState(); status("Student name added.");
  } catch (error) { feedback(form.querySelector(".form-feedback"), error.message, true); }
  finally { formBusy(form, false); }
}

async function addIssue(event) {
  event.preventDefault();
  if (!memberRequired() || capture.busy() || ($("capture-panel").hidden && !discardEditor())) return;
  const form = $("issue-form");
  const payload = { member_id: selectedMember, title: $("issue-title").value, purpose: $("issue-purpose").value };
  formBusy(form, true); feedback(form.querySelector(".form-feedback"), "Saving issue…");
  try {
    const issue = await request("/api/issues", payload);
    selectedIssue = issue.issue_id; selectedEntry = null;
    correctingEntry = null;
    $("entry-form").hidden = true;
    $("entry-detail").hidden = true;
    $("workspace-empty").hidden = false;
    $("evidence-feedback").hidden = true;
    form.hidden = true; await refreshState(); chooseIssue(issue.issue_id); status("Issue saved. Write the first entry when you are ready.");
    $("quick-note").focus();
  } catch (error) { feedback(form.querySelector(".form-feedback"), error.message, true); }
  finally { formBusy(form, false); }
}

$("member-select").addEventListener("change", () => {
  if (capture.busy()) { $("member-select").value = selectedMember; return; }
  const onTimeline = !selectedEntry && $("synthesis-panel").hidden && $("entry-form").hidden && !synthesis.isEditing();
  selectedMember = $("member-select").value; rememberWriter(selectedMember);
  updateAvailability(); $("correct-entry").disabled = !selectedMember;
  if (onTimeline) capture.render();
  if (!$("synthesis-panel").hidden) synthesis.render();
  if (selectedMember) status("Writer selected for this browser.");
});
$("add-student").addEventListener("click", () => { if (!notebook.admin || capture.busy()) return; $("student-form").reset(); feedback($("student-form").querySelector(".form-feedback"), ""); $("student-dialog").showModal(); });
$("cancel-student").addEventListener("click", () => $("student-dialog").close());
$("student-form").addEventListener("submit", addStudent);
function setBrowse(open) {
  const directory = $("issue-directory");
  if (open && !directory.open) directory.showModal();
  if (!open && directory.open) directory.close();
}
$("browse-toggle").onclick = () => { setBrowse(true); $("directory-search").focus(); };
$("close-directory").onclick = () => setBrowse(false);
$("directory-search").oninput = renderIndexes;
function openIssueForm(title = "") {
  if (!selectedMember) { setBrowse(false); memberRequired(); return; }
  setBrowse(true);
  const form = $("issue-form");
  form.reset(); form.hidden = false;
  $("issue-title").value = title;
  feedback(form.querySelector(".form-feedback"), "");
  $("issue-title").focus();
}
$("new-issue").onclick = () => openIssueForm();
$("cancel-issue").addEventListener("click", () => { $("issue-form").hidden = true; $("new-issue").focus(); });
$("issue-form").addEventListener("submit", addIssue);
$("new-entry").addEventListener("click", () => openEditor());
$("correct-entry").addEventListener("click", () => openEditor(notebook.entries.find((entry) => entry.entry_id === selectedEntry)));
$("cancel-entry").addEventListener("click", () => {
  if (!discardEditor()) return;
  $("entry-form").hidden = true;
  if (selectedEntry) renderEntry(); else chooseIssue(selectedIssue);
  $("new-entry").focus();
});
$("entry-form").addEventListener("input", () => { editorDirty = true; });
$("entry-form").addEventListener("submit", saveEntry);
$("entry-type").addEventListener("change", editorType);
$("unknown-date").addEventListener("change", dateMode);
$("upload-asset").addEventListener("click", uploadAsset);
$("asset-file").addEventListener("change",()=>{pendingAssetFile=$("asset-file").files[0] || null; editorDirty=true;});
$("entry-search").addEventListener("input", renderIndexes);
$("history-panel").addEventListener("toggle", loadHistory);
function readSynthesis() {
  if (!discardEditor()) return;
  selectedEntry = null;
  $("entry-form").hidden = true;
  showSynthesis();
}
$("show-synthesis").addEventListener("click", readSynthesis);
$("capture-synthesis").addEventListener("click", readSynthesis);
$("inbox").addEventListener("click", () => chooseIssue(null));
function publicationView(active) {
  $("publication").hidden = !active;
  document.querySelector(".workbench").hidden = active;
  $("updates-view").setAttribute("aria-pressed", String(!active));
  $("notebook-view").setAttribute("aria-pressed", String(active));
  if (active && notebook.admin) alerts.refresh();
}

async function refreshBackups() {
  await alerts.refresh();
}
$("backup-now").onclick = async () => {
  $("backup-now").disabled = true;
  try { await request("/api/backups", {}); await refreshBackups(); }
  catch (error) { $("backup-status").textContent = error.message; $("backup-now").disabled = false; }
};
function returnToWriting() {
  publicationView(false);
  if ($("capture-panel").hidden) {
    chooseIssue(capture.destination());
    if (!$("capture-panel").hidden) $("quick-note").focus();
  }
}
$("updates-view").onclick = returnToWriting;
$("back-to-draft").onclick = returnToWriting;
$("summary-back").onclick = returnToWriting;
$("notebook-view").onclick = () => {
  if (notebook.admin) { publicationView(true); return; }
  const form = $("admin-form");
  form.reset(); feedback(form.querySelector(".form-feedback"), "");
  $("admin-dialog").showModal();
};
$("cancel-admin").onclick = () => $("admin-dialog").close();
$("admin-form").onsubmit = async event => {
  event.preventDefault();
  const form = $("admin-form");
  const username = $("admin-username").value, password = $("admin-password").value;
  formBusy(form, true);
  try {
    await request("/api/admin/login", { username, password });
    $("admin-dialog").close();
    if (await refreshState() && notebook.admin) publicationView(true);
  } catch (error) { feedback(form.querySelector(".form-feedback"), error.message, true); }
  finally { $("admin-password").value = ""; formBusy(form, false); }
};
$("admin-logout").onclick = async () => {
  try {
    await request("/api/admin/logout", {});
    location.assign("/");
  } catch (error) { status(error.message, true); }
};
$("preview-notebook").addEventListener("click", requestPreview);
$("create-edition").addEventListener("click", () => { if (!notebook.admin) return; $("edition-form").reset(); feedback($("edition-form").querySelector(".form-feedback"), ""); $("edition-dialog").showModal(); });
$("cancel-edition").addEventListener("click", () => $("edition-dialog").close());
$("edition-form").addEventListener("submit", createEdition);
$("dismiss-job").addEventListener("click", () => { activeJobId = null; clearTimeout(jobTimer); $("job-panel").hidden = true; });
$("refresh-state").addEventListener("click", async () => {
  status("Refreshing the current notebook…");
  if (await refreshState()) {
    status("");
    if (activeJobId) pollJob(activeJobId);
    else { const unfinished = notebook.jobs.find((job) => ["queued", "running"].includes(job.status)); if (unfinished) watchJob(unfinished); }
  }
});
window.addEventListener("beforeunload", (event) => { drafts.flush().catch(()=>{}); if (editorDirty || capture.dirty() || synthesis.dirty()) { event.preventDefault(); event.returnValue = ""; } });
$("header-menu-toggle").onclick=()=>{const header=document.querySelector(".topbar"); const open=header.classList.toggle("menu-open"); $("header-menu-toggle").setAttribute("aria-expanded",String(open));};
$("header-navigation").addEventListener("click",()=>{document.querySelector(".topbar").classList.remove("menu-open"); $("header-menu-toggle").setAttribute("aria-expanded","false");});
document.addEventListener("keydown",event=>{if(event.key==="Escape" && document.querySelector(".topbar").classList.contains("menu-open")){document.querySelector(".topbar").classList.remove("menu-open"); $("header-menu-toggle").setAttribute("aria-expanded","false"); $("header-menu-toggle").focus();}});
refreshState(true);
alerts.refresh();
