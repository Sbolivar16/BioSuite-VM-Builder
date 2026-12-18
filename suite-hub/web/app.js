const grids = {
  platforms: document.getElementById("grid-platforms"),
  docking: document.getElementById("grid-docking"),
  visualization: document.getElementById("grid-visualization"),
};
const notebooksList = document.getElementById("notebooks-list");
const systemStrip = document.getElementById("system-strip");
const toastEl = document.getElementById("toast");
const logModal = document.getElementById("log-modal");
const logTitle = document.getElementById("log-title");
const logContent = document.getElementById("log-content");

let busyIds = new Set();

function showToast(msg) {
  toastEl.textContent = msg;
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => {
    toastEl.textContent = "";
  }, 5500);
}

function renderSystem(sys) {
  const tools = sys.tools || {};
  const items = [
    ["AutoDock Vina", tools.vina],
    ["OpenBabel", tools.obabel],
    ["GROMACS", tools.gromacs],
    ["PyMOL", tools.pymol],
    ["UCSF ChimeraX", tools.chimerax],
  ];
  systemStrip.innerHTML = items
    .map(
      ([label, ok]) =>
        `<span class="chip ${ok ? "ok" : "warn"}">${ok ? "●" : "○"} ${label}: ${
          ok ? "Listo" : label === "UCSF ChimeraX" ? "Instalación guiada (1 clic)" : "Pendiente"
        }</span>`
    )
    .join("");
}

function renderCard(app) {
  const isBusy = busyIds.has(app.id);
  let stateClass = "state-ready";
  let stateText = "Listo";

  if (app.kind === "web") {
    if (app.running) {
      stateClass = "state-running";
      stateText = `Activo :${app.port}`;
    } else if (!app.installed) {
      stateClass = "state-pending";
      stateText = "No instalado";
    }
  } else if (app.kind === "chimerax") {
    if (app.installed) {
      stateClass = "state-running";
      stateText = "Instalado";
    } else {
      stateClass = "state-pending";
      stateText = "Requiere licencia UCSF";
    }
  }

  let primaryLabel = "Abrir";
  if (isBusy) {
    primaryLabel = "Iniciando...";
  } else if (app.kind === "chimerax" && !app.installed) {
    primaryLabel = "Instalar ChimeraX";
  } else if (app.kind === "web" && app.running) {
    primaryLabel = "Abrir pestaña";
  } else if (app.kind === "web") {
    primaryLabel = "Iniciar y abrir";
  }

  const stopBtn =
    app.kind === "web" && app.running
      ? `<button class="btn btn-danger" data-action="stop" data-id="${app.id}">Detener</button>`
      : "";

  const logBtn = `<button class="btn btn-ghost" data-action="log" data-id="${app.id}" data-name="${app.name}">Log</button>`;

  return `
    <article class="card" style="--accent:${app.accent || "#38bdf8"}">
      <div>
        <div class="card-top">
          <span class="badge">${app.badge || ""}</span>
          <span class="state-pill ${stateClass}">${stateText}</span>
        </div>
        <h3>${app.name}</h3>
        <p>${app.subtitle}</p>
      </div>
      <div class="card-actions">
        <button class="btn btn-primary" data-action="start" data-id="${app.id}" ${isBusy ? "disabled" : ""}>
          ${primaryLabel}
        </button>
        ${stopBtn}
        ${logBtn}
      </div>
    </article>
  `;
}

function renderNotebooks(notebooks) {
  notebooksList.innerHTML = notebooks
    .map(
      (nb) => `
      <div class="nb-item">
        <div>
          <strong>${nb.title}</strong>
          <p>${nb.description}</p>
        </div>
        <div>
          <a class="btn btn-ghost" href="${nb.colab_url}" target="_blank" rel="noopener">Abrir en Colab / GitHub ↗</a>
        </div>
      </div>
    `
    )
    .join("");
}

async function refresh() {
  try {
    const resp = await fetch("/api/apps");
    const data = await resp.json();
    renderSystem(data.system || {});
    for (const key of Object.keys(grids)) {
      const list = (data.apps || []).filter((a) => a.category === key);
      grids[key].innerHTML = list.map(renderCard).join("");
    }
    renderNotebooks(data.notebooks || []);
  } catch (err) {
    showToast("Error conectando con Suite Hub.");
  }
}

async function handleAction(action, id, name) {
  if (action === "log") {
    const resp = await fetch(`/api/logs?id=${encodeURIComponent(id)}`);
    const data = await resp.json();
    logTitle.textContent = `Registro — ${name || id}`;
    logContent.textContent = data.log || "Sin registros.";
    logModal.classList.remove("hidden");
    return;
  }

  if (action === "start") {
    busyIds.add(id);
    await refresh();
    showToast(`Iniciando ${id}... puede tardar unos segundos la primera vez.`);
    try {
      const resp = await fetch("/api/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id }),
      });
      const data = await resp.json();
      if (data.ok) {
        showToast(data.message || "Listo.");
        if (data.url) {
          window.open(data.url, "_blank", "noopener");
        }
      } else {
        showToast(data.error || "No se pudo iniciar la aplicación.");
      }
    } finally {
      busyIds.delete(id);
      await refresh();
    }
    return;
  }

  if (action === "stop") {
    const resp = await fetch("/api/stop", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id }),
    });
    const data = await resp.json();
    showToast(data.message || "Detenido.");
    await refresh();
  }
}

document.addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-action]");
  if (!btn) return;
  handleAction(btn.dataset.action, btn.dataset.id, btn.dataset.name);
});

document.getElementById("btn-refresh").addEventListener("click", () => {
  showToast("Actualizando estado...");
  refresh();
});

document.getElementById("btn-folder").addEventListener("click", async () => {
  await fetch("/api/open-folder", { method: "POST" });
  showToast("Abriendo carpeta de notebooks...");
});

document.getElementById("log-close").addEventListener("click", () => {
  logModal.classList.add("hidden");
});

logModal.addEventListener("click", (e) => {
  if (e.target === logModal) logModal.classList.add("hidden");
});

refresh();
setInterval(refresh, 10000);
