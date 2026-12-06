// venue.js - venue dashboard (start / end session)

// im waitting on back end
// no login yet, so just use the demo venue the db seeds (Demo Bar = venue 1)
var VENUE_ID = 1;

// the session we are showing right now (null if there isnt one)
var currentSession = null;

function showSession() {
    var status = document.getElementById("session-status");
    var qr = document.getElementById("qr-code");
    var startButton = document.getElementById("start-button");
    var endButton = document.getElementById("end-button");

    if (currentSession && currentSession.is_active) {
        status.innerHTML = "Status: <b class=\"good-text\">Hosting</b> (session #" + escapeHtml(String(currentSession.session_id)) + ")";
        qr.textContent = currentSession.qr_code || "(no code)";
        startButton.disabled = true;
        endButton.disabled = false;
    } else {
        status.innerHTML = "Status: <b>Idle</b> (no session running)";
        qr.textContent = "(start a session first)";
        startButton.disabled = false;
        endButton.disabled = true;
    }
}

function showError(message) {
    document.getElementById("session-error").textContent = message;
}

// GET /venues/{venue_id}/session
function loadSession() {
    callApi("GET", "/venues/" + VENUE_ID + "/session").then(function (result) {
        if (result.ok) {
            currentSession = result.data;
        } else if (result.status === 404) {
            currentSession = null; // no session is fine, venue is just idle
        } else {
            showError(errorText(result));
        }
        showSession();
    });
}

// POST /venues/{venue_id}/session
function startSession() {
    showError("");
    callApi("POST", "/venues/" + VENUE_ID + "/session").then(function (result) {
        if (result.ok) {
            currentSession = result.data;
            showSession();
        } else {
            showError(errorText(result));
        }
    });
}

// POST /sessions/{session_id}/end
function endSession() {
    if (!currentSession) {
        return;
    }
    if (!confirm("End the session? Patrons won't be able to request songs anymore.")) {
        return;
    }
    showError("");
    callApi("POST", "/sessions/" + currentSession.session_id + "/end").then(function (result) {
        if (result.ok) {
            currentSession = null;
            showSession();
        } else {
            showError(errorText(result));
        }
    });
}

document.getElementById("venue-id").textContent = VENUE_ID;
loadSession();
