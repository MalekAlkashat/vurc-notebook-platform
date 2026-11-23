import { element } from "./presentation.js";

// Use submission time so a late account of earlier work still counts as new activity.
export function issueGroups(issues, entries, memberId, query) {
  const latest = new Map();
  const personal = new Map();
  for (const entry of entries) {
    const id = entry.primary_issue;
    const submitted = entry.submitted_at || "";
    if (submitted > (latest.get(id) || "")) latest.set(id, submitted);
    const people = [...(entry.authors || []), ...(entry.contributors || [])];
    if (memberId && people.includes(memberId) && submitted > (personal.get(id) || "")) {
      personal.set(id, submitted);
    }
  }
  const words = query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
  const matching = issues.filter(issue => {
    const text = (issue.title + " " + (issue.purpose || "")).toLocaleLowerCase();
    return words.every(word => text.includes(word));
  });
  const compare = activity => (a, b) =>
    (activity.get(b.issue_id) || "").localeCompare(activity.get(a.issue_id) || "")
    || (b.submitted_at || "").localeCompare(a.submitted_at || "")
    || a.title.localeCompare(b.title)
    || a.issue_id.localeCompare(b.issue_id);
  return {
    recent: matching.filter(issue => personal.has(issue.issue_id)).sort(compare(personal)).slice(0, 4),
    all: matching.sort(compare(latest))
  };
}

// The query and committed issue are separate so unconfirmed text cannot reroute a note.
export function issuePicker(host, {id, label, issues, entries = () => [], member = () => null, allowInbox = false, choose, create}) {
  const input = element("input");
  input.id = id;
  input.type = "text";
  input.autocomplete = "off";
  input.placeholder = "Search issues…";
  input.setAttribute("role", "combobox");
  input.setAttribute("aria-label", label);
  input.setAttribute("aria-autocomplete", "list");
  input.setAttribute("aria-expanded", "false");
  const list = element("div", undefined, "issue-results");
  list.id = id + "-options";
  list.hidden = true;
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", "Matching issues");
  input.setAttribute("aria-controls", list.id);
  host.classList.add("issue-picker");
  host.append(input, list);

  let current = null, edited = false, matches = [], active = -1;
  const display = () => current?.title || (allowInbox ? "Inbox" : "");
  function close() {
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    if (!edited) input.value = display();
  }
  function setCurrent(issue) {
    current = issue;
    edited = false;
    input.setCustomValidity("");
    close();
  }
  function highlight(index, scroll = true) {
    if (active >= 0) list.children[active]?.setAttribute("aria-selected", "false");
    active = index;
    const option = list.children[active];
    if (!option || !matches[active]) {
      input.removeAttribute("aria-activedescendant");
      return;
    }
    option.setAttribute("aria-selected", "true");
    input.setAttribute("aria-activedescendant", option.id);
    if (scroll) option.scrollIntoView({block:"nearest"});
  }
  function pick(index) {
    const match = matches[index];
    if (!match) return;
    const typed = input.value.trim();
    setCurrent(match.create ? current : match.issue || null);
    if (match.create) create(typed);
    else choose(current);
  }
  function show() {
    const query = edited ? input.value.trim().toLocaleLowerCase() : "";
    const groups = issueGroups(issues(), entries(), member(), query);
    const option = issue => ({title:issue.title, detail:issue.purpose, issue});
    matches = [...groups.recent.map(option), ...groups.all.map(option)];
    if (groups.recent.length && groups.all.length) matches[groups.recent.length].divider = true;
    if (allowInbox && (!query || "inbox".startsWith(query))) matches.push({title:"Inbox", detail:"File later"});
    if (create && !groups.all.some(issue => issue.title.toLocaleLowerCase() === query)) {
      matches.push({title:query ? "Create “" + input.value.trim() + "”" : "Create an issue", create:true});
    }
    list.replaceChildren();
    active = -1;
    matches.forEach((match,index) => {
      const row = element("div", undefined, "issue-option");
      if (match.divider) row.classList.add("issue-section-start");
      row.id = list.id + "-" + index;
      row.setAttribute("role","option");
      row.setAttribute("aria-selected","false");
      row.append(element("strong", match.title));
      if (match.detail) row.append(element("small", match.detail));
      row.onmousedown = event => event.preventDefault();
      row.onclick = () => pick(index);
      list.append(row);
    });
    if (!matches.length) list.append(element("p", "No matching issues.", "empty"));
    list.hidden = false;
    input.setAttribute("aria-expanded","true");
    highlight(0, false);
    list.scrollTop = 0;
  }
  input.onfocus = () => { input.select(); show(); };
  input.onclick = () => { if (list.hidden) { input.select(); show(); } };
  input.oninput = () => {
    edited = true;
    input.setCustomValidity("Choose an issue from the matches, or press Escape to keep the current destination.");
    show();
  };
  input.onblur = close;
  input.onkeydown = event => {
    if (event.isComposing) return;
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      setCurrent(current);
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (list.hidden) show();
      else highlight(Math.max(0, Math.min(matches.length - 1, active + (event.key === "ArrowDown" ? 1 : -1))));
    } else if (event.key === "Enter" && !list.hidden) {
      event.preventDefault();
      pick(active);
    }
  };
  setCurrent(null);
  return {setCurrent, sync(issue) {
    if (current?.issue_id !== issue?.issue_id || (!edited && list.hidden)) setCurrent(issue);
  }, valid: () => input.reportValidity()};
}
