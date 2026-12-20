# Architecture

The local CLI in examples/demo.py builds fixtures and renders Markdown or JSON. All planning code is synchronous and in memory.

- models.py defines the dataclass contract. Recipe IDs identify instances. Each step references its owning recipe and local prerequisite IDs. Use distinct instance IDs for repeated recipes. The slash separates instance and local IDs.
- graph.py checks references, builds the DAG and computes chain lengths and workload bounds.
- scheduler.py coordinates candidate generation, validation and ranking. Call schedule with a nonempty recipe list and a KitchenConfiguration. Invalid inputs raise ValueError. A late but feasible plan returns warnings.
- validation.py imports only domain types and standard library helpers. It can check a supplied ScheduleResult without running the scheduler.

Times are integer seconds on a shared timeline. The demo counts from midnight. Unit utilization is occupied seconds divided by elapsed meal time. Treat input mappings as immutable during planning.

## Future boundaries

A vanilla HTML, CSS and JavaScript client hosted on AWS Amplify will keep recipes in browser IndexedDB. A thin Amazon API Gateway HTTP API and AWS Lambda adapter will translate versioned JSON to domain objects and return validated plans. Keep network handling, persistence and CloudWatch monitoring outside the engine. Use AWS SAM for infrastructure in us-east-1. No cloud setup is required today.
