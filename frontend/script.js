// ==========================================
// CONFIGURATION
// ==========================================
// When the pages are served by FastAPI (http://127.0.0.1:8000/ or an HTTPS
// tunnel), use the same server. If index.html is opened as a file, fall back
// to the local API.
const API_URL = window.location.protocol === "file:" ? "http://127.0.0.1:8000/api" : "/api";

// ==========================================
// AUTH MANAGEMENT
// ==========================================
const getToken = () => localStorage.getItem("token");
const setToken = (token) => localStorage.setItem("token", token);
const clearAuth = () => { localStorage.removeItem("token"); localStorage.removeItem("user"); };

let currentUser = null;

async function logout() {
    if (watchId !== null) await stopSharing();
    clearAuth();
    window.location.replace("index.html");
}

// Escape text from the server before putting it into HTML
function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, ch => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[ch]));
}

// ==========================================
// CORE API HELPER
// ==========================================
async function apiCall(endpoint, method = "GET", body = null, requiresAuth = true) {
    const headers = { "Content-Type": "application/json" };
    
    if (requiresAuth) {
        const token = getToken();
        if (!token) {
            window.location.replace("index.html");
            return;
        }
        headers["Authorization"] = "Bearer " + token;
    }

    try {
        const response = await fetch(API_URL + endpoint, {
            method,
            headers,
            body: body ? JSON.stringify(body) : null
        });

        const data = await response.json();

        if (!response.ok) {
            if (response.status === 401 && !endpoint.includes("/auth/")) {
                clearAuth();
                window.location.replace("index.html");
            }
            throw new Error(data.detail || "API Error");
        }
        return data;
    } catch (error) {
        console.error("API Error:", error);
        throw error;
    }
}

// ==========================================
// AUTH FORMS MANAGEMENT
// ==========================================
function switchTab(tab) {
    const loginForm = document.getElementById("loginForm");
    const signupForm = document.getElementById("signupForm");
    const tabButtons = document.querySelectorAll(".tab-btn");
    
    tabButtons.forEach(btn => btn.classList.remove("active"));
    
    if (tab === "login") {
        loginForm.classList.add("active");
        signupForm.classList.remove("active");
        tabButtons[0].classList.add("active");
    } else if (tab === "signup") {
        loginForm.classList.remove("active");
        signupForm.classList.add("active");
        tabButtons[1].classList.add("active");
    }
}

async function loginUser(event) {
    event.preventDefault();
    const email = document.getElementById("loginEmail").value;
    const password = document.getElementById("loginPassword").value;
    const loginMessage = document.getElementById("loginMessage");
    
    try {
        const response = await apiCall("/auth/login", "POST", { email, password }, false);
        setToken(response.access_token);
        window.location.replace("dashboard.html");
    } catch (error) {
        loginMessage.textContent = "Login failed: " + error.message;
        loginMessage.style.color = "red";
    }
}

async function signupUser(event) {
    event.preventDefault();
    const email = document.getElementById("signupEmail").value;
    const password = document.getElementById("signupPassword").value;
    const signupMessage = document.getElementById("signupMessage");
    
    try {
        const response = await apiCall("/auth/signup", "POST", { email, password }, false);
        setToken(response.access_token);
        window.location.replace("dashboard.html");
    } catch (error) {
        signupMessage.textContent = "Signup failed: " + error.message;
        signupMessage.style.color = "red";
    }
}

// ==========================================
// DASHBOARD NAVIGATION
// ==========================================
function switchSection(sectionId) {
    // Hide all sections
    document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
    
    // Show selected section
    const target = document.getElementById(sectionId + "Section");
    if (target) target.classList.add('active');

    // The live map only polls while it's on screen
    if (sectionId === 'live') openLiveMap(); else stopLivePolling();

    // Trigger specific data loads
    if (sectionId === 'driver') loadDriverInfo();
    if (sectionId === 'staff') loadStaff();
    if (sectionId === 'studentBus') loadStudentBuses();
    if (sectionId === 'teacherBus') loadTeacherBuses();
    if (sectionId === 'notifications') loadNotifications();
    if (sectionId === 'complaints') loadMyComplaints();
}

// ==========================================
// DATA LOADING FUNCTIONS
// ==========================================

