"""Interactive-ready CLI for the static public-transit route engine."""
from argparse import ArgumentParser
from pathlib import Path
from graph import dijkstra, fewest_hops, components, kosaraju
from transit import demonstration, load_gtfs, disruption

def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--gtfs", type=Path, help="Local MTA regular GTFS ZIP")
    p.add_argument("--route", help="Optional route_id filter")
    p.add_argument("--service", help="Optional service_id filter")
    p.add_argument("--origin", help="GTFS stop_id, or A in demo")
    p.add_argument("--target", help="GTFS stop_id, or C in demo")
    p.add_argument("--block", nargs="*", help="Stop IDs removed in disruption simulation")
    p.add_argument("--list-stops", action="store_true", help="List up to 30 stop IDs")
    args = p.parse_args()
    if args.gtfs:
        dataset = load_gtfs(args.gtfs, route=args.route, service=args.service)
        print(f"Static GTFS: {args.gtfs.name}; trips loaded={dataset.trips_loaded}; "
              f"invalid records/segments={dataset.invalid_segments}")
    else:
        dataset = demonstration()
        print("Synthetic teaching scenario (not live MTA data)")
    g = dataset.graph
    print(f"Vertices={len(g.adj)}; directed edges={sum(1 for _ in g.edges())}; "
          f"weak components={len(components(g))}; SCCs={len(kosaraju(g))}")
    if args.list_stops or (args.gtfs and not (args.origin and args.target)):
        for v in list(g.adj)[:30]:
            print(f"{v}: {dataset.names[v]}")
        if not (args.origin and args.target):
            return
    if not args.gtfs and bool(args.origin) != bool(args.target):
        p.error("Specify both --origin and --target")
    origin, target = args.origin or "A", args.target or "C"
    print("Fewest hops:", fewest_hops(g, origin, target))
    print("Minimum estimated running seconds:", dijkstra(g, origin, target))
    blocked = args.block if args.block is not None else ([] if args.gtfs else ["D"])
    if blocked:
        print("Disruption:", disruption(g, origin, target, blocked))

if __name__ == "__main__":
    main()
