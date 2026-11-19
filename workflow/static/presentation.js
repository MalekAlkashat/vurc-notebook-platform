export function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function inline(parent, text) {
  const tokens = String(text).split(/(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^\)]+\))/g);
  for (const token of tokens) {
    const link = /^\[([^\]]+)\]\(([^\)]+)\)$/.exec(token);
    if (link && /^https?:\/\//i.test(link[2])) {
      const node = element("a", link[1]); node.href = link[2]; node.target = "_blank"; node.rel = "noopener noreferrer";
      parent.append(node);
    } else if (token.startsWith("**") && token.endsWith("**")) parent.append(element("strong", token.slice(2, -2)));
    else if (token.startsWith("`") && token.endsWith("`")) parent.append(element("code", token.slice(1, -1)));
    else parent.append(document.createTextNode(token));
  }
}

// Source HTML is always text. Only these Markdown forms create DOM elements.
export function renderWriting(container, text) {
  container.replaceChildren();
  const lines = String(text).split(/\r?\n/);
  for (let i = 0; i < lines.length;) {
    if (!lines[i].trim()) { i++; continue; }
    if (lines[i].startsWith("```")) {
      const code = []; i++;
      while (i < lines.length && !lines[i].startsWith("```")) code.push(lines[i++]);
      const pre = element("pre"); pre.append(element("code", code.join("\n"))); container.append(pre); i++; continue;
    }
    if (/^#{1,6}\s/.test(lines[i])) {
      const heading = element("h3"); inline(heading, lines[i++].replace(/^#+\s*/, "")); container.append(heading); continue;
    }
    if (/^[-*] /.test(lines[i])) {
      const list = element("ul");
      while (i < lines.length && /^[-*] /.test(lines[i])) { const item = element("li"); inline(item, lines[i++].slice(2)); list.append(item); }
      container.append(list); continue;
    }
    const paragraph = [lines[i++]];
    while (i < lines.length && lines[i].trim() && !/^(#{1,6}\s|```|[-*] )/.test(lines[i])) paragraph.push(lines[i++]);
    const node = element("p"); inline(node, paragraph.join("\n")); container.append(node);
  }
}

export function renderEntryWriting(container, body) {
  const marker = "## Original report\n";
  if (body.startsWith("## Import provenance\n") && body.includes(marker)) {
    const start = body.indexOf(marker) + marker.length;
    const end = body.indexOf("\n## Import note:", start);
    renderWriting(container, body.slice(start, end < 0 ? undefined : end));
    const details = element("details", undefined, "reading-details"); details.append(element("summary", "Import notes and source attribution"));
    const notes = element("div"); renderWriting(notes, body.slice(0, start - marker.length) + (end < 0 ? "" : body.slice(end)));
    details.append(notes); container.append(details);
  } else renderWriting(container, body);
}

export function renderGallery(container, figures, assets) {
  container.replaceChildren();
  for (const figure of figures) {
    const asset = assets.find((item) => item.asset_id === figure.asset_id);
    if (!asset?.mime_type.startsWith("image/")) continue;
    const item = element("figure", undefined, "evidence-figure");
    const link = element("a"); link.href = asset.url; link.target = "_blank"; link.rel = "noopener";
    const image = element("img"); image.src = asset.preview_url || asset.url; image.alt = figure.caption || asset.filename; image.loading = "lazy";
    image.addEventListener("error", () => { image.hidden = true; link.append(element("span", "Image unavailable. Open original file.")); });
    link.append(image); item.append(link);
    const caption = element("figcaption", figure.caption || asset.filename);
    item.append(caption); container.append(item);
  }
  container.hidden = !container.childElementCount;
}
