# Scaling

Measure before moving to the next row.

| Data per run | Tool |
| --- | --- |
| Fits comfortably in memory, row logic | Generators, Pydantic |
| Up to memory size, columnar operations | Polars or DuckDB |
| Larger than memory, one machine | DuckDB or Polars lazy/streaming, chunked files |
| Already in a warehouse | SQL there; Python only coordinates |
| Beyond one machine | Spark or a managed equivalent |

- Pydantic per row is slow for millions of rows: validate columns with a DataFrame schema (Pandera or Polars checks).
- CPU-bound row logic: `ProcessPoolExecutor` by partition. Waiting on APIs: `asyncio` with a concurrency limit.
- Store intermediate data as Parquet, not CSV or pickle.

## Machine learning

- Same shape: features → train → evaluate → register. Each is a step with versioned inputs.
- Share feature code between training and inference; duplicated logic causes skew.
- Split data by time or entity before computing statistics, to avoid leakage.
- Promote a model only if it passes a fixed evaluation; record data, code and parameters with it.
- Online inference is a service, not a pipeline.

## LLM steps

- Fixed sequence of prompts: a pipeline. The model choosing the next step: an agent.
- Validate each output against a schema; treat invalid output as a rejected record.
- Cache by content, prompt version and model; use batch APIs when latency does not matter.
- Set a budget per run and evaluate on a labelled sample before changing prompt or model.
