#!/usr/bin/env python3
"""
End-to-end test driver for the Charizard Client App (Personal Carbon Footprint Tracker)
"""

import sys
import requests


def usage():
    print("Usage:\n    python3 client_e2e.py <client_base_url>")
    print("Example:\n    python3 client_e2e.py http://127.0.0.1:5002")
    sys.exit(1)


def assert_contains(substring: str, text: str, msg: str) -> None:
    if substring not in text:
        raise AssertionError(msg)


def assert_not_contains(substring: str, text: str, msg: str) -> None:
    if substring in text:
        raise AssertionError(msg)


def test_home_registration(client_base: str) -> None:
    url = f"{client_base}/"
    print(f"[TEST 1] GET {url}")

    resp = requests.get(url)
    resp.raise_for_status()
    html = resp.text

    reg_error = "unable to register with the Charizard service"
    assert_not_contains(
        reg_error,
        html,
        "Client home page indicates registration with Charizard service FAILED.",
    )

    print("[TEST 1] Home page OK, registration successful.")


def test_add_event_and_analytics(client_base: str) -> None:
    add_url = f"{client_base}/add-event"
    print(f"[TEST 2] POST {add_url} (add event)")

    form_data = {
        "mode": "car",
        "distance_km": "10",
        "date": ""
    }

    resp = requests.post(add_url, data=form_data, allow_redirects=True)
    resp.raise_for_status()
    html = resp.text

    # Back on home page:
    assert_contains("Transportation History", html, "Home did not render after event submission.")
    assert_contains("Car", html, "Expected 'Car' event not found in history table.")
    assert_contains("10.00", html, "Expected '10.00' distance not found in history table.")

    # Check analytics are present and no analytics errors were thrown
    analytics_err_msg_1 = "Could not fetch analytics"
    analytics_err_msg_2 = "analytics could not be loaded"

    assert_not_contains(analytics_err_msg_1, html, "Analytics error found after adding event.")
    assert_not_contains(analytics_err_msg_2, html, "Analytics section did not load properly.")

    assert_contains("Analytics", html, "Analytics section missing.")
    assert_contains("kg CO₂", html, "CO₂ values missing in analytics.")

    print("[TEST 2] Event added and analytics loaded successfully.")


def test_suggestions_section(client_base: str) -> None:
    url = f"{client_base}/"
    print(f"[TEST 3] GET {url} (verify suggestions section)")

    resp = requests.get(url)
    resp.raise_for_status()
    html = resp.text

    assert_contains("Suggestions", html, "Suggestions section missing.")
    print("[TEST 3] Suggestions section present.")


def main():
    if len(sys.argv) < 2:
        usage()

    client_base = sys.argv[1].rstrip("/")
    print("=== E2E Test Driver: Flask Client ===")
    print(f"Client base URL: {client_base}")
    print("-------------------------------------")

    test_home_registration(client_base)
    test_add_event_and_analytics(client_base)
    test_suggestions_section(client_base)

    print("\nAll E2E client tests passed successfully!")


if __name__ == "__main__":
    main()
