"""ML training pipeline example: ingest → preprocess → train → evaluate → register."""
import asyncio
import hashlib
import json
import random

from mlpipe.engine.executor import execute_pipeline
from mlpipe.sdk.decorators import pipeline, step
from mlpipe.sdk.types import RetryPolicy


@step(name="ingest")
def ingest(ctx):
    """Simulate data ingestion."""
    random.seed(42)
    X = [[random.gauss(0, 1) for _ in range(4)] for _ in range(500)]
    y = [1 if sum(row) > 0 else 0 for row in X]
    ctx.log_metric("samples", len(X))
    ctx.log_metric("features", 4)
    return {"X": X, "y": y}


@step(name="preprocess", dependencies=["ingest"])
def preprocess(ctx, ingest=None):
    """Normalize features (simple min-max)."""
    X = ingest["X"]
    n_features = len(X[0])
    mins = [min(row[i] for row in X) for i in range(n_features)]
    maxs = [max(row[i] for row in X) for i in range(n_features)]
    X_norm = [
        [(row[i] - mins[i]) / (maxs[i] - mins[i] + 1e-8) for i in range(n_features)]
        for row in X
    ]
    ctx.log_metric("min_feature_range", min(maxs[i] - mins[i] for i in range(n_features)))
    return {"X": X_norm, "y": ingest["y"]}


@step(name="train", dependencies=["preprocess"], cacheable=False)
def train(ctx, preprocess=None):
    """Simulate model training (simple threshold classifier)."""
    X, y = preprocess["X"], preprocess["y"]
    split = int(len(X) * 0.8)
    X_train, y_train = X[:split], y[:split]
    X_test, y_test = X[split:], y[split:]

    # "Train" a simple model: average feature values per class
    class0 = [row for row, label in zip(X_train, y_train) if label == 0]
    class1 = [row for row, label in zip(X_train, y_train) if label == 1]
    centroid0 = [sum(r[i] for r in class0) / len(class0) for i in range(4)]
    centroid1 = [sum(r[i] for r in class1) / len(class1) for i in range(4)]

    model = {"centroid0": centroid0, "centroid1": centroid1}
    model_bytes = json.dumps(model).encode()
    ctx.log_artifact("model.json", model_bytes)
    ctx.log_metric("train_samples", len(X_train))

    return {"model": model, "X_test": X_test, "y_test": y_test}


@step(name="evaluate", dependencies=["train"])
def evaluate(ctx, train=None):
    """Evaluate the model on test data."""
    model = train["model"]
    X_test, y_test = train["X_test"], train["y_test"]

    def predict(row):
        d0 = sum((a - b) ** 2 for a, b in zip(row, model["centroid0"]))
        d1 = sum((a - b) ** 2 for a, b in zip(row, model["centroid1"]))
        return 0 if d0 < d1 else 1

    preds = [predict(row) for row in X_test]
    accuracy = sum(p == t for p, t in zip(preds, y_test)) / len(y_test)

    ctx.log_metric("accuracy", round(accuracy, 4))
    ctx.log_metric("test_samples", len(y_test))

    report = {"accuracy": accuracy, "test_samples": len(y_test)}
    ctx.log_artifact("eval_report.json", json.dumps(report).encode())
    return report


@step(
    name="register",
    dependencies=["evaluate", "train"],
    retry=RetryPolicy(max_attempts=2, base_delay=0.1),
)
def register(ctx, evaluate=None, train=None):
    """Register model if accuracy meets threshold."""
    accuracy = evaluate["accuracy"]
    threshold = ctx.parameters.get("min_accuracy", 0.6)

    if accuracy >= threshold:
        model_hash = hashlib.sha256(json.dumps(train["model"]).encode()).hexdigest()[:12]
        ctx.log_metric("model_registered", 1)
        return {"registered": True, "model_version": model_hash}
    else:
        ctx.log_metric("model_registered", 0)
        return {"registered": False, "reason": f"accuracy {accuracy} < {threshold}"}


@pipeline(name="ml_training")
def ml_training_pipeline():
    return [ingest, preprocess, train, evaluate, register]


async def main():
    print("Running ML training pipeline...")
    report = await execute_pipeline(
        ml_training_pipeline,
        parameters={"min_accuracy": 0.6},
    )

    if report.success:
        print("\nPipeline completed!")
        for name, result in report.step_results.items():
            metrics_str = ", ".join(f"{k}={v}" for k, v in result.context.metrics.items())
            print(f"  {name}: {result.duration:.3f}s | {metrics_str}")

        reg = report.step_results["register"].output
        if reg["registered"]:
            print(f"\nModel registered: version={reg['model_version']}")
        else:
            print(f"\nModel NOT registered: {reg['reason']}")
    else:
        print(f"\nFailed at '{report.failed_step}': {report.error}")


if __name__ == "__main__":
    asyncio.run(main())
