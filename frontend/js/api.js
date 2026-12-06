// api.js - stuff every page uses to talk to the back end

// the back end doesnt have CORS turned on yet so the browser cant call
// http://127.0.0.1:8000 directly from these pages. for now the pages go through
// a local preview server that forwards /api/... to the back end.
// im waitting on back end
// once they add CORS this can probably just be "http://127.0.0.1:8000"
var API_URL = "/api";

// turns seconds (181.0) into "3:01"
function formatDuration(seconds) {
    var mins = Math.floor(seconds / 60);
    var secs = Math.round(seconds % 60);
    if (secs < 10) {
        secs = "0" + secs;
    }
    return mins + ":" + secs;
}

// GET or POST something from the back end.
// body is optional, if you pass an object it gets sent as JSON
// gives back { ok: true/false, status: 200, data: {...} }
function callApi(method, path, body) {
    var options = { method: method };
    if (body) {
        options.headers = { "Content-Type": "application/json" };
        options.body = JSON.stringify(body);
    }

    return fetch(API_URL + path, options)
        .then(function (response) {
            return response.json().then(function (data) {
                return { ok: response.ok, status: response.status, data: data };
            });
        })
        .catch(function (error) {
            console.log(error);
            return { ok: false, status: 0, data: { detail: "Could not reach the server. Is the back end running?" } };
        });
}

// the back end sends errors like { "detail": "Session not found" }
function errorText(result) {
    if (result.data && typeof result.data.detail === "string") {
        return result.data.detail;
    }
    return "Something went wrong (error " + result.status + ")";
}

// ---------- remembering which songs I requested ----------
// the back end doesnt know who requested what yet (no patrons), so we keep a list
// in the browser of the queue item_ids this person added.
// im waitting on back end
// once patrons exist the queue items should come back with who requested them
function getMyRequests() {
    var saved = localStorage.getItem("myRequests");
    if (saved) {
        return JSON.parse(saved);
    }
    return [];
}

function saveMyRequest(queueItem) {
    var list = getMyRequests();
    list.push({
        item_id: queueItem.item_id,
        session_id: queueItem.session_id,
        title: queueItem.song.title,
        artist: queueItem.song.artist
    });
    localStorage.setItem("myRequests", JSON.stringify(list));
}

function isMyRequest(itemId) {
    var list = getMyRequests();
    for (var i = 0; i < list.length; i++) {
        if (list[i].item_id === itemId) {
            return true;
        }
    }
    return false;
}

// so people cant put html in song names and break the page
function escapeHtml(text) {
    var div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}
