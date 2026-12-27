# DiskPeek 0.22 audit follow-up

This builds on the [0.21 changes](audit-0.21.md). A Linux process waiting in locks_lock_inode_wait is evidence of a lock wait. Without the blocked file or a stack trace it does not identify a particular plugin. The observed aaPanel node downloads were distinct from the GitHub updater.

## Changes and reproducible checks

| Audit area | Evidence | Boundary |
|---|---|---|
| A, E, J · selection, backups and interrupted cleanup | wizard_test, stability18, release1415, lock22 and keyboard18 cover both approval levels, stop, draft, recovery and replay of per-step records | A running record without a result requires administrator review. Never retry a deletion automatically. |
| B, C, G · Docker, websites and comparisons | docker14_test, recognition16, history_test, services_test and compare_test. The shared image dialog carries the ID and observation time to the review flow. | Image attribution still requires supporting evidence. Refresh references before removal. |
| D, F, I · logs, files and categories | sample_test, audit21, areas_test and load22. The 301-archive sample displays 300 objects and counts 301 index matches. | Counts precede exclusions and grouping. Directory sizes overlap. |
| H · schedules | timer_test, updates, lock22 and about. Automatic checks have a separate timestamp. | Local events only. No off-host notification delivery. |
| W01–05 | pair22 uses 1,000 long directory names and 12,000 long file names in two scans. search22 checks 100,000 and 1,000,000 indexed records. pages22 simulates a 50,000-item endpoint. load22 checks deletion of 1, 100 and 500 disposable cache files. | Indexed queries and browser simulation are separate from physical scans. Export is deliberately exhaustive and can use more memory. |
| A02–07 | Shared engine, HTTP and wizard fixtures replace source splitting of test scripts. lock22 imports the engine directly. Build comparison covers packaged UI and permissions. | Some integration fixtures still adapt copied runtime source to a private tree. Further isolation and module separation are useful. |
| U04, U06, U09, S07 | Per-scan view context, shared image dialog, additional labels in all 17 dictionaries, export disclosure and ID isolation. | Some explanations, diagnostic errors and report text remain English. Export formats retain separate serializers. |

## Validation outside the fixture environment

A08 remains open. Use a disposable aaPanel server with a real administrator login. Record panel version, Python, cron service, plugin ownership and free space. Install 0.21 locally, retain an index and settings, then update via local ZIP and separately via the GitHub worker. Test a stalled connection, simultaneous tabs, a running scan and a second independent panel page. Check timer registration and the next automatic check. Verify uninstall removes only owned timers and reinstall retains private state. Repeat A–J with independent administrators and record comprehension and timings before considering 1.0.
