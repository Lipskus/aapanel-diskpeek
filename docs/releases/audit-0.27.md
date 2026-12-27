# DiskPeek 0.27 review and verification

An independent reviewer used Chromium with isolated sample data at 390 and 1366 pixels on the 0.25 build. The following cases informed the combined 0.26 and 0.27 changes.

| Reproduce | Observed in 0.25 | Handling in 0.27 |
| --- | --- | --- |
| Open Overview with candidates and no selection | 0 B looked like a scan result | Potential savings and candidate count until a selection exists |
| Inspect an image with shared layers | 2 GiB and 4 GiB appeared without a clear distinction | Size and estimated recovery shown separately |
| Select an image and review the plan on a phone | Returned to the same image list | Expanded selection and visible plan check |
| Supply incomplete Docker stats | Vue exception left a blank view | Controlled error with retry, no action on missing reference data |
| Open Settings with an unavailable mount | Unsolicited path change prevented updates | Original path retained and marked unavailable |
| Open Files on a phone and filter to zero results | Size off screen, no direct reset | Size follows name, reset clears search and filters |
| View the first measurement or compare a single scan | Total usage displayed as change, retry loop | Dash before a second reading, new scan action for missing comparison |
| Enter the selection step on a phone | Sticky footer covered rows | Selection controls stay in the document flow |

## Safety checks

The 16 file categories are enumerated in tests/rules27.py. Seven standard categories are allowed. The remaining files, Docker images and journal retention require advanced review. The file matching tests cover positive and negative paths. Matching a name alone never authorizes removal. Execution checks identity, open files, permissions, protection, file-specific conditions and available storage. Docker checks ID, references, protected tags and digests before a non-forced removal. Journals use the configured retention period through journalctl. These checks reduce risk but do not make concurrent filesystem changes impossible.

The interruption fixture stops a scan and exits a cleanup worker after one disposable file has been removed but before its completion record. It checks status access during validation, recovery, rejection of replay and read-only browsing under simulated low space. The update tests simulate low free space, GitHub responses, a failed post-install check, recovery and a repeat check after success. The previous updater performs a real Linux directory exchange in a temporary directory.

## Limits

The 0.27 tests use local Linux fixtures. No production service, user backup or real container was modified. A production aaPanel installation, live GitHub transport, cron scheduling and integration with aaPanel's Python runtime still require verification. UI strings outside the translated catalog include some English technical details. The previous live panel report covered aaPanel 8.0.9 on Ubuntu 24.04 LTS with DiskPeek 0.22.

For a live check, record the installed version, scan history and update mode. Install the test ZIP through the third-party plugin installer. Reopen the plugin, verify the settings, run a full scan and review a plan without confirming removal. Verify that navigation in another aaPanel tab remains responsive during validation. An actual scheduled update requires a newer stable GitHub release.
