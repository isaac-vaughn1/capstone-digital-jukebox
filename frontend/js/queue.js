// queue.js - shows the queue for the session this patron joined

var sessionId = localStorage.getItem("sessionId");
var myPatronId = localStorage.getItem("patronId");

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
        showMyRequests(items);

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

// my requests = the ones saved in the browser for this session.
// if its still in the queue we know its status, otherwise we dont (see the waiting note in queue.html)
function showMyRequests(queueItems) {
    var message = document.getElementById("my-requests-message");
    var table = document.getElementById("my-requests-table");
    var body = document.getElementById("my-requests-body");

    var mine = [];
    var all = getMyRequests();
    for (var i = 0; i < all.length; i++) {
        if (String(all[i].session_id) === String(sessionId)) {
            mine.push(all[i]);
        }
    }

    if (mine.length === 0) {
        message.textContent = "You haven't requested anything yet.";
        table.style.display = "none";
        return;
    }

    message.textContent = "";
    body.innerHTML = "";

    for (var j = 0; j < mine.length; j++) {
        var status = "not in the queue anymore";
        for (var k = 0; k < queueItems.length; k++) {
            if (queueItems[k].item_id === mine[j].item_id) {
                status = queueItems[k].status + " (#" + (k + 1) + " in line)";
            }
        }

        var row = document.createElement("tr");
        row.innerHTML =
            "<td>" + escapeHtml(mine[j].title) + "</td>" +
            "<td>" + escapeHtml(mine[j].artist) + "</td>" +
            "<td>" + escapeHtml(status) + "</td>";
        body.appendChild(row);
    }

    table.style.display = "table";
}

loadQueue();

// check again every 10 seconds so new requests show up
setInterval(loadQueue, 10000);
