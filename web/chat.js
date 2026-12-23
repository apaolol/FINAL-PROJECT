"use strict";

const form = document.querySelector("#chat-form");
const input = document.querySelector("#message");
const transcript = document.querySelector("#transcript");
const history = document.querySelector(".chat-history");
const statusLine = document.querySelector("#request-status");
const errorLine = document.querySelector("#request-error");
const reset = document.querySelector("#reset");
const send = document.querySelector("#send");
const mode = document.querySelector("#mode");
const modelPicker = document.querySelector("#chat-model");
const prompts = document.querySelectorAll("[data-prompt]");
const peso = new Intl.NumberFormat("en-PH", {style: "currency", currency: "PHP"});
const labels = {
  scan_competitors: "Competitor sample",
  compare_indicators: "Local indicators",
  search_knowledge: "Official-source evidence",
};
let busy = true;

async function request(path, payload) {
  const options = payload === undefined ? {} : {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload),
  };
  const response = await fetch(path, options);
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(typeof error?.detail === "string" ? error.detail : "The chat request failed. Try again.");
  }
  return response.json();
}

function setBusy(value, message = "", sending = false) {
  busy = value;
  send.disabled = value;
  send.classList.toggle("is-sending", sending);
  reset.disabled = value;
  modelPicker.disabled = value;
  for (const prompt of prompts) prompt.disabled = value;
  statusLine.textContent = message;
}

function setError(message, invalid = false) {
  errorLine.textContent = message;
  input.setAttribute("aria-invalid", String(invalid));
  if (invalid) input.setAttribute("aria-describedby", errorLine.id);
  else input.removeAttribute("aria-describedby");
}

function showContext(context) {
  document.querySelector("#brief-idea").textContent = context.idea ?? "Add a product idea";
  document.querySelector("#brief-location").textContent = context.location ?? "Cagayan de Oro";
  document.querySelector("#brief-budget").textContent = Number.isFinite(context.budget)
    ? peso.format(context.budget) : "Add a pilot budget";
}

function showMode(provider, fallback = false) {
  if (provider === "ollama") {
    mode.textContent = fallback ? "Ollama fallback" : "Ollama chat";
  } else if (provider === "gemini") {
    mode.textContent = "Gemini chat";
  } else {
    mode.textContent = fallback ? "Guided demo · model unavailable for this turn"
      : "Guided demo · local data and calculator";
  }
}

function showModelOptions(session) {
  for (const option of modelPicker.options) {
    option.disabled = option.value !== "auto" && !session.models?.[option.value];
  }
  modelPicker.value = [...modelPicker.options].some(option => option.value === session.model && !option.disabled)
    ? session.model : "auto";
}

function appendEmphasis(element, content) {
  const parts = content.split(/\*\*([^*\n]+)\*\*/);
  for (let index = 0; index < parts.length; index++) {
    if (index % 2 === 0) {
      element.append(parts[index]);
    } else {
      const strong = document.createElement("strong");
      strong.textContent = parts[index];
      element.append(strong);
    }
  }
}

function renderReply(element, content) {
  let list;
  let paragraph;
  for (const line of content.split(/\r?\n/)) {
    const bullet = line.match(/^[ \t]*[-*+][ \t]+(\S.*)$/);
    if (bullet) {
      paragraph = null;
      if (!list) {
        list = document.createElement("ul");
        element.append(list);
      }
      const item = document.createElement("li");
      appendEmphasis(item, bullet[1]);
      list.append(item);
    } else {
      list = null;
      if (!line.trim()) {
        paragraph = null;
        continue;
      }
      if (paragraph) {
        paragraph.append("\n");
      } else {
        paragraph = document.createElement("p");
        element.append(paragraph);
      }
      appendEmphasis(paragraph, line);
    }
  }
}

