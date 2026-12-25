#!/usr/bin/env python3
"""
WATCH DOGS - reference solver (no third-party dependencies).

usage: python3 solve.py ../Challenge_files/morning_run.gpx

Detects the 4 zero-cadence stationary pauses in morning_run.gpx,
intersects diagonals P1-P3 and P2-P4, and prints the target coordinate
for GEOINT lookup (The Foyer Café, 525 W Monroe St, Chicago).
"""

import argparse
import math
import statistics
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path

GPX_NS = "{http://www.topografix.com/GPX/1/1}"
GPXTPX_NS = "{http://www.garmin.com/xmlschemas/TrackPointExtension/v1}"

PAUSE_MIN_SECONDS = 20
PAUSE_MAX_MOVEMENT_M = 2.0


def haversine(lat1, lon1, lat2, lon2):
    radius = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def parse_time(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def load_points(path):
    root = ET.parse(path).getroot()
    points = []
    for index, trkpt in enumerate(root.iter(f"{GPX_NS}trkpt")):
        cad = trkpt.find(
            f"{GPX_NS}extensions/{GPXTPX_NS}TrackPointExtension/{GPXTPX_NS}cad"
        )
        course = trkpt.find(
            f"{GPX_NS}extensions/{GPXTPX_NS}TrackPointExtension/{GPXTPX_NS}course"
        )
        points.append(
            {
                "index": index,
                "lat": float(trkpt.get("lat")),
                "lon": float(trkpt.get("lon")),
                "time": parse_time(trkpt.find(f"{GPX_NS}time").text),
                "cadence": int(cad.text) if cad is not None else None,
                "course": float(course.text) if course is not None else None,
            }
        )
    return points


def find_pauses(points):
    groups = []
    current = []
    for point in points:
        still = point["cadence"] == 0 and (
            not current
            or haversine(
                current[-1]["lat"], current[-1]["lon"], point["lat"], point["lon"]
            )
            < PAUSE_MAX_MOVEMENT_M
        )
        if still and current and point["index"] != current[-1]["index"] + 1:
            groups.append(current)
            current = []
        if still:
            current.append(point)
        elif current:
            groups.append(current)
            current = []
    if current:
        groups.append(current)

    pauses = []
    for group in groups:
        duration = (
            group[-1]["time"] - group[0]["time"] + timedelta(seconds=3)
        ).total_seconds()
        if duration < PAUSE_MIN_SECONDS:
            continue
        courses = [p["course"] for p in group if p["course"] is not None]
        pauses.append(
            {
                "start": group[0]["time"],
                "duration": duration,
                "lat": statistics.mean(p["lat"] for p in group),
                "lon": statistics.mean(p["lon"] for p in group),
                "course": statistics.median(courses) if courses else None,
            }
        )
    return pauses


def crosshair(pauses):
    ordered = sorted(pauses, key=lambda p: p["start"])
    first, second, third, fourth = ordered[:4]

    x1, y1 = first["lon"], first["lat"]
    x2, y2 = third["lon"], third["lat"]
    x3, y3 = second["lon"], second["lat"]
    x4, y4 = fourth["lon"], fourth["lat"]
    denominator = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denominator) < 1e-12:
        return None, ordered
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denominator
    point = (y1 + t * (y2 - y1), x1 + t * (x2 - x1))
    return point, ordered


def main():
    parser = argparse.ArgumentParser(description="WATCH DOGS reference solver")
    parser.add_argument("gpx", type=Path, help="path to morning_run.gpx")
    args = parser.parse_args()

    if not args.gpx.is_file():
        alternate = Path(__file__).resolve().parent / args.gpx
        if alternate.is_file():
            args.gpx = alternate

    points = load_points(args.gpx)
    print(f"[+] Analyzed {len(points):,} trackpoints")

    pauses = find_pauses(points)
    if len(pauses) != 4:
        print(f"[-] Expected 4 stationary pauses, found {len(pauses)}")
        return 1
    print(
        f"[+] Detected {len(pauses)} stationary pause intervals "
        f"(duration > {PAUSE_MIN_SECONDS}s)"
    )

    point, ordered = crosshair(pauses)
    if point is None:
        print("[-] Diagonal lines are parallel; no intersection")
        return 1

    lat, lon = point
    for number, pause in enumerate(ordered, start=1):
        bearing_str = (
            f" | Bearing: {pause['course']:.1f}°"
            if pause["course"] is not None
            else ""
        )
        print(
            f"    - Pause {number}: ({pause['lat']:.6f}, {pause['lon']:.6f}) "
            f"| {pause['duration']:.0f}s{bearing_str}"
        )
    print(f"[+] Crosshair Intersection calculated at: ({lat:.6f}, {lon:.6f})")
    print(f"[+] Maps lookup: https://www.google.com/maps?q={lat:.6f},{lon:.6f}")
    print("[+] Target Cafe: The Foyer Café (525 W Monroe St, Chicago, IL 60661)")
    print("[FLAG] L3m0n{The_Foyer_Café}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
