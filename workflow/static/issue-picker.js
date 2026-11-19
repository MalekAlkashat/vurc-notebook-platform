import { element } from "./presentation.js";

// The query and committed issue are separate so unconfirmed text cannot reroute a note.
export function issuePicker(host, {id, label, issues, allowInbox = false, choose, create}) {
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
    const words = query.split(/\s+/).filter(Boolean);
    const rows = issues().filter(issue => {
      const text = (issue.title + " " + issue.purpose).toLocaleLowerCase();
      return words.every(word => text.includes(word));
    }).sort((a,b) => Number(b.title.toLocaleLowerCase().startsWith(query)) - Number(a.title.toLocaleLowerCase().startsWith(query))
      || a.title.localeCompare(b.title));
    matches = rows.map(issue => ({title:issue.title, detail:issue.purpose, issue}));
    if (allowInbox && (!query || "inbox".startsWith(query))) matches.unshift({title:"Inbox", detail:"File later"});
    if (create && !rows.some(issue => issue.title.toLocaleLowerCase() === query)) {
      matches.push({title:query ? "Create “" + input.value.trim() + "”" : "Create an issue", create:true});
    }
    list.replaceChildren();
    active = -1;
    matches.forEach((match,index) => {
      const row = element("div", undefined, "issue-option");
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
    const selected = matches.findIndex(item => !item.create && (item.issue?.issue_id || null) === (current?.issue_id || null));
    highlight(query ? 0 : Math.max(0, selected), false);
    list.scrollTop = 0;
    if (!query && selected > 0) list.scrollTop = list.children[selected].offsetTop - list.offsetTop;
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