async function searchBus() {
    const query = document.getElementById("searchInput").value;
    const resultsDiv = document.getElementById("searchResults");
    if (!query) return;

    resultsDiv.innerHTML = "<p>Searching...</p>";
    try {
        const data = await apiCall(`/schedule/search?dest=${encodeURIComponent(query)}`);
        resultsDiv.innerHTML = data.length ? data.map(bus => `
            <div class="bus-card">
                <div class="card-header">
                    <span class="badge">${bus.type.toUpperCase()}</span>
                    <h3>${bus.destination}</h3>
                </div>
                <p><strong>Time:</strong> ${bus.departure_time}</p>
                <p><strong>Route:</strong> ${bus.details}</p>
                <div class="driver-info">
                    <p><strong>Driver:</strong> ${bus.driver_name}</p>
                    <p><strong>Phone:</strong> ${bus.driver_mobile}</p>
                </div>
            </div>
        `).join('') : "<p>No buses found.</p>";
    } catch (e) { resultsDiv.innerHTML = "<p>Search failed.</p>"; }
}

async function loadStaff() {
    const list = document.getElementById("staffList");
    try {
        const staff = await apiCall("/staff");
        list.innerHTML = staff.map(s => `
            <div class="staff-card">
                <h3>${s.name}</h3>
                <p>Role: ${s.role}</p>
                <p>Phone: ${s.mobile_number}</p>
                <p>Route: ${s.route_destination}</p>
            </div>
        `).join('');
    } catch (e) { list.innerHTML = "Failed to load staff."; }
}

async function loadStudentBuses() {
    const list = document.getElementById("studentBusList");
    try {
        const buses = await apiCall("/schedule/type/student");
        list.innerHTML = buses.map(b => `
            <div class="bus-card">
                <h3>${b.destination}</h3>
                <p>Departure: ${b.departure_time}</p>
                <p>Route: ${b.details}</p>
            </div>
        `).join('');
    } catch (e) { list.innerHTML = "Failed to load schedules."; }
}

async function loadTeacherBuses() {
    const list = document.getElementById("teacherBusList");
    try {
        const buses = await apiCall("/schedule/type/teacher");
        list.innerHTML = buses.map(b => `
            <div class="bus-card">
                <h3>${b.destination}</h3>
                <p>Departure: ${b.departure_time}</p>
                <p>Route: ${b.details}</p>
            </div>
        `).join('');
    } catch (e) { list.innerHTML = "Failed to load schedules."; }
}

async function loadNotifications() {
    const list = document.getElementById("notificationsList");
    try {
        const data = await apiCall("/notifications");
        list.innerHTML = data.map(n => `
            <div class="notification-item">
                <h4>${n.title}</h4>
                <p>${n.message}</p>
                <small>${new Date(n.date).toLocaleDateString()}</small>
            </div>
        `).join('');
    } catch (e) { list.innerHTML = "Failed to load notifications."; }
}

async function submitComplaint(event) {
    event.preventDefault();
    const message = document.getElementById("complaintMessage").value;
    try {
        await apiCall("/complaints", "POST", { message });
        document.getElementById("complaintMessage").value = "";
        loadMyComplaints();
        alert("Complaint submitted!");
    } catch (e) { alert("Failed to submit."); }
}

async function loadMyComplaints() {
    const list = document.getElementById("complaintsList");
    try {
        const data = await apiCall("/complaints/my");
        list.innerHTML = data.map(c => `
            <div class="complaint-card status-${c.status}">
                <p>${c.message}</p>
                <span class="status-tag">${c.status.toUpperCase()}</span>
            </div>
        `).join('');
    } catch (e) { list.innerHTML = "Failed to load history."; }
}

// ==========================================
// LIVE MAP (everyone)
// ==========================================
const JU_CAMPUS = [23.8817, 90.2674];  // Jahangirnagar University, Savar
const LIVE_REFRESH_MS = 4000;
let liveMap = null;
let busMarkers = {};      // staff_id -> Leaflet marker
let livePollTimer = null;
let autoFit = true;          // keep every bus in view until the user moves the map
let followedBusId = null;    // set when the user clicks a bus in the list

