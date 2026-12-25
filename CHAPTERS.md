# Chapter lab index

The labs use their own inputs. Connection reuse saves 90 ms in the Chapter 19 lab and 80 ms in the book’s worked example.

Run python run_lab.py with the chapter number. Each row suggests a question to answer from the output and an invariant to check before changing the fixture.

| Chapter | What to try | What the result should establish |
| --- | --- | --- |
| 1. Defining request latency | Audit eight scheduled intents and a 200 ms deadline. | Four are proved timely. One unknown makes the supported range 50% to 62.5%. An unsent intent is still in the denominator. |
| 2. Latency distributions | Merge two exact observation populations with very different sizes. | The fleet p99 is 10 ms. The mean of the cohort p99s is 505 ms. A deadline inside a cumulative bucket has count bounds. |
| 3. Load testing | Compare a fixed arrival schedule and a completion-driven client through the same synthetic stall. | The open schedule preserves all twelve scheduled intents. The open run’s maximum arrival-to-finish delay is 66 ms, while its maximum service time is 6 ms. |
| 4. Distributed tracing | Reconstruct the dependency graph of the 420 ms photo from the book. | A 55 ms parallel lookup increases the sum of spans to 475 ms. The path through the queue, the read, the wait for the callback and the final check still takes 420 ms. |
| 5. CPU profiles | Compare inclusive and self samples before and after a change. | Decode rises from 30% to 40% of samples as its estimated CPU demand drops from 60 to 50 ms per result in the fixture. |
| 6. CPU counters | Divide both captures by their independently verified result counts. | Total cycles decrease while cycles per completed result rise. Use run_cpu_compare.py to measure an actual local paired experiment. |
| 7. Scheduling | Partition a waiter’s timeline into blocked and runnable intervals. | The example has 7 ms blocked and 4 ms runnable. The holder’s 4 ms scheduling delay lies inside the waiter’s blocked interval. |
| 8. Kernel probes | Compare a sampled probe and a full probe in paired synthetic runs. | The sampled probe stays within this example’s 5% overhead budget. A low overhead result in this fixture says nothing about another host. |
| 9. Process and cgroup memory | Account for two processes mapping the same pages. | Summed RSS is 440 MiB and summed PSS is 280 MiB. Cgroup headroom comes from the group’s own charge and limit. |
| 10. Memory leaks and fragmentation | Compare post-quiescence traced-live and resident samples. | Growing live allocations differ from flat live allocations with higher residency. A mapping or allocator capture can distinguish among the remaining causes. |
| 11. GC and retention | Intersect a pause with three request windows. | The overlap bounds are 10, 20 and 0 ms. A causal conclusion needs a dependency on the suspended work. |
| 12. Memory pressure | Convert matched PSI total deltas to percentages and admit three jobs against a byte budget. | The fixture yields 24% some pressure and 5% full pressure. The middle job fails the byte-budget check. |
| 13. NUMA and locality | Compare linear remote-access and replica-update costs. | The modeled crossover is 800 updates/s. A real result depends on measured placement and update behavior. |
| 14. Filesystem metadata | Separate serial metadata and data operations in two labeled sample traces. | Both read stages total 12 ms. Different metadata work explains the 44 versus 32 ms trace totals. |
| 15. Durability and writeback | Write and flush a disposable file, sync it, replace the name, then verify the bytes. | The steps have distinct timers. Directory sync is reported as skipped (not POSIX), unsupported, succeeded or failed; a failed sync or a failed close of the directory stops the lab and names each error number. Only a sync that succeeded has a duration. The verified read demonstrates visibility in this run, not survival after a crash. |
| 16. Block I/O | Choose queue depth from a synthetic result table and a 3 ms p99 bound. | Depth 16 is the highest verified rate satisfying the bound. Depth 32 raises headline throughput and misses the latency objective. |
| 17. Cloud storage | Convert IOPS at a stated size into a bandwidth limit, then reserve foreground capacity. | The instance is the limiting ceiling in the fixture. Recovery gets 40 MiB/s, and five attempts produce three successful logical operations. |
| 18. Database query plans | Compare SQLite plans around an ordered index with the same query and returned rows. | The ordered five-row answer stays equal. Run run_wal.py to compare checkpoint progress across a held and released snapshot. |
| 19. Network setup | Compare a cold and reused connection waterfall. | Reuse removes 90 ms of setup in the fixture. The response wait and body read are fixed. |
| 20. Receive queues | Difference cumulative counters over the same window. | Queue 0 accounts for most of the modeled drop increase. The socket overflow counter stays flat. |
| 21. Fan-out | Spend the same number of shard misses across parents in two different patterns. | Three missed shards can yield three failed parents or one, depending on correlation. |
| 22. Containers | Compare requested, ready and serving counts beside throttling. | The move to four requested replicas at 30 s precedes four serving at 75 s by 45 s. |
| 23. GPU pipelines | Schedule jobs across one copy engine and one compute engine. | Completion falls from 56 ms serially to 38 ms with overlap in the model. The first result still takes 14 ms. In the streaming comparison, output tokens/s rises from 900 to 1,100 while qualified requests/s falls from 8.8 to 7.3. |
| 24. Capacity and recovery | Calculate growth during reduced service, then use spare capacity to drain the backlog. | The queue adds 240 jobs and drains in 40 seconds while arrivals continue. |
| 25. Canary analysis | Compare matched blocks and a deadline guardrail. | Every paired latency change favors the candidate. The deadline-miss increase still produces a hold. |
| 26. Architecture trade-offs | Run a 2 × 2 comparison of cache and isolation effects. | The combined effect contains a 25 ms interaction. The two isolated effects alone give the wrong joint estimate. |
| 27. AI-assisted diagnosis | Execute two denominator choices over the companion SQLite worksheet. | Excluding expired intents suggests improvement. Counting all eligible intents shows the timely share falling from 95% to 92%. |

## Build on the photo investigation

Run run_restore.py twice, first with one worker and then with four. Compare the queue, read and verification fields for one intent in each run. Check that all scheduled intents appear once. Compare the same scope across runs before interpreting any percentile. This is a local queue exercise. It adds a delay to the read stage and uses a disposable file. The program keeps its original name, run_restore.py. In the book, the same steps bring a photo to a phone.

## When to use the original programs

| File under book-labs/ | Chapter | What it reproduces |
| --- | --- | --- |
| measure_manifest.py | 14 | Verified scan versus indexed lookup on 40,000 made-up names. The book calls such a list a photo list, and engineers call it a manifest |
| measure_resource_boundaries.py | 11, 14 | Retained allocations and individual-file versus packed reads |
| measure_two_owners.py | 11 | Release one payload’s two references in both orders |
| measure_publication_boundary.py | 14 | Releasing 128 records together (the program's folder policy) or one by one, including a corrupted final record |
| measure_index_work.py | 18 | SQLite read and update callback counts with ordered result and checksum controls |
| measure_diagnostic_workflows.py | 4, 7, 24 | Export selection, worker CPU clocks, profiler scope and shard placement. From CPython 3.12, cProfile uses hooks that cover the whole interpreter, so a profile started inside one worker can count one or two checksum calls. Do not read that count as a stable result |
| replay_storage_paths.py | 16 | Healthy, transition, degraded and restored logical storage paths |
| ai_incident.sql | 27 | Constructed incident worksheet for checking a release conclusion |
