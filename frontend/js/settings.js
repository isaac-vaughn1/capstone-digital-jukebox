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
        if (result.ok) {
            fillForm(result.data);
            showSettingsMessage("<span class=\"good-text\">Saved!</span>");
        } else {
            showSettingsMessage("<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>");
        }
    });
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
}

refreshUser().then(startSettings);