function openLiveMap() {
    if (typeof L === "undefined") {
        document.getElementById("liveMap").innerHTML =
            `<p class="muted" style="padding:20px">Map library failed to load. Check your internet connection and refresh.</p>`;
        return;
    }
    if (!liveMap) {
        liveMap = L.map("liveMap").setView(JU_CAMPUS, 11);
        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            maxZoom: 19,
            attribution: "&copy; OpenStreetMap contributors"
        }).addTo(liveMap);
        // Once the user pans or zooms the map themselves, stop moving it for them
        const userMoved = () => { autoFit = false; followedBusId = null; };
        liveMap.on("dragstart", userMoved);
        liveMap.getContainer().addEventListener("wheel", userMoved, { passive: true });
    }
    // Leaflet needs a size refresh when its container was hidden
    setTimeout(() => liveMap.invalidateSize(), 50);
    stopLivePolling();
    refreshLiveBuses();
    livePollTimer = setInterval(refreshLiveBuses, LIVE_REFRESH_MS);
}

function stopLivePolling() {
    if (livePollTimer) clearInterval(livePollTimer);
    livePollTimer = null;
}

function makeBusIcon() {
    return L.divIcon({ className: "bus-marker", html: "🚌", iconSize: [34, 34], iconAnchor: [17, 17] });
}

function busPopupHtml(bus) {
    const speed = bus.speed_kmh != null ? `${bus.speed_kmh.toFixed(0)} km/h` : "—";
    return `<strong>${escapeHtml(bus.route_destination)} bus</strong><br>
            Driver: ${escapeHtml(bus.driver_name)}<br>
            Speed: ${speed}<br>
            Updated ${bus.seconds_ago}s ago`;
}

async function refreshLiveBuses() {
    const list = document.getElementById("liveBusList");
    let buses;
    try {
        buses = await apiCall("/live/buses");
    } catch (e) {
        list.innerHTML = `<p class="muted">Couldn't load live buses.</p>`;
        return;
    }

    const seen = new Set();
    if (!liveMap) return;
    buses.forEach(bus => {
        seen.add(bus.staff_id);
        const pos = [bus.latitude, bus.longitude];
        if (busMarkers[bus.staff_id]) {
            busMarkers[bus.staff_id].setLatLng(pos).setPopupContent(busPopupHtml(bus));
        } else {
            busMarkers[bus.staff_id] = L.marker(pos, { icon: makeBusIcon() })
                .addTo(liveMap)
                .bindPopup(busPopupHtml(bus));
        }
    });
    // Remove buses that stopped sharing
    Object.keys(busMarkers).forEach(id => {
        if (!seen.has(Number(id))) {
            liveMap.removeLayer(busMarkers[id]);
            delete busMarkers[id];
        }
    });

    // Keep the map on the buses
    if (followedBusId !== null && busMarkers[followedBusId]) {
        liveMap.panTo(busMarkers[followedBusId].getLatLng());
    } else if (autoFit && buses.length) {
        const bounds = L.latLngBounds(buses.map(b => [b.latitude, b.longitude]));
        liveMap.fitBounds(bounds, { padding: [40, 40], maxZoom: 15 });
    }

    list.innerHTML = buses.length ? buses.map(bus => `
        <div class="live-bus-item" onclick="focusBus(${bus.staff_id})">
            <div class="live-dot"></div>
            <div>
                <strong>${escapeHtml(bus.route_destination)}</strong>
                <div class="muted small">${escapeHtml(bus.driver_name)} ·
                    ${bus.speed_kmh != null ? bus.speed_kmh.toFixed(0) + " km/h" : "—"} ·
                    ${bus.seconds_ago}s ago</div>
            </div>
        </div>
    `).join("") + `<button class="btn-show-all" onclick="showAllBuses()">Show all buses</button>`
      : `<p class="muted">No buses are sharing their location right now.</p>`;
}

// Click a bus in the list: zoom in and keep following it
function focusBus(staffId) {
    const marker = busMarkers[staffId];
    if (!marker) return;
    followedBusId = staffId;
    liveMap.setView(marker.getLatLng(), 16);
    marker.openPopup();
}

function showAllBuses() {
    followedBusId = null;
    autoFit = true;
    refreshLiveBuses();
}

// ==========================================
// DRIVER: SHARE GPS LOCATION
// ==========================================
const SEND_EVERY_MS = 4000;
let watchId = null;
let lastPosition = null;
let sendTimer = null;
let wakeLock = null;

async function loadDriverInfo() {
    try {
        const me = await apiCall("/driver/me");
        document.getElementById("driverName").textContent = me.name;
        document.getElementById("driverRoute").textContent = me.route_destination;
    } catch (e) {
        document.getElementById("driverName").textContent = "Not a driver account";
    }
}

