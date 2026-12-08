// approve/reject new venues 

function loadPending() {
    var message = document.getElementById("admin-message");
    var table = document.getElementById("pending-table");
    var body = document.getElementById("pending-body");

    callApi("GET", "/admin/venues/pending").then(function (result) {
        if (!result.ok) {
            message.innerHTML = "<span class=\"error-text\">" + escapeHtml(errorText(result)) + "</span>";
            table.style.display = "none";
            return;
        }
        if (result.data.length === 0) {
            message.textContent = "No venues are waiting for approval.";
            table.style.display = "none";
            return;
        }

        message.textContent = result.data.length + " venue(s) waiting:";
        body.innerHTML = "";
        for (var i = 0; i < result.data.length; i++) {
            var venue = result.data[i];
            var row = document.createElement("tr");
            row.innerHTML =
                "<td>" + escapeHtml(venue.name) + "</td>" +
                "<td>" + escapeHtml(venue.owner_username) + "</td>" +
                "<td>" + escapeHtml(venue.owner_email) + "</td>" +
                "<td>" +
                "<button type=\"button\" class=\"small-button\" onclick=\"decide(" + venue.venue_id + ", 'approve')\">Approve</button> " +
                "<button type=\"button\" class=\"small-button button-red\" onclick=\"decide(" + venue.venue_id + ", 'reject')\">Reject</button>" +
                "</td>";
            body.appendChild(row);
        }
        table.style.display = "table";
    });
}

function decide(venueId, action) {
    callApi("POST", "/admin/venues/" + venueId + "/" + action).then(function (result) {
        if (!result.ok) {
            document.getElementById("admin-message").textContent = errorText(result);
            return;
        }
        loadPending();
    });
}

if (getRole() === "admin") {
    loadPending();
}
