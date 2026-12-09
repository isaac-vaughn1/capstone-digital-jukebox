// player.js - the venue's speaker tab. Spotify's Web Playback SDK turns this tab into a Spotify device

// the logged in owner's venue, filled in by startPlayerPage() at the bottom
var PLAYER_VENUE_ID = null;

var player = null;
var sdkLoaded = false;
var spotifyConnected = false;
var deviceReady = false;

// what the player was doing last time it told us, so we can tell when a song ends
var lastTrackId = null;
var lastPaused = true;
var syncFailed = false;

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
            deviceReady = true;
            syncPlayer(null);
        } else {
            setPlayerStatus("Couldn't register");
            showPlayerMessage(errorText(result), true);
        }
    });
}

function playerOffline() {
    deviceReady = false;
    callApi("DELETE", "/venues/" + PLAYER_VENUE_ID + "/player/device");
}

// POST /venues/{venue_id}/player/sync. the back end decides what plays next,
// this just says if we're playing and which song just finished
function syncPlayer(endedSongId) {
    if (!deviceReady) {
        return;
    }
    player.getCurrentState().then(function (state) {
        var body = { playing: state ? !state.paused : false, ended_song_id: endedSongId, track: trackReport(state) };
        callApi("POST", "/venues/" + PLAYER_VENUE_ID + "/player/sync", body).then(function (result) {
            if (!result.ok) {
                syncFailed = true;
                showPlayerMessage(errorText(result), true);
            } else if (syncFailed) {
                syncFailed = false;
                showPlayerMessage("", false);
            }
        });
    });
}

function trackId(track) {
    return track.id || track.uri.split(":").pop();
}

// the song we're on, so the dashboard and patrons can see ambient songs too
function trackReport(state) {
    if (!state || !state.track_window.current_track) {
        return null;
    }
    var track = state.track_window.current_track;
    return {
        song_id: trackId(track),
        title: track.name,
        artist: track.artists.map(function (artist) { return artist.name; }).join(", "),
        album: track.album ? track.album.name : null,
        album_art_url: track.album && track.album.images.length ? track.album.images[0].url : null,
        duration_seconds: Math.round((state.duration || 0) / 1000)
    };
}

// spotify doesn't say when a song ends. it ended if the song that was playing is now paused at the start,
// or a different song took its place
function checkSongEnded(state) {
    if (!state || !state.track_window.current_track) {
        return;
    }
    var id = trackId(state.track_window.current_track);
    var ended = null;
    if (lastTrackId && !lastPaused && (id !== lastTrackId || (state.paused && state.position === 0))) {
        ended = lastTrackId;
    }
    lastTrackId = id;
    lastPaused = state.paused;
    if (ended) {
        syncPlayer(ended);
    }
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
    player.addListener("player_state_changed", function (state) {
        showNowPlaying(state);
        checkSongEnded(state);
    });

    player.connect();

    // check in every couple of seconds so new requests start when nothing is playing
    setInterval(function () {
        syncPlayer(null);
    }, REFRESH_MS);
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
