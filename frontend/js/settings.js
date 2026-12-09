// settings.js - venue owner's settings (GET / PATCH /venues/{venue_id}/settings)

// the logged in owner's venue, filled in by startSettings() at the bottom
var SETTINGS_VENUE_ID = null;

function showSettingsMessage(html) {
    document.getElementById("settings-message").innerHTML = html;
}

// put the saved settings into the form
function fillForm(settings) {
    var form = document.getElementById("settings-form");
    form.paid_mode.checked = settings.paid_mode;
    form.song_price.value = (settings.song_price_cents / 100).toFixed(2); // cents -> dollars
    form.queue_limit.value = settings.queue_limit;
    form.repeat_cooldown_minutes.value = settings.repeat_cooldown_minutes;
    form.explicit_allowed.checked = settings.explicit_allowed;
    form.allow_untagged_songs.checked = settings.allow_untagged_songs;

    var boxes = form.querySelectorAll("input[name=genres]");
    for (var i = 0; i < boxes.length; i++) {
        boxes[i].checked = settings.allowed_genres.indexOf(boxes[i].value) !== -1;
    }
}

// GET /venues/{venue_id}/settings
function loadSettings() {
    callApi("GET", "/venues/" + SETTINGS_VENUE_ID + "/settings").then(function (result) {
        if (result.ok) {
            fillForm(result.data);
        } else {
            showSettingsMessage("<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>");
        }
    });
}

// PATCH /venues/{venue_id}/settings with everything on the form
function saveSettings(event) {
    event.preventDefault(); // dont let the form reload the page

    var form = document.getElementById("settings-form");
    var genres = [];
    var boxes = form.querySelectorAll("input[name=genres]");
    for (var i = 0; i < boxes.length; i++) {
        if (boxes[i].checked) {
            genres.push(boxes[i].value);
        }
    }

    var body = {
        paid_mode: form.paid_mode.checked,
        song_price_cents: Math.round(Number(form.song_price.value || 0) * 100), // dollars -> cents
        queue_limit: Number(form.queue_limit.value || 50),
        repeat_cooldown_minutes: Number(form.repeat_cooldown_minutes.value || 0),
        explicit_allowed: form.explicit_allowed.checked,
        allow_untagged_songs: form.allow_untagged_songs.checked,
        allowed_genres: genres
    };

    showSettingsMessage("Saving...");
    callApi("PATCH", "/venues/" + SETTINGS_VENUE_ID + "/settings", body).then(function (result) {
        if (!result.ok) {
            showSettingsMessage("<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>");
            return;
        }
        fillForm(result.data);

        // the playlist is saved separately with PUT /venues/{venue_id}/ambient
        var playlistId = form.ambient_playlist_id.value || null;
        callApi("PUT", "/venues/" + SETTINGS_VENUE_ID + "/ambient", { spotify_playlist_id: playlistId }).then(function (saved) {
            if (saved.ok) {
                showSettingsMessage("<span class=\"good-text\">Saved!</span>");
            } else {
                showSettingsMessage("<span class=\"error-text\">Settings saved, but not the playlist: " +
                    escapeHtml(errorText(saved)) + "</span>");
            }
        });
    });
}

// GET /venues/{venue_id}/spotify/playlists for the dropdown, then GET /venues/{venue_id}/ambient to pick the saved one
function loadPlaylists() {
    var select = document.getElementById("ambient_playlist_id");
    var message = document.getElementById("playlist-message");

    callApi("GET", "/venues/" + SETTINGS_VENUE_ID + "/spotify/playlists").then(function (result) {
        if (!result.ok) {
            message.textContent = errorText(result);
        } else if (result.data.length === 0) {
            message.textContent = "No playlists found. Connect Spotify on the dashboard to pick one.";
        }
        var playlists = result.ok ? result.data : [];
        for (var i = 0; i < playlists.length; i++) {
            addPlaylistOption(playlists[i].id, playlists[i].name + " (" + playlists[i].total_tracks + " songs)");
        }

        callApi("GET", "/venues/" + SETTINGS_VENUE_ID + "/ambient").then(function (ambient) {
            if (ambient.ok && ambient.data.spotify_playlist_id) {
                // keep the saved one even if it didn't come back in the list
                if (!select.querySelector("option[value=\"" + CSS.escape(ambient.data.spotify_playlist_id) + "\"]")) {
                    addPlaylistOption(ambient.data.spotify_playlist_id, ambient.data.name);
                }
                select.value = ambient.data.spotify_playlist_id;
            }
        });
    });
}

function addPlaylistOption(id, text) {
    var option = document.createElement("option");
    option.value = id;
    option.textContent = text;
    document.getElementById("ambient_playlist_id").appendChild(option);
}

function startSettings() {
    if (!getUser()) {
        return; // auth.js already sent them to login
    }
    var venue = getMyVenue();
    if (!venue) {
        showSettingsMessage("<span class=\"error-text\">Your account doesn't have a venue.</span>");
        return;
    }
    SETTINGS_VENUE_ID = venue.venue_id;
    loadSettings();
    loadPlaylists();
}

refreshUser().then(startSettings);
