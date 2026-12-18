
import networkx as nx
import osmnx as ox
import math

from collections import deque
from functools import lru_cache


@lru_cache(maxsize=4)
def build_road_graph(city):
    """
    Download and cache the drivable road network.
    """

    graph = ox.graph.graph_from_place(
        f"{city}, Pakistan",
        network_type="drive",
        simplify=True
    )

    graph = ox.distance.add_edge_lengths(graph)

    return graph


def find_nearest_node(graph, latitude, longitude):
    """
    Find the nearest road-network node.
    """

    return ox.distance.nearest_nodes(
        graph,
        X=longitude,
        Y=latitude
    )


def get_edge_distance(graph, u, v):
    """
    Get the shortest available edge length
    between two connected nodes.
    """

    edges = graph.get_edge_data(u, v)

    if not edges:
        raise ValueError("Road connection not found.")

    return min(
        data.get("length", 0)
        for data in edges.values()
    )


def haversine_distance(graph, node1, node2):
    """
    Calculate straight-line distance in meters.
    """

    lat1 = math.radians(graph.nodes[node1]["y"])
    lon1 = math.radians(graph.nodes[node1]["x"])

    lat2 = math.radians(graph.nodes[node2]["y"])
    lon2 = math.radians(graph.nodes[node2]["x"])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 6371000 * 2 * math.asin(
        math.sqrt(min(1, a))
    )


def bfs_search(graph, start, goal):
    """
    Breadth-First Search.
    Finds a path with minimum number of edges.
    """

    queue = deque([[start]])
    visited = {start}

    while queue:

        path = queue.popleft()
        current = path[-1]

        if current == goal:
            return path

        for neighbor in graph.neighbors(current):

            if neighbor not in visited:

                visited.add(neighbor)
                queue.append(path + [neighbor])

    return None


def dfs_search(graph, start, goal):
    """
    Depth-First Search.
    Explores one branch before backtracking.
    """

    stack = [[start]]
    visited = set()

    while stack:

        path = stack.pop()
        current = path[-1]

        if current == goal:
            return path

        if current in visited:
            continue

        visited.add(current)

        for neighbor in graph.neighbors(current):

            if neighbor not in visited:
                stack.append(path + [neighbor])

    return None


def astar_search(graph, start, goal):
    """
    A* Search using road distance and
    Haversine straight-line heuristic.
    """

    def heuristic(node, target):
        return haversine_distance(
            graph,
            node,
            target
        )

    return nx.astar_path(
        graph,
        start,
        goal,
        heuristic=heuristic,
        weight="length"
    )


def calculate_route(graph, start, goal, algorithm):
    """
    Run the selected search algorithm
    and calculate total road distance.
    """

    algorithm = algorithm.lower()

    if algorithm == "bfs":

        path = bfs_search(
            graph, start, goal
        )

    elif algorithm == "dfs":

        path = dfs_search(
            graph, start, goal
        )

    elif algorithm == "astar":

        path = astar_search(
            graph, start, goal
        )

    else:

        raise ValueError(
            "Unsupported search algorithm."
        )

    if not path:
        return None

    coordinates = [
        [
            graph.nodes[node]["y"],
            graph.nodes[node]["x"]
        ]
        for node in path
    ]

    total_distance = sum(
        get_edge_distance(graph, u, v)
        for u, v in zip(path[:-1], path[1:])
    )

    return {
        "algorithm": algorithm.upper(),
        "path": coordinates,
        "total_distance_meters": round(
            total_distance, 2
        ),
        "nodes_visited_in_path": len(path)
    }
