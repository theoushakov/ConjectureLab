from conjecturelab import BinaryMatrixSpace, search

result = search(BinaryMatrixSpace(3, 3, up_to_permutation=True),
                lambda a: a.matching_size() == a.rows,
                admissible=lambda a: a.rows == a.cols and min(*a.row_sums(), *a.col_sums()) > 0)
print(result.counterexample.to_dict() if result.counterexample else result.status)
