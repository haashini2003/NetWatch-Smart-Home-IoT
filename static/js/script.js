let monitoringInterval = null;
let monitoringInProgress = false;


async function monitorDevices() {

    if (monitoringInProgress) return;

    monitoringInProgress = true;

    try {

        const response = await fetch("/api/monitor");

        if (!response.ok) {
            throw new Error("Unable to monitor devices");
        }

        const results = await response.json();

        displayResults(results);

    } catch (error) {

        document.getElementById("monitorStatus").textContent =
            "Monitoring Error: " + error.message;

    } finally {

        monitoringInProgress = false;

    }
}


function displayResults(results) {

    let online = 0;
    let offline = 0;
    let latencies = [];

    const table = document.getElementById("deviceTable");

    table.innerHTML = "";

    if (results.length === 0) {

        table.innerHTML = `
            <tr>
                <td colspan="4">No devices registered.</td>
            </tr>
        `;

    }

    results.forEach(device => {

        if (device.status === "Online") {

            online++;

            const latency = parseFloat(
                device.latency.replace(" ms", "")
            );

            if (!isNaN(latency)) {
                latencies.push(latency);
            }

        } else {

            offline++;

        }

        const row = document.createElement("tr");

        const values = [
            device.name,
            device.ip,
            device.status,
            device.latency
        ];

        values.forEach((value, index) => {

            const cell = document.createElement("td");

            cell.textContent = value;

            if (index === 2) {

                cell.className =
                    device.status === "Online"
                    ? "online"
                    : "offline";

            }

            row.appendChild(cell);

        });

        table.appendChild(row);

    });


    document.getElementById("total").textContent =
        results.length;

    document.getElementById("online").textContent =
        online;

    document.getElementById("offline").textContent =
        offline;


    const average = latencies.length
        ? (
            latencies.reduce((a, b) => a + b, 0) /
            latencies.length
        ).toFixed(2)
        : 0;

    document.getElementById("average").textContent =
        average + " ms";


    document.getElementById("lastUpdated").textContent =
        "Last updated: " + new Date().toLocaleTimeString();

}


function startMonitoring() {

    if (monitoringInterval !== null) return;

    document.getElementById("monitorStatus").textContent =
        "Monitoring Status: Running (Every 10 seconds)";

    document.getElementById("startBtn").disabled = true;

    document.getElementById("stopBtn").disabled = false;

    monitorDevices();

    monitoringInterval = setInterval(
        monitorDevices,
        10000
    );

}


function stopMonitoring() {

    if (monitoringInterval !== null) {

        clearInterval(monitoringInterval);

        monitoringInterval = null;

    }

    document.getElementById("monitorStatus").textContent =
        "Monitoring Status: Stopped";

    document.getElementById("startBtn").disabled = false;

    document.getElementById("stopBtn").disabled = true;

}

// ---------------- PAGE NAVIGATION ----------------

const navigationLinks = document.querySelectorAll(".nav-link");

const pages = {
    dashboard: {
        element: "dashboardPage",
        title: "Dashboard",
        subtitle: "Monitor your network at a glance"
    },

    devices: {
        element: "devicesPage",
        title: "Device Management",
        subtitle: "Manage your network devices"
    },

    alerts: {
        element: "alertsPage",
        title: "Network Alerts",
        subtitle: "Monitor network issues and notifications"
    },

    reports: {
        element: "reportsPage",
        title: "Network Reports",
        subtitle: "View network performance reports"
    }
};


navigationLinks.forEach(link => {

    link.addEventListener("click", function(event) {

        event.preventDefault();

        const selectedPage = this.dataset.page;

        // Hide all pages
        Object.values(pages).forEach(page => {
            document.getElementById(page.element).hidden = true;
        });

        // Show selected page
        const page = pages[selectedPage];

        if (!page) return;

        document.getElementById(page.element).hidden = false;

        // Update page title
        document.getElementById("pageTitle").textContent =
            page.title;

        document.getElementById("pageSubtitle").textContent =
            page.subtitle;

        // Update active sidebar link
        navigationLinks.forEach(nav => {
            nav.classList.remove("active");
        });

        this.classList.add("active");

        if (selectedPage === "alerts") {
    loadAlerts();
}

    });

});


// ---------------- LOAD ALERT HISTORY ----------------

async function loadAlerts() {

    const table = document.getElementById("alertsTable");

    table.innerHTML = `
        <tr>
            <td colspan="5">Loading alerts...</td>
        </tr>
    `;

    try {

        const response = await fetch("/api/alerts");

        if (!response.ok) {
            throw new Error("Unable to load alerts");
        }

        const alerts = await response.json();

        table.innerHTML = "";

        if (alerts.length === 0) {

            table.innerHTML = `
                <tr>
                    <td colspan="5">No alerts available yet.</td>
                </tr>
            `;

            return;
        }

        alerts.forEach(alert => {

            const row = document.createElement("tr");

            const values = [
                alert.device_name,
                alert.ip,
                alert.alert_type,
                alert.message,
                alert.created_at
            ];

            values.forEach((value, index) => {

                const cell = document.createElement("td");

                cell.textContent = value;

                if (index === 2) {
                    cell.className =
                        alert.alert_type === "Device Offline"
                        ? "offline"
                        : "online";
                }

                row.appendChild(cell);

            });

            table.appendChild(row);

        });

    } catch (error) {

        table.innerHTML = `
            <tr>
                <td colspan="5">Error loading alerts.</td>
            </tr>
        `;

        console.error(error);

    }
}

// ---------------- LOAD REPORTS ----------------

async function loadReports() {

    const table = document.getElementById("reportsTable");

    if (!table) {
        console.error("Reports table not found");
        return;
    }

    table.innerHTML = `
        <tr>
            <td colspan="6">Loading reports...</td>
        </tr>
    `;

    try {

        const response = await fetch("/api/reports");

        if (!response.ok) {
            throw new Error("Unable to load reports");
        }

        const data = await response.json();

        // Update report summary
        document.getElementById("reportTotal").textContent =
            data.total_checks ?? 0;

        document.getElementById("reportOnline").textContent =
            data.online_checks ?? 0;

        document.getElementById("reportOffline").textContent =
            data.offline_checks ?? 0;

        document.getElementById("reportAvailability").textContent =
            data.availability ?? "0%";

        // Display device reports
        table.innerHTML = "";

        const devices = data.devices || [];

        if (devices.length === 0) {

            table.innerHTML = `
                <tr>
                    <td colspan="6">No monitoring reports available yet.</td>
                </tr>
            `;

            return;
        }

        devices.forEach(device => {

            const row = document.createElement("tr");

            const values = [
                device.device_name ?? device.name ?? "Unknown",
                device.ip ?? "N/A",
                device.total_checks ?? 0,
                device.online_checks ?? 0,
                device.offline_checks ?? 0,
                device.last_checked ?? "N/A"
            ];

            values.forEach(value => {

                const cell = document.createElement("td");

                cell.textContent = value;

                row.appendChild(cell);

            });

            table.appendChild(row);

        });

    } catch (error) {

        console.error("Reports Error:", error);

        table.innerHTML = `
            <tr>
                <td colspan="6">Error loading reports.</td>
            </tr>
        `;

    }
}

// -------- AUTOMATIC ALERT REFRESH --------

setInterval(() => {
    const alertsPage = document.getElementById("alertsPage");

    if (alertsPage && !alertsPage.hidden) {
        loadAlerts();
    }
}, 10000);