import numpy as np

def cosine_similarity(a, b):
    a = np.array(a)
    b = np.array(b)
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

# quick test with tiny vectors
print(cosine_similarity([1, 0], [1, 0]))   # same direction -> 1.0
print(cosine_similarity([1, 0], [0, 1]))   # unrelated -> 0.0
print(cosine_similarity([1, 0], [-1, 0]))  # opposite -> -1.0