from mlpipe.sdk.context import StepContext


class TestStepContext:
    def test_log_artifact(self):
        ctx = StepContext(step_name="s", run_id="r1")
        ctx.log_artifact("model.pkl", b"data", version="1")
        assert len(ctx.artifacts) == 1
        assert ctx.artifacts[0].name == "model.pkl"
        assert ctx.artifacts[0].data == b"data"
        assert ctx.artifacts[0].metadata == {"version": "1"}

    def test_log_metric(self):
        ctx = StepContext(step_name="s", run_id="r1")
        ctx.log_metric("accuracy", 0.95)
        ctx.log_metric("loss", 0.05)
        assert ctx.metrics == {"accuracy": 0.95, "loss": 0.05}

    def test_artifacts_immutable_copy(self):
        ctx = StepContext(step_name="s", run_id="r1")
        ctx.log_artifact("a", b"x")
        arts = ctx.artifacts
        arts.clear()
        assert len(ctx.artifacts) == 1
