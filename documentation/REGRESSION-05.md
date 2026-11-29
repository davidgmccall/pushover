# Phase 5 — Rate limits and duplicate handling

Add local calendar month and hour period markers, preserving legacy counter keys. Legacy files with matching keys retain counters on first use because their original dates cannot be determined. Reset consecutive duplicates on changed messages and hour rollover; persist threshold before exit 255. Reset hourly over-limit counter on rollover. Update all shared-state writers together. Atomic writes and concurrency remain Phase 6 work; token-bearing filenames remain Phase 7 work.

README updated from supplied original for phases 2–5. Verified Python 3.13.5: 27 tests, 187 statements, 66 branches, no misses or partial branches. Tests use mocked HTTPS and socket guards. Python 3.14 local verification pending.
