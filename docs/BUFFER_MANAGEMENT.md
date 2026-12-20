# Buffer management

A transition is an estimated gap between successive assignments of the same cook. The default is 60 seconds. The initial plan retains the static scheduling order and propagates each cook's next availability. The next start is the maximum of prior resource releases, dependency completion and its scheduled floor. Two cooks transitioning together therefore consume one wall-clock interval. Passive waits retain equipment without scheduling human handoffs. Task duration stays unchanged. Confirming completion releases the cook immediately. An accelerated forecast can reclaim unused allowance.

The initial transition-adjusted makespan determines the recommended reserve. Keep this target fixed during recovery so a delay crossing a threshold does not inflate the original budget.

| Adjusted minutes | Reserve minutes |
|---|---|
| Under 30 | 5 |
| 30 to under 60 | 10 |
| 60 to under 120 | 15 |
| 120 or more | 20 |

BufferConfig accepts four custom tier values in seconds, a manual override and an enabled flag for meal reserve. BufferConfig(0, False) disables both policies for regression fixtures. Static Milestone 1 scheduling is unchanged.

- Recommended start = deadline − adjusted duration − recommended reserve.
- Predicted completion = maximum forecast finish.
- Signed slack = deadline − predicted completion.
- Remaining reserve = min(recommended reserve, max(0, slack)).
- Consumed reserve = recommended reserve − remaining reserve.
- Uncovered delay = max(0, −slack).

Starting late reduces available reserve immediately. Spare time above the reserve remains visible as slack. The reserve is never added to cooking time. A 50-minute meal ending at 12:50 for 13:00 service has 600 seconds available. A five-minute delay leaves 300 seconds. Another ten minutes leaves zero and produces 300 seconds of uncovered delay. The recommendation is arithmetic reverse planning, without a backwards task optimizer.
