

// MATCHES
async function createMatches(){

    const players = [...document.querySelectorAll('input[name="players"]:checked')]
        .map(cb => cb.value);

    if(players.length < 2){
        alert("Minimaal 2 spelers");
        return;
    }

    try {
        const res = await fetch("/matches/create", {
            method:"POST",
            headers: {"Content-Type":"application/json"},
            body: JSON.stringify({players})
        });
        const data = await res.json();
        if(!res.ok || data.error){
            alert(data.error || "Automatisch matchen mislukt");
            return;
        }

        if(data.unmatched.length > 0){
            sessionStorage.setItem("msg", "Geen tegenstander gevonden voor: " + data.unmatched.join(", "));
        } else {
            sessionStorage.removeItem("msg");
        }
        location.reload();
    } catch(error) {
        alert("Automatisch matchen mislukt: controleer de verbinding met de server.");
    }
}

function dismissMatchingWarning(){
    sessionStorage.removeItem("msg");
    document.getElementById("matchingWarning").hidden = true;
}

async function approve(id){

    await fetch("/match/approve", {
        method:"POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({
            match_id:id,
            manual_date:
                document.getElementById("manualDate").value
        })
    });

    location.reload();
}

let correctionMatchId = null;

function correctPending(id, total1, highRun1, total2, highRun2, turns){
    correctionMatchId = id;

    document.getElementById("c_total1").value = total1;
    document.getElementById("c_high_run1").value = highRun1;
    document.getElementById("c_total2").value = total2;
    document.getElementById("c_high_run2").value = highRun2;
    document.getElementById("c_turns").value = turns;

    document.getElementById("correctionModal").style.display = "flex";
}

function closeCorrection(){
    document.getElementById("correctionModal").style.display = "none";
    correctionMatchId = null;
}

async function saveCorrection(){
    const total1 = parseInt(document.getElementById("c_total1").value);
    const highRun1 = parseInt(document.getElementById("c_high_run1").value) || 0;
    const total2 = parseInt(document.getElementById("c_total2").value);
    const highRun2 = parseInt(document.getElementById("c_high_run2").value) || 0;
    const turns = parseInt(document.getElementById("c_turns").value);

    if([total1, total2, turns].some(Number.isNaN) || turns < 1){
        alert("Vul geldige scores en minimaal 1 beurt in");
        return;
    }

    const res = await fetch("/match/correct", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
            match_id: correctionMatchId,
            total1,
            total2,
            turns,
            high_run1: highRun1,
            high_run2: highRun2,
            manual_date: document.getElementById("manualDate").value
        })
    });
    const data = await res.json();

    if(!res.ok || data.error){
        alert(data.error || "Corrigeren mislukt");
        return;
    }

    location.reload();
}

// DELETE
async function deletePlayer(name){

    if(!confirm("Verwijder speler " + name + " en alle resultaten van deze speler?")) return;

    const res = await fetch("/players/delete", {
        method:"POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({name})
    });

    const data = await res.json();
    if(!res.ok || data.error){
        alert(data.error || "Speler verwijderen mislukt");
        return;
    }
    location.reload();
}


function filterPlayers(){
    const q = document.getElementById("playerFilter").value.trim().toLowerCase();
    document.querySelectorAll(".player-row").forEach(row => {
        row.hidden = q !== "" && !row.dataset.name.includes(q);
    });
}

function selectAllPlayers(checked){
    document.querySelectorAll(".player-row:not([hidden]) input[name='players']")
        .forEach(cb => cb.checked = checked);
    updatePlayerCount();
}

function updatePlayerCount(){
    const el = document.getElementById("playerCount");
    if(!el) return;
    const n = document.querySelectorAll('input[name="players"]:checked').length;
    el.textContent = n + " geselecteerd";
}


function fillAverageInputs(){
    const select = document.getElementById("avgPlayerSelect");
    const libreInput = document.getElementById("editAvgLibre");
    const bandInput = document.getElementById("editAvgBand");

    if(!select || !libreInput || !bandInput || select.selectedIndex < 0){
        return;
    }

    const selected = select.options[select.selectedIndex];
    libreInput.value = selected.dataset.libre || "";
    bandInput.value = selected.dataset.band || "";
}


