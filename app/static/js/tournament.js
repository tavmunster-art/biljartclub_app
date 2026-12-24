const tournamentFormStorageKey = "tournamentForm";

function selectedPlayers() {
  return Array.from(document.querySelectorAll('input[name="tplayers"]:checked'))
    .map(input => input.value);
}

function updatePlayerCount() {
  document.getElementById("playerCount").textContent = selectedPlayers().length;
}

function selectAllPlayers(checked) {
  document.querySelectorAll(".player-item").forEach(item => {
    if (item.hidden) return;
    item.querySelector("input").checked = checked;
  });
  updatePlayerCount();
  saveTournamentForm();
}

function filterPlayers() {
  const term = document.getElementById("playerFilter").value.trim().toLowerCase();
  document.querySelectorAll(".player-item").forEach(item => {
    item.hidden = term && !item.textContent.toLowerCase().includes(term);
  });
}

function restoreTournamentForm() {
  const savedForm = sessionStorage.getItem(tournamentFormStorageKey);
  if (!savedForm) return;

  const form = JSON.parse(savedForm);
  document.getElementById("tName").value = form.name || "";
  document.getElementById("tGameType").value = form.gameType || "libre";
  document.getElementById("tMaxTurns").value = form.maxTurns || 20;
  document.getElementById("tDuration").value = form.duration || 180;
  document.getElementById("tNumTables").value = form.numTables || 4;
  document.getElementById("tTurnSeconds").value = form.turnSeconds || "";
  document.getElementById("tTurnSecondsCalculated").value = form.turnSecondsCalculated || "";

  document.querySelectorAll('input[name="tplayers"]').forEach(input => {
    input.checked = (form.players || []).includes(input.value);
  });
}

function saveTournamentForm() {
  const form = {
    name: document.getElementById("tName").value,
    gameType: document.getElementById("tGameType").value,
    maxTurns: document.getElementById("tMaxTurns").value,
    duration: document.getElementById("tDuration").value,
    numTables: document.getElementById("tNumTables").value,
    turnSeconds: document.getElementById("tTurnSeconds").value,
    turnSecondsCalculated: document.getElementById("tTurnSecondsCalculated").value,
    players: selectedPlayers()
  };
  sessionStorage.setItem(tournamentFormStorageKey, JSON.stringify(form));
}

function copyCalculatedTurnSeconds() {
  const calculated = document.getElementById("tTurnSecondsCalculated").value;
  if (calculated) {
    document.getElementById("tTurnSeconds").value = calculated;
  }
}

function getEffectiveTurnSeconds() {
  const manualValue = document.getElementById("tTurnSeconds").value.trim();
  if (manualValue) {
    return parseFloat(manualValue);
  }
  const calculatedValue = document.getElementById("tTurnSecondsCalculated").value.trim();
  return calculatedValue ? parseFloat(calculatedValue) : null;
}

function postJson(url, payload) {
  return fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  }).then(r => r.json());
}

function estimateMaxTurns() {
  const manualTurnSeconds = document.getElementById("tTurnSeconds").value.trim();

  const msg = document.getElementById("estimateMsg");
  msg.textContent = "";

  postJson("/tournament/estimate", {
    game_type: document.getElementById("tGameType").value,
    players: selectedPlayers(),
    duration_minutes: parseFloat(document.getElementById("tDuration").value),
    num_tables: parseInt(document.getElementById("tNumTables").value, 10),
    avg_turn_seconds: manualTurnSeconds ? parseFloat(manualTurnSeconds) : null
  }).then(data => {
    if (data.error) {
      document.getElementById("createMsg").textContent = data.error;
      return;
    }
    document.getElementById("createMsg").textContent = "";
    document.getElementById("tTurnSecondsCalculated").value = data.calculated_avg_turn_seconds;
    saveTournamentForm();

    const intro = `Gemiddeld moyenne deelnemers: ${data.avg_moyenne} (stootmoyenne + 1). `;
    msg.textContent = data.format === "knockout"
      ? `${intro}Partijen worden te kort voor een groepensysteem: knock-out geadviseerd. ` +
        `${data.total_matches} wedstrijden totaal, ${data.matches_per_table} per tafel. ` +
        `Aanbevolen max. beurten: ${data.recommended_max_turns}.`
      : `${intro}${data.group_count} groep(en), ${data.total_matches} wedstrijden totaal, ` +
        `${data.matches_per_table} per tafel. Aanbevolen max. beurten: ${data.recommended_max_turns}.`;
  });
}

function acceptRecommendation() {
  document.getElementById("createMsg").textContent = "";

  postJson("/tournament/create_recommended", {
    name: document.getElementById("tName").value.trim(),
    game_type: document.getElementById("tGameType").value,
    players: selectedPlayers(),
    duration_minutes: parseFloat(document.getElementById("tDuration").value),
    num_tables: parseInt(document.getElementById("tNumTables").value, 10),
    avg_turn_seconds: getEffectiveTurnSeconds()
  }).then(data => {
    if (data.error) {
      document.getElementById("createMsg").textContent = data.error;
      return;
    }
    saveTournamentForm();
    location.href = `/tournament/play?id=${data.id}`;
  });
}

