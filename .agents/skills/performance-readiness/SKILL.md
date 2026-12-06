---
name: performance-readiness
description: Measure application performance or assess whether a Rust component is justified for the agent platform.
---

# Performance readiness

Choose stable, explicit interfaces and portable data formats where they solve actual integration needs. Capture useful timings for retrieval, model calls, tool actions, and end-to-end requests without logging private content by default. Establish a reproducible baseline with representative workloads before selecting a performance target.

Profile first. Consider Rust only for a demonstrated bottleneck where a bounded experiment can compare latency, resource usage, reliability, and maintenance cost against the current implementation. A Python-to-Rust rewrite or shared SQLite file is not automatically a speedup or a safe concurrent design.
