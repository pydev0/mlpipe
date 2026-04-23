import pytest

from mlpipe.exceptions import DAGValidationError
from mlpipe.sdk.decorators import pipeline, step
from mlpipe.sdk.pipeline import PipelineDefinition
from mlpipe.sdk.step import StepDefinition
from mlpipe.sdk.types import RetryPolicy


class TestStepDecorator:
    def test_basic_step(self):
        @step(name="load_data")
        def load(ctx):
            return "data"

        assert isinstance(load, StepDefinition)
        assert load.name == "load_data"
        assert load.dependencies == []
        assert load.cacheable is True

    def test_step_with_deps(self):
        @step(name="train", dependencies=["preprocess"], cacheable=False)
        def train(ctx, preprocess=None):
            pass

        assert train.dependencies == ["preprocess"]
        assert train.cacheable is False

    def test_step_with_retry(self):
        policy = RetryPolicy(max_attempts=5, base_delay=2.0)

        @step(name="flaky", retry=policy)
        def flaky(ctx):
            pass

        assert flaky.retry_policy.max_attempts == 5
        assert flaky.retry_policy.base_delay == 2.0

    def test_step_uses_func_name_as_default(self):
        @step()
        def my_step(ctx):
            pass

        assert my_step.name == "my_step"


class TestPipelineDecorator:
    def test_valid_pipeline(self):
        @step(name="a")
        def step_a(ctx):
            pass

        @step(name="b", dependencies=["a"])
        def step_b(ctx, a=None):
            pass

        @pipeline(name="test_pipe")
        def my_pipeline():
            return [step_a, step_b]

        assert isinstance(my_pipeline, PipelineDefinition)
        assert my_pipeline.name == "test_pipe"
        assert len(my_pipeline.steps) == 2

    def test_pipeline_with_cycle_fails(self):
        @step(name="x", dependencies=["y"])
        def step_x(ctx, y=None):
            pass

        @step(name="y", dependencies=["x"])
        def step_y(ctx, x=None):
            pass

        with pytest.raises(DAGValidationError, match="Cycle"):
            @pipeline(name="bad")
            def bad():
                return [step_x, step_y]

    def test_pipeline_version_hash_stable(self):
        @step(name="a")
        def s_a(ctx):
            pass

        @pipeline(name="p")
        def p1():
            return [s_a]

        hash1 = p1.version_hash()

        @step(name="a")
        def s_a2(ctx):
            pass

        @pipeline(name="p")
        def p2():
            return [s_a2]

        hash2 = p2.version_hash()
        assert hash1 == hash2
