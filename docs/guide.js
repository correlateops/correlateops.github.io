"use strict";

const byId = id => document.getElementById(id);
const smallScreen = window.matchMedia("(max-width: 59rem)");
const languages = {sh: "Terminal", php: "PHP", go: "Go", rust: "Rust", json: "JSON", dotenv: ".env"};
const chapters = document.querySelector(".contents");
function placeMenu() {
  chapters.open = !smallScreen.matches;
  if (!smallScreen.matches) {
    const aside = document.querySelector("aside");
    const link = chapters.querySelector('[aria-current="page"]');
    if (link.offsetTop > aside.clientHeight - link.offsetHeight * 2) {
      aside.scrollTop = link.offsetTop - aside.clientHeight / 2;
    }
  }
}
smallScreen.addEventListener("change", placeMenu);
placeMenu();

const links = [...document.querySelectorAll(".outline a")];
const headings = links.map(a => byId(a.hash.slice(1)));
let active = -1;
function showSection() {
  const offset = document.querySelector("header").offsetHeight + 55;
  let position = headings.findLastIndex(h => h.getBoundingClientRect().top <= offset);
  if (innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) position = links.length - 1;
  if (position === active) return;
  if (active >= 0) links[active].removeAttribute("aria-current");
  active = position;
  if (active >= 0) links[active].setAttribute("aria-current", "location");
}
if (links.length && Array.prototype.findLastIndex) {
  showSection();
  window.addEventListener("scroll", showSection, {passive:true});
  window.addEventListener("resize", showSection);
}

document.querySelectorAll("pre > code").forEach(code => {
  const pre = code.parentElement;
  const container = document.createElement("div");
  container.className = "sample";
  container.dataset.type = languages[code.className.replace("language-", "")] || "Example";
  const copy = document.createElement("button");
  copy.type = "button";
  copy.textContent = "Copy";
  copy.setAttribute("aria-live","polite");
  copy.setAttribute("title","Copy code");
  pre.before(container);
  container.append(copy,pre);
  let reset;
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(code.textContent.trimEnd());
      copy.textContent = "Copied";
    } catch {
      const selection = window.getSelection();
      selection.selectAllChildren(code);
      copy.textContent = "Selected. Use Copy";
    }
    clearTimeout(reset);
    reset = setTimeout(()=> {copy.textContent = "Copy";},2600);
  });
});

const find = byId("find");
const dialog = document.querySelector("dialog");
const input = byId("query");
const results = byId("results");
const count = byId("count");
const normalize = s => s.toLowerCase().replace(/[-_:/\s]+/g," ").trim();
const searchEntries = entries.map(item => ({
  ...item, heading: normalize(item.title), body: normalize(item.text), group: normalize(item.chapter)
}));

function matches(phrase) {
  const words = phrase.split(" ").filter(Boolean);
  if (!words.length) {
    return searchEntries.filter(e=>!e.href.includes("#")).slice(0,7);
  }
  const ranked = [];
  for (const e of searchEntries) {
    let score = e.heading === phrase ? 150 : e.heading.includes(phrase) ? 80 : e.body.includes(phrase) ? 24 : 0;
    const match = words.every(word => {
      if (e.heading.includes(word)) score += 12;
      else if (e.body.includes(word)) score += 4;
      else if (e.group.includes(word)) score += 2;
      else return false;
      return true;
    });
    if (match) ranked.push({e,score});
  }
  ranked.sort((a,b)=>b.score-a.score);
  return ranked.map(item=>item.e);
}

function showResults() {
  const phrase = normalize(input.value);
  const items = matches(phrase);
  const limited = items.slice(0,15);
  count.textContent = phrase
    ? !items.length ? "No results. Try a shorter search or switch packages."
      : items.length > 15 ? "Showing the first 15 results. Type more to narrow the list."
      : items.length + (items.length === 1 ? " result" : " results")
    : "Browse guides";
  results.replaceChildren();
  limited.forEach(item => {
    const link = document.createElement("a");
    link.href = item.href;
    const title = document.createElement("strong");
    title.textContent = item.title;
    link.append(title);
    if (item.title !== item.chapter) {
      const info = document.createElement("span");
      info.textContent = item.chapter;
      link.append(info);
    }
    link.addEventListener("click",event=>{
      if (event.ctrlKey || event.metaKey || event.shiftKey) return;
      dialog.close();
      if (link.pathname === location.pathname && link.hash) {
        const heading = byId(link.hash.slice(1));
        if (heading) {
          heading.tabIndex = -1;
          heading.focus({preventScroll:true});
        }
      }
    });
    results.append(link);
  });
  results.scrollTop = 0;
}

function openSearch() {
  input.value = "";
  showResults();
  dialog.showModal();
  input.focus();
}

if (typeof dialog.showModal === "function") {
  find.hidden = false;
  find.addEventListener("click",openSearch);
  byId("close").addEventListener("click",()=>dialog.close());
  input.addEventListener("input",showResults);
  document.addEventListener("keydown",event=>{
    if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey && !dialog.open &&
        !event.target.matches("input,textarea,select,[contenteditable]")) {
      event.preventDefault();
      openSearch();
    }
  });
  dialog.addEventListener("keydown",event=>{
    if (event.key === "Enter" && event.target === input && results.firstElementChild) {
      event.preventDefault();
      results.firstElementChild.click();
    }
    if (!["ArrowDown","ArrowUp"].includes(event.key)) return;
    if (event.target !== input && !event.target.matches(".results a")) return;
    event.preventDefault();
    let next;
    if (event.key === "ArrowDown") {
      next = event.target === input ? results.firstElementChild : event.target.nextElementSibling;
    } else {
      next = event.target === input ? results.lastElementChild : event.target.previousElementSibling;
    }
    (next || input).focus();
  });
}
