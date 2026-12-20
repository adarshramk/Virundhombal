# Milestone 3 results

Times are local. Durations and preference penalties use seconds. These illustrative preferences provide no food safety guidance.

## A. Scheduling modes

### BALANCED

backward/Local-0, span 4200s, penalty 300s, lateness 0s.

- Cake/1 11:50 to 12:10, wait 3000s
- Biryani/1 12:10 to 12:35, wait 1500s
- Paneer gravy/1 12:35 to 12:50, wait 600s
- Chapati/1 12:50 to 13:00, wait 0s
- Cook-1 active 4200s, idle 0s, utilization 100.0%

### FASTEST

forward/Local-0, span 4200s, penalty 8400s, lateness 0s.

- Cake/1 11:00 to 11:20, wait 6000s
- Biryani/1 11:20 to 11:45, wait 4500s
- Paneer gravy/1 11:45 to 12:00, wait 3600s
- Chapati/1 12:00 to 12:10, wait 3000s
- Cook-1 active 4200s, idle 0s, utilization 100.0%

### FRESHNESS_FIRST

backward/Local-0, span 4200s, penalty 300s, lateness 0s.

- Cake/1 11:50 to 12:10, wait 3000s
- Biryani/1 12:10 to 12:35, wait 1500s
- Paneer gravy/1 12:35 to 12:50, wait 600s
- Chapati/1 12:50 to 13:00, wait 0s
- Cook-1 active 4200s, idle 0s, utilization 100.0%

### STABLE_RECOVERY

backward/Local-0, span 4200s, penalty 300s, lateness 0s.

- Cake/1 11:50 to 12:10, wait 3000s
- Biryani/1 12:10 to 12:35, wait 1500s
- Paneer gravy/1 12:35 to 12:50, wait 600s
- Chapati/1 12:50 to 13:00, wait 0s
- Cook-1 active 4200s, idle 0s, utilization 100.0%

### Evidence for balanced selection

- Cake/1 INTENTIONAL_WAIT Latest placement leaves 3000s before Cake.
- Cake/1 DEADLINE_PRIORITY Ready at 43800, deadline 46800, late by 0s.
- Cake/1 FRESHNESS_PREFERENCE Selected service 46800, wait 3000s, preference excess 0s.
- Biryani/1 COOK_UNAVAILABLE Cook-1 occupied by Cake/1 until 43800.
- Biryani/1 RESOURCE_CONFLICT Assignment starts at the previous release.
- Biryani/1 DEADLINE_PRIORITY Ready at 45300, deadline 46800, late by 0s.
- Biryani/1 FRESHNESS_PREFERENCE Selected service 46800, wait 1500s, preference excess 300s.
- Paneer gravy/1 COOK_UNAVAILABLE Cook-1 occupied by Biryani/1 until 45300.
- Paneer gravy/1 RESOURCE_CONFLICT Assignment starts at the previous release.
- Paneer gravy/1 DEADLINE_PRIORITY Ready at 46200, deadline 46800, late by 0s.
- Paneer gravy/1 FRESHNESS_PREFERENCE Selected service 46800, wait 600s, preference excess 0s.
- Chapati/1 COOK_UNAVAILABLE Cook-1 occupied by Paneer gravy/1 until 46200.
- Chapati/1 RESOURCE_CONFLICT Assignment starts at the previous release.
- Chapati/1 DEADLINE_PRIORITY Ready at 46800, deadline 46800, late by 0s.
- Chapati/1 FRESHNESS_PREFERENCE Selected service 46800, wait 0s, preference excess 0s.

## B. backward/Chain

Start 12:35, finish 12:55, target 12:55, slack 300s, reserve shortfall 0s.

## C. forward/Chain

Start 12:40, finish 13:00, target 12:55, slack 0s, reserve shortfall 300s.
backward/FCFS needs an earlier start for this resource order

## D. Legacy kitchen comparison

| Cooks | Burners | Minutes | Saved minutes | Delay seconds | Marginal gain in seconds | Possible limits |
|---|---|---|---|---|---|---|
| 1 | 1 | 85 | 0 | 0 | {'cook': 900, 'burner': 600} | ['cook'] |
| 1 | 2 | 75 | 10 | 0 | {'cook': 1500} | ['cook'] |
| 2 | 1 | 70 | 15 | 0 | {'burner': 1200} | ['burner'] |
| 2 | 2 | 50 | 35 | 0 | {} | [] |
| 3 | 3 | 45 | 40 | 0 | {} | [] |

## E. Independent continuation

BLOCKED. Started ['veg/1'] while both burners were offline.

## F. Unconfirmed activity

CONDITIONAL. ['a/1 release at 43501 requires confirmation']

## G. Early confirmation

Changed 0 pending tasks.

## H. Mandatory deadline

Selected lateness 0s, preference penalty 600s. Candidate pairs of lateness and penalty in seconds [(0, 600), (600, 0)].

## I. Separate courses

- main served at 13:00, wait 0s.
- sweet served at 13:15, wait 0s.
