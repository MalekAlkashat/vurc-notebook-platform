import {element, renderEntryWriting, renderGallery} from "./presentation.js";

import { issuePicker } from "./issue-picker.js";
import { drawingBoard } from "./drawing.js";

export function captureView(api) {
  const $ = id => document.getElementById(id);
  const form = $("quick-form");
  let files = [], dirty = false, busy = false, requestId;
  const drawing = drawingBoard({issue:api.issue,status:api.status,clearDraft:api.clearDrawingDraft,
    async attach(file) {
      if(!selectFiles([file])) throw new Error("This entry already has 30 attachments. Remove one before attaching the drawing.");
      try { await api.cacheDraft(); return {cached:true}; }
      catch { api.status("Drawing attached in this tab. Device caching failed; save the entry before leaving.",true); return {cached:false}; }
    }});
  const placement = issuePicker($("placement"), {
    id: "quick-destination", label: "File under", issues: () => api.state().issues, entries: () => api.state().entries, member: api.member, allowInbox: true,
    choose: issue => api.chooseIssue(issue?.issue_id || null), create: api.createIssue
  });
  function reset() {
    placement.setCurrent(null);
    files.forEach(item => { if (item.url) URL.revokeObjectURL(item.url); });
    files = []; dirty = false; requestId = crypto.randomUUID(); form.reset();
    previews();
    $("quick-feedback").textContent = "";
    const now = new Date();
    $("quick-date").value = new Date(now - now.getTimezoneOffset() * 60000).toISOString().slice(0,10);
  }
  let destinationId = null;
  function leave() {
    if (busy) return false;
    $("capture-panel").hidden = true;
    return true;
  }
  function render() {
    const state = api.state(), issue = state.issues.find(item => item.issue_id === api.issue());
    $("capture-panel").hidden = false;
    const recent = !issue && !state.inbox.length;
    $("capture-heading").textContent = issue?.title || (recent ? "Recent entries" : "Inbox");
    $("capture-purpose").textContent = issue?.purpose || (recent ? "" : "Choose an issue for each of these entries.");
    destinationId = issue?.issue_id || null;
    placement.sync(issue);
    $("capture-synthesis").hidden = !issue;
    const memberName = id => state.members.find(item => item.member_id === id)?.display_name || "Unknown student";
    $("quick-writer").textContent = api.member() ? "Writing as " + memberName(api.member()) : "Choose your name to sign";
    $("quick-save").disabled = busy;
    const people = $("quick-people");
    const selected = [...people.querySelectorAll(":checked")].map(input => input.value);
    people.replaceChildren();
    for (const member of state.members.filter(person => person.member_id !== api.member())) {
      const label = element("label"), input = element("input"); input.type = "checkbox"; input.value = member.member_id;
      input.checked = selected.includes(input.value); label.append(input,member.display_name); people.append(label);
    }
    if (!people.childElementCount) people.textContent = "No other students added.";
    const list = $("timeline"); list.replaceChildren();
    const records = issue ? state.entries.filter(entry => entry.primary_issue === issue.issue_id) : [...(recent ? state.entries : state.inbox)];
    records.sort((a,b) => (b.work_time.start || "").localeCompare(a.work_time.start || "") || b.submitted_at.localeCompare(a.submitted_at));
    let previousDay;
    for (const record of recent ? records.slice(0, 5) : records) {
      const article = element("article"), body = element("div", undefined, "log-writing"), gallery = element("div",undefined,"figure-gallery");
      const names = record.authors.map(memberName).join(", ");
      const others = (record.contributors || []).map(memberName).join(", ");
      const date = record.work_time.start;
      const dateLabel = date ? new Intl.DateTimeFormat(undefined, {day:"numeric", month:"short", year:"numeric"}).format(new Date(date + "T12:00:00")) : record.work_time.reported_label;
      if (dateLabel !== previousDay) {
        list.append(element("div", dateLabel, "log-date"));
        previousDay = dateLabel;
      }
      article.append(element("p", [names, others && "with " + others].filter(Boolean).join(" · "), "entry-byline"));
      if (recent) article.append(element("h3", state.issues.find(item => item.issue_id === record.primary_issue)?.title || record.title));
      renderEntryWriting(body, record.body); article.append(body);
      const assets = record.assets.map(id => state.assets.find(asset => asset.asset_id === id)).filter(Boolean);
      renderGallery(gallery,assets,state.assets); article.append(gallery);
      for (const asset of assets.filter(item => !item.mime_type.startsWith("image/"))) {
        const link = element("a", asset.caption || asset.filename); link.href = asset.url; article.append(link,element("br"));
      }
      if (issue || recent) {
        const button = element("button","Read entry →","quiet log-link"); button.onclick = () => api.open(record.entry_id); article.append(button);
      } else if (state.issues.length) {
        const controls = element("div", undefined, "filing-controls");
        const host = element("div"), button = element("button", "File entry");
        button.disabled = true;
        let selected;
        const picker = issuePicker(host, {id:"file-" + record.request_id, label:"Destination issue", issues:() => state.issues, entries:() => state.entries, member:api.member,
          choose: item => { selected = item; button.disabled = !api.member(); }});
        button.onclick = async () => {
          if (!selected || !picker.valid()) return;
          button.disabled = true;
          try {
            await api.request("/api/captures/" + record.request_id + "/file",{member_id:api.member(),primary_issue:selected.issue_id});
            await api.refresh();
          } catch(error) { api.status(error.message,true); button.disabled = false; }
        };
        controls.append(host,button); article.append(controls);
      }
      list.append(article);
    }
    if (!records.length) list.append(element("p",issue ? "No updates for this issue yet." : "Save your first entry to start the log.","empty"));
  }
  function previews() {
    const area = $("quick-previews"); area.replaceChildren();
    $("attachment-count").textContent = files.length ? `${files.length} selected` : "";
    for (const item of files) {
      const row = element("div",undefined,"quick-file");
      if (item.url) { const img = element("img"); img.src = item.url; img.alt = item.file.name; row.append(img); }
      const label = element("label",item.file.name), caption = element("input"); caption.placeholder = "Optional caption";
      caption.value = item.caption; caption.disabled = !!item.asset;
      caption.oninput = () => { item.caption = caption.value; };
      label.append(caption);
      const remove = element("button","Remove","quiet"); remove.type = "button";
      remove.onclick = () => { if (item.url) URL.revokeObjectURL(item.url); files = files.filter(other => other !== item); previews(); };
      row.append(label,remove); area.append(row);
    }
  }
  form.oninput = event => { if (event.target.id !== "quick-destination") dirty = true; };
  function addFiles(event) {
    const chosen = [...event.target.files]; event.target.value = "";
    selectFiles(chosen);
  }
  function selectFiles(chosen) {
    if (chosen.some(file => file.size > 10*1024*1024) || chosen.length + files.length > 30) {
      $("quick-feedback").textContent = "Choose up to 30 files, each 10 MiB or smaller."; return false;
    }
    for (const file of chosen) files.push({file, caption:"", url:/^image\/(jpeg|png)$/.test(file.type) ? URL.createObjectURL(file) : null});
    $("quick-feedback").textContent = "";
    dirty = true; previews(); return true;
  }
  $("quick-files").onchange = addFiles;
  $("quick-camera").onchange = addFiles;
  form.onsubmit = async event => {
    event.preventDefault(); if (busy) return;
    if (!api.member()) {
      $("quick-feedback").textContent = api.state().members.length
        ? "Choose your name to sign this entry."
        : "Ask the admin to add your name before saving.";
      $("member-select").focus();
      return;
    }
    const member = api.member(), issue = api.issue(), date = $("quick-date").value;
    const data = {member_id:member, primary_issue:issue, request_id:requestId, body:$("quick-note").value,
      work_date:date || null, time_label:date || "Date unknown",
      contributors:[...$("quick-people").querySelectorAll(":checked")].map(input => input.value)};
    busy = true; form.inert = true; $("quick-feedback").textContent = "Saving update…";
    let uploadName;
    try {
      for (const [index, item] of files.entries()) {
        uploadName = item.file.name;
        $("quick-feedback").textContent = `Uploading ${index + 1} of ${files.length} · ${item.file.name}`;
        if (!item.asset) item.asset = await api.request("/api/assets",{member_id:member,filename:item.file.name,
          caption:item.caption,content_base64:await api.base64(item.file)});
      }
      uploadName = null;
      $("quick-feedback").textContent = "Saving entry…";
      await api.request("/api/captures",{...data,assets:files.map(item => item.asset.asset_id)});
      dirty = false;
      await api.clearDraft().catch(() => api.status("Entry saved. Its device draft could not be cleared; do not resubmit the cached copy.", true));
      reset(); if (await api.refresh()) api.status(issue ? "Entry saved to " + (api.state().issues.find(item => item.issue_id === issue)?.title || "this issue") + "." : "Entry saved to Inbox.");
    } catch(error) { $("quick-feedback").textContent = uploadName ? uploadName + " · " + error.message : error.message; previews(); }
    finally { busy = false; form.inert = false; $("quick-save").disabled = false; }
  };
  reset();
  function draft() {
    if (!dirty) return null;
    return {value:{body:$("quick-note").value, date:$("quick-date").value, issueId:destinationId, requestId,
      contributors:[...$("quick-people").querySelectorAll(":checked")].map(input=>input.value)},
      files:files.map(item=>({file:item.file, caption:item.caption, asset:item.asset}))};
  }
  function restore(value, restoredFiles) {
    reset();
    $("quick-note").value = value.body;
    $("quick-date").value = value.date;
    requestId = value.requestId;
    files = restoredFiles.map(item=>({...item, asset:api.state().assets.some(asset=>asset.asset_id===item.asset?.asset_id) ? item.asset : null,
      url:/^image\/(jpeg|png)$/.test(item.file.type) ? URL.createObjectURL(item.file) : null}));
    render();
    for (const input of $("quick-people").querySelectorAll("input")) input.checked = value.contributors.includes(input.value);
    dirty = true; previews();
    $("quick-feedback").textContent = "Recovered from this device. Check the name and issue before saving.";
  }
  return {render,leave,draft,restore,drawing,discard:()=>{reset();drawing.discard();render();},destination:()=>destinationId,dirty:()=>dirty || drawing.dirty(),busy:()=>busy};
}
