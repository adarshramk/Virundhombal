# Milestone 2 results

Logical clock times. Buffer values and timers use seconds. Scheduling fixtures only.

## A. Burner failure, 10 min Payasam

Original plan

- paneer/1 12:30 to 12:55 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}
- rice/1 12:30 to 12:45 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}
- sweet/1 12:45 to 12:55 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}

12:45 EQUIPMENT_FAILED Burner-2. Completed ['rice/1']. Running ['paneer/1'].

- paneer/1 IN_PROGRESS, remaining 600, overdue 0

**together** from 12:55
to 13:05, serve 13:05. Recommended start 12:35. Reserve 0, consumed 0, remaining 0, delay 300.
- EQUIPMENT_FAILED at 45900. 1 future tasks changed.
- sweet/1 starts at 46500 instead of 45900 with {'Burner': ('Burner-1',), 'Cook': ('Cook-2',)}
- Payasam late by 300s
- Next pending activity in 600s.

**split** from 12:55
to 13:05, serve 13:00. Recommended start 12:35. Reserve 0, consumed 0, remaining 0, delay 300.
- EQUIPMENT_FAILED at 45900. 1 future tasks changed.
- sweet/1 starts at 46500 instead of 45900 with {'Burner': ('Burner-1',), 'Cook': ('Cook-2',)}
- Payasam late by 300s
- Next pending activity in 600s.

## A. Burner failure, 15 min Payasam

Original plan

- paneer/1 12:30 to 12:55 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}
- rice/1 12:30 to 12:45 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}
- sweet/1 12:45 to 13:00 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}

12:45 EQUIPMENT_FAILED Burner-2. Completed ['rice/1']. Running ['paneer/1'].

- paneer/1 IN_PROGRESS, remaining 600, overdue 0

**together** from 13:00
to 13:10, serve 13:10. Recommended start 12:30. Reserve 0, consumed 0, remaining 0, delay 600.
- EQUIPMENT_FAILED at 45900. 1 future tasks changed.
- sweet/1 starts at 46500 instead of 45900 with {'Burner': ('Burner-1',), 'Cook': ('Cook-2',)}
- Payasam late by 600s
- Next pending activity in 600s.

**split** from 13:00
to 13:10, serve 13:00. Recommended start 12:30. Reserve 0, consumed 0, remaining 0, delay 600.
- EQUIPMENT_FAILED at 45900. 1 future tasks changed.
- sweet/1 starts at 46500 instead of 45900 with {'Burner': ('Burner-1',), 'Cook': ('Cook-2',)}
- Payasam late by 600s
- Next pending activity in 600s.

## B. Early finish

Original plan

- p/0 10:00 to 10:10 {'Cook': ('Cook-1',)}
- p/1 10:10 to 10:30 {'Cook': ('Cook-1',)}
- p/2 10:30 to 10:45 {'Cook': ('Cook-1',)}

10:05 TASK_COMPLETED p/0. Completed ['p/0']. Running [].


**continue** from 10:45
to 10:40, serve 13:00. Recommended start 12:15. Reserve 0, consumed 0, remaining 0, delay 0.
- TASK_COMPLETED at 36300. 2 future tasks changed.
- p/1 starts at 36300 instead of 36600 with {'Cook': ('Cook-1',)}
- p/2 starts at 37500 instead of 37800 with {'Cook': ('Cook-1',)}

**Cook-1 original** from 10:45
to 10:45, serve 13:00. Recommended start 12:15. Reserve 0, consumed 0, remaining 0, delay 0.
- TASK_COMPLETED at 36300. 0 future tasks changed.
- Next pending activity in 300s.

**Cook-1 custom** from 10:45
to 10:48, serve 13:00. Recommended start 12:15. Reserve 0, consumed 0, remaining 0, delay 0.
- TASK_COMPLETED at 36300. 2 future tasks changed.
- p/1 starts at 36780 instead of 36600 with {'Cook': ('Cook-1',)}
- p/2 starts at 37980 instead of 37800 with {'Cook': ('Cook-1',)}
- Next pending activity in 480s.

## C. Independent timers at minute 5

Original plan

- b/1 12:00 to 12:12 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}
- a/1 12:00 to 12:05 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}

12:05 CLOCK . Completed []. Running ['b/1', 'a/1'].

- b/1 IN_PROGRESS, remaining 420, overdue 0
- a/1 AWAITING_CONFIRMATION, remaining 0, overdue 0

**forecast** from 12:12
to 12:12, serve 13:00. Recommended start 12:48. Reserve 0, consumed 0, remaining 0, delay 0.
- CLOCK at 43500. 0 future tasks changed.
- Unconfirmed releases are estimates only

## C. Independent timers at minute 7

Original plan

- b/1 12:00 to 12:12 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}
- a/1 12:00 to 12:05 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}

12:07 CLOCK . Completed []. Running ['b/1', 'a/1'].

