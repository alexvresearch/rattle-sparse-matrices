"""Check the rectangular offsets and the path Laplacian in differences.rt."""
import numpy as np
from scipy.sparse import diags

wide = diags([1.0, -0.0, 4.0], 2, shape=(3, 5))
tall = diags([1.0, -0.0, 4.0], -2, shape=(5, 3))
np.testing.assert_array_equal(wide.toarray(), tall.T.toarray())
assert wide.diagonal(2).tolist() == [1.0, 0.0, 4.0]
assert diags([7.0], 2, shape=(4, 3)).tocsr()[0, 2] == 7.0

for offset in (-(2**63), 2**63 - 1):
    try:
        diags([1.0], offset, shape=(3, 5))
    except (ValueError, OverflowError):
        print("Rejected offset", offset)
    else:
        raise AssertionError(offset)

difference = diags([-np.ones(4), np.ones(4)], [0, 1], shape=(4, 5))
slopes = difference @ np.array([2., 5., 8., 7., 9.])
assert slopes.tolist() == [3., 3., -1., 2.]
laplacian = difference.T @ slopes
assert laplacian.tolist() == [-3., 0., 4., -3., 2.]
print(laplacian)
