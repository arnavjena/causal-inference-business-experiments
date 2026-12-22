"""Command-line tools for independent two-group experiments."""

import argparse

from .analysis import compare, design


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    test = commands.add_parser("test", help="Compare large independent groups")
    test.add_argument(
        "--assigned", type=int, nargs=2, required=True, metavar=("USERS", "EVENTS")
    )
    test.add_argument(
        "--control", type=int, nargs=2, required=True, metavar=("USERS", "EVENTS")
    )
    plan = commands.add_parser(
        "plan", help="Plan a two-sided test with a 5 percent significance level"
    )
    plan.add_argument(
        "--baseline", type=float, required=True, help="Control events per 100,000"
    )
    plan.add_argument(
        "--extra", type=float, required=True, help="Minimum extra events per 100,000"
    )
    plan.add_argument(
        "--share", type=float, default=0.5, help="Assigned fraction, default 0.5"
    )
    plan.add_argument(
        "--power", type=float, default=0.8, help="Desired power, default 0.8"
    )
    args = parser.parse_args()
    try:
        if args.command == "test":
            out = compare(*args.assigned, *args.control)
            print(f"Assigned {out['rate1']:.4%} | Control {out['rate0']:.4%}")
            print(f"Difference per 100,000 = {out['difference'] * 1e5:+.1f}")
            print(f"95% interval = [{out['low'] * 1e5:.1f}, {out['high'] * 1e5:.1f}]")
            print(
                "Two-sided p < 0.0001"
                if out["p"] is None or out["p"] < 0.0001
                else f"Two-sided p = {out['p']:.4f}"
            )
        else:
            result = design(
                args.baseline / 1e5, args.extra / 1e5, args.share, args.power
            )
            print(f"Assigned {result['assigned']:,} | Control {result['control']:,}")
    except ValueError as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
