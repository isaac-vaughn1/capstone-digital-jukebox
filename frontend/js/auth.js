// roles
var NAV_LINKS = [
    { href: "index.html",    text: "Home",            roles: ["guest", "patron", "owner", "admin"] },
    { href: "join.html",     text: "Join a Session",  roles: ["guest", "patron"] },
    { href: "search.html",   text: "Request a Song",  roles: ["guest", "patron"] },
    { href: "queue.html",    text: "Queue",           roles: ["guest", "patron"] },
    { href: "venue.html",    text: "Venue Dashboard", roles: ["owner"] },
    { href: "settings.html", text: "Venue Settings",  roles: ["owner"] },
    { href: "admin.html",    text: "Approve Venues",  roles: ["admin"] }
];

function getToken() {
    return localStorage.getItem("authToken");
}

function getUser() {
    var saved = localStorage.getItem("authUser");
    return saved ? JSON.parse(saved) : null;
}

function getMyVenue() {
    var saved = localStorage.getItem("authVenue");
    return saved ? JSON.parse(saved) : null;
}

function getRole() {
    var user = getUser();
    return user ? user.role : "guest";
}

// data is what /auth/login, /auth/signup or /auth/me sends back
function saveLogin(data) {
    if (data.token) {
        localStorage.setItem("authToken", data.token);
    }
    localStorage.setItem("authUser", JSON.stringify(data.user));
    if (data.venue) {
        localStorage.setItem("authVenue", JSON.stringify(data.venue));
    } else {
        localStorage.removeItem("authVenue");
    }
}

function clearLogin() {
    localStorage.removeItem("authToken");
    localStorage.removeItem("authUser");
    localStorage.removeItem("authVenue");
}

function logOut() {
    clearLogin();
    window.location.href = "index.html";
}

// fills in nav div with only the links this person should see
function buildNav() {
    var nav = document.querySelector(".nav");
    if (!nav) {
        return;
    }
    var role = getRole();
    var page = window.location.pathname.split("/").pop() || "index.html";
    nav.innerHTML = "";

    for (var i = 0; i < NAV_LINKS.length; i++) {
        var link = NAV_LINKS[i];
        if (link.roles.indexOf(role) === -1) {
            continue;
        }
        var a = document.createElement("a");
        a.href = link.href;
        a.textContent = link.text;
        if (link.href === page) {
            a.className = "active";
        }
        nav.appendChild(a);
    }

    var account = document.createElement("a");
    if (getUser()) {
        account.href = "#";
        account.textContent = "Log out (" + getUser().username + ")";
        account.onclick = function (event) {
            event.preventDefault();
            logOut();
        };
    } else {
        account.href = "login.html";
        account.textContent = "Login";
    }
    nav.appendChild(account);
}

// pages that need a role say so with data-roles="owner"
// returns false if they aren't allowed
function guardPage() {
    var needed = document.body.getAttribute("data-roles");
    if (!needed) {
        return true;
    }
    if (needed.split(",").indexOf(getRole()) === -1) {
        var page = window.location.pathname.split("/").pop();
        window.location.href = "login.html?next=" + encodeURIComponent(page);
        return false;
    }
    return true;
}

// returns a promise so pages can wait for it
function refreshUser() {
    if (!getToken()) {
        return Promise.resolve(null);
    }
    return callApi("GET", "/auth/me").then(function (result) {
        if (result.ok) {
            saveLogin(result.data);
        } else if (result.status === 401) {
            clearLogin(); // token expired or account gone
        }
        buildNav();
        guardPage();
        return getUser();
    });
}

buildNav();
guardPage();
