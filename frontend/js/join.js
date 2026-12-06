// join.js - patron joins a venue's session

function joinSession(event) {
    event.preventDefault(); // dont let the form reload the page

    var venueId = document.getElementById("venue-code").value.trim();
    var name = document.getElementById("display-name").value.trim();
    var message = document.getElementById("join-message");

    if (venueId === "") {
        message.innerHTML = "<span class=\"error-text\">Please type in a Venue ID.</span>";
        return;
    }

    message.textContent = "Checking...";

    callApi("GET", "/venues/" + encodeURIComponent(venueId) + "/session").then(function (result) {
        if (result.ok && result.data.is_active) {
            // remember which session we joined so the other pages know
            localStorage.setItem("venueId", result.data.venue_id);
            localStorage.setItem("sessionId", result.data.session_id);
            localStorage.setItem("displayName", name || "Guest");

            message.innerHTML = "<span class=\"good-text\">Joined! Taking you to the song search...</span>";
            setTimeout(function () {
                window.location.href = "search.html";
            }, 800);
        } else if (result.status === 422) {
            message.innerHTML = "<span class=\"error-text\">The Venue ID has to be a number.</span>";
        } else if (result.status === 404) {
            message.innerHTML = "<span class=\"error-text\">That venue doesn't have a session running right now.</span>";
        } else {
            message.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
        }
    });
}

// if the link had ?venue=1 in it, fill that in for them
var params = new URLSearchParams(window.location.search);
if (params.get("venue")) {
    document.getElementById("venue-code").value = params.get("venue");
}
