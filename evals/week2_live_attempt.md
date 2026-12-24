# Week 2 live evaluation attempt

Date: November 22, 2026. Configured model: `openai/gpt-5-mini` through OpenRouter. The request kept the project’s no-data-collection and zero-data-retention routing requirements.

| Check | Observed result |
|---|---:|
| Evaluation questions | 15 |
| Cases with retrieved passages that attempted a model call | 13 |
| Requests that produced a model response | 0 |
| Unsupported questions withheld by retrieval before a model call | 2 |
| Unsupported questions whose model behavior could be scored | 0 |

A gateway probe confirmed OpenRouter returned HTTP 402, which indicates a credit or spending restriction. The key information request succeeded and indicated a free-tier account with an individual key limit that was not exhausted. A free Gemma 4 probe returned HTTP 404 because no endpoint matched the current data policy. No model accuracy, citation quality, or model abstention score is available from this attempt.

The [offline scorecard](week2_offline_baseline.md) remains the retrieval-only result. Once funded access is available, repeat the unchanged evaluation with `uv run python evals/week2.py --live` and score model abstentions separately from cases withheld before a model call.
