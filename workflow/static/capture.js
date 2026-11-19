import {element, renderEntryWriting, renderGallery} from "./presentation.js";

export function captureView(api) {
  const $ = id => document.getElementById(id);
  const form = $("quick-form");
  let files = [], dirty = false, busy = false, requestId;
  function reset() {
    files.forEach(item => { if (item.url) URL.revokeObjectURL(item.url); });
    files = []; dirty = false; requestId = crypto.randomUUID(); form.reset();
    $("quick-previews").replaceChildren();
    $("quick-feedback").textContent = "";
    const now = new Date();
    $("quick-date").value = new Date(now - now.getTimezoneOffset() * 60000).toISOString().slice(0,10);
  }
  function leave() {
    if (busy || (dirty && !confirm("Discard this unsaved update?"))) return false;
    reset(); $("capture-panel").hidden = true; return true;
  }
  function render() {
    const state = api.state(), issue = state.issues.find(item => item.issue_id === api.issue());
    $("capture-panel").hidden = false;
    $("capture-heading").textContent = issue?.title || "Inbox";
    $("capture-purpose").textContent = issue?.purpose || "Entries waiting for an issue.";
    const destination = $("quick-destination");
    destination.replaceChildren(new Option("Inbox · file later", ""));
    for (const item of state.issues) destination.add(new Option(item.title, item.issue_id));
    destination.add(new Option("+ Create an issue", "create-issue"));
    destination.value = issue?.issue_id || "";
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
    const records = issue ? state.entries.filter(entry => entry.primary_issue === issue.issue_id) : [...state.inbox];
    records.sort((a,b) => (b.work_time.start || "").localeCompare(a.work_time.start || "") || b.submitted_at.localeCompare(a.submitted_at));
    for (const record of records) {
      const article = element("article"), body = element("div"), gallery = element("div",undefined,"figure-gallery");
      const names = record.authors.map(memberName).join(", ");
      const others = (record.contributors || []).map(memberName).join(", ");
      article.append(element("h3", [record.work_time.start || record.work_time.reported_label, names, others && "with " + others].filter(Boolean).join(" · ")));
      renderEntryWriting(body, record.body); article.append(body);
      const assets = record.assets.map(id => state.assets.find(asset => asset.asset_id === id)).filter(Boolean);
      renderGallery(gallery,assets,state.assets); article.append(gallery);
      for (const asset of assets.filter(item => !item.mime_type.startsWith("image/"))) {
        const link = element("a", asset.caption || asset.filename); link.href = asset.url; article.append(link,element("br"));
      }
      if (issue) {
        const button = element("button","Entry details","quiet"); button.onclick = () => api.open(record.entry_id); article.append(button);
      } else if (state.issues.length) {
        const select = element("select"); select.setAttribute("aria-label","Destination issue");
        select.add(new Option("Choose issue",""));
        for (const item of state.issues) select.add(new Option(item.title,item.issue_id));
        const button = element("button","File under issue"); button.disabled = true;
        select.onchange = () => { button.disabled = !select.value || !api.member(); };
        button.onclick = async () => {
          button.disabled = true;
          try { await api.request("/api/captures/" + record.request_id + "/file",{member_id:api.member(),primary_issue:select.value}); await api.refresh(); }
          catch(error) { api.status(error.message,true); button.disabled = false; }
        };
        article.append(select,button);
      }
      list.append(article);
    }
    if (!records.length) list.append(element("p",issue ? "No updates for this issue yet." : "Your unfiled entries will appear here.","empty"));
  }
  function previews() {
    const area = $("quick-previews"); area.replaceChildren();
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
  form.oninput = () => { dirty = true; };
  $("quick-files").onchange = event => {
    const chosen = [...event.target.files]; event.target.value = "";
    if (chosen.some(file => file.size > 10*1024*1024) || chosen.length + files.length > 30) {
      $("quick-feedback").textContent = "Choose up to 30 files, each 10 MiB or smaller."; return;
    }
    for (const file of chosen) files.push({file, caption:"", url:file.type.startsWith("image/") ? URL.createObjectURL(file) : null});
    dirty = true; previews();
  };
  form.onsubmit = async event => {
    event.preventDefault(); if (busy) return;
    if (!api.member()) {
      $("quick-feedback").textContent = "Choose your name to sign this entry.";
      if (api.state().members.length) $("member-select").focus(); else $("add-student").click();
      return;
    }
    const member = api.member(), issue = api.issue(), date = $("quick-date").value;
    const data = {member_id:member, primary_issue:issue, request_id:requestId, body:$("quick-note").value,
      work_date:date || null, time_label:date || "Date unknown",
      contributors:[...$("quick-people").querySelectorAll(":checked")].map(input => input.value)};
    busy = true; form.inert = true; $("quick-feedback").textContent = "Saving update…";
    try {
      for (const item of files) {
        if (!item.asset) item.asset = await api.request("/api/assets",{member_id:member,filename:item.file.name,
          caption:item.caption,content_base64:await api.base64(item.file)});
      }
      await api.request("/api/captures",{...data,assets:files.map(item => item.asset.asset_id)});
      reset(); if (await api.refresh()) api.status(issue ? "Entry saved to " + (api.state().issues.find(item => item.issue_id === issue)?.title || "this issue") + "." : "Entry saved to Inbox.");
    } catch(error) { $("quick-feedback").textContent = error.message; previews(); }
    finally { busy = false; form.inert = false; $("quick-save").disabled = false; }
  };
  reset();
  return {render,leave,dirty:()=>dirty,busy:()=>busy};
}
