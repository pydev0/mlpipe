"""Integration test for the executor running a real pipeline locally."""
import pytest

from mlpipe.engine.executor import execute_pipeline
from mlpipe.sdk.decorators import pipeline, step


@pytest.mark.asyncio
async def test_execute_simple_pipeline():
    @step(name="load")
    def load(ctx):
        ctx.log_metric("rows", 100)
        return {"data": [1, 2, 3]}

    @step(name="transform", dependencies=["load"])
    def transform(ctx, load=None):
        return {"data": [x * 2 for x in load["data"]]}

    @step(name="save", dependencies=["transform"])
    def save(ctx, transform=None):
        ctx.log_artifact("result.json", b'{"done": true}')
        return "saved"

    @pipeline(name="simple")
    def simple():
        return [load, transform, save]

    report = await execute_pipeline(simple, parameters={"env": "test"})
    assert report.success
    assert set(report.step_results.keys()) == {"load", "transform", "save"}
    assert report.step_results["save"].output == "saved"
    assert report.step_results["load"].context.metrics["rows"] == 100
    assert len(report.step_results["save"].context.artifacts) == 1


@pytest.mark.asyncio
async def test_execute_diamond_dag():
    @step(name="root")
    def root(ctx):
        return 10

    @step(name="left", dependencies=["root"])
    def left(ctx, root=None):
        return root + 1

    @step(name="right", dependencies=["root"])
    def right(ctx, root=None):
        return root + 2

    @step(name="merge", dependencies=["left", "right"])
    def merge(ctx, left=None, right=None):
        return left + right

    @pipeline(name="diamond")
    def diamond():
        return [root, left, right, merge]

    report = await execute_pipeline(diamond)
    assert report.success
    assert report.step_results["merge"].output == 23  # (10+1) + (10+2)
