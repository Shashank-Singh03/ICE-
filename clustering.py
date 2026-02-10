"""Clustering logic for grouping similar incidents."""
import numpy as np
from typing import Optional
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score


def cluster_by_category(tickets: list[dict]) -> dict[str, list[dict]]:
    """Group tickets by their category field."""
    clusters = {}
    for ticket in tickets:
        category = ticket.get("category", "unknown")
        if category not in clusters:
            clusters[category] = []
        clusters[category].append(ticket)
    return clusters


def cluster_by_embeddings(
    tickets: list[dict],
    embeddings: list[list[float]],
    n_clusters: Optional[int] = None
) -> list[list[int]]:
    """Cluster tickets using embeddings and K-Means."""
    if not embeddings or len(embeddings) < 2:
        return [[i for i in range(len(tickets))]]
    
    # Filter out None embeddings
    valid_indices = [i for i, e in enumerate(embeddings) if e is not None]
    valid_embeddings = [embeddings[i] for i in valid_indices]
    
    if len(valid_embeddings) < 2:
        return [[i for i in range(len(tickets))]]
    
    X = np.array(valid_embeddings)
    
    # Determine optimal number of clusters
    if n_clusters is None:
        n_clusters = min(6, max(2, len(valid_embeddings) // 20))
    
    n_clusters = min(n_clusters, len(valid_embeddings))
    
    try:
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = kmeans.fit_predict(X)
        
        # Group indices by cluster label
        cluster_groups = {}
        for idx, label in enumerate(labels):
            original_idx = valid_indices[idx]
            if label not in cluster_groups:
                cluster_groups[label] = []
            cluster_groups[label].append(original_idx)
        
        return list(cluster_groups.values())
    except Exception as e:
        print(f"Clustering error: {e}")
        return [[i for i in range(len(tickets))]]


def calculate_cluster_quality(embeddings: list[list[float]], labels: list[int]) -> float:
    """Calculate silhouette score for cluster quality."""
    if len(set(labels)) < 2:
        return 0.0
    
    valid_embeddings = [e for e in embeddings if e is not None]
    if len(valid_embeddings) < 2:
        return 0.0
    
    try:
        X = np.array(valid_embeddings)
        return float(silhouette_score(X, labels[:len(valid_embeddings)]))
    except Exception:
        return 0.0
