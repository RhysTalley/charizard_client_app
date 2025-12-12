from flask import Flask, render_template, request, redirect, url_for, flash
import requests
import datetime as dt
import socket
from typing import List, Dict, Optional

app = Flask(__name__)
app.secret_key = "dev-secret-key"  # for flash messages

BASE_API_URL = "https://charizard-carbon-estimator-901787757680.us-east1.run.app/"

# will be populated at startup by register_client()
USER_ID: Optional[str] = None
API_KEY: Optional[str] = None

# in-memory only transport history (does not persist across server restarts)
# each event has the form: {"mode": str, "distance_km": float, "date_str": "YYYY-MM-DD"}
transport_events: List[Dict] = []


def find_free_port(start: int = 5000, max_tries: int = 50) -> int:
    """
    Find a free TCP port starting at `start`. Tries up to `max_tries` ports.
    Returns the first free port found.
    """
    for offset in range(max_tries):
        port = start + offset
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                # Port is in use, try the next one
                continue
            # Successful bind: port is free. Close socket and return it.
            return port

    # Fallback if nothing found; Flask will likely fail, but at least it's explicit.
    return start


def register_client():
    """
    Register this Flask app as a client with the carbon estimation service.
    This should run once at server startup to obtain USER_ID and API_KEY.
    """
    global USER_ID, API_KEY

    # Avoid re-registering if already set (e.g., in debug reloads)
    if USER_ID is not None and API_KEY is not None:
        return

    try:
        payload = {"app_name": "personal_carbon_footprint_tracker"}
        resp = requests.post(f"{BASE_API_URL}/users/register", json=payload, timeout=5)
    except Exception as e:
        print(f"[register_client] Failed to contact carbon service: {e}")
        return

    if resp.status_code == 201:
        data = resp.json()
        USER_ID = data.get("user_id")
        API_KEY = data.get("api_key")
        print(f"[register_client] Registered user_id={USER_ID}")
    else:
        print(f"[register_client] Registration failed, status={resp.status_code}, body={resp.text}")


# Run registration once when the module is imported
register_client()


def api_headers():
    """Helper to build auth headers for API calls."""
    return {"X-API-Key": API_KEY} if API_KEY else {}


@app.route("/")
def home():
    """
    Home dashboard:
    - Shows transport history (from in-memory list)
    - If at least one event exists and API credentials are available,
      fetch lifetime/7d/30d analytics and suggestions.
    """
    analytics = None
    suggestions = []

    if transport_events and USER_ID and API_KEY:
        # Lifetime footprint
        try:
            lf_resp = requests.get(
                f"{BASE_API_URL}/users/{USER_ID}/lifetime-footprint",
                headers=api_headers(),
                timeout=5,
            )
            if lf_resp.status_code == 200:
                analytics = lf_resp.json()
            else:
                flash("Could not fetch analytics from carbon service.", "error")
                print("[lifetime-footprint] Error:", lf_resp.status_code, lf_resp.text)
        except Exception as e:
            flash("Error contacting carbon service for analytics.", "error")
            print("[lifetime-footprint] Exception:", e)

        # Suggestions
        try:
            sug_resp = requests.get(
                f"{BASE_API_URL}/users/{USER_ID}/suggestions",
                headers=api_headers(),
                timeout=5,
            )
            if sug_resp.status_code == 200:
                data = sug_resp.json()
                suggestions = data.get("suggestions", [])
            else:
                print("[suggestions] Error:", sug_resp.status_code, sug_resp.text)
        except Exception as e:
            print("[suggestions] Exception:", e)

    # Show most recent events first
    events_sorted = sorted(
        transport_events,
        key=lambda e: e.get("date_str", ""),
        reverse=True,
    )

    return render_template(
        "home.html",
        events=events_sorted,
        analytics=analytics,
        suggestions=suggestions,
        user_registered=USER_ID is not None and API_KEY is not None,
    )


@app.route("/add-event", methods=["GET", "POST"])
def add_event():
    """
    Add transportation event page.
    GET: render form.
    POST: validate input, send to /transit endpoint, store event in memory,
          redirect back to home.
    """
    if request.method == "POST":
        if USER_ID is None or API_KEY is None:
            flash("Carbon service is not registered; cannot add events right now.", "error")
            return redirect(url_for("home"))

        mode = request.form.get("mode", "").strip()
        distance_str = request.form.get("distance_km", "").strip()
        date_str = request.form.get("date", "").strip()  # YYYY-MM-DD or ""

        # Basic validation
        if not mode:
            flash("Please choose a transportation mode.", "error")
            return redirect(url_for("add_event"))

        try:
            distance_km = float(distance_str)
            if distance_km <= 0:
                raise ValueError
        except ValueError:
            flash("Distance must be a positive number.", "error")
            return redirect(url_for("add_event"))

        # Build payload for the transit endpoint
        payload = {
            "mode": mode,
            "distance_km": distance_km,
        }

        # If user supplied a date, convert to Unix epoch seconds
        display_date_str: str
        if date_str:
            try:
                dt_obj = dt.datetime.strptime(date_str, "%Y-%m-%d")
                # treat as UTC midnight
                ts = int(dt_obj.replace(tzinfo=dt.timezone.utc).timestamp())
                payload["ts"] = ts
                display_date_str = date_str
            except ValueError:
                flash("Invalid date format. Use YYYY-MM-DD.", "error")
                return redirect(url_for("add_event"))
        else:
            # Use current date for display; let server set ts
            today = dt.date.today()
            display_date_str = today.isoformat()

        # Send to carbon service
        try:
            resp = requests.post(
                f"{BASE_API_URL}/users/{USER_ID}/transit",
                json=payload,
                headers=api_headers(),
                timeout=5,
            )
        except Exception as e:
            flash("Error contacting carbon service when adding event.", "error")
            print("[transit] Exception:", e)
            return redirect(url_for("home"))

        if resp.status_code != 201:
            flash("Carbon service rejected the event. Please try again.", "error")
            print("[transit] Error:", resp.status_code, resp.text)
            return redirect(url_for("home"))

        # Store event in memory
        transport_events.append(
            {
                "mode": mode,
                "distance_km": distance_km,
                "date_str": display_date_str,
            }
        )

        flash("Transportation event added.", "success")
        return redirect(url_for("home"))

    # GET
    modes = ["car", "bus", "subway", "train", "bike", "walk", "taxi"]
    return render_template("add_event.html", modes=modes)


if __name__ == "__main__":
    port = find_free_port(start=5000, max_tries=50)
    print(f"Starting Flask app on http://127.0.0.1:{port}")
    app.run(debug=True, port=port, use_reloader=False)