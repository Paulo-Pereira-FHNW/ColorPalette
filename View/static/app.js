const appShell = document.getElementById("appShell");
const rail = document.getElementById("rail");
const railToggle = document.getElementById("railToggle");
const wheelPanel = document.getElementById("wheelPanel");
const sidebar = document.getElementById("sidebar");
const overviewPanel = document.getElementById("overviewPanel");
const shapeSelect = document.getElementById("shapeSelect");
const wheel = document.getElementById("wheel");
const wheelPalette = document.getElementById("wheelPalette");
const overlay = document.getElementById("overlay");
const receivedColorsList = document.getElementById("receivedColors");
const recommendationsStack = document.getElementById("recommendations");
const overviewMainColor = document.getElementById("overviewMainColor");
const overviewGroups = document.getElementById("overviewGroups");
const viewButtons = Array.from(document.querySelectorAll("[data-view]"));

const lineOrder = ["3rd Gen Acrylics", "Metallic Colors", "Clear Colors", "Ink Colors", "Auxiliary Products"];
const shapePoints = {
  triangle: [
    { x: 50, y: 24 },
    { x: 26, y: 72 },
    { x: 74, y: 72 },
  ],
  quad: [
    { x: 34, y: 30 },
    { x: 66, y: 34 },
    { x: 78, y: 61 },
    { x: 39, y: 74 },
  ],
};
const SVG_NS = "http://www.w3.org/2000/svg";

let currentView = "wheel";
let currentPalette = [];
let currentState = null;
let currentRotation = 0;
let dragState = null;

function colorSummary(color) {
  return `${color.articleNumber} | ${color.name}`;
}

function colorDetails(color) {
  return `${color.articleNumber} | ${color.name} | ${color.line} | V=${Number(color.value).toFixed(2)} | ${color.hexColor}`;
}

function createDot(color) {
  const dot = document.createElement("span");
  dot.className = "color-dot";
  dot.style.background = color.hexColor;
  return dot;
}

function createSvgElement(tagName, attributes = {}) {
  const element = document.createElementNS(SVG_NS, tagName);
  for (const [key, value] of Object.entries(attributes)) {
    element.setAttribute(key, String(value));
  }
  return element;
}

