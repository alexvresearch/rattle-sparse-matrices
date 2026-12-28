"""Compare the full-width DIA fixtures in operations.rt and dia.rt."""
import numpy as np
from scipy.sparse import dia_array

wide = dia_array(([[90., 91., 1., -0., 3.], [4., 5., 92., 93., 94.]], [2, -1]), shape=(3, 5))
tall = dia_array(([[1., -0., 3.], [99., 4., 5.]], [-2, 1]), shape=(5, 3))
assert wide.nnz == tall.nnz == 5
np.testing.assert_array_equal(wide.toarray(), tall.toarray().T)
assert (wide @ np.arange(1., 6.)).tolist() == [3., 4., 25.]
assert np.signbit(wide.data[0, 3])
try:
    dia_array((np.ones((3, 2)), [1, -1, 1]), shape=(3, 2))
except ValueError:
    pass
else:
    raise AssertionError("duplicate offsets accepted")

data = [[99., 1., 1., 1., 1.], [-1., -1., -1., -1., 99.]]
difference = dia_array((data, [1, 0]), shape=(4, 5))
assert difference.nnz == 8
slopes = difference @ np.array([2., 5., 8., 7., 9.])
assert slopes.tolist() == [3., 3., -1., 2.]
print(slopes)
