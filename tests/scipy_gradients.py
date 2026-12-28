"""The same two multi-target updates as examples/gradients.rt."""
import numpy as np
from scipy.sparse import csr_array

features = csr_array([[1., 0., 2.], [0., 3., 0.], [1., 1., 0.]])
observed = np.array([[2., 5.], [4., 1.], [0., 3.]])
weights = np.array([[1., 2.], [1., 0.], [0., 1.]])
for _ in range(2):
    residuals = features @ weights - observed
    gradient = features.T @ residuals
    weights -= gradient / 16.
assert weights.ravel().tolist() == [0.86328125, 2.203125, 1.08984375, 0.3359375, 0.2265625, 1.203125]
print(weights)
