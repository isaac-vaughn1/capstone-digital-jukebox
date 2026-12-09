// venue.js - venue dashboard (start / end session)

// the logged in owner's venue, filled in by startDashboard() at the bottom
var VENUE_ID = null;

// the session we are showing right now (null if there isnt one)
var currentSession = null;

// what the queue and patrons tables showed last time, so the 2 second refresh only redraws when something changed
// (redrawing every time would reset the buttons while the owner is clicking them)
var lastQueueJson = null;
var lastPatronsJson = null;

function showSession() {
    var status = document.getElementById("session-status");
    var qr = document.getElementById("qr-code");
    var startButton = document.getElementById("start-button");
    var endButton = document.getElementById("end-button");

    if (currentSession && currentSession.is_active) {
        status.innerHTML = "Status: <b class=\"good-text\">Hosting</b> (session #" + escapeHtml(String(currentSession.session_id)) + ")";
        qr.textContent = currentSession.qr_code || "(no code)";
        showJoinInfo(currentSession.qr_code);
        startButton.disabled = true;
        endButton.disabled = false;
    } else {
        status.innerHTML = "Status: <b>Idle</b> (no session running)";
        qr.textContent = "(start a session first)";
        showJoinInfo(null);
        startButton.disabled = false;
        endButton.disabled = true;
    }

    loadQueue();
    loadPatrons();
}

// the join link + QR picture. the link uses this page's address so phones on the same wifi can open it
function showJoinInfo(code) {
    var qrBox = document.getElementById("qr-image");
    var link = document.getElementById("join-link");
    qrBox.innerHTML = "";

    if (!code) {
        link.textContent = "";
        link.removeAttribute("href");
        return;
    }

    var url = window.location.origin + "/join.html?code=" + encodeURIComponent(code);
    link.href = url;
    link.textContent = url;
    new QRCode(qrBox, { text: url, width: 200, height: 200 });
}

// GET /sessions/{session_id}/patrons and fill the Connected Patrons table
function loadPatrons() {
    var message = document.getElementById("patrons-message");
    var table = document.getElementById("patrons-table");
    var body = document.getElementById("patrons-body");

    if (!currentSession || !currentSession.is_active) {
        message.textContent = "Start a session to see who's connected.";
        table.style.display = "none";
        lastPatronsJson = null;
        return;
    }

    callApi("GET", "/sessions/" + currentSession.session_id + "/patrons").then(function (result) {
        if (!result.ok) {
            message.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
            table.style.display = "none";
            lastPatronsJson = null;
            return;
        }

        var patrons = result.data;
        var json = JSON.stringify(patrons);
        if (json === lastPatronsJson) {
            return; // nothing changed
        }
        lastPatronsJson = json;
        if (patrons.length === 0) {
            message.textContent = "Nobody has joined yet.";
            table.style.display = "none";
            return;
        }

        message.textContent = patrons.length + " connected:";
        body.innerHTML = "";

        for (var i = 0; i < patrons.length; i++) {
            var patron = patrons[i];
            var row = document.createElement("tr");
            row.setAttribute("data-patron-id", patron.patron_id);
            row.innerHTML =
                "<td>" + escapeHtml(patron.display_name) + "</td>" +
                "<td>" + escapeHtml(patron.status) + "</td>" +
                "<td>" + new Date(patron.connected_at).toLocaleTimeString() + "</td>" +
                "<td><button type=\"button\" class=\"small-button button-red\" onclick=\"banPatron(" + patron.patron_id + ")\">Block</button></td>";
            body.appendChild(row);
        }

        table.style.display = "table";
    });
}

function showBanAction(text) {
    document.getElementById("ban-action").textContent = text;
}

// POST /sessions/{session_id}/patrons/{patron_id}/ban with the reason + length from the Blocked Patrons box
function banPatron(patronId) {
    var reason = document.getElementById("ban-reason").value.trim();
    var minutes = document.getElementById("ban-length").value;

    if (!confirm("Block this patron? They won't be able to join or request songs.")) {
        return;
    }

    var body = { reason: reason || null, minutes: minutes ? Number(minutes) : null };
    callApi("POST", "/sessions/" + currentSession.session_id + "/patrons/" + patronId + "/ban", body).then(function (result) {
        if (result.ok) {
            showBanAction(result.data.display_name + " was blocked.");
            loadPatrons();
            loadBans();
        } else {
            showBanAction("Couldn't block them: " + errorText(result));
        }
    });
}

