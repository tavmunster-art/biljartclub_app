document.getElementById("clubLogout").addEventListener("click", async function(event) {
    event.preventDefault();
    if (!confirm("Uitloggen slaat de spelers-CSV op en stopt de server voor alle tellers. Actieve wedstrijden verdwijnen. Doorgaan?")) return;

    try {
        const logout = await fetch("/logout", {method: "POST"});
        const data = await logout.json();
        if (!logout.ok) {
            throw new Error(data.error || "Uitloggen en stoppen van de server is mislukt.");
        }
        document.body.replaceChildren();
        const message = document.createElement("main");
        message.className = "page";
        message.textContent = "Uitgelogd. De spelers-CSV is opgeslagen in " + data.path + ". De server wordt gestopt.";
        document.body.appendChild(message);
    } catch (error) {
        alert(error.message || "Uitloggen mislukt.");
    }
});
