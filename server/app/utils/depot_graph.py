"""
Depot graph for shortest-path calculations between bays / tracks.
Uses BFS on an adjacency list representation.
"""

from collections import deque
from typing import Dict, List, Tuple


class DepotGraph:
    def __init__(self, connections: Dict[str, List[str]]):
        self.adj: Dict[str, List[str]] = connections

    def shortest_path(self, src: str, dst: str) -> Tuple[int, List[str]]:
        """Return (distance, path) using BFS. Distance = number of edges."""
        if src == dst:
            return 0, [src]

        visited = {src}
        queue = deque([(src, [src])])

        while queue:
            node, path = queue.popleft()
            for neighbour in self.adj.get(node, []):
                if neighbour == dst:
                    return len(path), path + [neighbour]
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append((neighbour, path + [neighbour]))

        # No path found
        return float("inf"), []

    def all_distances_from(self, src: str) -> Dict[str, int]:
        """BFS distances from *src* to every reachable node."""
        dist = {src: 0}
        queue = deque([src])
        while queue:
            node = queue.popleft()
            for nb in self.adj.get(node, []):
                if nb not in dist:
                    dist[nb] = dist[node] + 1
                    queue.append(nb)
        return dist
