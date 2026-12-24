let currentTournamentId = null;

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, ch => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]
  ));
}

function loadTournament(id) {
  currentTournamentId = id;

  fetch(`/tournament/${id}/data`)
    .then(r => r.json())
    .then(renderTournament)
    .catch(() => {
      document.getElementById("tournamentDetail").innerHTML =
        '<div class="alert alert-error">Toernooi laden mislukt. Controleer de verbinding.</div>';
    });
}

function renderTournament(data) {
  const el = document.getElementById("tournamentDetail");

  if (data.error) {
    el.innerHTML = `<div class="alert alert-error">${esc(data.error)}</div>`;
    return;
  }

  const t = data.tournament;

  let html = `<section class="card"><h2>${esc(t.name)}
    <span class="badge">${esc(t.game_type)}</span>
    <span class="badge">max ${esc(t.max_turns)} beurten</span></h2>`;

  if (data.champion) {
    html += `<p class="champion">🏆 Toernooiwinnaar: ${esc(data.champion)}</p>`;
  }
  if (data.report) {
    html += `<p><a class="btn btn-small" href="/reports/${encodeURIComponent(data.report)}" target="_blank">📄 Rapport downloaden</a></p>`;
  }
  html += `</section>`;

  const groupNumbers = Object.keys(data.groups).map(Number).sort((a, b) => a - b);
  const isDone = list => list.matches.length && list.matches.every(m => m.status === "done");

  if (t.format === "knockout") {
    for (const roundNo of groupNumbers) {
      html += renderGroup(`Ronde ${roundNo}`, data.groups[roundNo]);
    }

    const lastRoundNo = groupNumbers[groupNumbers.length - 1];
    if (groupNumbers.length > 0 && isDone(data.groups[lastRoundNo]) && t.status !== "done") {
      html += `<div class="actions"><button type="button" class="btn btn-primary" onclick="nextRound()">Volgende ronde</button></div>`;
    }

    el.innerHTML = html;
    return;
  }

  for (const groupNo of groupNumbers) {
    html += renderGroup(`Groep ${groupNo}`, data.groups[groupNo]);
  }

  const allGroupsDone = groupNumbers.every(g => isDone(data.groups[g]));

  if (!data.final && allGroupsDone && groupNumbers.length > 1) {
    html += `<div class="actions"><button type="button" class="btn btn-primary" onclick="startFinal()">Finale starten (groepswinnaars)</button></div>`;
  }

  if (data.final) {
    html += renderGroup("Finale", data.final);
    if (data.final.matches.every(m => m.status === "done") && t.status !== "done") {
      html += `<div class="actions"><button type="button" class="btn btn-primary" onclick="finishTournament()">Toernooi afsluiten</button></div>`;
    }
  } else if (allGroupsDone && t.status !== "done" && groupNumbers.length === 1) {
    html += `<div class="actions"><button type="button" class="btn btn-primary" onclick="finishTournament()">Toernooi afsluiten</button></div>`;
  }

  el.innerHTML = html;
}

function renderGroup(title, group) {
  let html = `<section class="card"><h2>${esc(title)}</h2>`;

  html += `<div class="table-wrap"><table class="standings"><thead><tr>
    <th>#</th><th>Speler</th><th>Punten</th><th>Weerstand</th><th>Moyenne</th></tr></thead><tbody>`;
  group.standings.forEach((s, index) => {
    html += `<tr><td>${index + 1}</td><td>${esc(s.player)}</td><td>${esc(s.points)}</td>
      <td>${esc(s.weerstand)}</td><td>${esc(s.seed_avg)}</td></tr>`;
  });
  html += `</tbody></table></div><div class="matches">`;

  for (const m of group.matches) {
    html += renderMatch(m);
  }

  return html + `</div></section>`;
}

function renderMatch(m) {
  if (m.player2 === "(vrijloting)") {
    return `<div class="match done"><span>${esc(m.player1)}</span> <span class="hint">vrijloting, automatisch door</span></div>`;
  }

  const isDone = m.status === "done";
  const readonly = isDone ? "readonly" : "";
  const resultTurn = m.turn_reached1 ?? m.turn_reached2 ?? m.turns_played ?? "";

  return `<div class="match${isDone ? " done" : ""}" id="match-${m.id}" data-target1="${esc(m.target1)}" data-target2="${esc(m.target2)}">
    <div class="side">
      <span class="name">${esc(m.player1)}</span>
      <span class="target">te maken: ${esc(m.target1)}</span>
      <input type="number" min="0" inputmode="numeric" placeholder="gemaakt" aria-label="Caramboles ${esc(m.player1)}" id="c1-${m.id}" value="${isDone ? esc(m.caramboles1) : ""}" ${readonly}>
    </div>
    <div class="vs">vs</div>
    <div class="side">
      <span class="name">${esc(m.player2)}</span>
      <span class="target">te maken: ${esc(m.target2)}</span>
      <input type="number" min="0" inputmode="numeric" placeholder="gemaakt" aria-label="Caramboles ${esc(m.player2)}" id="c2-${m.id}" value="${isDone ? esc(m.caramboles2) : ""}" ${readonly}>
    </div>
    <div class="side turn">
      <span class="target">in beurt</span>
      <input type="number" min="1" inputmode="numeric" placeholder="beurt" aria-label="Beurten" id="tr-${m.id}" value="${esc(resultTurn)}" ${readonly}>
    </div>
    <div class="match-actions">
      ${isDone ? `<button type="button" class="btn btn-small" onclick="enableResultCorrection(${m.id})">Corrigeren</button>` : ""}
      <button type="button" class="btn btn-small btn-primary" onclick="submitResult(${m.id})">Opslaan</button>
    </div>
  </div>`;
}

function enableResultCorrection(matchId) {
  document.getElementById(`match-${matchId}`).querySelectorAll("input")
    .forEach(input => input.removeAttribute("readonly"));
}

function postAction(url, payload) {
  return fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: payload === undefined ? undefined : JSON.stringify(payload)
  })
    .then(r => r.json())
    .then(data => {
      if (data.error) {
        alert(data.error);
        return;
      }
      loadTournament(currentTournamentId);
    });
}

function submitResult(matchId) {
  const row = document.getElementById(`match-${matchId}`);
  const target1 = parseInt(row.dataset.target1, 10);
  const target2 = parseInt(row.dataset.target2, 10);

  const caramboles1 = parseInt(document.getElementById(`c1-${matchId}`).value, 10) || 0;
  const caramboles2 = parseInt(document.getElementById(`c2-${matchId}`).value, 10) || 0;
  const trValue = document.getElementById(`tr-${matchId}`).value;
  const turn = trValue === "" ? null : parseInt(trValue, 10);

  postAction(`/tournament/${currentTournamentId}/result`, {
    match_id: matchId,
    caramboles1,
    caramboles2,
    turn_reached1: caramboles1 >= target1 ? turn : null,
    turn_reached2: caramboles2 >= target2 ? turn : null,
    turns_played: turn
  });
}

function startFinal() {
  postAction(`/tournament/${currentTournamentId}/final`);
}

function nextRound() {
  postAction(`/tournament/${currentTournamentId}/next_round`);
}

function finishTournament() {
  sessionStorage.removeItem("tournamentForm");
  postAction(`/tournament/${currentTournamentId}/finish`);
}

const initialId = document.getElementById("tournamentDetail").dataset.tournamentId;
if (initialId) {
  loadTournament(parseInt(initialId, 10));
}
