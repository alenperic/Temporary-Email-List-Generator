"use strict";
const byId = id => document.getElementById(id);
const raw = "https://raw.githubusercontent.com/alenperic/Temporary-Email-List-Generator/main/";
const domain = byId("domain");
const statusLine = byId("status");
const result = byId("result");
let domains;

async function read(name) {
  const response = await fetch(raw + name, {credentials:"omit", referrerPolicy:"no-referrer"});
  if (!response.ok) throw new Error("Snapshot unavailable");
  return response.text();
}

async function start() {
  try {
    const [text, report] = await Promise.all([read("domains.txt"), read("report.json").then(JSON.parse)]);
    const bytes = new TextEncoder().encode(text);
    const digest = await crypto.subtle.digest("SHA-256", bytes);
    const hash = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
    const names = new Set(text.trim().split("\n"));
    if (!report.count || report.count !== names.size || hash !== report.sha256) throw new Error("Invalid snapshot");
    const date = new Date(report.generated_at).toLocaleDateString("en-US", {
      month:"short", day:"numeric", year:"numeric", timeZone:"UTC"
    });
    const age = (Date.now() - Date.parse(report.generated_at)) / 86400000;
    statusLine.textContent = names.size.toLocaleString("en-US") + " domains  ·  " + (matchMedia("(max-width: 375px)").matches ? "" : "Updated ") + date;
    if (age > 9) statusLine.textContent += " · Update overdue";
    domains = names;
    byId("check").disabled = false;
  } catch (error) {
    statusLine.textContent = "Snapshot unavailable. Check GitHub releases.";
    result.textContent = "The list could not be verified. Try again later.";
    console.error(error);
  }
}

function checkName(event) {
  event.preventDefault();
  if (!domains) return;
  const name = domain.value.trim().toLowerCase().replace(/\.$/,"");
  result.dataset.hit = "false";
  if (!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{1,59})$/.test(name) || name.length > 253) {
    result.textContent = "Enter just the domain, such as gmail.com.";
    return;
  }
  const hit = domains.has(name);
  result.dataset.hit = String(hit);
  result.textContent = hit ? name + " is listed. Review the signup before taking action." :
    name + " is not on this list. This does not verify the address.";
}
byId("lookup").addEventListener("submit", checkName);
domain.addEventListener("input", () => {result.textContent = "";});
if (matchMedia("(max-width: 600px)").matches) domain.placeholder = "Enter a domain";
document.querySelectorAll(".examples button").forEach(button => button.onclick = () => {
  domain.value = button.textContent;
  byId("lookup").requestSubmit();
});
byId("subscribe").onclick = () => byId("subscriptions").showModal();
byId("close").onclick = () => byId("subscriptions").close();
document.querySelectorAll("[data-copy]").forEach(button => {
  const label = button.textContent;
  button.onclick = async () => {
    const code = byId(button.dataset.copy);
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = "Copied";
    } catch {
      const selection = window.getSelection();
      selection.selectAllChildren(code);
      button.textContent = "Select & copy";
    }
    setTimeout(() => {button.textContent = label;}, 2200);
  };
});
start();
