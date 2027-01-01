"""Reproducible built-in experiments."""
import argparse
import json
from . import GraphSpace, BinaryMatrixSpace, BallSpace, search, solve_balls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=["graphs", "matrices", "balls"])
    parser.add_argument("--size", type=int, default=None, help="vertices, matrix rows or children")
    parser.add_argument("--cols", type=int, default=3, help="matrix columns or colors")
    parser.add_argument("--budget", type=int, default=None)
    parser.add_argument("--labelled", action="store_true", help="disable symmetry reduction")
    args = parser.parse_args()
    if args.size is None:
        args.size = 5 if args.experiment == "graphs" else 3
    if args.size < 1 or args.cols < 1 or (args.budget is not None and args.budget < 0):
        parser.error("dimensions must be positive and budget nonnegative")
    symmetry = not args.labelled
    if args.experiment == "graphs":
        space = GraphSpace(args.size, connected=True, up_to_isomorphism=symmetry)
        conjecture = lambda g: g.chromatic_number() <= 2
        admissible = lambda g: g.triangle_free()
    elif args.experiment == "matrices":
        space = BinaryMatrixSpace(args.size, args.cols, up_to_permutation=symmetry)
        conjecture = lambda a: a.matching_size() == a.rows
        admissible = lambda a: a.rows == a.cols and min(*a.row_sums(), *a.col_sums()) > 0
        if args.size != args.cols:
            parser.error("matching experiment requires --size equal to --cols")
    else:
        space = BallSpace(args.size, args.cols, up_to_permutation=symmetry)
        conjecture = lambda a: solve_balls(a) is not None
        admissible = lambda _: True
    result = search(space, conjecture, admissible=admissible, max_objects=args.budget)
    print(json.dumps({
        "experiment": args.experiment, "size": args.size, "cols": args.cols,
        "symmetry_reduced": symmetry, "budget": args.budget,
        "status": result.status.value, "examined": result.examined,
        "checked": result.checked, "reduction_checks": result.reduction_checks,
        "original": result.original.to_dict() if result.original is not None else None,
        "counterexample": result.counterexample.to_dict() if result.counterexample is not None else None,
    }, indent=2))


if __name__ == "__main__":
    main()