function pointsToPath(points) {
  return `${points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`).join(" ")} Z`;
}

function renderListItem(color, details = true) {
  const item = document.createElement("li");
  item.appendChild(createDot(color));
  item.appendChild(document.createTextNode(details ? colorDetails(color) : colorSummary(color)));
  return item;
}

function renderColorList(target, colors, details = true) {
  target.innerHTML = "";
  for (const color of colors) {
    target.appendChild(renderListItem(color, details));
  }
}

function renderRecommendations(payload) {
  recommendationsStack.innerHTML = "";
  receivedColorsList.innerHTML = "";

  if (!payload) {
    return;
  }

  const receivedColors = payload.receivedColors || [];
  const recommendationBlocks = payload.recommendationBlocks || [];

  for (const entry of receivedColors) {
    const row = document.createElement("li");
    row.appendChild(createDot(entry.color));
    row.appendChild(document.createTextNode(`${entry.label}: ${colorDetails(entry.color)}`));
    receivedColorsList.appendChild(row);
  }

  for (const block of recommendationBlocks) {
    const wrapper = document.createElement("section");
    wrapper.className = "recommendation-group";

    const heading = document.createElement("div");
    heading.className = "recommendation-title";
    heading.textContent = `${block.label} | ${colorSummary(block.baseColor)}`;
    wrapper.appendChild(heading);

    const list = document.createElement("ul");
    list.className = "recommendation-list";

    for (const item of block.recipes || []) {
      const row = document.createElement("li");
      row.appendChild(createDot(item.color));
      row.appendChild(document.createTextNode(`${item.label}: ${colorDetails(item.color)}`));
      list.appendChild(row);
    }

    wrapper.appendChild(list);
    recommendationsStack.appendChild(wrapper);
  }

  if (!receivedColors.length && payload.core) {
    for (const item of payload.core) {
      const row = document.createElement("li");
      row.appendChild(createDot(item.color));
      row.appendChild(document.createTextNode(`${item.label}: ${colorDetails(item.color)}`));
      receivedColorsList.appendChild(row);
    }
  }

  if (!recommendationBlocks.length && payload.finishes) {
    const wrapper = document.createElement("section");
    wrapper.className = "recommendation-group";

    const heading = document.createElement("div");
    heading.className = "recommendation-title";
    heading.textContent = "Glaze / Wash / Layer";
    wrapper.appendChild(heading);

    const list = document.createElement("ul");
    list.className = "recommendation-list";

    for (const item of payload.finishes) {
      const row = document.createElement("li");
      row.appendChild(createDot(item.color));
      row.appendChild(document.createTextNode(`${item.label}: ${colorDetails(item.color)}`));
      list.appendChild(row);
    }

    wrapper.appendChild(list);
    recommendationsStack.appendChild(wrapper);
  }
}

function groupPaletteByLine(colors, mainColorId) {
  const groups = new Map();

  for (const color of colors) {
    if (color.id === mainColorId) {
      continue;
    }

    const line = color.line || "Sonstige";
    if (!groups.has(line)) {
      groups.set(line, []);
    }
    groups.get(line).push(color);
  }

  const orderedLines = [
    ...lineOrder.filter((line) => groups.has(line)),
    ...Array.from(groups.keys()).filter((line) => !lineOrder.includes(line)).sort((left, right) => left.localeCompare(right)),
  ];

  return orderedLines.map((line) => {
    const items = groups
      .get(line)
      .slice()
      .sort((left, right) => left.value - right.value || left.articleNumber.localeCompare(right.articleNumber));
    return { line, items };
  });
}

function renderOverview(colors, mainColorId) {
  overviewMainColor.innerHTML = "";
  overviewGroups.innerHTML = "";

  if (!colors.length) {
    return;
  }

  const mainColor = colors.find((color) => color.id === mainColorId) || colors[0];
  const mainRow = document.createElement("div");
  mainRow.className = "overview-main-row";
  mainRow.appendChild(createDot(mainColor));
  mainRow.appendChild(document.createTextNode(colorDetails(mainColor)));
  overviewMainColor.appendChild(mainRow);

  const grouped = groupPaletteByLine(colors, mainColor.id);
  for (const group of grouped) {
    const card = document.createElement("section");
    card.className = "overview-group";

    const heading = document.createElement("h3");
    heading.textContent = `${group.line} (${group.items.length})`;
    card.appendChild(heading);

    const rows = document.createElement("div");
    rows.className = "overview-rows";

    for (const color of group.items) {
      const row = document.createElement("div");
      row.className = "overview-row";

      const left = document.createElement("div");
      left.appendChild(createDot(color));
      left.appendChild(document.createTextNode(`${color.articleNumber} | ${color.name}`));

      const meta = document.createElement("div");
      meta.className = "meta";
      meta.textContent = `V=${Number(color.value).toFixed(2)} · ${color.groupKey}`;

      row.appendChild(left);
      row.appendChild(meta);
      rows.appendChild(row);
    }

    card.appendChild(rows);
    overviewGroups.appendChild(card);
  }
}

function normalizeRotation(value) {
  return ((value % 360) + 360) % 360;
}

function pointerAngle(event) {
  const bounds = wheel.getBoundingClientRect();
  const centerX = bounds.left + bounds.width / 2;
  const centerY = bounds.top + bounds.height / 2;
  const deltaX = event.clientX - centerX;
  const deltaY = event.clientY - centerY;
  return Math.atan2(deltaY, deltaX) * (180 / Math.PI);
}

function setRotation(rotation) {
  currentRotation = normalizeRotation(rotation);
  wheelPalette.style.transform = `rotate(${currentRotation}deg)`;
}

function startDrag(event) {
  if (!event.isPrimary) {
    return;
  }

  event.preventDefault();
  wheel.setPointerCapture(event.pointerId);
  dragState = {
    pointerId: event.pointerId,
    startAngle: pointerAngle(event),
    startRotation: currentRotation,
  };
  wheel.classList.add("is-dragging");
}

function updateDrag(event) {
  if (!dragState || dragState.pointerId !== event.pointerId) {
    return;
  }

  const angle = pointerAngle(event);
  const nextRotation = dragState.startRotation + (angle - dragState.startAngle);
  setRotation(nextRotation);
}

async function finishDrag(event) {
  if (!dragState || dragState.pointerId !== event.pointerId) {
    return;
  }

  if (wheel.hasPointerCapture(event.pointerId)) {
    wheel.releasePointerCapture(event.pointerId);
  }
  dragState = null;
  wheel.classList.remove("is-dragging");
  await refreshState();
}

async function loadPalette() {
  const response = await fetch("/api/palette", { cache: "no-store" });
  if (!response.ok) {
    throw new Error("Palette konnte nicht geladen werden.");
  }

  currentPalette = await response.json();
  renderOverview(currentPalette, currentState?.mainColorId || currentPalette[0]?.id || null);
}

function applyView(viewName) {
  currentView = viewName;
  appShell.classList.toggle("view-overview", viewName === "overview");
  appShell.classList.toggle("view-wheel", viewName === "wheel");

  wheelPanel.hidden = viewName !== "wheel";
  sidebar.hidden = viewName !== "wheel";
  overviewPanel.hidden = viewName !== "overview";

  for (const button of viewButtons) {
    const isActive = button.dataset.view === viewName;
    button.classList.toggle("is-active", isActive);
    button.setAttribute("aria-pressed", String(isActive));
  }
}

function updateWheelPresentation(shape) {
  overlay.innerHTML = "";

  const points = shapePoints[shape] || shapePoints.triangle;
  const path = createSvgElement("path", {
    d: pointsToPath(points),
    class: "shape-connection",
  });
  overlay.appendChild(path);

  for (const point of points) {
    overlay.appendChild(
      createSvgElement("circle", {
        cx: point.x,
        cy: point.y,
        r: 17,
        class: "shape-guide shape-guide-soft",
      }),
    );
    overlay.appendChild(
      createSvgElement("circle", {
        cx: point.x,
        cy: point.y,
        r: 12.5,
        class: "shape-guide shape-guide-dashed",
      }),
    );
    overlay.appendChild(
      createSvgElement("circle", {
        cx: point.x,
        cy: point.y,
        r: 2.2,
        class: "shape-node",
      }),
    );
  }
}

async function refreshState() {
  const shape = shapeSelect.value;
  const rotation = currentRotation;

  updateWheelPresentation(shape);

  const response = await fetch(`/api/state?shape=${encodeURIComponent(shape)}&rotation=${rotation}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error("Status konnte nicht geladen werden.");
  }

  currentState = await response.json();
  renderRecommendations(currentState.recommendations);
  renderOverview(currentPalette, currentState.mainColorId || currentPalette[0]?.id || null);
}

function bindEvents() {
  viewButtons.forEach((button) => {
    button.addEventListener("click", () => applyView(button.dataset.view || "wheel"));
  });

  railToggle.addEventListener("click", () => {
    appShell.classList.toggle("rail-collapsed");
  });

  shapeSelect.addEventListener("change", refreshState);

  wheel.addEventListener("pointerdown", startDrag);
  wheel.addEventListener("pointermove", updateDrag);
  wheel.addEventListener("pointerup", finishDrag);
  wheel.addEventListener("pointercancel", finishDrag);
}

async function start() {
  try {
    bindEvents();
    applyView("wheel");
    setRotation(0);
    await loadPalette();
    await refreshState();
  } catch (error) {
    const text = error instanceof Error ? error.message : "Unbekannter Fehler";
    receivedColorsList.innerHTML = `<li>Fehler: ${text}</li>`;
  }
}

start();
