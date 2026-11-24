"use strict";

// IndexedDB keeps File/Blob bytes without base64 or localStorage size limits.
export function deviceDrafts({ scope, member, memberName, report }) {
  const $ = id => document.getElementById(id);
  const adapters = new Map(), active = new Map(), written = new Set(), fileKeys = new WeakMap();
  let database, queue = Promise.resolve(), enabled = false, restoring = false;
  function open() {
    if (!database) database = new Promise((resolve, reject) => {
      const request = indexedDB.open("eng-book-device-drafts", 1);
      request.onupgradeneeded = () => { request.result.createObjectStore("drafts", {keyPath:"id"}); request.result.createObjectStore("files", {keyPath:"id"}); };
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
      request.onblocked = () => reject(new Error("Device draft storage is blocked by another tab."));
    });
    return database;
  }
  async function transact(stores, mode, operation) {
    const db = await open();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(stores, mode);
      let value;
      tx.oncomplete = () => resolve(value);
      tx.onabort = tx.onerror = () => reject(tx.error || new Error("Device draft storage failed."));
      operation(tx, result => { value = result; });
    });
  }
  const all = () => transact(["drafts"], "readonly", (tx, result) => {
    const request = tx.objectStore("drafts").getAll(); request.onsuccess = () => result(request.result.filter(item => item.scope === scope()));
  });
  const enqueue = action => { const next = queue.then(action); queue = next.catch(() => {}); return next; };
  function notice(message, failed = false) { if ($("draft-status").textContent !== message) $("draft-status").textContent = message; $("draft-status").classList.toggle("error", failed); }
  async function remove(record) {
    await transact(["drafts", "files"], "readwrite", tx => {
      const store = tx.objectStore("drafts");
      const current = store.get(record.id);
      current.onsuccess = () => {
        const value = current.result;
        if (!value || (record.revision ? value.revision !== record.revision : value.updated_at !== record.updated_at)) return;
        store.delete(record.id);
        for (const file of value.files || []) tx.objectStore("files").delete(file.id);
      };
    });
  }
  async function persist(kind, snapshot, identity) {
    if (!identity.scope || !snapshot) return;
    const activeKey = identity.scope + ":" + kind;
    let current = active.get(activeKey);
    if (!current) { current = {id:crypto.randomUUID(), fingerprint:null}; active.set(activeKey, current); }
    const fileRecords = (snapshot.files || []).map(item => {
      if (!fileKeys.has(item.file)) fileKeys.set(item.file, crypto.randomUUID());
      return {id:current.id + ":" + fileKeys.get(item.file), file:item.file, caption:item.caption || "", asset:item.asset || null};
    });
    const refs = fileRecords.map(({file, ...item}) => ({...item, name:file.name, size:file.size, type:file.type}));
    const fingerprint = JSON.stringify([identity, snapshot.value, refs]);
    if (current.fingerprint === fingerprint) return;
    const record = {id:current.id, ...identity, kind,
      updated_at:Date.now(), revision:crypto.randomUUID(), value:snapshot.value, files:refs};
    await transact(["drafts", "files"], "readwrite", tx => {
      const store = tx.objectStore("drafts"), files = tx.objectStore("files");
      const previous = store.get(record.id);
      previous.onsuccess = () => {
        for (const old of previous.result?.files || []) if (!refs.some(item=>item.id===old.id)) files.delete(old.id);
        store.put(record);
        for (const item of fileRecords) {
          // Another tab may have recovered/deleted an older copy. Re-create missing bytes.
          if (!written.has(item.id)) files.put({id:item.id, file:item.file});
          else { const found=files.get(item.id); found.onsuccess=()=>{if(!found.result) files.put({id:item.id,file:item.file});}; }
        }
      };
    });
    for (const item of fileRecords) written.add(item.id);
    current.fingerprint = fingerprint;
    current.record = record;
    if (current.recovered) { await remove(current.recovered); current.recovered = null; }
    notice("Draft cached on this device. Not submitted.");
  }
  function flush() {
    if (!enabled || restoring) return Promise.resolve();
    // Take snapshots now, before a navigation or successful save changes the form.
    const identity = {scope:scope(), member:member(), writer:memberName()};
    const pending = [...adapters].map(([kind, adapter]) => [kind, adapter.snapshot(), identity]).filter(([, value]) => value);
    return enqueue(async () => {
      for (const [kind, value, owner] of pending) await persist(kind, value, owner);
    }).catch(error => {
      notice("Device draft cache failed. Keep this tab open and save to the notebook or copy your writing somewhere safe.", true);
      report?.(error);
      throw error;
    });
  }
  async function clear(kind) {
    const activeKey = scope() + ":" + kind;
    await enqueue(async () => {
      const current = active.get(activeKey);
      if (current?.record) await remove(current.record);
      if (current?.recovered) await remove(current.recovered);
      active.delete(activeKey);
    }).catch(error => {
      notice(kind === "drawing" ? "PNG attached to this entry, but its drawing recovery copy could not be cleared. Save entry to submit it." : "Saved to the notebook, but its device draft could not be cleared. Do not resubmit the cached copy.", true);
      throw error;
    });
    notice(kind === "drawing" ? "PNG cached with this entry on this device. Save entry to submit it." : "Saved to the notebook. Its device draft was cleared.");
  }
  async function show() {
    try {
      await flush().catch(()=>{});
      const records = (await all()).sort((a,b) => b.updated_at - a.updated_at);
      const list = $("device-draft-list"); list.replaceChildren();
      if (!records.length) { const p = document.createElement("p"); p.textContent = "No recoverable drafts for this account on this device."; list.append(p); }
      for (const record of records) {
        const card = document.createElement("article"); card.className = "device-draft-card";
        const title = document.createElement("h3"); title.textContent = `${record.kind === "drawing" ? "Drawing" : record.kind === "capture" ? "Entry" : record.kind === "entry" ? "Entry / correction" : "Synthesis"} · ${record.writer || "Name not chosen"}`;
        const summary = document.createElement("p"); summary.textContent = `${new Date(record.updated_at).toLocaleString()} · ${record.files.length} attachments`;
        const text = document.createElement("p"); text.textContent = String(record.value.body || record.value.fields?.body || "").slice(0,160);
        const recover = document.createElement("button"); recover.type = "button"; recover.textContent = "Recover draft";
        recover.onclick = async () => {
          recover.disabled = true;
          try {
            await flush();
            const files = [];
            for (const ref of record.files) {
              const stored = await transact(["files"], "readonly", (tx, result) => { const request = tx.objectStore("files").get(ref.id); request.onsuccess = () => result(request.result); });
              if (!stored?.file) throw new Error("An attachment is missing from device storage. The draft was retained.");
              files.push({file:stored.file, caption:ref.caption, asset:ref.asset});
            }
            restoring = true;
            active.clear(); // Existing forms were flushed; preserve their cached versions separately.
            await adapters.get(record.kind).restore(record.value, files, record.member);
            active.set(record.scope + ":" + record.kind, {id:crypto.randomUUID(), recovered:record, fingerprint:null});
            restoring = false;
            await flush();
            $("device-drafts").close();
          } catch (error) { restoring = false; notice(error.message || "Draft recovery failed. The stored draft was retained.", true); recover.disabled = false; }
        };
        const discard = document.createElement("button"); discard.type = "button"; discard.className = "quiet"; discard.textContent = "Delete device draft";
        discard.onclick = async () => {
          if (!window.confirm("Delete this device draft? This does not delete any saved notebook entry.")) return;
          try { await remove(record); for (const [key, value] of active) if (value.id === record.id) { adapters.get(record.kind).discard?.(); active.delete(key); } await show(); }
          catch { notice("The device draft could not be deleted.", true); }
        };
        card.append(title,summary,text,recover,discard); list.append(card);
      }
      if (!$("device-drafts").open) $("device-drafts").showModal();
    } catch { notice("Device drafts are unavailable. Keep unsaved writing open and save it to the notebook.", true); }
  }
  $("recover-device-drafts").onclick = show;
  $("close-device-drafts").onclick = () => $("device-drafts").close();
  const attempt = () => { flush().catch(() => {}); };
  document.addEventListener("input", attempt);
  document.addEventListener("change", attempt);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") attempt(); });
  window.addEventListener("pagehide", attempt);
  setInterval(attempt, 1000);
  return {register:(kind, adapter) => adapters.set(kind, adapter), flush, clear,
    async enable() {
      if (enabled) return;
      enabled = true;
      try { const records = await all(); notice(records.length ? `${records.length} device draft(s) can be recovered.` : "Drafts cache automatically on this device."); }
      catch { notice("Device draft storage is unavailable. Keep unsaved writing open and save to the notebook.", true); }
    }};
}