function createTournament() {
  const name = document.getElementById("tName").value.trim();
  const gameType = document.getElementById("tGameType").value;
  const maxTurns = parseInt(document.getElementById("tMaxTurns").value, 10);
  const durationMinutes = parseFloat(document.getElementById("tDuration").value);
  const players = selectedPlayers();

  document.getElementById("createMsg").textContent = "";
  document.getElementById("estimateMsg").textContent = "";

  postJson("/tournament/duration", {
    players,
    game_type: gameType,
    max_turns: maxTurns,
    duration_minutes: durationMinutes,
    num_tables: parseInt(document.getElementById("tNumTables").value, 10),
    avg_turn_seconds: getEffectiveTurnSeconds()
  }).then(data => {
    if (data.error) {
      document.getElementById("createMsg").textContent = data.error;
      return;
    }

    if (data.duration_exceeded && !confirm(
      `De berekende toernooiduur is ${data.required_minutes} minuten. ` +
      `Dit overschrijdt de ingestelde duur van ${durationMinutes} minuten. Toch aanmaken?`
    )) {
      return;
    }

    postJson("/tournament/create", {
      name,
      game_type: gameType,
      max_turns: maxTurns,
      players
    }).then(created => {
      if (created.error) {
        document.getElementById("createMsg").textContent = created.error;
        return;
      }
      saveTournamentForm();
      location.href = `/tournament/play?id=${created.id}`;
    });
  });
}

function deleteTournament(id) {
  if (!confirm("Toernooi verwijderen?")) return;

  fetch(`/tournament/${id}/delete`, { method: "POST" })
    .then(r => r.json())
    .then(() => location.reload());
}

async function backupReportRequest(url, options) {
  const response = await fetch(url, options);
  if (!response.ok && !(response.headers.get("content-type") || "").includes("application/json")) {
    throw new Error("Serverfout (" + response.status + ").");
  }
  const data = await response.json();
  if (!response.ok || data.error) {
    throw new Error(data.error || "De actie is mislukt.");
  }
  return data;
}

function showBackupReportMessage(message, isError = false) {
  const element = document.getElementById("backupReportMessage");
  element.textContent = message;
  element.className = isError ? "msg msg-error" : "msg msg-ok";
}

async function loadBackups() {
  const data = await backupReportRequest("/backup/list");
  const list = document.getElementById("backupList");
  list.replaceChildren();
  data.files.filter(file => file.endsWith(".db")).forEach(file => {
    const option = document.createElement("option");
    option.value = file;
    option.textContent = file;
    list.appendChild(option);
  });
}

async function loadReports() {
  const data = await backupReportRequest("/reports/list");
  const list = document.getElementById("reportList");
  list.replaceChildren();
  data.files.forEach(file => {
    const link = document.createElement("a");
    link.href = "/reports/" + encodeURIComponent(file);
    link.textContent = file;
    link.target = "_blank";
    link.rel = "noopener";
    list.appendChild(link);
  });
}

async function makeBackup() {
  try {
    const data = await backupReportRequest("/backup/create", {method: "POST"});
    await loadBackups();
    showBackupReportMessage("Backup gemaakt: " + data.file);
  } catch (error) {
    showBackupReportMessage("Backup maken mislukt: " + error.message, true);
  }
}

async function restoreBackup() {
  const file = document.getElementById("backupList").value;
  if (!file) {
    showBackupReportMessage("Kies eerst een backup.", true);
    return;
  }
  if (!confirm("Backup herstellen? Alle huidige toernooigegevens worden vervangen.")) return;
  try {
    await backupReportRequest("/backup/restore", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({file})
    });
    alert("Backup hersteld. Kies opnieuw een toernooi.");
    location.reload();
  } catch (error) {
    showBackupReportMessage("Backup herstellen mislukt: " + error.message, true);
  }
}

async function makeTournamentReport() {
  const id = document.getElementById("reportButton").dataset.tournamentId;
  if (!id) {
    showBackupReportMessage("Kies eerst een toernooi.", true);
    return;
  }
  try {
    const data = await backupReportRequest(`/tournament/${id}/report`, {method: "POST"});
    await loadReports();
    showBackupReportMessage("Rapport gemaakt: " + data.file);
  } catch (error) {
    showBackupReportMessage("Rapport maken mislukt: " + error.message, true);
  }
}

Promise.all([loadBackups(), loadReports()]).catch(error => {
  showBackupReportMessage("Backup- en rapportlijst laden mislukt: " + error.message, true);
});

restoreTournamentForm();
updatePlayerCount();
document.getElementById("playerFilter").addEventListener("input", filterPlayers);
document.getElementById("playersBox").addEventListener("change", () => {
  updatePlayerCount();
  saveTournamentForm();
});
document.getElementById("createForm").addEventListener("change", saveTournamentForm);
