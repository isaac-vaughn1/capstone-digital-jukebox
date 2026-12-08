// api.js - stuff every page uses to talk to the back end

// where the back end lives
// the back end has CORS enabled in main.py so the pages can call it directly
// the back end runs on the same computer as these pages, on port 8000.
// using the page's hostname means a phone that opened http://192.168.x.x:5500 talks to http://192.168.x.x:8000
var API_URL = "http://" + (window.location.hostname || "127.0.0.1") + ":8000";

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
    var options = { method: method, headers: {} };

    // if someone is logged in send their token so the backend knows who they are
    var token = localStorage.getItem("authToken");
    if (token) {
        options.headers["Authorization"] = "Bearer " + token;
    }

    if (body) {
        options.headers["Content-Type"] = "application/json";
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
    // 422 errors come back as a list, ex: [{ "msg": "venue_name is required..." }]
    if (result.data && Array.isArray(result.data.detail) && result.data.detail.length > 0) {
        return result.data.detail[0].msg;
    }
    return "Something went wrong (error " + result.status + ")";
}

// ---------- remembering which songs I requested ----------
// the queue says who requested each song now (patron_id), this list is just for the My Requests box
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

// so people cant put html in song names and break the page
function escapeHtml(text) {
    var div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}
