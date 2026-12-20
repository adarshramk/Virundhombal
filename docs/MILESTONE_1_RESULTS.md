# Milestone 1 results

Scheduling fixtures only. These provide no cooking or food safety guidance. Times are local. Durations are minutes.

## A. Festive lunch

2 cooks, 2 burners, 11:00 to 13:00.

Vegetable Biryani, Paneer gravy, Payasam

| Strategy | Duration | Delay | Valid |
|---|---|---|---|
| FCFS | 50 | 0 | True |
| SPT | 50 | 0 | True |
| LPT | 70 | 0 | True |
| Chain | 50 | 0 | True |
| Main | 50 | 0 | True |
| Swap | 50 | 0 | True |

Sequential 115, best 50 (Chain), saved 65. Critical path 45, lower bound 45, gap 5. Makespan proven optimal by bound match = False.

| Task | Step | Requires | Start | End | Units |
|---|---|---|---|---|---|
| rice/A | Wash rice | - | 11:00 | 11:05 | Cook-1 |
| rice/C | Chop vegetables | - | 11:00 | 11:10 | Cook-2 |
| rice/B | Soak rice | rice/A | 11:05 | 11:25 | - |
| paneer/F | Chop onions | - | 11:05 | 11:15 | Cook-1 |
| rice/D | Prepare masala | rice/C | 11:10 | 11:25 | Cook-2, Burner-1 |
| paneer/G | Prepare gravy | paneer/F | 11:15 | 11:35 | Cook-1, Burner-2 |
| rice/E | Cook biryani | rice/B, rice/D | 11:25 | 11:45 | Burner-1 |
| sweet/H | Prepare payasam | - | 11:35 | 11:50 | Cook-2, Burner-2 |

## B. Two burners

0 cooks, 2 burners, 11:00 to 13:00.

Burner benchmark

| Strategy | Duration | Delay | Valid |
|---|---|---|---|
| FCFS | 35 | 0 | True |
| SPT | 35 | 0 | True |
| LPT | 35 | 0 | True |
| Chain | 35 | 0 | True |
| Main | 35 | 0 | True |
| Swap | 30 | 0 | True |

Sequential 60, best 30 (Swap), saved 30. Critical path 15, lower bound 30, gap 0. Makespan proven optimal by bound match = True.

| Task | Step | Requires | Start | End | Units |
|---|---|---|---|---|---|
| bench/4 | Job 4 | - | 11:00 | 11:10 | Burner-1 |
| bench/2 | Job 2 | - | 11:00 | 11:15 | Burner-2 |
| bench/3 | Job 3 | - | 11:10 | 11:20 | Burner-1 |
| bench/1 | Job 1 | - | 11:15 | 11:30 | Burner-2 |
| bench/5 | Job 5 | - | 11:20 | 11:30 | Burner-1 |

## C. Resource comparison

Same festive lunch and serving window as A.

| Cooks | Burners | Strategy | Duration | Bound | Gap | Delay | Valid |
|---|---|---|---|---|---|---|---|
| 1 | 1 | Chain | 85 | 75 | 10 | 0 | True |
| 1 | 2 | Chain | 75 | 75 | 0 | 0 | True |
| 2 | 1 | Swap | 70 | 70 | 0 | 0 | True |
| 2 | 2 | Chain | 50 | 45 | 5 | 0 | True |
| 3 | 3 | Chain | 45 | 45 | 0 | 0 | True |
