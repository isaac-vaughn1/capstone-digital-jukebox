// join.js - patron joins a session with the code from the QR code or the sign

function joinSession(event) {
    event.preventDefault(); // dont let the form reload the page

    var code = document.getElementById("join-code").value.trim().toUpperCase();
    var name = document.getElementById("display-name").value.trim();
    var message = document.getElementById("join-message");

    if (code === "") {
        message.innerHTML = "<span class=\"error-text\">Please type in the join code.</span>";
        return;
    }

    message.textContent = "Checking...";

    // send our browser id back if we have one so we stay the same patron
    var body = { client_token: localStorage.getItem("clientToken") };

    callApi("POST", "/join/" + encodeURIComponent(code), body).then(function (result) {
        if (result.ok) {
            // remember the session so the other pages know
            localStorage.setItem("clientToken", result.data.client_token);
            localStorage.setItem("joinCode", code);
            localStorage.setItem("sessionId", result.data.session_id);
            localStorage.setItem("patronId", result.data.patron_id);
            localStorage.setItem("venueName", result.data.venue_name || "");
            localStorage.setItem("displayName", name || result.data.display_name);
            localStorage.removeItem("venueId"); // from the old join-by-venue-id page

            message.innerHTML = "<span class=\"good-text\">Joined " + escapeHtml(result.data.venue_name || "the session") +
                "! Taking you to the song search...</span>";
            setTimeout(function () {
                window.location.href = "search.html";
            }, 800);
        } else if (result.status === 404) {
            message.innerHTML = "<span class=\"error-text\">That code doesn't match a session. Double check it.</span>";
        } else if (result.status === 409) {
            message.innerHTML = "<span class=\"error-text\">That session has ended.</span>";
        } else {
            message.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
        }
    });
}

// the QR code links to join.html?code=K7M2QX, so fill that in for them
var params = new URLSearchParams(window.location.search);
if (params.get("code")) {
    document.getElementById("join-code").value = params.get("code").toUpperCase();
}