- b/1 IN_PROGRESS, remaining 300, overdue 0
- a/1 AWAITING_CONFIRMATION, remaining 0, overdue 120

**forecast** from 12:12
to 12:12, serve 13:00. Recommended start 12:48. Reserve 0, consumed 0, remaining 0, delay 0.
- CLOCK at 43620. 0 future tasks changed.
- Unconfirmed releases are estimates only

## D. Simultaneous expiry

Original plan

- a/1 12:00 to 12:05 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}
- b/1 12:00 to 12:05 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}
- a/2 12:05 to 12:10 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}

12:05 TASK_STARTED a/2. Completed ['a/1']. Running ['b/1', 'a/2'].

- b/1 AWAITING_CONFIRMATION, remaining 0, overdue 0
- a/2 IN_PROGRESS, remaining 300, overdue 0

**forecast** from 12:10
to 12:10, serve 13:00. Recommended start 12:50. Reserve 0, consumed 0, remaining 0, delay 0.
- TASK_STARTED at 43500. 0 future tasks changed.
- Unconfirmed releases are estimates only

## E. Add 0 minutes

Original plan

- meal/1 12:00 to 12:50 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}

12:00 TASK_STARTED meal/1. Completed []. Running ['meal/1'].

- meal/1 IN_PROGRESS, remaining 3000, overdue 0

**forecast** from 12:50
to 12:50, serve 13:00. Recommended start 12:00. Reserve 600, consumed 0, remaining 600, delay 0.
- TASK_STARTED at 43200. 0 future tasks changed.

## E. Add 5 minutes

Original plan

- meal/1 12:00 to 12:50 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}

12:00 TASK_EXTENDED meal/1. Completed []. Running ['meal/1'].

- meal/1 IN_PROGRESS, remaining 3300, overdue 0

**forecast** from 12:50
to 12:55, serve 13:00. Recommended start 12:00. Reserve 600, consumed 300, remaining 300, delay 0.
- TASK_EXTENDED at 43200. 0 future tasks changed.
- meal/1 extended by 300s to 46500. Retains ('Burner-1',). Dependent tasks [].

## E. Add 10 minutes

Original plan

- meal/1 12:00 to 12:50 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}

12:00 TASK_EXTENDED meal/1. Completed []. Running ['meal/1'].

- meal/1 IN_PROGRESS, remaining 3900, overdue 0

**forecast** from 12:50
to 13:05, serve 13:05. Recommended start 12:00. Reserve 600, consumed 600, remaining 0, delay 300.
- TASK_EXTENDED at 43200. 0 future tasks changed.
- meal/1 extended by 600s to 47100. Retains ('Burner-1',). Dependent tasks [].
- Meal late by 300s

## F. Occupied burner

Original plan

- paneer/1 12:30 to 12:55 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}
- rice/1 12:30 to 12:45 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}
- sweet/1 12:45 to 12:55 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}

12:35 EQUIPMENT_FAILED Burner-1. Completed []. Running ['rice/1'].

- rice/1 IN_PROGRESS, remaining 600, overdue 0

**forecast** from 12:55
Blocked. wait for restoration, manual intervention, paneer/1 restart
- paneer/1 blocked by intervention
- paneer/1 interrupted after 300s. Explicit decision required.
- paneer/1 is non-interruptible. Manual review required before resuming.

## G. All burners unavailable

Original plan

- paneer/1 12:30 to 12:55 {'Burner': ('Burner-1',), 'Cook': ('Cook-1',)}
- rice/1 12:30 to 12:45 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}
- sweet/1 12:45 to 12:55 {'Burner': ('Burner-2',), 'Cook': ('Cook-2',)}

12:35 EQUIPMENT_FAILED Burner-2. Completed []. Running [].


**forecast** from 12:55
Blocked. wait for restoration, manual intervention, paneer/1 restart, rice/1 restart
- paneer/1 blocked by Burner, intervention
- rice/1 blocked by Burner, intervention
- sweet/1 blocked by Burner
- paneer/1 interrupted after 300s. Explicit decision required.
- paneer/1 is non-interruptible. Manual review required before resuming.
- rice/1 interrupted after 300s. Explicit decision required.
- rice/1 is non-interruptible. Manual review required before resuming.

## H. Reload and continue

Original plan

- p/0 10:00 to 10:10 {'Cook': ('Cook-1',)}
- p/1 10:10 to 10:30 {'Cook': ('Cook-1',)}
- p/2 10:30 to 10:45 {'Cook': ('Cook-1',)}

10:05 TASK_STARTED p/1. Completed ['p/0']. Running ['p/1'].

- p/1 IN_PROGRESS, remaining 1200, overdue 0

**forecast** from 10:40
to 10:40, serve 13:00. Recommended start 12:15. Reserve 0, consumed 0, remaining 0, delay 0.
- TASK_STARTED at 36300. 0 future tasks changed.
- Next pending activity in 1200s.
