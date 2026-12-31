"""Command-line interface for the static public-transit route engine."""

from argparse import ArgumentParser
from pathlib import Path
from zipfile import BadZipFile

from graph import components, dijkstra, fewest_hops, kosaraju
from transit import demonstration, disruption, load_gtfs


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--gtfs", type=Path, help="Local MTA regular GTFS ZIP")
    p.add_argument("--route", help="Optional route_id filter")
    p.add_argument("--service", help="Optional service_id filter")
    p.add_argument("--origin", help="GTFS stop_id, or A in demo")
    p.add_argument("--target", help="GTFS stop_id, or C in demo")
    p.add_argument(
        "--block", nargs="*", help="Stop IDs removed in disruption simulation"
    )
    p.add_argument("--list-stops", action="store_true", help="List up to 30 stop IDs")
    args = p.parse_args()
    if bool(args.origin) != bool(args.target):
        p.error("Specify both --origin and --target")
    if not args.gtfs and (args.route is not None or args.service is not None):
        p.error("--route and --service require --gtfs")
    if args.gtfs and args.block and not args.origin:
        p.error("--block requires a GTFS origin and target")
    try:
        if args.gtfs:
            dataset = load_gtfs(args.gtfs, route=args.route, service=args.service)
            print(
                f"Static GTFS: {args.gtfs.name}; trips loaded={dataset.trips_loaded}; "
                f"validation issues={dataset.invalid_segments}"
            )
        else:
            dataset = demonstration()
            print("Synthetic demonstration (not live MTA data)")
        g = dataset.graph
        print(
            f"Vertices={len(g.adj)}; directed edges={sum(1 for _ in g.edges())}; "
            f"weak components={len(components(g))}; SCCs={len(kosaraju(g))}"
        )
        if args.list_stops or (args.gtfs and not args.origin):
            for v in list(g.adj)[:30]:
                print(f"{v}: {dataset.names[v]}")
            if not args.origin:
                return
        origin, target = args.origin or "A", args.target or "C"
        # Only apply the built-in disruption to the default scenario.
        blocked = (
            args.block
            if args.block is not None
            else (["D"] if not args.gtfs and not args.origin else [])
        )
        impact = disruption(g, origin, target, blocked) if blocked else None
        print("Fewest hops:", fewest_hops(g, origin, target))
        print("Minimum estimated running seconds:", dijkstra(g, origin, target))
        if impact is not None:
            print("Disruption:", impact)
    except (ValueError, KeyError, OSError, BadZipFile) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
