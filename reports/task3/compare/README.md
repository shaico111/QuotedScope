# Generator comparison — blind naturalness rating (task 3, round 3)

30 customer messages: 10 from each of three generators, all produced from the same specs with the same, fixed prompt.
The generators are hidden and the order is shuffled (a different order for each of you).

For each message, write one value in `natural`:
- `ok`: a real bank customer could plausibly send exactly this.
- `not ok`: contradictory, odd, padded, or nothing a customer would send.

`notes` is optional (one short reason helps). **Do not** label intents or states. About 10 minutes.

These messages are deliberately **not** pre-filtered by Claude, because this sheet compares the generators. Claude's
own verdicts are stored separately (`data/generated/`, local) and are compared with yours afterwards to check that
Claude's pre-review matches your judgment. When you are done, commit your file and tell Claude.

> **Note (2026-12-06):** this sheet measures naturalness only, on already-filtered messages, so it does not decide the generator. Filling it in is optional; it calibrates Claude's judgment. See `../generator_comparison_reanalysis.md` §5.

> **SUPERSEDED (2026-12-06):** not needed; the eligibility pilot replaced this rating.
