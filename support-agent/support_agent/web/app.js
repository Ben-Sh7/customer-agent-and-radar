"use strict";

// Everything the model or the knowledge base produced is untrusted: the page only ever builds
// DOM nodes with textContent, never from HTML strings.

const chat = document.getElementById("chat");
const form = document.getElementById("form");
const input = document.getElementById("input");
const send = document.getElementById("send");
const welcome = document.getElementById("welcome");

let session = null; // the server keeps the conversation
let conversation = 0; // bumped by "New chat" so a late answer is not added to the new one

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function add(node) {
  chat.append(node);
  chat.scrollTop = chat.scrollHeight;
  return node;
}

function inline(node, text) {
  text.split(/\*\*(.+?)\*\*/g).forEach((part, i) => {
    node.append(i % 2 ? el("strong", "", part) : document.createTextNode(part));
  });
}

// A very small, safe subset of Markdown: paragraphs, lists and bold.
function formatted(text) {
  const box = el("div");
  let list = null;
  for (const line of text.split("\n")) {
    const item = line.match(/^\s*(?:([-*])|(\d+)[.)])\s+(.*)$/);
    if (item) {
      const tag = item[2] ? "ol" : "ul";
      if (!list || list.tagName.toLowerCase() !== tag) {
        list = el(tag);
        if (item[2]) list.start = Number(item[2]);
        box.append(list);
      }
      const li = el("li");
      inline(li, item[3]);
      list.append(li);
    } else if (line.trim()) {
      list = null;
      const p = el("p");
      p.dir = "auto";
      inline(p, line.replace(/^#+\s*/, ""));
      box.append(p);
    }
  }
  return box;
}

function details(toolCalls) {
  const sources = new Set();
  const badges = [];
  for (const [index, call] of toolCalls.entries()) {
    let result = {};
    try { result = JSON.parse(call.result); } catch { /* not JSON: nothing to show */ }
    if (call.name === "search_knowledge_base") {
      for (const r of result.results || []) {
        sources.add(r.section ? `${r.article}: ${r.section}` : r.article);
      }
    } else if (call.is_error) {
      // A failed attempt that was then redone successfully is not news to the customer.
      const redone = toolCalls.slice(index + 1).some((c) => c.name === call.name && !c.is_error);
      if (!redone) {
        badges.push(["warn", result.error || `${call.name.replaceAll("_", " ")}: not possible`]);
      }
    } else if (call.name === "lookup_device") {
      badges.push(["", result.warranty_active ? "Device checked: in warranty" : "Device checked: warranty expired"]);
    } else if (call.name === "request_replacement") {
      badges.push(["", `Replacement requested: ${result.rma}`]);
    } else if (call.name === "escalate_to_human") {
      badges.push(["warn", `Sent to a human agent: ticket ${result.ticket}`]);
    }
  }
  const box = el("div");
  if (badges.length) {
    const row = el("div", "badges");
    for (const [kind, text] of badges) row.append(el("span", `badge ${kind}`, text));
    box.append(row);
  }
  if (sources.size) {
    const block = el("details");
    block.append(el("summary", "", `Help articles used (${sources.size})`));
    const list = el("ul");
    for (const source of sources) list.append(el("li", "", source));
    block.append(list);
    box.append(block);
  }
  return box;
}

function errorText(status) {
  if (status === 409 || status === 410) return "This conversation ended. Press New chat to continue.";
  if (status === 429) return "The demo has reached its usage limit. Restart the server to continue.";
  if (status === 400 || status === 413) return "That message could not be sent. Try a shorter one or start a new chat.";
  return "Something went wrong. The server window shows the reason.";
}

async function ask(message) {
  welcome.remove();
  const bubble = add(el("div", "msg user", message));
  bubble.dir = "auto";
  const typing = add(el("div", "msg bot typing"));
  typing.setAttribute("aria-label", "The assistant is typing");
  typing.append(el("i"), el("i"), el("i"));
  send.disabled = true;
  const current = conversation;
  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(session ? { message, session } : { message }),
    });
    const data = await response.json().catch(() => ({}));
    if (current !== conversation) return;
    typing.remove();
    if (!response.ok) {
      if (response.status === 410) session = null;
      add(el("div", "msg error", errorText(response.status)));
      return;
    }
    const reply = data.reply || "(no answer)";
    const answer = el("div", "msg bot");
    answer.append(formatted(reply), details(data.tool_calls || []));
    add(answer);
    session = data.session || null;
  } catch {
    if (current !== conversation) return;
    typing.remove();
    add(el("div", "msg error", "Cannot reach the server. Is it still running?"));
  } finally {
    send.disabled = false;
    input.focus();
  }
}

function grow() {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight + 2}px`;
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || send.disabled) return;
  input.value = "";
  grow();
  ask(message);
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});
input.addEventListener("input", grow);

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => { if (!send.disabled) ask(chip.textContent); });
});

document.getElementById("reset").addEventListener("click", () => {
  conversation += 1;
  session = null;
  send.disabled = false;
  chat.replaceChildren(welcome);
  input.value = "";
  grow();
  input.focus();
});

input.focus();
