"""Simple pipeline example: load → transform → save."""
import asyncio
import json

from mlpipe.engine.executor import execute_pipeline
from mlpipe.sdk.decorators import pipeline, step
from mlpipe.sdk.types import RetryPolicy


@step(name="load_data")
def load_data(ctx):
    """Simulate loading data from a source."""
    data = [{"id": i, "value": i * 10} for i in range(100)]
    ctx.log_metric("rows_loaded", len(data))
    return data


@step(name="transform", dependencies=["load_data"])
def transform(ctx, load_data=None):
    """Filter and transform the data."""
    filtered = [row for row in load_data if row["value"] > 200]
    ctx.log_metric("rows_after_filter", len(filtered))
    return filtered


@step(
    name="save_results",
    dependencies=["transform"],
    retry=RetryPolicy(max_attempts=3, base_delay=0.5),
)
def save_results(ctx, transform=None):
    """Save the processed results."""
    output = json.dumps(transform, indent=2).encode()
    ctx.log_artifact("results.json", output, format="json")
    ctx.log_metric("output_size_bytes", len(output))
    return {"saved": True, "count": len(transform)}


@pipeline(name="simple_etl")
def simple_etl_pipeline():
    return [load_data, transform, save_results]


async def main():
    print("Running simple ETL pipeline...")
    report = await execute_pipeline(
        simple_etl_pipeline,
        parameters={"source": "demo"},
    )

    if report.success:
        print("\nPipeline completed successfully!")
        for name, result in report.step_results.items():
            print(f"  {name}: {result.duration:.3f}s (cache_hit={result.cache_hit})")
            if result.context.metrics:
                for k, v in result.context.metrics.items():
                    print(f"    metric: {k} = {v}")
    else:
        print(f"\nPipeline failed at step '{report.failed_step}': {report.error}")


if __name__ == "__main__":
    asyncio.run(main())
