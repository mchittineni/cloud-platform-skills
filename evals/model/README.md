# Model-graded evals

These cases run a real model with [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals),
with and without the plugin, on five plain-words prompts taken from
[`../held-out.json`](../held-out.json). They answer the question the offline gate cannot: does a
real model load the right skill, and is its answer better with the skill than without it?

Each case has two graders:

- `skill-fired` (`tool_used` on `Skill`): did the model load the expected skill? In a two-arm run
  it is reported, not scored.
- `answer` (`llm`): does the answer meet the skill's key points? This is scored in both arms, so
  the delta between them is the skill's measured value.

## Run

They cost money and need credentials, so they never run on pull requests. Start the
**Model evals** workflow by hand (Actions, then Run workflow); it needs an `ANTHROPIC_API_KEY`
repository secret and stops at the `max_cost_usd` input (default 5 USD). Locally, with Claude Code
2.1.269 or later:

```bash
for dir in evals/model/*/; do
  plugin="$(basename "$dir")"   # cases are grouped by the plugin that holds the skill
  claude plugin eval "skills/$plugin" --eval-dir "$PWD/$dir" --ablation with-without \
    --trust-plugin --no-publish --model claude-sonnet-5-5 --judge-model claude-haiku-5-5 \
    --max-cost-usd 5 --json "results-$plugin.json"
done
```

## Record a run

Add a row to [`RESULTS.md`](RESULTS.md) with the date, Claude Code version, model, judge, and the
with-plugin score, without-plugin score and delta from each `aggregate-result.json`. Keep old rows:
the history shows whether description changes helped real routing.
