# Virundhombal · விருந்தோம்பல்

Your recipes. Your kitchen. Perfectly timed.

For WeMakeDevs × AWS Winter Hacks 2026, help families coordinate festive meals around real kitchen constraints. The product must work without Bedrock, external language models or paid AI services.

## Current scope

A local forward planner models recipe steps, ingredients, dependency graphs, active and passive attention, multiple cooks and equipment. It compares feasible schedules, considers workload balance and explains assignments.

## Product roadmap

- Families create personalized recipes and edit preloaded festive dishes, servings, ingredients, steps and dependencies. Store the personal cookbook locally in IndexedDB.
- Plan backwards from serving deadlines. Add freshness-aware scheduling, adaptive transition allowances with a configurable one-minute default and an adaptive overall meal buffer. Consider CP-SAT as an optional advanced optimizer.
- Run independent task timers with individual completion confirmation and no automatic global pause. Handle early completion with an optional break, delays, changing cook availability and dynamic equipment failure recovery.
- Reschedule remaining work while preserving completed tasks, minimizing disruption and balancing workload. Explain scheduling decisions and changes.
- Preserve the approved HTML reference identity across responsive desktop, tablet and mobile layouts. Include light and dark themes, configurable audio notifications and a separate accelerated demonstration mode.
- Add AWS serverless scheduling, hosting, monitoring and repeatable infrastructure as described in the architecture.