function addEvidence(article, evidence) {
  const section = document.createElement("section");
  section.className = "evidence";
  const title = document.createElement("h3");
  title.textContent = labels[evidence.tool] ?? "Tool result";
  const text = document.createElement("p");
  text.className = "evidence-text";
  text.textContent = evidence.summary;
  section.append(title, text);
  if (evidence.sources.length) {
    const list = document.createElement("ul");
    list.className = "sources";
    for (const source of evidence.sources) {
      let url;
      try { url = new URL(source.url); } catch { continue; }
      if (url.protocol !== "https:") continue;
      const li = document.createElement("li");
      const link = document.createElement("a");
      link.href = url.href;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = source.title;
      const meta = document.createElement("span");
      meta.className = "source-meta";
      meta.textContent = [
        source.period ? "Data period: " + source.period : "",
        source.checked ? "Checked: " + source.checked : "",
        source.reference,
        "Opens in a new tab",
      ].filter(Boolean).join(" · ");
      link.setAttribute("aria-label", source.title + " (opens in a new tab)");
      li.append(link, meta);
      list.append(li);
    }
    if (list.childElementCount) section.append(list);
  }
  article.append(section);
}

function renderTurn(role, content, evidence = []) {
  const article = document.createElement("article");
  article.className = role === "user" ? "turn user" : "turn";
  const speaker = document.createElement("span");
  speaker.className = "speaker";
  speaker.textContent = role === "user" ? "You" : "Timpla";
  const text = document.createElement(role === "user" ? "p" : "div");
  text.className = "turn-text";
  if (role === "user") {
    text.textContent = content;
  } else {
    const estimates = evidence.filter(result => result.tool === "calculate_break_even");
    const onlyEstimate = estimates.length > 0 && estimates.length === evidence.length;
    const reply = [
      ...(onlyEstimate ? [] : [content]),
      ...estimates.map(result => result.summary),
    ].filter(Boolean).join("\n\n");
    renderReply(text, reply);
  }
  article.append(speaker, text);
  for (const result of evidence) {
    if (result.tool !== "calculate_break_even") addEvidence(article, result);
  }
  transcript.append(article);
}

function showLatestExchange() {
  const latestTurn = transcript.lastElementChild;
  const previousTurn = latestTurn?.previousElementSibling;
  const start = previousTurn?.matches(".user") ? previousTurn : latestTurn;
  if (!start) return;
  const inset = parseFloat(getComputedStyle(history).paddingBlockStart);
  history.scrollTop += start.getBoundingClientRect().top
    - history.getBoundingClientRect().top - inset;
}

async function loadSession() {
  try {
    const session = await request("/api/session");
    for (const turn of session.messages) renderTurn(turn.role, turn.content, turn.evidence);
    showLatestExchange();
    showContext(session.context);
    showModelOptions(session);
    const lastReply = session.messages.findLast(turn => turn.role === "assistant");
    showMode(lastReply?.mode ?? (session.configured ? "gemini" : "guided"), lastReply?.fallback);
  } catch {
    mode.textContent = "Connection interrupted";
    setError("Could not load the conversation. You can try sending a message.");
  } finally {
    setBusy(false);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy) return;
  const message = input.value.trim();
  if (!message) {
    setError("Enter a message before sending.", true);
    input.focus();
    return;
  }
  setError("");
  setBusy(true, "Sending message and waiting for a reply.", true);
  const scrollAtSend = history.scrollTop;
  let announcement = "";
  try {
    const result = await request("/api/chat", {message, model: modelPicker.value});
    const followReply = history.scrollTop >= scrollAtSend;
    renderTurn("user", message);
    renderTurn("assistant", result.answer, result.evidence);
    if (followReply) showLatestExchange();
    announcement = "Message sent. Reply received.";
    if (input.value.trim() === message) input.value = "";
    showContext(result.context);
    showMode(result.mode, result.fallback);
    if (document.activeElement === document.body || document.activeElement === input) {
      input.focus({preventScroll: true});
    }
  } catch (error) {
    setError(error.message);
  } finally {
    setBusy(false, announcement);
  }
});

input.addEventListener("input", () => setError(""));
input.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.shiftKey || event.isComposing || event.keyCode === 229) return;
  event.preventDefault();
  if (!busy) form.requestSubmit();
});

for (const prompt of prompts) {
  prompt.addEventListener("click", () => {
    input.value = prompt.dataset.prompt;
    setError("");
    input.focus();
  });
}

reset.addEventListener("click", async () => {
  if (busy) return;
  setError("");
  setBusy(true, "Starting a new conversation…");
  try {
    const session = await request("/api/reset", {});
    transcript.replaceChildren();
    input.value = "";
    showContext(session.context);
    showModelOptions(session);
    showMode(session.configured ? "gemini" : "guided");
    input.focus();
  } catch (error) {
    setError(error.message);
  } finally {
    setBusy(false);
  }
});

loadSession();
