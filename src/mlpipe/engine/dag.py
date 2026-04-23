from __future__ import annotations

from collections import deque

from mlpipe.exceptions import DAGValidationError


def topological_sort(edges: dict[str, list[str]]) -> list[str]:
    """Kahn's algorithm. Returns steps in execution order."""
    in_degree: dict[str, int] = {node: 0 for node in edges}
    for deps in edges.values():
        for dep in deps:
            if dep not in in_degree:
                raise DAGValidationError(f"Unknown dependency: '{dep}'")
            in_degree[dep] = in_degree.get(dep, 0)

    # Recount properly
    in_degree = {node: 0 for node in edges}
    for node, deps in edges.items():
        for dep in deps:
            in_degree[node] += 1  # node depends on dep → node has higher in-degree

    # Wait, the edges dict is {node: [its dependencies]}, meaning node depends on deps.
    # For topological sort, we need the reverse: dep → node (dep must come before node).
    # in_degree[node] = number of deps node has.
    in_degree = {node: len(deps) for node, deps in edges.items()}

    queue: deque[str] = deque()
    for node, deg in in_degree.items():
        if deg == 0:
            queue.append(node)

    # Build reverse adjacency: dep → list of nodes that depend on it
    reverse: dict[str, list[str]] = {node: [] for node in edges}
    for node, deps in edges.items():
        for dep in deps:
            reverse[dep].append(node)

    result: list[str] = []
    while queue:
        node = queue.popleft()
        result.append(node)
        for dependent in reverse[node]:
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                queue.append(dependent)

    if len(result) != len(edges):
        raise DAGValidationError("Cycle detected in DAG")

    return result


def get_ready_steps(
    edges: dict[str, list[str]],
    completed: set[str],
    running: set[str],
) -> list[str]:
    """Return steps whose dependencies are all completed and aren't running yet."""
    ready = []
    for node, deps in edges.items():
        if node in completed or node in running:
            continue
        if all(dep in completed for dep in deps):
            ready.append(node)
    return ready
