// search.js - song search for patrons

// ---------- who are we connected to ----------
var venueId = localStorage.getItem("venueId");
var sessionId = localStorage.getItem("sessionId");
var displayName = localStorage.getItem("displayName") || "Guest";

function showConnected() {
    var info = document.getElementById("connected-info");

    if (!venueId) {
        info.innerHTML = "You haven't joined a session yet. <a href=\"join.html\">Join one here</a>.";
        return;
    }

    // double check the session is still going
    callApi("GET", "/venues/" + encodeURIComponent(venueId) + "/session").then(function (result) {
        if (result.ok && String(result.data.session_id) === String(sessionId)) {
            info.innerHTML = "Venue <b>" + escapeHtml(venueId) + "</b>, session #" + escapeHtml(sessionId) +
                " &mdash; signed in as <b>" + escapeHtml(displayName) + "</b>";
        } else {
            info.innerHTML = "<span class=\"error-text\">The session you joined has ended.</span> <a href=\"join.html\">Join again</a>.";
            localStorage.removeItem("sessionId");
        }
    });
}

// ---------- search ----------
// the form is a normal GET form so the search ends up in the url (search.html?q=...)
function runSearch(query) {
    var message = document.getElementById("results-message");
    var table = document.getElementById("results-table");
    var body = document.getElementById("results-body");

    message.textContent = "Searching...";

    callApi("GET", "/songs?q=" + encodeURIComponent(query)).then(function (result) {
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

            var row = document.createElement("tr");
            row.innerHTML =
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
// im waitting on back end
// right now the back end puts every song straight in the queue. it doesnt check bans / genres /
// explicit / queue limit / cooldown yet, and theres no paid mode (should go to payment.html)
function requestSong(songId, button) {
    var message = document.getElementById("request-message");

    if (!sessionId) {
        message.innerHTML = "<span class=\"error-text\">You need to join a session first.</span> <a href=\"join.html\">Join one here</a>.";
        return;
    }

    button.disabled = true;
    message.textContent = "Sending your request...";

    callApi("POST", "/sessions/" + encodeURIComponent(sessionId) + "/queue", { song_id: songId }).then(function (result) {
        button.disabled = false;

        if (result.ok) {
            saveMyRequest(result.data);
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
