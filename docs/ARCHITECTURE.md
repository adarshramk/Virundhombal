# Architecture

The local CLI in examples/demo.py builds fixtures and renders Markdown or JSON. All planning code is synchronous and in memory.

- models.py defines the dataclass contract. Recipe IDs identify instances. Each step references its owning recipe and local prerequisite IDs. Use distinct instance IDs for repeated recipes. The slash separates instance and local IDs.
- graph.py checks references, builds the DAG and computes chain lengths and workload bounds.
- scheduler.py coordinates candidate generation, validation and ranking. Call schedule with a nonempty recipe list and a KitchenConfiguration. Invalid inputs raise ValueError. A late but feasible plan returns warnings.
- validation.py imports only domain types and standard library helpers. It can check a supplied ScheduleResult without running the scheduler.

Times are integer seconds on a shared timeline. The demo counts from midnight. Unit utilization is occupied seconds divided by elapsed meal time. Treat input mappings as immutable during planning.

## Session and optimization services

contracts.py encodes v1 records. session.py applies logical events atomically. recovery.py evaluates revised plans against fixed actual work. buffers.py propagates per-cook handoffs and calculates the meal reserve. continuation.py exposes conditional forecast evidence and separately validated immediate actions during blockage.

optimization.py wraps the unchanged static scheduler with deadline and preference scoring, backward placement and bounded refinement. It reuses the original validator and checks calendars and handoffs separately. insights.py derives evidence from scheduled intervals and runs optional configuration comparisons. The application chooses between pre-cooking optimization and live event recovery. They share domain objects without sharing mutable planning state.

## HTTP integration

api/local_server.py and api/lambda_handler.py normalize requests into the same api/router.py. The router handles JSON, CORS, errors and response metadata. services/recipes.py loads bundled resources and validates custom inputs. services/planning.py calls the existing optimizer and checks accepted plans. services/sessions.py replays each client-owned snapshot using the session engine. The HTTP path supplies independently validated optimized rows directly to Session. Existing Python callers without accepted rows retain legacy behavior.

The planning snapshot contains recipe instances stripped of ingredients, preferences, mode, calendars, reserve and unit assignments. No live user state survives a request. Start validates constraints without optimizing a second time. Recovery ranks future work against recorded facts, dish deadlines, rest, freshness and availability. A client decision is revalidated against the replayed revision before commitment.

## Browser application

The frontend is a static HTML, CSS and ES module application. It consumes the shared JSON API over Fetch and stores personal data through IndexedDB. Timers derive from logical timestamps. The Python engine owns assignment, validation and recovery. See [frontend architecture](FRONTEND_ARCHITECTURE.md) for module responsibilities and [browser storage](BROWSER_STORAGE.md) for state ownership. The development server maps only explicitly listed browser assets and API routes. The Lambda adapter remains API-only.

## Future boundaries

A vanilla HTML, CSS and JavaScript client hosted on AWS Amplify will keep recipes in browser IndexedDB. A thin Amazon API Gateway HTTP API and AWS Lambda adapter will translate versioned JSON to domain objects and return validated plans. Keep network handling, persistence and CloudWatch monitoring outside the engine. Use AWS SAM for infrastructure in us-east-1. No cloud setup is required today.
