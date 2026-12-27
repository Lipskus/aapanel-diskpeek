# Audit follow-up for DiskPeek 0.21

The audit reviewed 0.20.0 (e1ae702). This release is an intermediate milestone. The remaining items below must be reviewed before a 1.0 decision.

## Shipped changes

- U01, F02, F10. The overview separates selected, standard and review-only estimates. Targets are informational. The standard action counts only additions that fit within the limit. The current standard IDs come from the backend.
- U02, U07, F01, F03, F06. Single first-scan form, observed scan state, explicit refresh without a DOM event argument, confirmed source changes and retained invalid edits.
- U03–05, U08, F04–05, F09. Area subtypes in new indexes, file and directory view context, backup series, direct site and Docker tabs, growth sorting, labelled sample limits and duplicate scope checks. Existing indexes require a fresh scan for subtype filters.
- S01–03, S05–06. Retired forced log rotation, new quarantine actions, build removal and size-based image attribution. Historical records remain accessible. Interrupted records show a read-only comparison. Interrupted plans are archived by ID. Cleanup permissions are separate from update mode.
- S04, S07, F07–08. Backup usage, manual retention guidance, identifying CSV consent and local event labels. The existing backend already rejected matching schedule times when both schedules were enabled. External alerts are outside this release.
- W01–02, W05. Forecast before index rotation, cached directory prefixes, free-space and budget checks. Forecasts use a previous full index as an estimate, not a reservation.
- A01–03, A06–07. Clean build comparison including UI, Chromium checks, repair of the stale Areas expectation, common request timeouts, execution status lookup after lost responses, explicit compiler and browser test dependencies.

## Evidence and limits

A local SQLite fixture with 1,000 directories returned 100 matches among 100,000 files in 0.097 seconds and 1,000 among 1,000,000 in 0.890 seconds. One query per size on this machine, including the result count and first page. These are indexed searches only, not filesystem scans or production guarantees.

## Still open

- A08. Disposable aaPanel VM with real authentication, installation, both update methods, uninstall and reinstall. No live server was modified during testing.
- W03–04. On-demand detail paging for large candidate sets and measurements for 1, 100 and 500 real operations. Repeat the two-scan test with large directory trees and long names.
- U03–04, U06, U09, F05, S07. Finish consolidation of inspectors and export flows, context retention across every view, exact totals for diagnostic samples and complete localization. Existing detailed English descriptions remain.
- A02–06. Replace remaining source-patching test fixtures with explicit adapters, remove remaining obsolete branches, and unify errors and recovery across every operation.
- Repeat scenarios A–J and validate comprehension with independent administrators.
