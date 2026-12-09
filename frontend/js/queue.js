// queue.js - shows the queue for the session this patron joined

var sessionId = localStorage.getItem("sessionId");
var myPatronId = localStorage.getItem("patronId");
var clientToken = localStorage.getItem("clientToken");

// what each status means to a patron
var STATUS_TEXT = {
    queued: "Waiting",
    playing: "Playing now",
    played: "Played",
    skipped: "Skipped",
    removed: "Removed by the venue",
    rejected: "Not allowed",
    requested: "Sent",
    awaiting_payment: "Waiting for payment"
};

// GET /sessions/{session_id}/now-playing. a request, the venue's ambient music, or null for silence
function loadNowPlaying() {
    callApi("GET", "/sessions/" + encodeURIComponent(sessionId) + "/now-playing").then(function (result) {
        var nowPlaying = document.getElementById("now-playing");
        if (!result.ok) {
            return;
        }
        if (!result.data) {
            nowPlaying.textContent = "Nothing playing right now.";
            return;
        }
        var now = result.data;
        var from = "the venue's music";
        if (now.source === "request") {
            from = "requested by " + (String(now.patron_id) === String(myPatronId) ? "you" : (now.requested_by || "the venue"));
        }
        nowPlaying.innerHTML = "<b>" + escapeHtml(now.song.title) + "</b> &mdash; " + escapeHtml(now.song.artist) +
            " <i>(" + escapeHtml(from) + ")</i>";
    });
}

// GET /sessions/{session_id}/queue
function loadQueue() {
    var message = document.getElementById("queue-message");
    var table = document.getElementById("queue-table");
    var body = document.getElementById("queue-body");

    if (!sessionId) {
        message.innerHTML = "You haven't joined a session yet. <a href=\"join.html\">Join one here</a>.";
        return;
    }

    callApi("GET", "/sessions/" + encodeURIComponent(sessionId) + "/queue").then(function (result) {
        if (!result.ok) {
            message.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
            table.style.display = "none";
            return;
        }

        var items = result.data;
        loadMyRequests();
        loadNowPlaying();

        if (items.length === 0) {
            message.innerHTML = "The queue is empty. <a href=\"search.html\">Request a song!</a>";
            table.style.display = "none";
            return;
        }

        message.textContent = items.length + " song(s) waiting:";
        body.innerHTML = "";

        for (var i = 0; i < items.length; i++) {
            var item = items[i];
            var who = String(item.patron_id) === String(myPatronId) ? "<b>You</b>" : escapeHtml(item.requested_by || "The venue");
            var explicit = item.song.is_explicit ? " <span class=\"explicit-tag\">E</span>" : "";

            var row = document.createElement("tr");
            row.innerHTML =
                "<td>" + (i + 1) + "</td>" +
                "<td>" + escapeHtml(item.song.title) + explicit + "</td>" +
                "<td>" + escapeHtml(item.song.artist) + "</td>" +
                "<td>" + formatDuration(item.song.duration_seconds) + "</td>" +
                "<td>" + who + "</td>";
            body.appendChild(row);
        }

        table.style.display = "table";
    });
}

// GET /sessions/{session_id}/my-requests?client_token=...
// every song I asked for in this session and what happened to it, newest first
function loadMyRequests() {
    var message = document.getElementById("my-requests-message");
    var table = document.getElementById("my-requests-table");
    var body = document.getElementById("my-requests-body");

    if (!clientToken) {
        message.textContent = "You haven't requested anything yet.";
        table.style.display = "none";
        return;
    }

    var path = "/sessions/" + encodeURIComponent(sessionId) + "/my-requests?client_token=" + encodeURIComponent(clientToken);
    callApi("GET", path).then(function (result) {
        if (!result.ok) {
            message.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
            table.style.display = "none";
            return;
        }

        var mine = result.data;
        if (mine.length === 0) {
            message.textContent = "You haven't requested anything yet.";
            table.style.display = "none";
            return;
        }

        message.textContent = "";
        body.innerHTML = "";

        for (var i = 0; i < mine.length; i++) {
            var item = mine[i];
            var status = STATUS_TEXT[item.status] || item.status;
            if (item.status === "queued" && item.position) {
                status += " (#" + item.position + " in line)";
            }

            var row = document.createElement("tr");
            row.innerHTML =
                "<td>" + escapeHtml(item.song.title) + "</td>" +
                "<td>" + escapeHtml(item.song.artist) + "</td>" +
                "<td>" + escapeHtml(status) + "</td>";
            body.appendChild(row);
        }

        table.style.display = "table";
    });
}

loadQueue();

// check again every couple of seconds so new requests and status changes show up
setInterval(loadQueue, REFRESH_MS);
