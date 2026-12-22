# Technical references

These links lead to documentation owned by others. That documentation is not part of this repository, and the MIT License here does not cover it.

- Chapters 2–3 use the terminology in [Prometheus histograms](https://prometheus.io/docs/practices/histograms/) and [Grafana k6 open and closed models](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/open-vs-closed/). The deterministic arithmetic labs run directly in Python.
- Chapter 4 uses the distinction between trace sampling policies described by [OpenTelemetry](https://opentelemetry.io/docs/concepts/sampling/).
- Chapter 6 uses Python’s process CPU and performance-counter clocks. [Python time documentation](https://docs.python.org/3/library/time.html)
- Chapters 9, 12 and 22 distinguish Linux cgroup resource accounting and pressure signals. [Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) · [Linux PSI](https://docs.kernel.org/accounting/psi.html)
- Chapter 18 uses actual SQLite experiments and references PostgreSQL 18 for production plan interpretation. [SQLite query plans](https://www.sqlite.org/eqp.html) · [SQLite WAL](https://www.sqlite.org/wal.html) · [SQLite checkpoint results](https://www.sqlite.org/pragma.html#pragma_wal_checkpoint) · [PostgreSQL 18 EXPLAIN](https://www.postgresql.org/docs/18/sql-explain.html)
- Chapter 22 discusses the Kubernetes control plane separately from request service. [Horizontal Pod Autoscaler](https://v1-35.docs.kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)
- Chapter 23 distinguishes client streaming clocks and hardware timelines. [NVIDIA AIPerf metrics](https://docs.nvidia.com/aiperf/v0.7.0/reference/ai-perf-metrics-reference) · [Nsight Systems](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)
- Chapter 25’s matched-block lab uses sign exchangeability as an explicit null assumption. The synthetic data allow an exact enumeration of all 64 signs. The rollout decision still uses the deadline guardrail. [SciPy permutation test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html) · [Google SRE canarying](https://sre.google/workbook/canarying-releases/)
