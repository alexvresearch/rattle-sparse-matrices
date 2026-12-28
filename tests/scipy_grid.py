"""Reference the stored ordering and five-point stencil in grid.rt."""
import numpy as np
from scipy.sparse import csr_array, diags, eye, kron

a = csr_array([[2., 0., -1.], [0., 0., 0.]])
b = csr_array([[3.], [-4.]])
product = kron(a, b, format="csr")
assert product.indptr.tolist() == [0, 2, 4, 4, 4]
assert product.indices.tolist() == [0, 2, 0, 2]
assert product.data.tolist() == [6., -3., -8., 4.]

x = diags([-1., 2., -1.], [-1, 0, 1], shape=(3, 3))
y = diags([-1., 2., -1.], [-1, 0, 1], shape=(2, 2))
stencil = kron(eye(2), x, format="csr") + kron(y, eye(3), format="csr")
result = stencil @ np.arange(1., 7.)
assert result.tolist() == [-2., -1., 4., 10., 8., 16.]
print(result)
