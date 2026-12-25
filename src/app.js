"use strict";

const byId = id => document.getElementById(id);
const product = byId("product");
const dialog = document.querySelector("dialog");
const php = {
  command: byId("install").textContent,
  image: product.getAttribute("src"),
  width: Number(product.getAttribute("width")),
  height: Number(product.getAttribute("height")),
  alt: product.alt,
  caption: byId("caption").textContent,
  steps: byId("steps").cloneNode(true),
  verify: byId("verify").cloneNode(true),
  capture: byId("capture").href,
  alert: byId("alert").href
};
const go = {
  command: "go get github.com/correlateops/laravel-go@latest",
  image: "alert-rules.png",
  width: 1360,
  height: 960,
  alt: "The Go demo shows checkout exceptions, slow queries and slow responses tracked by three separate rules.",
  caption: "Alert rules · Laravel Go demo",
  steps: instruction("Run the Go command above, add ", "correlateops.New()", " to your host’s packages and review the preflight with ", "laravel correlateops:install --json", ". Follow the installation guide to apply migrations and create an administrator."),
  verify: instruction("In a development app with notifications off, run ", "laravel correlateops:test", ". Find the printed ID in Events."),
  capture: "go-capture.html#investigate-events",
  alert: "go.html#check-capture-and-alerting"
};

const rust = {
  command: "cargo add correlateops-laravel-rust@0.1.0",
  image: "slow-requests.png",
  width: 1280,
  height: 920,
  alt: "The Rust dashboard compares 235 slow requests across four routes. Checkout has the highest P95.",
  caption: "Slow requests · Laravel Rust demo",
  steps: instruction("Add the crate to a Laravel Rust 0.5.0 app. Register ", "CorrelateOpsServiceProvider", " in ", "src/app.rs", ", review the pending migrations and create a dashboard administrator."),
  verify: instruction("Run ", "laravel correlateops:test", " in development. Find the printed ID in Events. Enable request timings to see slow routes in Performance."),
  capture: "rust-capture.html#trace-a-slow-operation",
  alert: "rust.html#first-alert"
};

const packages = {php, go, rust};
const options = [...document.querySelectorAll('input[name="framework"]')];

function instruction(...parts) {
  const block = document.createElement("p");
  parts.forEach((text, index) => {
    const node = document.createElement(index % 2 ? "code" : "span");
    node.textContent = text;
    block.append(node);
  });
  return block;
}

function selectPackage() {
  const selected = options.find(input => input.checked);
  const edition = selected.value;
  const config = packages[edition];
  const repo = "https://github.com/correlateops/laravel-" + edition;
  const command = byId("install");
  command.replaceChildren();
  for (const [index, part] of config.command.split("/").entries()) {
    if (index) command.append("/", document.createElement("wbr"));
    command.append(part);
  }
  byId("which").textContent = selected.labels[0].textContent;
  byId("guide").href = edition + ".html#installation";
  byId("docs").href = edition + ".html";
  byId("faq").href = edition + "-faq.html";
  byId("releases").href = edition + "-releases.html";
  byId("terms").href = edition + "-license.html";
  byId("security").href = edition + "-security.html";
  byId("source").href = repo;
  byId("capture").href = config.capture;
  byId("alert").href = config.alert;
  for (const id of ["verify", "steps"]) {
    byId(id).replaceChildren(...config[id].cloneNode(true).childNodes);
  }
  byId("caption").textContent = config.caption;
  byId("status").textContent = "";
  product.width = config.width;
  product.height = config.height;
  product.alt = config.alt;
  product.src = config.image;
}
byId("choices").disabled = false;
function readEdition() {
  const edition = new URLSearchParams(location.search).get("package");
  const selected = options.find(input => input.value === edition) || options[0];
  selected.checked = true;
  selectPackage();
}
byId("choices").addEventListener("change", () => {
  selectPackage();
  const url = new URL(location.href);
  url.searchParams.set("package", document.querySelector("input[name=framework]:checked").value);
  if (location.protocol !== "file:") history.replaceState(null, "", url);
});
readEdition();
window.addEventListener("pageshow", () => {
  if (location.protocol !== "file:") readEdition();
});

const copy = byId("copy");
copy.disabled = false;
copy.addEventListener("click", async () => {
  const code = byId("install");
  const command = code.textContent;
  const status = byId("status");
  try {
    await navigator.clipboard.writeText(command);
    if (command === code.textContent) status.textContent = "Copied";
  } catch {
    if (command !== code.textContent) return;
    window.getSelection().selectAllChildren(code);
    status.textContent = "Command selected. Use your device’s Copy action.";
  }
});

for (const id of ["enlarge", "open"]) {
  const button = byId(id);
  button.disabled = false;
  button.addEventListener("click", () => {
    byId("fullsize").href = product.src;
    byId("zoom").src = product.src;
    byId("zoom").alt = product.alt;
    dialog.showModal();
  });
}
byId("close").addEventListener("click", () => dialog.close());

const insights = [
  "The request took 1,480 ms from start to finish. Compare it with other requests to the same route.",
  "This query took 287 ms. Check whether it ran repeatedly during checkout.",
  byId("insight").textContent
];
const rows = document.querySelectorAll(".trace button");
byId("hint").textContent = "Select a row in this example to see what the duration tells you.";
for (const row of rows) {
  row.addEventListener("click", () => {
    for (const other of rows) other.setAttribute("aria-pressed", String(other === row));
    byId("insight").textContent = insights[row.dataset.key];
  });
}