// GET /venues/{venue_id}/bans and fill the Blocked Patrons table
function loadBans() {
    var message = document.getElementById("bans-message");
    var table = document.getElementById("bans-table");
    var body = document.getElementById("bans-body");

    callApi("GET", "/venues/" + VENUE_ID + "/bans").then(function (result) {
        if (!result.ok) {
            message.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
            table.style.display = "none";
            return;
        }

        var bans = result.data;
        if (bans.length === 0) {
            message.textContent = "Nobody is blocked.";
            table.style.display = "none";
            return;
        }

        message.textContent = bans.length + " blocked:";
        body.innerHTML = "";

        for (var i = 0; i < bans.length; i++) {
            var ban = bans[i];
            var row = document.createElement("tr");
            row.innerHTML =
                "<td>" + escapeHtml(ban.display_name) + "</td>" +
                "<td>" + escapeHtml(ban.reason) + "</td>" +
                "<td>" + (ban.expires_at ? new Date(ban.expires_at).toLocaleString() : "Forever") + "</td>" +
                "<td><button type=\"button\" class=\"small-button\" onclick=\"liftBan(" + ban.ban_id + ")\">Unblock</button></td>";
            body.appendChild(row);
        }

        table.style.display = "table";
    });
}

// DELETE /venues/{venue_id}/bans/{ban_id}
function liftBan(banId) {
    callApi("DELETE", "/venues/" + VENUE_ID + "/bans/" + banId).then(function (result) {
        showBanAction(result.ok ? result.data.display_name + " was unblocked." : "Couldn't unblock: " + errorText(result));
        loadBans();
        loadPatrons();
    });
}

// GET /sessions/{session_id}/queue and put it in the Manage Queue table
function loadQueue() {
    var message = document.getElementById("manage-queue-message");
    var table = document.getElementById("manage-queue-table");
    var body = document.getElementById("manage-queue-body");

    if (!currentSession || !currentSession.is_active) {
        message.textContent = "Start a session to see the queue.";
        table.style.display = "none";
        lastQueueJson = null;
        return;
    }

    callApi("GET", "/sessions/" + currentSession.session_id + "/queue").then(function (result) {
        if (!result.ok) {
            message.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
            table.style.display = "none";
            lastQueueJson = null;
            return;
        }

        var items = result.data;
        var json = JSON.stringify(items);
        if (json === lastQueueJson) {
            return; // nothing changed
        }
        lastQueueJson = json;
        if (items.length === 0) {
            message.textContent = "Nobody has requested anything yet.";
            table.style.display = "none";
            return;
        }

        message.textContent = items.length + " song(s) in the queue:";
        body.innerHTML = "";

        for (var i = 0; i < items.length; i++) {
            var item = items[i];
            var row = document.createElement("tr");
            row.setAttribute("data-item-id", item.item_id);

            // Paid? doesn't come back from the queue endpoint yet (payments)
            var isFirst = (i === 0);
            var isLast = (i === items.length - 1);

            row.innerHTML =
                "<td>" + (i + 1) + "</td>" +
                "<td>" + escapeHtml(item.song.title) + "</td>" +
                "<td>" + escapeHtml(item.song.artist) + "</td>" +
                "<td>" + escapeHtml(item.requested_by || "-") + "</td>" +
                "<td><i>?</i></td>" +
                "<td>" +
                // this song is at position i + 1, so up = i and down = i + 2
                "<button type=\"button\" class=\"small-button\" onclick=\"moveItem(" + item.item_id + ", " + i + ")\"" +
                    (isFirst ? " disabled" : "") + ">&uarr;</button> " +
                "<button type=\"button\" class=\"small-button\" onclick=\"moveItem(" + item.item_id + ", " + (i + 2) + ")\"" +
                    (isLast ? " disabled" : "") + ">&darr;</button> " +
                "<button type=\"button\" class=\"small-button button-red\" onclick=\"removeItem(" + item.item_id + ")\">Remove</button>" +
                "</td>";
            body.appendChild(row);
        }

        table.style.display = "table";
    });
}

function showQueueAction(text) {
    document.getElementById("manage-queue-action").textContent = text;
}

// PATCH /sessions/{session_id}/queue/{item_id}
function moveItem(itemId, newPosition) {
    showQueueAction("");
    callApi("PATCH", "/sessions/" + currentSession.session_id + "/queue/" + itemId, { position: newPosition })
        .then(function (result) {
            if (!result.ok) {
                showQueueAction(errorText(result));
            }
            loadQueue();
        });
}

