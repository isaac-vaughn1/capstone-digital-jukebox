// login.js - login + sign up forms

function showMessage(id, text, isError) {
    var el = document.getElementById(id);
    el.textContent = text;
    el.className = isError ? "error-text" : "good-text";
}

// after logging in go back to the page they wanted, or their "home" for their role
function goAfterLogin(user) {
    var next = new URLSearchParams(window.location.search).get("next");
    // only allow our own pages like "venue.html", not some other website
    if (next && /^[a-z]+\.html$/.test(next)) {
        window.location.href = next;
    } else if (user.role === "owner") {
        window.location.href = "venue.html";
    } else if (user.role === "admin") {
        window.location.href = "admin.html";
    } else {
        window.location.href = "join.html";
    }
}

document.getElementById("login-form").addEventListener("submit", function (event) {
    event.preventDefault();
    callApi("POST", "/auth/login", {
        username: document.getElementById("username").value,
        password: document.getElementById("password").value
    }).then(function (result) {
        if (!result.ok) {
            showMessage("login-message", errorText(result), true);
            return;
        }
        saveLogin(result.data);
        goAfterLogin(result.data.user);
    });
});

var roleSelect = document.getElementById("role");
roleSelect.addEventListener("change", function () {
    document.getElementById("venue-name-field").style.display =
        roleSelect.value === "owner" ? "block" : "none";
});

document.getElementById("signup-form").addEventListener("submit", function (event) {
    event.preventDefault();
    var body = {
        username: document.getElementById("new-username").value,
        email: document.getElementById("new-email").value,
        password: document.getElementById("new-password").value,
        role: roleSelect.value
    };
    if (body.role === "owner") {
        body.venue_name = document.getElementById("venue-name").value;
    }
    callApi("POST", "/auth/signup", body).then(function (result) {
        if (!result.ok) {
            showMessage("signup-message", errorText(result), true);
            return;
        }
        saveLogin(result.data);
        goAfterLogin(result.data.user);
    });
});
