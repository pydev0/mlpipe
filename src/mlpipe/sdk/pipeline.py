from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

from mlpipe.exceptions import DAGValidationError
from mlpipe.sdk.step import StepDefinition


@dataclass
class PipelineDefinition:
    name: str
    steps: list[StepDefinition] = field(default_factory=list)

    def add_step(self, step: StepDefinition) -> None:
        if any(s.name == step.name for s in self.steps):
            raise DAGValidationError(f"Duplicate step name: '{step.name}'")
        self.steps.append(step)

    @property
    def dag_edges(self) -> dict[str, list[str]]:
        return {s.name: s.dependencies for s in self.steps}

    def validate(self) -> None:
        step_names = {s.name for s in self.steps}
        # Check all dependencies reference existing steps
        for s in self.steps:
            for dep in s.dependencies:
                if dep not in step_names:
                    raise DAGValidationError(
                        f"Step '{s.name}' depends on unknown step '{dep}'"
                    )
        # Check for cycles using DFS
        visited: set[str] = set()
        in_stack: set[str] = set()

        def _dfs(node: str) -> None:
            visited.add(node)
            in_stack.add(node)
            for dep_name in self.dag_edges.get(node, []):
                if dep_name in in_stack:
                    raise DAGValidationError(
                        f"Cycle detected involving step '{dep_name}'"
                    )
                if dep_name not in visited:
                    _dfs(dep_name)
            in_stack.discard(node)

        for s in self.steps:
            if s.name not in visited:
                _dfs(s.name)

    def version_hash(self) -> str:
        content = json.dumps(
            {
                "name": self.name,
                "steps": [s.to_dict() for s in self.steps],
            },
            sort_keys=True,
        )
        return hashlib.sha256(content.encode()).hexdigest()

    def to_registration_payload(self) -> dict:
        return {
            "name": self.name,
            "version_hash": self.version_hash(),
            "step_definitions": {s.name: s.to_dict() for s in self.steps},
            "dag_edges": self.dag_edges,
        }