// DELETE /sessions/{session_id}/queue/{item_id}
function removeItem(itemId) {
    if (!confirm("Remove this song from the queue?")) {
        return;
    }
    showQueueAction("");
    callApi("DELETE", "/sessions/" + currentSession.session_id + "/queue/" + itemId).then(function (result) {
        if (result.ok) {
            showQueueAction("Song removed.");
        } else {
            showQueueAction(errorText(result));
        }
        loadQueue();
    });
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

// GET /spotify/status. only checked on load and when the owner comes back to this tab, since it asks Spotify
function loadSpotifyStatus() {
    callApi("GET", "/spotify/status").then(function (result) {
        var status = document.getElementById("spotify-status");
        var button = document.getElementById("spotify-connect");
        if (result.ok && result.data.connected) {
            status.innerHTML = "<span class=\"good-text\">Connected</span> (" + escapeHtml(result.data.account) + ")";
            button.textContent = "Switch Spotify Account";
        } else if (result.ok) {
            status.textContent = "Not connected";
            button.textContent = "Connect Spotify";
        } else {
            status.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
        }
    });
}

// GET /spotify/login-url then send a new tab to Spotify's login page
function connectSpotify() {
    // open the tab now, browsers block tabs opened later by code
    var tab = window.open("", "_blank");
    callApi("GET", "/spotify/login-url").then(function (result) {
        if (result.ok) {
            tab.location.href = result.data.url;
        } else {
            tab.close();
            document.getElementById("spotify-status").textContent = errorText(result);
        }
    });
}

// GET /sessions/{session_id}/now-playing
function loadNowPlaying() {
    var nowPlaying = document.getElementById("dash-now-playing");
    if (!currentSession || !currentSession.is_active) {
        nowPlaying.textContent = "Nothing";
        return;
    }
    callApi("GET", "/sessions/" + currentSession.session_id + "/now-playing").then(function (result) {
        if (!result.ok) {
            return;
        }
        if (!result.data) {
            nowPlaying.textContent = "Nothing";
            return;
        }
        var now = result.data;
        var from = now.source === "ambient" ? "ambient music" : "requested by " + (now.requested_by || "you");
        nowPlaying.innerHTML = "<b>" + escapeHtml(now.song.title) + "</b> &mdash; " + escapeHtml(now.song.artist) +
            " <i>(" + escapeHtml(from) + (now.paused ? ", paused" : "") + ")</i>";
    });
}

// POST /sessions/{session_id}/player/skip, /pause or /resume
function playerCommand(command) {
    var action = document.getElementById("player-action");
    if (!currentSession || !currentSession.is_active) {
        action.textContent = "Start a session first.";
        return;
    }
    action.textContent = "";
    callApi("POST", "/sessions/" + currentSession.session_id + "/player/" + command).then(function (result) {
        if (!result.ok) {
            action.textContent = errorText(result);
        }
        loadNowPlaying();
        loadQueue();
    });
}

// GET /venues/{venue_id}/player
function loadPlayerStatus() {
    callApi("GET", "/venues/" + VENUE_ID + "/player").then(function (result) {
        var status = document.getElementById("player-status");
        if (!result.ok) {
            status.textContent = errorText(result);
        } else if (result.data.online) {
            status.innerHTML = "<span class=\"good-text\">Online</span>";
        } else {
            status.textContent = "Offline (open the player and click Start Player)";
        }
    });
}

// top box of the dashboard. venue comes from GET /auth/me (saved by refreshUser in auth.js)
function showVenueInfo(venue) {
    var statusNames = {
        pending_verification: "Waiting for an admin to approve it",
        rejected: "Rejected",
        idle: "Approved (not hosting right now)",
        hosting: "Hosting a session"
    };
    document.getElementById("venue-name").textContent = venue.name;
    document.getElementById("venue-status").textContent = statusNames[venue.status] || venue.status;
}

function startDashboard() {
    var venue = getMyVenue();
    if (!getUser()) {
        return; // auth.js already sent them to login
    }
    if (!venue) {
        showError("Your account doesn't have a venue.");
        return;
    }

    VENUE_ID = venue.venue_id;
    document.getElementById("venue-id").textContent = venue.name + " (#" + venue.venue_id + ")";
    showVenueInfo(venue);

    if (venue.status === "pending_verification" || venue.status === "rejected") {
        document.getElementById("session-status").innerHTML = venue.status === "rejected"
            ? "Status: <b class=\"error-text\">Rejected</b> (an admin turned this venue down)"
            : "Status: <b>Waiting for approval</b> (an admin has to approve your venue first)";
        document.getElementById("start-button").disabled = true;
        document.getElementById("end-button").disabled = true;
        return;
    }

    loadSession();
    loadBans();
    loadSpotifyStatus();
    loadPlayerStatus();
    // check the queue and patrons again every couple of seconds so new requests show up
    setInterval(loadQueue, REFRESH_MS);
    setInterval(loadPatrons, REFRESH_MS);
    setInterval(loadPlayerStatus, REFRESH_MS);
    setInterval(loadNowPlaying, REFRESH_MS);
    window.addEventListener("focus", loadSpotifyStatus);
}

// ask the back end first so a venue that just got approved shows as approved
refreshUser().then(startDashboard);
