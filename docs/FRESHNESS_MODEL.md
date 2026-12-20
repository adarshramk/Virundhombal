# Freshness preferences

These settings represent personal quality preferences. They provide no food safety guidance. The demonstration uses five minutes for Chapati, twenty for Biryani and Paneer gravy, and 120 for Cake. Families can change or disable every window.

A Preference keyed by recipe instance can specify serving, deadline, window, weight, rest and enabled. Deadline defaults to the course deadline, then the kitchen deadline. Serving defaults to that resolved deadline. A separate serving timestamp allows a later intended service while retaining an earlier required handoff. Set both when moving the mandatory deadline too.

- Finish is the last scheduled task finish for a dish.
- Waiting seconds = max(0, intended service − finish).
- Preference excess = max(0, waiting − window). Disabled or absent windows give zero.
- Weighted penalty = excess × nonnegative integer weight.
- Ready time = finish + mandatory rest.
- Lateness = max(0, ready − required deadline).
- Signed slack = required deadline − ready.
- Earliest service = max(ready, intended service).

The optimizer never serves a dish before its required rest ends. A rest requiring equipment should instead be an explicit passive task with dependencies and demand. Do not model the same rest twice. Dish-level rest is resource-free. A late dish has a separate lateness cost even if its preference penalty is zero.

One reserve is computed from the transition-adjusted legacy cooking duration using the configured tiers or override. Hold that recommendation constant across candidates. Backward completion target = earlier of intended service and required deadline − reserve − mandatory rest. No reserve is deducted from task durations. The per-dish shortfall objective sums missing reserve seconds across dishes. These are preference costs, not extra minutes added to the meal.

In the four-dish demonstration the two 70-minute preparations have different absolute finishes. Biryani finishes at 12:35 for 13:00 service under BALANCED. Its 25-minute wait exceeds the selected 20-minute window by five minutes. The other three dishes incur no excess.