function setShareStatus(text, state) {
    const el = document.getElementById("shareStatus");
    el.textContent = text;
    el.className = "share-status " + state;   // on | off | error
}

function startSharing() {
    if (!("geolocation" in navigator)) {
        setShareStatus("This browser has no GPS support.", "error");
        return;
    }
    if (!window.isSecureContext) {
        setShareStatus("GPS only works over HTTPS (or on localhost). Open the app through an https:// link.", "error");
        return;
    }
    setShareStatus("Waiting for GPS…", "on");
    watchId = navigator.geolocation.watchPosition(onPosition, onGeoError, {
        enableHighAccuracy: true,
        maximumAge: 0,
        timeout: 20000
    });
    // Send the latest position every few seconds, even when the bus is standing
    // still, so students can see it's still live.
    sendTimer = setInterval(sendLatestPosition, SEND_EVERY_MS);
    requestWakeLock();
    document.getElementById("startShareBtn").style.display = "none";
    document.getElementById("stopShareBtn").style.display = "block";
}

function onPosition(pos) {
    const firstFix = lastPosition === null;
    lastPosition = pos;
    const c = pos.coords;
    document.getElementById("driverCoords").textContent = `${c.latitude.toFixed(5)}, ${c.longitude.toFixed(5)}`;
    document.getElementById("driverSpeed").textContent = c.speed != null ? `${(c.speed * 3.6).toFixed(0)} km/h` : "—";
    document.getElementById("driverAccuracy").textContent = `±${Math.round(c.accuracy)} m`;
    if (firstFix) sendLatestPosition();
}

function onGeoError(err) {
    const messages = {
        1: "Location permission denied. Allow location for this site in your browser settings.",
        2: "GPS signal not available. Try moving outdoors.",
        3: "GPS is taking too long. Still trying…"
    };
    setShareStatus(messages[err.code] || "GPS error.", err.code === 3 ? "on" : "error");
}

async function sendLatestPosition() {
    if (!lastPosition) return;
    const c = lastPosition.coords;
    const body = {
        latitude: c.latitude,
        longitude: c.longitude,
        speed_kmh: c.speed != null ? Math.min(Math.max(c.speed * 3.6, 0), 200) : null,
        heading: c.heading != null && !Number.isNaN(c.heading) ? c.heading % 360 : null,
        accuracy_m: c.accuracy
    };
    try {
        await apiCall("/driver/location", "POST", body);
        setShareStatus("● Sharing live location", "on");
        document.getElementById("driverLastSent").textContent = new Date().toLocaleTimeString();
    } catch (e) {
        setShareStatus("Couldn't reach the server. Retrying…", "error");
    }
}

async function stopSharing() {
    if (watchId !== null) navigator.geolocation.clearWatch(watchId);
    watchId = null;
    clearInterval(sendTimer);
    sendTimer = null;
    lastPosition = null;
    releaseWakeLock();
    try { await apiCall("/driver/stop", "POST"); } catch (e) { /* ignore */ }
    setShareStatus("Not sharing", "off");
    document.getElementById("startShareBtn").style.display = "block";
    document.getElementById("stopShareBtn").style.display = "none";
}

// Keep the phone screen on while sharing (supported on most Android browsers)
async function requestWakeLock() {
    try {
        if ("wakeLock" in navigator) wakeLock = await navigator.wakeLock.request("screen");
    } catch (e) { /* not critical */ }
}
function releaseWakeLock() {
    if (wakeLock) wakeLock.release().catch(() => {});
    wakeLock = null;
}
document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && watchId !== null) requestWakeLock();
});

// ==========================================
// INITIAL LOAD
// ==========================================
async function checkAuthAndLoad() {
    if (!getToken()) {
        window.location.replace("index.html");
        return;
    }
    try {
        currentUser = await apiCall("/me");
    } catch (e) {
        return;  // apiCall already redirects on an expired token
    }
    if (currentUser.role === "driver") {
        document.getElementById("driverNavLink").style.display = "";
        switchSection("driver");
    } else {
        switchSection("live");
    }
}

// ==========================================
// DOM CONTENT LOADED
// ==========================================
document.addEventListener("DOMContentLoaded", function() {
    // Check if on dashboard page
    if (window.location.href.includes("dashboard.html")) {
        checkAuthAndLoad();
    }
});
