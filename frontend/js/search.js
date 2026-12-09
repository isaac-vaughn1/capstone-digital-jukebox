// search.js - song search for patrons

// ---------- who are we connected to ----------
var sessionId = localStorage.getItem("sessionId");
var joinCode = localStorage.getItem("joinCode");
var clientToken = localStorage.getItem("clientToken");
var displayName = localStorage.getItem("displayName") || "Guest";

function showConnected() {
    var info = document.getElementById("connected-info");

    if (!sessionId || !joinCode) {
        info.innerHTML = "You haven't joined a session yet. <a href=\"join.html\">Join one here</a>.";
        return;
    }

    // join again with the same browser id. it's the same patron, and it tells us if the session ended
    callApi("POST", "/join/" + encodeURIComponent(joinCode), { client_token: clientToken }).then(function (result) {
        if (result.ok && String(result.data.session_id) === String(sessionId)) {
            info.innerHTML = "<b>" + escapeHtml(result.data.venue_name || "The venue") + "</b> &mdash; you're <b>" +
                escapeHtml(displayName) + "</b>";
            document.getElementById("leave-button").style.display = "inline-block";
        } else if (result.status === 403) {
            info.innerHTML = "<span class=\"error-text\">You've been blocked at this venue.</span>";
        } else {
            info.innerHTML = "<span class=\"error-text\">The session you joined has ended.</span> <a href=\"join.html\">Join again</a>.";
            localStorage.removeItem("sessionId");
            localStorage.removeItem("joinCode");
        }
    });
}

// POST /sessions/{session_id}/leave, then forget the session.
// clientToken stays so we're the same patron (and still banned, if we were) if we come back
function leaveSession() {
    if (!confirm("Leave this session? Songs you requested stay in the queue.")) {
        return;
    }

    callApi("POST", "/sessions/" + encodeURIComponent(sessionId) + "/leave", { client_token: clientToken }).then(function () {
        // forget it even if the server said no (ex: the session already ended)
        localStorage.removeItem("sessionId");
        localStorage.removeItem("joinCode");
        localStorage.removeItem("patronId");
        localStorage.removeItem("venueName");
        window.location.href = "join.html";
    });
}

// ---------- search ----------
// the form is a normal GET form so the search ends up in the url (search.html?q=...)
// typing also searches, after a short pause

// only the newest search gets shown, in case an older one comes back late
var searchCount = 0;
var searchTimer = null;

function runSearch(query) {
    var message = document.getElementById("results-message");
    var table = document.getElementById("results-table");
    var body = document.getElementById("results-body");
    var thisSearch = ++searchCount;

    message.textContent = "Searching...";

    callApi("GET", "/songs?q=" + encodeURIComponent(query)).then(function (result) {
        if (thisSearch !== searchCount) {
            return;
        }
        if (!result.ok) {
            message.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
            table.style.display = "none";
            return;
        }

        var songs = result.data;
        if (songs.length === 0) {
            message.textContent = "No songs found for \"" + query + "\".";
            table.style.display = "none";
            return;
        }

        message.textContent = songs.length + " song(s) found:";
        body.innerHTML = "";

        for (var i = 0; i < songs.length; i++) {
            var song = songs[i];
            var explicit = song.is_explicit ? " <span class=\"explicit-tag\">E</span>" : "";

            var art = song.album_art_url
                ? "<img class=\"album-art\" src=\"" + escapeHtml(song.album_art_url) + "\" alt=\"\">"
                : "";

            var row = document.createElement("tr");
            row.innerHTML =
                "<td>" + art + "</td>" +
                "<td>" + escapeHtml(song.title) + explicit + "</td>" +
                "<td>" + escapeHtml(song.artist) + "</td>" +
                "<td>" + escapeHtml(song.genres.join(", ")) + "</td>" +
                "<td>" + formatDuration(song.duration_seconds) + "</td>" +
                "<td><button type=\"button\" class=\"small-button\" data-song-id=\"" + escapeHtml(song.song_id) + "\">Request</button></td>";

            row.querySelector("button").onclick = function () {
                requestSong(this.getAttribute("data-song-id"), this);
            };

            body.appendChild(row);
        }

        table.style.display = "table";
    });
}

// POST /sessions/{session_id}/queue with { "song_id": "..." }
// theres no paid mode yet (should go to payment.html)
function requestSong(songId, button) {
    var message = document.getElementById("request-message");

    if (!sessionId) {
        message.innerHTML = "<span class=\"error-text\">You need to join a session first.</span> <a href=\"join.html\">Join one here</a>.";
        return;
    }

    button.disabled = true;
    message.textContent = "Sending your request...";

    callApi("POST", "/sessions/" + encodeURIComponent(sessionId) + "/queue", { song_id: songId, client_token: clientToken }).then(function (result) {
        button.disabled = false;

        if (result.ok) {
            message.innerHTML = "<span class=\"good-text\"><b>" + escapeHtml(result.data.song.title) +
                "</b> was added to the queue!</span> <a href=\"queue.html\">See the queue</a>";
        } else {
            message.innerHTML = "<span class=\"error-text\">Couldn't request that song: " + escapeHtml(errorText(result)) + "</span>";
        }
    });
}

// ---------- run when the page loads ----------
showConnected();

var params = new URLSearchParams(window.location.search);
var q = params.get("q");
if (q !== null) {
    document.getElementById("q").value = q;
    runSearch(q);
}

document.getElementById("q").addEventListener("input", function () {
    var text = this.value.trim();
    clearTimeout(searchTimer);
    if (text.length < 2) {
        return;
    }
    searchTimer = setTimeout(function () {
        runSearch(text);
    }, 300);
});
