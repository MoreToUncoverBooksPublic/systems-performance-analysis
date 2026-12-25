# Systems Performance Analysis

Companion examples for **Systems Performance Analysis — Tracing Latency Across the Technology Stack** by Jagan, More to Uncover.

The book follows one slow tap in a photo backup app. The people and the app are invented. The methods, tools and local measurements are real. Each chapter lab uses its own made-up inputs, so its numbers can differ from the book’s. Compare the method and the units before you compare the results.

The companion includes 27 chapter labs, three additional live experiments, and the eight files used for the book’s original labs. The seven original Python scripts are in book-labs/ alongside the SQLite worksheet.

## Python and SQLite

Use **CPython 3.12 through 3.15** to reproduce the verified runs. The scripts use Python's standard library, including its bundled `sqlite3`. No pip packages are required. The code targets Python 3.10 or later. The December 2026 verification covered the exact versions below.

| CPython | Bundled SQLite | Verification on Windows 11 x64, before the December 22 update |
| --- | --- | --- |
| 3.12.14 | 3.53.1 | Full companion passed |
| 3.13.15 | 3.50.4 | Original verification environment and full rerun passed |
| 3.14.11 | 3.50.4 | Full companion passed |
| 3.15.3 | 3.53.4 | Full companion passed |

Each full run checked six regression tests, all 27 chapter labs in optimized mode, the restore runs with one and four workers, the CPU comparison, the WAL experiment, all seven original Python scripts, and the SQL worksheet through Python's SQLite module. Compare correctness checks and observed trends across versions. Timings, SQLite query plans and directory-sync results may vary.

The update of December 22, 2026 matched names and messages to the photo story and added the zero-clock warning to `run_cpu_compare.py`. No timed work changed. The same full run then passed on Linux with CPython 3.12.3 (SQLite 3.45.1) and CPython 3.13.18 (SQLite 3.55.0). It was not repeated on Windows.

The update of December 25, 2026 changed only the Chapter 15 lab. It reports whether the directory sync was skipped, unsupported, succeeded or failed. A failed sync, or a failed close of the directory, stops the lab before the readback, and the message names each error. Three tests with injected errors bring the count to nine. The same full run then passed on Linux with CPython 3.11.18 (SQLite 3.45.1), 3.12.3 (3.45.1), 3.13.18 (3.55.0) and 3.14.6 (3.53.1). It was not repeated on Windows.

Check which interpreter and SQLite build your shell is using:

    python --version
    python -c "import sqlite3; print(sqlite3.sqlite_version)"

If multiple versions are installed on Windows, select a specific one, for example `py -3.15 run_lab.py all`. On Linux or macOS, use `python3` if that is the command for your selected interpreter.

## Start with a chapter

From the repository root, run:

    python run_lab.py list
    python run_lab.py 3
    python run_lab.py all

On Windows, Python Launcher users can substitute py -3 for python. Each lab identifies its method and emits JSON. The label synthetic means that the inputs are made up. Synthetic labs, models and simulations have fixed teaching inputs. Measured nanoseconds, SQLite plan details and optional directory-sync results depend on your environment.

Open CHAPTERS.md for the chapter map, predicted observations and interpretation. The book explains the worked cases on paper. Use these examples to rerun the method and vary one condition at a time.

## Three live experiments

    python run_restore.py --workers 1
    python run_restore.py --workers 4
    python run_cpu_compare.py
    python run_wal.py

`run_restore.py` keeps its original name. It reads one small temporary file many times, as the workers in the book read photos, and adds the same delay to every read. It emits one record per intent. For each one, `queue_ns`, `read_stage_ns` and `verify_ns` add up to `admit_to_verified_ns`. The CPU experiment alternates the two lookup modes and validates every result. It times the lookup with both elapsed and process CPU clocks after building the index. The SQLite experiment compares a passive checkpoint while an old read snapshot is active and after it is released.

### Reading a short CPU sample

Check `zero_cpu_intervals` and `timing_warning` in the output of `run_cpu_compare.py` alongside the raw pairs. A timer can report zero CPU time even when a lookup takes work. Zero means too short to measure. If the median is zero, report it as below the clock’s resolution and leave out speedup ratios. Increase the query count in `capture()`, repeat all eight pairs, and keep the correctness checks and the new count.

## Original book programs

The original Python files accept one new output pathname. The book runs them from inside book-labs, for example:

    cd book-labs
    python measure_manifest.py my_run.json
    python measure_two_owners.py my-owners.json

From the repository root, put book-labs/ before the program name. Use a fresh output filename each time. Measurements in the book came from their recorded environments. A repeat lets you compare invariants, direction and causes on your system.

These eight files did not change for the photo story, so some names inside them are older. `measure_manifest.py` searches a list of 40,000 made-up names, which the book calls a photo list. In `measure_publication_boundary.py`, the folder policy releases nothing until every record has passed its check, and the individual policy releases each record at once.

The SQL worksheet runs in an in-memory SQLite database:

    sqlite3 :memory:

In the SQLite prompt:

    .read book-labs/ai_incident.sql

From inside book-labs, use `.read ai_incident.sql`, or run `sqlite3 :memory: < ai_incident.sql` in a shell with input redirection.

The chapter 27 lab also evaluates the relevant calculation using Python’s bundled SQLite. It requires no separately installed sqlite3 shell.

## Verify the examples

    python -m unittest discover -s tests
    python -O run_lab.py all

The fixture checks are active during optimized runs. You can read or download each file in GitHub’s file view.

Technical references for the experiments are listed in SOURCES.md.

## License

The project’s own code is available under the [MIT License](LICENSE), copyright 2026 More to Uncover.

The license does not cover the book *Systems Performance Analysis*, including its text, figures and cover. It gives no rights to the names or logos of the book, the series or More to Uncover. It also does not cover third-party material, such as the documentation linked in SOURCES.md, or Python and SQLite themselves. Those belong to their owners and have their own terms.
