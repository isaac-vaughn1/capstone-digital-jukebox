// player.js - the venue's speaker tab. Spotify's Web Playback SDK turns this tab into a Spotify device

// the logged in owner's venue, filled in by startPlayerPage() at the bottom
var PLAYER_VENUE_ID = null;

var player = null;
var sdkLoaded = false;
var spotifyConnected = false;
function showPlayerMessage(text, isError) {
    var message = document.getElementById("player-message");
    message.textContent = text;
    message.className = isError ? "error-text" : "";
}

function setPlayerStatus(text) {
    document.getElementById("player-status").textContent = text;
}

// the SDK script calls this once it has loaded
window.onSpotifyWebPlaybackSDKReady = function () {
    sdkLoaded = true;
    enableStart();
};

function enableStart() {
    document.getElementById("start-player").disabled = !(sdkLoaded && spotifyConnected && PLAYER_VENUE_ID) || player !== null;
}

// GET /spotify/status
function checkSpotify() {
    callApi("GET", "/spotify/status").then(function (result) {
        var status = document.getElementById("spotify-status");
        if (result.ok && result.data.connected) {
            spotifyConnected = true;
            status.textContent = "Connected (" + result.data.account + ")";
        } else if (result.ok) {
            status.innerHTML = "Not connected. <a href=\"venue.html\">Connect it on the dashboard</a>, then reload this page.";
        } else {
            status.textContent = errorText(result);
        }
        enableStart();
    });
}

// GET /venues/{venue_id}/player/token. the SDK asks again whenever its token runs out
function getSpotifyToken(callback) {
    callApi("GET", "/venues/" + PLAYER_VENUE_ID + "/player/token").then(function (result) {
        if (result.ok) {
            callback(result.data.access_token);
        } else {
            showPlayerMessage(errorText(result), true);
        }
    });
}

// PUT /venues/{venue_id}/player/device so the back end knows where to send songs
function registerDevice(deviceId) {
    callApi("PUT", "/venues/" + PLAYER_VENUE_ID + "/player/device", { device_id: deviceId }).then(function (result) {
        if (result.ok) {
            setPlayerStatus("Online, ready to play");
            showPlayerMessage("", false);
        } else {
            setPlayerStatus("Couldn't register");
            showPlayerMessage(errorText(result), true);
        }
    });
}

function playerOffline() {
    callApi("DELETE", "/venues/" + PLAYER_VENUE_ID + "/player/device");
}

function showNowPlaying(state) {
    var nowPlaying = document.getElementById("now-playing");
    if (!state || !state.track_window.current_track) {
        nowPlaying.textContent = "Nothing yet.";
        return;
    }

    var track = state.track_window.current_track;
    var artists = track.artists.map(function (artist) { return artist.name; }).join(", ");
    nowPlaying.innerHTML = "<b>" + escapeHtml(track.name) + "</b> &mdash; " + escapeHtml(artists) +
        (state.paused ? " <i>(paused)</i>" : "");
}

function startPlayer() {
    if (player) {
        return;
    }

    player = new Spotify.Player({
        name: "Digital Jukebox - " + getMyVenue().name,
        getOAuthToken: getSpotifyToken,
        volume: 0.8
    });

    // browsers only play sound after a click on the page, this tells the SDK this click counts
    player.activateElement();
    enableStart();
    setPlayerStatus("Connecting...");

    player.addListener("ready", function (data) {
        registerDevice(data.device_id);
    });
    player.addListener("not_ready", function () {
        setPlayerStatus("Offline, reconnecting...");
        playerOffline();
    });
    player.addListener("initialization_error", function (error) {
        showPlayerMessage("This browser can't play Spotify: " + error.message, true);
    });
    player.addListener("authentication_error", function () {
        showPlayerMessage("The Spotify login stopped working. Connect Spotify again on the dashboard.", true);
    });
    player.addListener("account_error", function () {
        showPlayerMessage("This Spotify account needs Premium to play music.", true);
    });
    player.addListener("autoplay_failed", function () {
        showPlayerMessage("The browser blocked the music. Click anywhere on this page.", true);
    });
    player.addListener("player_state_changed", showNowPlaying);

    player.connect();
}

// closing the tab takes the player offline. keepalive lets the request finish after the page is gone
window.addEventListener("pagehide", function () {
    if (!player) {
        return;
    }
    fetch(API_URL + "/venues/" + PLAYER_VENUE_ID + "/player/device", {
        method: "DELETE",
        keepalive: true,
        headers: { "Authorization": "Bearer " + getToken() }
    });
});

function startPlayerPage() {
    if (!getUser()) {
        return; // auth.js already sent them to login
    }
    var venue = getMyVenue();
    if (!venue) {
        showPlayerMessage("Your account doesn't have a venue.", true);
        return;
    }

    PLAYER_VENUE_ID = venue.venue_id;
    checkSpotify();
}

refreshUser().then(startPlayerPage);
