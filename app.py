
from flask import Flask, request, render_template, jsonify, redirect
from monitoring.ping_monitor import check_device
import sqlite3
import ipaddress
import os

app = Flask(__name__)

DATABASE = os.path.join(app.root_path, "netwatch.db")

DEVICE_TYPES = ("Router", "Switch", "PC", "Server", "Other")


# ---------------- DATABASE CONNECTION ----------------

def get_db():
    connection = sqlite3.connect(DATABASE, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


# ---------------- INITIALIZE DATABASE ----------------

def initialize_database():

    connection = get_db()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            ip TEXT NOT NULL UNIQUE,
            device_type TEXT NOT NULL DEFAULT 'PC'
        )
    """)

    columns = [
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(devices)"
        ).fetchall()
    ]

    if "device_type" not in columns:
        connection.execute("""
            ALTER TABLE devices
            ADD COLUMN device_type TEXT NOT NULL DEFAULT 'PC'
        """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS device_states (
            ip TEXT PRIMARY KEY,
            status TEXT NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_name TEXT NOT NULL,
            ip TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS monitoring_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_name TEXT NOT NULL,
            ip TEXT NOT NULL,
            status TEXT NOT NULL,
            latency TEXT,
            checked_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    connection.commit()
    connection.close()


initialize_database()


# ---------------- STATUS UPDATE HELPER ----------------

def save_device_status(connection, name, ip, status, latency):

    previous = connection.execute("""
        SELECT status FROM device_states WHERE ip = ?
    """, (ip,)).fetchone()

    # Generate alert only when status changes
    if previous and previous["status"] != status:

        if status == "Offline":
            alert_type = "Device Offline"
            message = name + " is now offline."

        else:
            alert_type = "Device Recovered"
            message = name + " is back online."

        connection.execute("""
            INSERT INTO alerts
            (device_name, ip, alert_type, message)
            VALUES (?, ?, ?, ?)
        """, (name, ip, alert_type, message))

    # Save latest status
    connection.execute("""
        INSERT INTO device_states (ip, status)
        VALUES (?, ?)
        ON CONFLICT(ip)
        DO UPDATE SET status = excluded.status
    """, (ip, status))

    # Save monitoring history
    connection.execute("""
        INSERT INTO monitoring_logs
        (device_name, ip, status, latency)
        VALUES (?, ?, ?, ?)
    """, (
        name,
        ip,
        status,
        str(latency) if latency is not None else "N/A"
    ))


# ---------------- HOME ----------------

@app.route("/")
def home():

    connection = get_db()

    devices = connection.execute("""
        SELECT
            devices.*,
            COALESCE(device_states.status, 'Unknown') AS status
        FROM devices
        LEFT JOIN device_states
        ON devices.ip = device_states.ip
        ORDER BY devices.id DESC
    """).fetchall()

    connection.close()

    return render_template(
        "index.html",
        devices=devices,
        message=request.args.get("message", "")
    )


# ---------------- ADD DEVICE ----------------

@app.route("/add_device", methods=["POST"])
def add_device():

    name = request.form.get("name", "").strip()
    ip = request.form.get("ip", "").strip()
    device_type = request.form.get("device_type", "PC").strip()

    if not name or not ip:
        return redirect("/?message=Please+fill+all+fields")

    if device_type not in DEVICE_TYPES:
        return redirect("/?message=Invalid+device+type")

    try:
        ip = str(ipaddress.ip_address(ip))
    except ValueError:
        return redirect("/?message=Invalid+IP+address")

    connection = get_db()

    try:
        connection.execute("""
            INSERT INTO devices (name, ip, device_type)
            VALUES (?, ?, ?)
        """, (name, ip, device_type))

        connection.commit()

    except sqlite3.IntegrityError:
        connection.close()
        return redirect("/?message=IP+already+exists")

    connection.close()

    return redirect("/?message=Device+added+successfully")


# ---------------- EDIT DEVICE ----------------

@app.route("/edit_device/<int:device_id>", methods=["POST"])
def edit_device(device_id):

    name = request.form.get("name", "").strip()
    ip = request.form.get("ip", "").strip()
    device_type = request.form.get("device_type", "PC").strip()

    if not name or not ip:
        return redirect("/?message=Please+fill+all+fields")

    if device_type not in DEVICE_TYPES:
        return redirect("/?message=Invalid+device+type")

    try:
        ip = str(ipaddress.ip_address(ip))
    except ValueError:
        return redirect("/?message=Invalid+IP+address")

    connection = get_db()

    old_device = connection.execute("""
        SELECT ip FROM devices WHERE id = ?
    """, (device_id,)).fetchone()

    if not old_device:
        connection.close()
        return redirect("/?message=Device+not+found")

    old_ip = old_device["ip"]

    try:
        connection.execute("""
            UPDATE devices
            SET name = ?, ip = ?, device_type = ?
            WHERE id = ?
        """, (name, ip, device_type, device_id))

        if old_ip != ip:
            connection.execute("""
                DELETE FROM device_states WHERE ip = ?
            """, (old_ip,))

        connection.commit()

    except sqlite3.IntegrityError:
        connection.close()
        return redirect("/?message=IP+already+exists")

    connection.close()

    return redirect("/?message=Device+updated+successfully")


# ---------------- DELETE DEVICE ----------------

@app.route("/delete_device/<int:device_id>", methods=["POST"])
def delete_device(device_id):

    connection = get_db()

    device = connection.execute("""
        SELECT ip FROM devices WHERE id = ?
    """, (device_id,)).fetchone()

    if device:

        ip = device["ip"]

        connection.execute("""
            DELETE FROM devices WHERE id = ?
        """, (device_id,))

        connection.execute("""
            DELETE FROM device_states WHERE ip = ?
        """, (ip,))

    connection.commit()
    connection.close()

    return redirect("/?message=Device+removed+successfully")


# ---------------- EXISTING MONITORING API ----------------

@app.route("/api/monitor")
def monitor_api():

    connection = get_db()

    try:

        devices = connection.execute("""
            SELECT * FROM devices ORDER BY id
        """).fetchall()

        results = []

        for device in devices:

            try:
                result = check_device(device["ip"])
            except Exception:
                result = {
                    "status": "Offline",
                    "latency": "N/A"
                }

            status = result.get("status", "Offline")

            if status not in ("Online", "Offline"):
                status = "Offline"

            latency = result.get("latency", "N/A")

            save_device_status(
                connection,
                device["name"],
                device["ip"],
                status,
                latency
            )

            results.append({
                "name": device["name"],
                "ip": device["ip"],
                "device_type": device["device_type"],
                "status": status,
                "latency": latency
            })

        connection.commit()

        return jsonify(results)

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        connection.close()


# ---------------- LIVE MONITOR UPDATE API ----------------

@app.route("/api/update_devices", methods=["POST"])
def update_devices():

    data = request.get_json(silent=True)

    if not isinstance(data, list):
        return jsonify({
            "error": "Invalid monitoring data"
        }), 400

    connection = get_db()

    try:

        updated = []

        for item in data:

            if not isinstance(item, dict):
                continue

            ip = item.get("ip")
            status = item.get("status")
            latency = item.get("latency")

            if not isinstance(ip, str):
                continue

            try:
                ip = str(ipaddress.ip_address(ip))
            except ValueError:
                continue

            if status not in ("ONLINE", "OFFLINE"):
                continue

            device = connection.execute("""
                SELECT name, ip, device_type
                FROM devices
                WHERE ip = ?
            """, (ip,)).fetchone()

            if not device:
                continue

            current_status = (
                "Online" if status == "ONLINE" else "Offline"
            )

            save_device_status(
                connection,
                device["name"],
                ip,
                current_status,
                latency
            )

            updated.append({
                "name": device["name"],
                "ip": ip,
                "device_type": device["device_type"],
                "status": current_status,
                "latency": latency
            })

        connection.commit()

        return jsonify({
            "message": "Live monitoring data updated",
            "updated_devices": len(updated),
            "devices": updated
        })

    except Exception as error:

        connection.rollback()

        return jsonify({
            "error": str(error)
        }), 500

    finally:
        connection.close()


# ---------------- ALERT HISTORY API ----------------

@app.route("/api/alerts")
def alerts_api():

    connection = get_db()

    alerts = connection.execute("""
        SELECT *
        FROM alerts
        ORDER BY id DESC
        LIMIT 100
    """).fetchall()

    connection.close()

    return jsonify([dict(alert) for alert in alerts])


# ---------------- REPORTS API ----------------

@app.route("/api/reports")
def reports_api():

    connection = get_db()

    total_checks = connection.execute("""
        SELECT COUNT(*) AS total
        FROM monitoring_logs
    """).fetchone()["total"]

    online_checks = connection.execute("""
        SELECT COUNT(*) AS total
        FROM monitoring_logs
        WHERE status = 'Online'
    """).fetchone()["total"]

    offline_checks = connection.execute("""
        SELECT COUNT(*) AS total
        FROM monitoring_logs
        WHERE status = 'Offline'
    """).fetchone()["total"]

    device_reports = connection.execute("""
        SELECT
            device_name,
            ip,
            COUNT(*) AS total_checks,
            SUM(CASE WHEN status = 'Online' THEN 1 ELSE 0 END)
                AS online_checks,
            SUM(CASE WHEN status = 'Offline' THEN 1 ELSE 0 END)
                AS offline_checks,
            MAX(checked_at) AS last_checked
        FROM monitoring_logs
        GROUP BY ip
        ORDER BY device_name
    """).fetchall()

    latest_logs = connection.execute("""
        SELECT *
        FROM monitoring_logs
        ORDER BY id DESC
        LIMIT 20
    """).fetchall()

    connection.close()

    availability = (
        round((online_checks / total_checks) * 100, 2)
        if total_checks else 0
    )

    return jsonify({
        "total_checks": total_checks,
        "online_checks": online_checks,
        "offline_checks": offline_checks,
        "availability": availability,
        "devices": [dict(device) for device in device_reports],
        "latest_logs": [dict(log) for log in latest_logs]
    })


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )


@app.route("/smart-home")
def smart_home():
    return render_template("smart_home.html")
