# RC1 review and test scope

An independent reviewer inspected the 0.29 baseline, covering UI, runtime, update handling and packaging. The reviewer exercised English, German and Arabic at mobile and desktop widths. The implementation team verified the RC fixes separately.

| Finding | RC1 change | Regression coverage |
| --- | --- | --- |
| Stable-only version parsing rejected an installed RC | Parse installed RC revisions and keep stable-only remote checks | updates.py, upgrade27.py, update16.py |
| Tiny map tiles clipped values | Combine the tail, fit content to rendered size, expose the complete list | home_rc.py |
| Scan errors hard to locate | Announce errors inside the active dialog | home_rc.py |
| English scan dialog and partially translated overview | Expand catalogs and check key coverage across all locales | locales.py |
| Formatted counts could become NaN | Format raw counts once | home_rc.py |
| Partial results could be confused with the last completed scan | Localize last full scan and partial coverage notices | pages22.py, locales.py |
| SQLite validation held the shared API lock | Use a separate diagnostic lock and recheck identity under a short lock before isolation | lock22.py |

The zero-recovery fixture supplies eleven categories and a failed scan request. It exercises 390, 940 and 1366 pixel viewports and confirms that every category is accessible. Upgrade fixtures simulate transport and a future stable ZIP. They do not predict whether aaPanel will accept a particular version string or whether an administrator’s cron service runs.

The 17 catalogs have matching keys. This check cannot judge translation quality or cover English text outside the catalogs. Reports, technical diagnostics and some advanced prompts still need localization review. Live import, real Docker and journal operations, panel responsiveness during large index checks and unattended upgrades remain field tests. See [release checks](../development.md#release-checks).
