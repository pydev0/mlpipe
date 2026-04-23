import pytest

from mlpipe.engine.dag import get_ready_steps, topological_sort
from mlpipe.exceptions import DAGValidationError


class TestTopologicalSort:
    def test_linear_chain(self):
        edges = {"a": [], "b": ["a"], "c": ["b"]}
        result = topological_sort(edges)
        assert result == ["a", "b", "c"]

    def test_diamond(self):
        edges = {"a": [], "b": ["a"], "c": ["a"], "d": ["b", "c"]}
        result = topological_sort(edges)
        assert result.index("a") < result.index("b")
        assert result.index("a") < result.index("c")
        assert result.index("b") < result.index("d")
        assert result.index("c") < result.index("d")

    def test_single_node(self):
        assert topological_sort({"x": []}) == ["x"]

    def test_independent_nodes(self):
        edges = {"a": [], "b": [], "c": []}
        result = topological_sort(edges)
        assert set(result) == {"a", "b", "c"}

    def test_cycle_detection(self):
        edges = {"a": ["b"], "b": ["a"]}
        with pytest.raises(DAGValidationError, match="Cycle"):
            topological_sort(edges)

    def test_self_cycle(self):
        edges = {"a": ["a"]}
        with pytest.raises(DAGValidationError, match="Cycle"):
            topological_sort(edges)

    def test_unknown_dependency(self):
        edges = {"a": ["z"]}
        with pytest.raises(DAGValidationError, match="Unknown dependency"):
            topological_sort(edges)


class TestGetReadySteps:
    def test_initial_ready(self):
        edges = {"a": [], "b": ["a"], "c": ["a"]}
        assert get_ready_steps(edges, completed=set(), running=set()) == ["a"]

    def test_after_first_complete(self):
        edges = {"a": [], "b": ["a"], "c": ["a"]}
        ready = get_ready_steps(edges, completed={"a"}, running=set())
        assert set(ready) == {"b", "c"}

    def test_excludes_running(self):
        edges = {"a": [], "b": ["a"]}
        assert get_ready_steps(edges, completed={"a"}, running={"b"}) == []

    def test_all_completed(self):
        edges = {"a": [], "b": ["a"]}
        assert get_ready_steps(edges, completed={"a", "b"}, running=set()) == []