async function updatePlayerAverages(){
    const select = document.getElementById("avgPlayerSelect");
    const libreInput = document.getElementById("editAvgLibre");
    const bandInput = document.getElementById("editAvgBand");

    if(!select || select.selectedIndex < 0){
        alert("Geen speler geselecteerd");
        return;
    }

    const avgLibre = parseFloat(libreInput.value);
    const avgBand = parseFloat(bandInput.value);

    if(Number.isNaN(avgLibre) || Number.isNaN(avgBand) || avgLibre < 0 || avgBand < 0){
        alert("Moyenne moet 0 of een positief getal zijn");
        return;
    }

    const playerName = select.value;
    const res = await fetch("/players/averages", {
        method:"POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({
            name: playerName,
            avg_libre: avgLibre,
            avg_band: avgBand
        })
    });

    const data = await res.json();

    if(!res.ok || data.error){
        alert(data.error || "Moyenne wijzigen mislukt");
        return;
    }

    alert("Moyennes opgeslagen");
    location.reload();
}

// MANUAL
let currentMatchId = null;
let manualTakeover = false;

// HANDMATIGE MATCH
async function createManual(){

    const p1 = document.getElementById("p1").value;
    const p2 = document.getElementById("p2").value;
    const game = document.getElementById("gameType").value;

    if(p1 === p2){
        alert("Kies 2 verschillende spelers");
        return;
    }

    const res = await fetch("/matches/manual", {
        method:"POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({
            player1: p1,
            player2: p2,
            game_type: game
        })
    });

    const data = await res.json();

    if(data.error){
        alert(data.error);
        return;
    }

    location.reload();
}

function manualEntry(id, claimed){
    if(claimed && !confirm("Deze wedstrijd is door een teller geclaimd. Handmatige invoer neemt de wedstrijd over; de teller kan geen uitslag meer insturen. Doorgaan?")) return;
    currentMatchId = id;
    manualTakeover = claimed;

    document.getElementById("m_total1").value = "";
    document.getElementById("high_run1").value = "";
    document.getElementById("m_total2").value = "";
    document.getElementById("high_run2").value = "";
    document.getElementById("m_turns").value = "";

    document.getElementById("manualModal").style.display = "flex";
}

function closeManual(){
    document.getElementById("manualModal").style.display = "none";
}

async function saveManual(){

    const t1 = parseInt(m_total1.value);
    const t2 = parseInt(m_total2.value);
    const tr = parseInt(m_turns.value);


    if(isNaN(t1) || isNaN(t2) || isNaN(tr)){
        alert("Ongeldige invoer");
        return;
    }

    try {
        const res = await fetch("/manual/result", {
            method:"POST",
            headers: {"Content-Type":"application/json"},
            body: JSON.stringify({
                match_id: currentMatchId,
                takeover: manualTakeover,
                total1: t1,
                total2: t2,
                turns: tr,
                high_run1:
                parseInt(document.getElementById("high_run1").value) || 0,

                high_run2:
                parseInt(document.getElementById("high_run2").value) || 0,

                manual_date: document.getElementById("manualDate").value
            })
        });

        const data = await res.json();

        if(!res.ok || data.error){
            alert(data.error || "Opslaan mislukt");
            return;
        }

        location.reload();
    } catch(error) {
        alert("Opslaan mislukt: geen verbinding met de server");
    }
}

// SETTINGS

async function loadTurns(){

    const input = document.getElementById("turnsInput");
    if(!input) return;

    const res = await fetch("/settings/get");
    const data = await res.json();

    input.value = data.turns;
}

async function saveTurns(){

    const turns = parseInt(document.getElementById("turnsInput").value);

    if(isNaN(turns) || turns < 0){
        alert("Beurten moet 0 of een positief geheel getal zijn");
        return;
    }

    await fetch("/settings/set", {
        method:"POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({turns})
    });

    // 🔥 waarde direct terugzetten (voorkomt leeg veld)
    document.getElementById("turnsInput").value = turns;

    location.reload();
}

async function changePassword(){
    const currentPassword = document.getElementById("currentPassword").value;
    const newPassword = document.getElementById("newPassword").value;
    const confirmation = document.getElementById("confirmPassword").value;

    const res = await fetch("/coordinator/password", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
            current_password: currentPassword,
            new_password: newPassword,
            confirmation: confirmation
        })
    });
    const data = await res.json();

    if(data.error){
        alert(data.error);
        return;
    }

    alert("Wachtwoord gewijzigd");
    document.getElementById("currentPassword").value = "";
    document.getElementById("newPassword").value = "";
    document.getElementById("confirmPassword").value = "";
}

