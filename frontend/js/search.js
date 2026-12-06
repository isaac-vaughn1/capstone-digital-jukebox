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
                "<td>" + escapeHtml(song.genre) + "</td>" +
                "<td>" + formatDuration(song.duration) + "</td>" +
                "<td><button type=\"button\" class=\"small-button\" data-title=\"" + escapeHtml(song.title) + "\">Request</button></td>";

            row.querySelector("button").onclick = function () {
                requestSong(this.getAttribute("data-title"));
            };

            body.appendChild(row);
        }

        table.style.display = "table";
    });
}

// im waitting on back end
// there is no endpoint to add a song to the queue yet (Patron.requestSong -> validate -> Queue.addSong,
// or go to payment.html if the venue is in paid mode)
function requestSong(title) {
    document.getElementById("request-message").innerHTML =
        "You picked <b>" + escapeHtml(title) + "</b>, but requesting songs is " +
        "<i>waiting for back end to be coded</i>.";
}

// ---------- run when the page loads ----------
showConnected();

var params = new URLSearchParams(window.location.search);
var q = params.get("q");
if (q !== null) {
    document.getElementById("q").value = q;
    runSearch(q);
}
