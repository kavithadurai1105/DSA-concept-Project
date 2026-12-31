"""Read GTFS files and build static transit stop-time connections."""

from __future__ import annotations

from collections import defaultdict
from csv import DictReader
from dataclasses import dataclass
from io import TextIOWrapper
from itertools import pairwise
from pathlib import Path
from zipfile import ZipFile

from graph import Graph, bfs, dijkstra

MTA_URL = "https://rrgtfsfeeds.s3.amazonaws.com/gtfs_subway.zip"


def service_seconds(value: str) -> int:
    """GTFS times can exceed 24 hours, unlike datetime.time."""
    pieces = value.split(":")
    if len(pieces) != 3 or not all(part.isdigit() for part in pieces):
        raise ValueError(f"invalid GTFS time: {value!r}")
    h, m, s = map(int, pieces)
    if m >= 60 or s >= 60:
        raise ValueError(f"invalid GTFS time: {value!r}")
    return h * 3600 + m * 60 + s


@dataclass(frozen=True)
class StopTime:
    stop: str
    sequence: int
    arrival: int
    departure: int


@dataclass
class Transit:
    graph: Graph
    names: dict[str, str]
    invalid_segments: int = 0
    trips_loaded: int = 0


def rows(archive: ZipFile, filename: str, required: set[str]):
    with (
        archive.open(filename) as raw,
        TextIOWrapper(raw, encoding="utf-8-sig", newline="") as txt,
    ):
        reader = DictReader(txt)
        if not required <= set(reader.fieldnames or []):
            raise ValueError(
                f"{filename} missing columns: {required - set(reader.fieldnames or [])}"
            )
        yield from reader


def load_gtfs(
    path: Path, *, route: str | None = None, service: str | None = None
) -> Transit:
    """Load all scheduled hop observations, retaining minimum weight per pair.

    Optional route/service ID selection permits tractable subsets. No waiting,
    time of day, service date, inferred reverse travel or transfer is assumed.
    """
    g = Graph()
    names: dict[str, str] = {}
    by_trip: dict[str, list[StopTime]] = defaultdict(list)
    problems = 0
    with ZipFile(path) as z:
        for row in rows(z, "stops.txt", {"stop_id", "stop_name"}):
            sid = row["stop_id"]
            if not sid or not sid.strip() or sid in names:
                raise ValueError(f"invalid or duplicate stop ID: {sid!r}")
            name = row["stop_name"]
            if not name or not name.strip():
                raise ValueError(f"missing stop name for {sid!r}")
            names[sid] = name
        selected: set[str] = set()
        seen_trips: set[str] = set()
        for row in rows(z, "trips.txt", {"trip_id", "route_id", "service_id"}):
            trip_id = row["trip_id"]
            if not all(
                row[key] and row[key].strip()
                for key in ("trip_id", "route_id", "service_id")
            ):
                raise ValueError(
                    "trips.txt contains a missing trip, route or service ID"
                )
            if trip_id in seen_trips:
                raise ValueError(f"duplicate trip ID: {trip_id!r}")
            seen_trips.add(trip_id)
            if (route is None or row["route_id"] == route) and (
                service is None or row["service_id"] == service
            ):
                selected.add(trip_id)
        if not selected:
            raise ValueError("no trips match route/service filter")
        bad_trip: set[str] = set()
        for row in rows(
            z,
            "stop_times.txt",
            {"trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time"},
        ):
            trip = row["trip_id"]
            if trip not in seen_trips:
                problems += 1
                continue
            if trip not in selected:
                continue
            try:
                if row["stop_id"] not in names:
                    raise ValueError("unknown stop")
                seq = int(row["stop_sequence"])
                arr, dep = (
                    service_seconds(row["arrival_time"]),
                    service_seconds(row["departure_time"]),
                )
                if seq < 0 or dep < arr:
                    raise ValueError("invalid stop record")
                by_trip[trip].append(StopTime(row["stop_id"], seq, arr, dep))
            except (ValueError, TypeError, AttributeError):
                problems += 1
                bad_trip.add(trip)
        loaded = 0
        # Distinguish missing stop-time records from intentionally excluded trips.
        problems += len(selected - by_trip.keys() - bad_trip)
        for trip, observations in by_trip.items():
            if trip in bad_trip:
                continue  # never join stops across a corrupt observation
            observations.sort(key=lambda x: x.sequence)
            if len(observations) < 2 or len({s.sequence for s in observations}) != len(
                observations
            ):
                problems += 1
                continue
            loaded += 1
            for s in observations:
                g.add_vertex(s.stop)
            for a, b in pairwise(observations):
                duration = b.arrival - a.departure
                if duration < 0:
                    problems += 1
                    continue
                g.add_edge(a.stop, b.stop, duration)
        if not loaded:
            raise ValueError("no usable trips remain after stop-time validation")
    return Transit(g, names, problems, loaded)


def demonstration() -> Transit:
    """Explicitly synthetic demonstration fixture, no claim of actual MTA data."""
    g = Graph()
    for u, v, duration in [
        ("A", "B", 120),
        ("B", "D", 120),
        ("D", "C", 60),
        ("A", "C", 480),
        ("D", "E", 60),
    ]:
        g.add_edge(u, v, duration)
    g.add_vertex("F")
    return Transit(g, {v: f"Station {v}" for v in g.adj})


def disruption(g: Graph, origin: str, target: str, blocked: list[str]) -> dict:
    g.require(origin, target, *blocked)
    if origin in blocked or target in blocked:
        raise ValueError("origin/target must remain available")
    reduced = g.without(blocked)
    before = set(bfs(g, origin))
    after = set(bfs(reduced, origin))
    return {
        "before": dijkstra(g, origin, target),
        "after": dijkstra(reduced, origin, target),
        "blocked": sorted(set(blocked)),
        "newly_unreachable": sorted(before - after - set(blocked)),
        "already_unreachable": sorted(set(g.adj) - before - set(blocked)),
    }