// BACKUP
async function makeBackup(){
    const res = await fetch("/backup/create", {method:"POST"});
    const data = await res.json();

    if(data.error){
        alert(data.error);
        return;
    }

    loadBackups();
}

async function loadBackups(){
    const list = document.getElementById("backupList");
    if(!list) return;

    const res = await fetch("/backup/list");
    const data = await res.json();

    list.innerHTML = "";
    data.files.forEach(f=>{
        const opt = document.createElement("option");
        opt.textContent = f;
        list.appendChild(opt);
    });
}

async function restoreBackup(){

    const res = await fetch("/backup/restore", {
        method:"POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({
            file: backupList.value
        })
    });

    const data = await res.json();

    if(data.error){
        alert(data.error);
        return;
    }

    alert(
        "Backup hersteld. Moyennes zijn opnieuw afgeleid uit ranking. " +
        "Controleer of wijzig ze bij 'Moyenne wijzigen'."
    );

    location.reload();
}

// REPORT
async function generateReport(){
    const res = await fetch("/report/generate", {method:"POST"});
    const data = await res.json();

    if(!res.ok || data.error){
        alert(data.error || "Rapport maken mislukt");
        return;
    }

    await loadReports();
    alert("Rapport gemaakt");
}

async function loadReports(){
    const reportList = document.getElementById("reportList");
    if(!reportList) return;

    const res = await fetch("/reports/list");
    const data = await res.json();

    reportList.innerHTML = "";
    data.files.forEach(file => {
        const link = document.createElement("a");
        link.href = "/reports/" + encodeURIComponent(file);
        link.textContent = file;
        link.target = "_blank";
        reportList.appendChild(link);
        reportList.appendChild(document.createElement("br"));
    });
}

// SEASON
async function closeSeason(){

    if(!confirm(
        "Seizoen afsluiten? Eerst worden het seizoenrapport en een backup opgeslagen. " +
        "Daarna worden alle resultaten gewist. Alleen spelersnamen en nieuwe moyennes " +
        "blijven behouden. Resultaten zijn terug te halen via de backup."
    )) return;

    const res = await fetch("/season/close", {method:"POST"});
    const data = await res.json();

    if(data.error){
        alert(data.error);
        return;
    }

    location.reload();
}

// INIT
window.onload = function(){

    // ==============================
    // INSTELLINGEN
    // ==============================

    loadTurns();

    loadBackups();
    loadReports();
    fillAverageInputs();
    updatePlayerCount();

    // ==============================
    // MELDINGEN
    // ==============================

    const msg = sessionStorage.getItem("msg");

    if(msg && document.getElementById("matchingWarning")){
        document.getElementById("msg").textContent = msg;
        document.getElementById("matchingWarning").hidden = false;
    }

    // ==============================
    // DATUM INITIALISEREN
    // ==============================

    const dateInput =
        document.getElementById("manualDate");

    if(dateInput){

        const today = new Date();

        const yyyy = today.getFullYear();

        const mm = String(
            today.getMonth() + 1
        ).padStart(2, "0");

        const dd = String(
            today.getDate()
        ).padStart(2, "0");

        const todayString = `${yyyy}-${mm}-${dd}`;

        // opgeslagen datum
        let savedDate =
            sessionStorage.getItem("manualDate");

        // geen opgeslagen datum
        if(!savedDate){

            savedDate = todayString;
        }

        

        dateInput.value = savedDate;

        // opslaan bij wijziging
        dateInput.addEventListener(
            "change",
            function(){

                sessionStorage.setItem(
                    "manualDate",
                    this.value
                );
            }
        );
    }
}

// AUTO REFRESH

let lastActivity = Date.now();

// gebruiker actief?
document.addEventListener("input", () => {
    lastActivity = Date.now();
});

document.addEventListener("click", () => {
    lastActivity = Date.now();
});

// auto refresh alleen bij inactiviteit
setInterval(() => {

    // alleen het matching-scherm ververst zichzelf
    if(!document.getElementById("matchesBoard")){
        return;
    }

    // popup open?
    for(const id of ["manualModal", "correctionModal"]){
        const modal = document.getElementById(id);
        if(modal && modal.style.display === "flex"){
            return;
        }
    }

    // laatste activiteit minder dan 10 sec geleden?
    if(Date.now() - lastActivity < 10000){
        return;
    }

    location.reload();

}, 5000);