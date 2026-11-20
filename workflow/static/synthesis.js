import { element, renderWriting, renderGallery } from "./presentation.js";

export function synthesisView(api) {
  const $ = (id) => document.getElementById(id);
  let dirty = false;
  let expectedRevision = null;
  let editorSources = [];
  const current = () => api.notebook().syntheses.find((item) => item.issue_id === api.issue());
  const entries = () => api.notebook().entries.filter((item) => item.primary_issue === api.issue());

  function render() {
    const draft = current();
    const sources = entries();
    $("synthesis-panel").hidden = false;
    $("synthesis-empty").hidden = Boolean(draft);
    $("synthesis-reading").hidden = !draft;
    $("edit-synthesis").textContent = draft ? "Edit synthesis" : "Write synthesis";
    $("edit-synthesis").disabled = !api.member() || !sources.length;
    $("synthesis-version-history").open = false;
    if (!draft) {
      $("synthesis-title").textContent = "Bring the entries together";
      $("synthesis-status").textContent = "Issue synthesis";
      return;
    }
    $("synthesis-title").textContent = draft.title;
    $("synthesis-status").textContent = `${draft.authorship === "ai_assisted" ? "AI-assisted synthesis" : "Student-written synthesis"} · For student review`;
    $("synthesis-stale").hidden = !draft.stale;
    const contributorIds = new Set(sources.flatMap((entry) => entry.authors));
    const names = api.notebook().members.filter((member) => contributorIds.has(member.member_id)).map((member) => member.display_name);
    $("synthesis-byline").textContent = `Based on ${draft.sources.length} ${draft.sources.length === 1 ? "entry" : "entries"} · ${names.join(", ")}`;
    renderWriting($("synthesis-body"), draft.body);
    renderGallery($("synthesis-figures"), draft.figures, api.notebook().assets);
    const list = $("synthesis-sources"); list.replaceChildren();
    draft.sources.forEach((ref, index) => {
      const source = api.notebook().entries.find((entry) => entry.entry_id === ref.entry_id);
      const item = element("li");
      const button = element("button", `[${index + 1}] ${source?.title || "Source entry"}`, "source-button"); button.type = "button";
      button.addEventListener("click", () => api.chooseEntry(ref.entry_id));
      item.append(button);
      if (source) item.append(element("span", `${source.work_time.start || "Date unknown"}${source.source_revision !== ref.source_revision ? " · revised since synthesis" : ""}`, "row-meta"));
      list.append(item);
    });
  }

  function openEditor() {
    const draft = current();
    expectedRevision = draft?.source_revision || null;
    editorSources = entries().map((entry) => ({ entry_id: entry.entry_id, source_revision: entry.source_revision }));
    $("synthesis-edit-title").value = draft?.title || api.notebook().issues.find((issue) => issue.issue_id === api.issue()).title;
    $("synthesis-edit-body").value = draft?.body || "";
    $("synthesis-authorship").value = draft?.authorship || "ai_assisted";
    $("synthesis-authorship").disabled = draft?.authorship === "ai_assisted";
    $("synthesis-editor-sources").textContent = `This version will use all ${editorSources.length} current entries in this issue. Check the writing against these sources before saving.`;
    const captions = $("synthesis-edit-figures"); captions.replaceChildren();
    const ids = new Set(entries().flatMap((entry) => entry.assets));
    for (const id of ids) {
      const asset = api.notebook().assets.find((item) => item.asset_id === id);
      if (!asset?.mime_type.startsWith("image/")) continue;
      const label = element("label", `Caption: ${asset.filename}`);
      const input = element("textarea"); input.rows = 2; input.dataset.assetId = id; input.maxLength = 1500;
      input.value = draft?.figures.find((figure) => figure.asset_id === id)?.caption || "";
      label.append(input); captions.append(label);
    }
    $("synthesis-feedback").textContent = "";
    $("synthesis-editor").hidden = false; $("synthesis-panel").hidden = true;
    dirty = false; $("synthesis-edit-body").focus();
  }

  function close(force = false) {
    if (dirty && !force && !window.confirm("Discard the unsaved synthesis changes?")) return false;
    dirty = false; $("synthesis-editor").hidden = true; $("synthesis-panel").hidden = true;
    return true;
  }

  $("edit-synthesis").addEventListener("click", openEditor);
  $("cancel-synthesis").addEventListener("click", () => { if (close()) { render(); $("edit-synthesis").focus(); } });
  $("synthesis-editor").addEventListener("input", () => { dirty = true; });
  $("synthesis-editor").addEventListener("submit", async (event) => {
    event.preventDefault();
    const figures = [...$("synthesis-edit-figures").querySelectorAll("textarea")].filter((input) => input.value.trim()).map((input) => ({ asset_id: input.dataset.assetId, caption: input.value }));
    const payload = { member_id: api.member(), issue_id: api.issue(), expected_revision: expectedRevision,
      sources: editorSources, title: $("synthesis-edit-title").value, body: $("synthesis-edit-body").value,
      authorship: $("synthesis-authorship").value, figures };
    $("save-synthesis").disabled = true; $("synthesis-feedback").textContent = "Saving synthesis…";
    try {
      await api.request("/api/syntheses", payload); dirty = false;
      await api.clearDraft().catch(() => api.status("Synthesis saved. Its device draft could not be cleared.", true));
      $("synthesis-editor").hidden = true; await api.refresh(); render();
      api.status("Synthesis saved. The original entries and previous versions are retained.");
    } catch (error) { $("synthesis-feedback").textContent = error.message; }
    finally { $("save-synthesis").disabled = false; }
  });
  $("synthesis-version-history").addEventListener("toggle", async () => {
    if (!$("synthesis-version-history").open) return;
    const issueId = api.issue(); const list = $("synthesis-revisions"); list.textContent = "Loading versions…";
    try {
      const result = await api.request(`/api/issues/${encodeURIComponent(issueId)}/synthesis-history`);
      if (issueId !== api.issue()) return;
      list.replaceChildren();
      for (const revision of result.revisions) {
        const details = element("details", undefined, "reading-details");
        details.append(element("summary", `Version ${revision.version} · ${new Date(revision.saved_at).toLocaleString()}`));
        const body = element("div", undefined, "entry-writing"); renderWriting(body, revision.body); details.append(body); list.append(details);
      }
    } catch (error) { list.textContent = `${error.message} Close and reopen to retry.`; }
  });
  function draft() {
    if (!dirty) return null;
    return {value:{issueId:api.issue(), title:$("synthesis-edit-title").value, body:$("synthesis-edit-body").value,
      authorship:$("synthesis-authorship").value, expectedRevision, editorSources,
      figures:[...$("synthesis-edit-figures").querySelectorAll("textarea")].map(input=>({asset_id:input.dataset.assetId, caption:input.value}))}};
  }
  function restore(value) {
    openEditor();
    expectedRevision = value.expectedRevision;
    editorSources = value.editorSources;
    $("synthesis-edit-title").value = value.title; $("synthesis-edit-body").value = value.body;
    $("synthesis-authorship").value = value.authorship;
    for (const figure of value.figures) {
      let input = [...$("synthesis-edit-figures").querySelectorAll("textarea")].find(item=>item.dataset.assetId===figure.asset_id);
      if (!input) { const label = element("label", "Previously selected image"); input = element("textarea"); input.dataset.assetId = figure.asset_id; label.append(input); $("synthesis-edit-figures").append(label); }
      input.value = figure.caption;
    }
    dirty = true;
    $("synthesis-feedback").textContent = "Recovered device draft. Original source revisions are retained; review any conflict before saving.";
  }
  return { render, close, draft, restore, dirty: () => dirty, isEditing: () => !$("synthesis-editor").hidden };
}
