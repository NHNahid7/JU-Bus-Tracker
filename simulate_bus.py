"""
Demo simulator: drives buses along real routes to Jahangirnagar University
so you can show the live map without anyone riding a bus.

It logs in as the seeded driver accounts and posts GPS updates to the same
/api/driver/location endpoint the driver's phone uses.

Usage (with the server running and seed.py already run):
    python simulate_bus.py                      # Uttara + Mirpur buses
    python simulate_bus.py --buses uttara       # just one bus
    python simulate_bus.py --step 80 --interval 2 --url http://localhost:8000

Only uses the Python standard library.
"""
import argparse
import json
import math
import random
import signal
import threading
import time
import urllib.error
import urllib.request

# Approximate waypoints (lat, lng) from each pickup point to the JU campus.
ROUTES = {
    "uttara": {
        "email": "driver.uttara@juniv.edu",
        "points": [
            (23.8738, 90.4003),  # Uttara House Building
            (23.8806, 90.4005),  # Abdullahpur
            (23.8890, 90.3640),  # Dhour / Kamarpara
            (23.8960, 90.3170),  # Ashulia Bazar
            (23.9306, 90.2770),  # Baipail
            (23.9126, 90.2577),  # Nabinagar
            (23.8817, 90.2650),  # JU main gate
        ],
    },
    "mirpur": {
        "email": "driver.mirpur@juniv.edu",
        "points": [
            (23.8069, 90.3687),  # Mirpur 10
            (23.7838, 90.3442),  # Gabtoli
            (23.7900, 90.3170),  # Amin Bazar
            (23.7930, 90.2780),  # Hemayetpur
            (23.8440, 90.2560),  # Savar Bazar
            (23.8817, 90.2650),  # JU main gate
        ],
    },
    "bangobazar": {
        "email": "driver.bangobazar@juniv.edu",
        "points": [
            (23.7226, 90.4106),  # Bangabazar
            (23.7382, 90.3958),  # Shahbag
            (23.7465, 90.3760),  # Dhanmondi 27
            (23.7838, 90.3442),  # Gabtoli
            (23.7930, 90.2780),  # Hemayetpur
            (23.8440, 90.2560),  # Savar Bazar
            (23.8817, 90.2650),  # JU main gate
        ],
    },
}

PASSWORD = "driver123"


def haversine_m(a, b):
    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2)
    return 2 * 6371000 * math.asin(math.sqrt(h))


def bearing_deg(a, b):
    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    y = math.sin(lng2 - lng1) * math.cos(lat2)
    x = (math.cos(lat1) * math.sin(lat2)
         - math.sin(lat1) * math.cos(lat2) * math.cos(lng2 - lng1))
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def densify(points, step_m):
    """Split the route into roughly step_m-long hops."""
    out = []
    for a, b in zip(points, points[1:]):
        n = max(1, int(haversine_m(a, b) // step_m))
        for i in range(n):
            t = i / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append(points[-1])
    return out


def request(url, payload=None, token=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read() or b"{}")


def run_bus(name, base, step_m, interval, loop, stop_event):
    route = ROUTES[name]
    try:
        token = request(f"{base}/api/auth/login",
                        {"email": route["email"], "password": PASSWORD})["access_token"]
    except urllib.error.HTTPError as e:
        print(f"[{name}] login failed ({e.code}). Did you run seed.py?")
        return

    path = densify(route["points"], step_m)
    print(f"[{name}] driving {len(path)} points as {route['email']}")
    try:
        while not stop_event.is_set():
            for i, pos in enumerate(path):
                if stop_event.is_set():
                    break
                nxt = path[min(i + 1, len(path) - 1)]
                request(f"{base}/api/driver/location", {
                    "latitude": round(pos[0], 6),
                    "longitude": round(pos[1], 6),
                    "speed_kmh": round(random.uniform(28, 45), 1) if i < len(path) - 1 else 0,
                    "heading": round(bearing_deg(pos, nxt), 1),
                    "accuracy_m": round(random.uniform(4, 12), 1),
                }, token)
                stop_event.wait(interval)
            if stop_event.is_set():
                break
            print(f"[{name}] arrived at JU")
            if not loop:
                break
    finally:
        try:
            request(f"{base}/api/driver/stop", {}, token)
            print(f"[{name}] stopped sharing")
        except Exception:
            pass


def main():
    p = argparse.ArgumentParser(description="Simulate buses on the live map")
    p.add_argument("--url", default="http://localhost:8000", help="server base URL")
    p.add_argument("--buses", default="uttara,mirpur",
                   help=f"comma-separated, from: {', '.join(ROUTES)}")
    p.add_argument("--step", type=float, default=120, help="metres moved per update")
    p.add_argument("--interval", type=float, default=2, help="seconds between updates")
    p.add_argument("--loop", action="store_true", help="restart the route on arrival")
    args = p.parse_args()

    names = [n.strip() for n in args.buses.split(",") if n.strip()]
    unknown = [n for n in names if n not in ROUTES]
    if unknown:
        p.error(f"unknown bus(es): {', '.join(unknown)}")

    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    threads = [threading.Thread(target=run_bus,
                                args=(n, args.url.rstrip("/"), args.step,
                                      args.interval, args.loop, stop))
               for n in names]
    for t in threads:
        t.start()
    print("Open the student Live Map now. Press Ctrl+C to stop.")
    try:
        while any(t.is_alive() for t in threads):
            time.sleep(0.5)
    except KeyboardInterrupt:
        stop.set()
        for t in threads:
            t.join()


if __name__ == "__main__":
    main()
