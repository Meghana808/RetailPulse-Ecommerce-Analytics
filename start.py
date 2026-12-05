"""
start.py
--------
RetailPulse – One-click startup script.

Usage:
    python start.py

This script:
  1. Starts the Flask API backend (src/api.py) on port 5000
  2. Generates the HTML report (output/report_summary.html)
  3. Opens the website in your default browser
"""

import os
import sys
import time
import subprocess
import webbrowser
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
API_SCRIPT = os.path.join(BASE_DIR, "src", "api.py")
REPORT_SCRIPT = os.path.join(BASE_DIR, "src", "generate_report_html.py")
FRONTEND_URL = "http://localhost:5001/"


def wait_for_server(url, retries=15, delay=1.0):
    """Poll until the server responds or we give up."""
    for i in range(retries):
        try:
            urllib.request.urlopen(url + "api/health", timeout=2)
            return True
        except Exception:
            time.sleep(delay)
    return False


def main():
    print("=" * 55)
    print("  RetailPulse – Starting up")
    print("=" * 55)

    # 1. Launch the backend
    print("\n[1/3] Starting Flask API backend…")
    proc = subprocess.Popen(
        [sys.executable, API_SCRIPT],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    # 2. Wait for it to become ready
    print("[2/3] Waiting for server to start…", end="", flush=True)
    if wait_for_server(FRONTEND_URL):
        print(" ready!")
    else:
        print("\n  ERROR: Server did not start in time.")
        print("  Try running manually:  python src/api.py")
        proc.terminate()
        sys.exit(1)

    # 3. Generate report
    print("[3/3] Generating HTML report…")
    subprocess.run([sys.executable, REPORT_SCRIPT], check=False)

    # 4. Open browser
    print("\n" + "=" * 55)
    print("  RetailPulse is running!")
    print("=" * 55)
    print(f"  Website : {FRONTEND_URL}")
    print(f"  API     : {FRONTEND_URL}api/dashboard")
    print(f"  Store   : {FRONTEND_URL}api/store/products")
    print(f"  Report  : output/report_summary.html")
    print("\n  Press Ctrl+C to stop the server.")
    print("=" * 55)

    webbrowser.open(FRONTEND_URL)

    # Keep the process alive
    try:
        proc.wait()
    except KeyboardInterrupt:
        print("\n  Shutting down…")
        proc.terminate()


if __name__ == "__main__":
    main()
