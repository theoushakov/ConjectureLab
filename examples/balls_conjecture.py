"""Exact finite experiment for the disjoint-swaps conjecture."""
from conjecturelab import BallDistribution, BallSpace, search, solve_balls

a = BallDistribution(((3, 0, 0), (0, 3, 0), (0, 0, 3)))
witness = solve_balls(a)
assert witness is not None and witness.verify(a)
print("Example:", a.to_dict(), "witness:", witness.to_dict())
result = search(BallSpace(3, 3, up_to_permutation=True),
                lambda instance: solve_balls(instance) is not None)
print(result)
