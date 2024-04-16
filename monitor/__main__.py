from copy import deepcopy
import argparse, csv, json, sys, tempfile, shutil
from pathlib import Path
from .experiment import sweep
from .state import Monitor, calibrate, observations


def process(state, stream, output, checkpoint):
    # Spool until the chunk validates. Never emit a partial chunk on bad input.
    staged = deepcopy(state)
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as temp:
        for row in observations(stream):
            for event in staged.feed(*row):
                print(json.dumps(event), file=temp)
        staged.write(checkpoint)
        state.channels = staged.channels
        temp.seek(0)
        shutil.copyfileobj(temp, output)


def main():
    p = argparse.ArgumentParser()
    commands = p.add_subparsers(dest="action", required=True)
    f = commands.add_parser("learn")
    f.add_argument("checkpoint", type=Path)
    f.add_argument("--max-gap", type=int, default=5)
    f.add_argument("--floor", type=float, default=0.01)
    f.add_argument("--limit", type=float, default=5)
    f.add_argument("--slack", type=float, default=0.5)
    s = commands.add_parser("scan")
    s.add_argument("checkpoint", type=Path)
    s.add_argument("--save", type=Path, required=True)
    e = commands.add_parser("experiment")
    e.add_argument("--trials", type=int, default=500)
    e.add_argument("--shift", type=float, default=1)
    args = p.parse_args()
    try:
        if args.action == "learn":
            if args.checkpoint.exists():
                raise ValueError("choose a new checkpoint")
            calibrate(
                observations(sys.stdin),
                args.max_gap,
                args.floor,
                args.slack,
                args.limit,
            ).write(args.checkpoint)
        elif args.action == "scan":
            process(Monitor.read(args.checkpoint), sys.stdin, sys.stdout, args.save)
        else:
            for row in sweep(args.trials, args.shift):
                print(json.dumps(row))
    except (ValueError, csv.Error, OSError, ArithmeticError) as err:
        p.error(str(err))


if __name__ == "__main__":
    main()
