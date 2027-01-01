# Record for an evaluation

Publish the planned design before scoring. Use this checklist with the actual manifest and run output. Redact credentials and endpoint secrets.

- Name the exact repository commit, judge version, Python build and external timestamp of the commitment.
- Identify both entrants including provider, model snapshot, adapter, public prompt hash, tools, decoding settings, context truncation, caching, token limits, inference region and test dates. Explicitly record unknown settings.
- State the claim and the primary estimand. Use A points for direct competition and A minus B completion for registration assistance. Declare which is primary before evaluating.
- List tracks and groups, unique worlds per group, repeats, decision clock, call and spend limits, early stopping rule, and the predetermined handling of transport failures. Describe any prior exposure to the generator, public practice sets and opponents.
- For measured latency give machine, routing, warm-up, connector, queue conditions, and separate cold-start behavior. Keep clocks separate.
- Record completed and aborted runs, fault types, retries, token totals with metering coverage, cost and currency if known, invalid actions and timeouts. Retain every committed attempt, including failed attempts.
- Release the external digest, reveal, raw CSV, redacted metadata, score summaries and all required audit traces after the event. State the verification command and outcome. Protect private test files while other entrants are still playing.
- Report point share, completion difference, both completion rates, reliability, conditional Q, W/D/L, paired intervals, per-group sample sizes and results. Include limitations and example failures. Report exploratory analyses separately.

## Suggested comparative protocol for a new evaluation

Choose and freeze one candidate, the opponent and all settings. Start with a small public calibration to estimate variance and cost. For a confirmatory comparison choose the number of *worlds* from a precision target for the paired world differences. As an illustration, with independent worlds and a world-difference SD of 0.30, the normal approximation gives about 139 worlds for a 95% half-width of 0.05. Inflate for each separately reported track, use balanced strata and verify coverage empirically. The pilot's 25 worlds per group are a development choice.

A direct match supports a conclusion about that pair. For a broader claim, preregister a panel of opponents, freeze identical disjoint development and evaluation pools, cross over order and report the full pair matrix. A cyclic ordering is possible. Cluster at world level across pairs that reuse a board. The CLI estimates intervals for **one** matchup at a time. It does not provide simultaneous inference across a panel.

Use fresh sessions on every mirrored leg and repeat. Prefer at least three runs per seat to describe variable systems when affordable. Repetition estimates stochastic variation on a given world. The built-in policies are deterministic at a fixed clock, so repeating them adds no evidence. The public suite uses one run per seat.
