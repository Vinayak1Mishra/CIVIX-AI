"""DBSCAN clustering on the surface of the Earth (Ester et al., 1996)."""
import numpy as np


def dbscan_haversine(coords_rad: np.ndarray, eps: float, min_samples: int) -> np.ndarray:
    """
    Cluster number of each point, or -1 for noise. `coords_rad` holds latitude and longitude in
    radians and `eps` is the neighbour distance in radians. Same labels as
    sklearn.cluster.DBSCAN(metric="haversine"); tests/backend/test_vercel_ready.py compares the two.
    """
    n = len(coords_rad)
    lat, lon = coords_rad[:, 0], coords_rad[:, 1]
    labels = np.full(n, -1)

    def near(i):
        a = np.sin((lat - lat[i]) / 2) ** 2 + np.cos(lat) * np.cos(lat[i]) * np.sin((lon - lon[i]) / 2) ** 2
        return np.flatnonzero(2 * np.arcsin(np.sqrt(np.clip(a, 0, 1))) <= eps)

    neighbours = [near(i) for i in range(n)]
    core = np.array([len(x) >= min_samples for x in neighbours], dtype=bool)
    cluster = 0
    for start in range(n):
        if labels[start] != -1 or not core[start]:
            continue
        labels[start] = cluster
        stack = [start]
        while stack:
            for j in neighbours[stack.pop()]:
                if labels[j] == -1:
                    labels[j] = cluster
                    if core[j]:
                        stack.append(j)
        cluster += 1
    return labels
