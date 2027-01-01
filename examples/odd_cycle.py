from conjecturelab import GraphSpace, search

result = search(GraphSpace(5, connected=True, up_to_isomorphism=True),
                lambda g: g.chromatic_number() <= 2,
                admissible=lambda g: g.triangle_free())
print(result.counterexample.to_dict() if result.counterexample else result.status)
