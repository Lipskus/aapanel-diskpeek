<p align="center"><img src="diskpeek/icon.png" width="72" alt="DiskPeek"></p>
<h1 align="center">DiskPeek for aaPanel</h1>
<p align="center">Find what fills your server, inspect individual files and Docker images, and review every cleanup action before it runs.</p>
<p align="center">
  <strong><a href="https://github.com/Lipskus/aapanel-diskpeek/releases/latest/download/diskpeek.zip">Download the latest stable DiskPeek</a></strong> ·
  <a href="#install-or-update">Installation</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="https://buycoffee.to/lipskus">☕ Buy me a coffee</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/overview-dark.png">
  <img src="docs/images/overview-light.png" width="100%" alt="DiskPeek overview showing potential savings, current disk usage and changes since the previous scan">
</picture>

<p align="center"><sub>Demo server · <a href="docs/images/overview-light.png">Light theme</a> · <a href="docs/images/overview-dark.png">Dark theme</a></sub></p>

## Compatibility

**Tested with aaPanel 8.0.x** on Ubuntu 24.04 LTS. The reported panel version was 8.0.9. Live use was confirmed for DiskPeek 0.22. The 0.25 checks use isolated Linux fixtures and Chromium. Other 8.0.x builds have not been individually verified.

## Install or update

1. Download [diskpeek.zip](https://github.com/Lipskus/aapanel-diskpeek/releases/latest/download/diskpeek.zip) and keep it zipped. The GitHub source archive has a different layout.
2. Upload the ZIP in aaPanel’s third-party plugin installer. The package includes the compiled UI and uses the panel’s Python runtime.
3. Open DiskPeek and run a full scan. Review the largest areas in **Analyzer**, then open **Cleanup** to inspect individual candidates.

**Before you confirm** — Check which actions are permanent. Quarantine is available for existing records only. Review their status before restoring or permanently deleting any file. For Docker images, verify that you can pull or rebuild the image before deleting it.

Upgrading from 0.18? A full scan refreshes category labels. Older history may retain previous labels. Uninstalling keeps settings, history and quarantine in `/var/lib/diskpeek`.

## Screenshots

These screenshots show DiskPeek 0.21.0 running with synthetic data. Select an image to open it at full size.

| Where did the space go? | What can I remove? |
| --- | --- |
| [![Disk map by category](docs/images/disk-map.png)](docs/images/disk-map.png) | [![Cleanup candidates and safety checks](docs/images/cleanup.png)](docs/images/cleanup.png) |
| The **disk map** shows how much space each category occupies. | **Cleanup** lists individual candidates and explains the checks they passed. |
| [![Docker image protected by a linked container](docs/images/docker-image.png)](docs/images/docker-image.png) | [![Review of four permanent operations before confirmation](docs/images/review-plan.png)](docs/images/review-plan.png) |
| **Docker image details** show why a linked container blocks removal. | **Plan review** lists permanent actions and estimates the space you can recover. |

## Updates

Click the version next to the logo or open **Settings → Updates · About DiskPeek**. Choose **Check for updates** to check immediately. Reopen the plugin after installation.

| Mode | Behavior |
| --- | --- |
| Manual | No startup network request to GitHub. Check and install on request. |
| Ask on startup | Checks GitHub at most once a day when opened. Offers installation if a newer stable version is available. You can postpone the reminder for one day in this browser. |
| Automatic updates | Runs daily at 04:17 server time as root via `/etc/cron.d/diskpeek_updates`. The timer is independent of scan schedules and cleanup permissions. |

The default is **Ask on startup**. Existing automatic timers remain enabled. Selecting either other mode removes the automatic timer. A missed or busy scheduled run waits until the next day.

The updater requires outbound HTTPS to GitHub, a standard root-owned aaPanel installation and Linux atomic directory exchange. Scheduled updates also require a running cron service. DiskPeek compares the ZIP with the SHA-256 digest in the GitHub release metadata, validates the archive and checks Python startup before and after the swap. This relies on the security of the publishing GitHub account. A failed post-install check triggers rollback. Each successful update retains its predecessor in a private `.diskpeek-backup-*` directory beside the plugin. About lists backup paths and total usage. Automatic pruning is off by default. Enable **Keep two update backups** to prune older registered copies after successful updates. Unregistered, modified and unrecognized backups are preserved. The updater does not run installation scripts or replace scan data in `/var/lib/diskpeek`.

![Update preferences](docs/images/about.png)

[Preview the startup prompt with a simulated future version](docs/images/update-prompt.png) · [Audit follow-up and validation limits](docs/releases/audit-0.22.md)

### Update backups

The optional **Keep two update backups** setting is off by default. After a successful installation, the updater can remove older, unchanged copies it has registered. Legacy folders, unrecognized contents and changed copies remain available for manual review. This setting only applies to DiskPeek plugin backups.

## Panel integration

The UI follows the host panel's light or dark appearance. It watches the panel document and ignores browser preferences and earlier DiskPeek theme overrides. The scan status shows the scope alongside the result.

The backend reads BTPanel/languages/language.pl and falls back to the default in [aaPanel language settings](https://github.com/aaPanel/aaPanel/blob/master/BTPanel/languages/settings.json) if the selection is missing. Reopen DiskPeek after changing languages. Unsupported selections use English.

The navigation, dashboard and common actions have localized labels for English, German, French, Spanish, Portuguese, Vietnamese, Indonesian, Russian, Korean, Ukrainian, Italian, Turkish, Simplified Chinese, Traditional Chinese, Persian, Arabic and Lao. Arabic and Persian use right-to-left layout. Localization is partial. Detailed explanations, diagnostics, reports and confirmation words still use English. The plugin bundles local dictionaries and does not send text to a translation service.

## Build and test

Use Linux with Node.js, npm and Python 3. Run the following in a disposable development environment as an unprivileged user.

```sh
npm ci
npm run build
python3 tests/updates.py
python3 -m pip install -r requirements-test.txt
python3 -m playwright install chromium
cd tests
mkdir -p artifacts
python3 audit21.py
python3 about.py
python3 locales.py
python3 ui18.py
python3 wizard_test.py
```

The build generates diskpeek/index.html and dist/diskpeek.zip. Tests use synthetic data and a local HTTP server. Set CHROMIUM to override the browser executable. The migration test update16.py expects DISKPEEK_PREVIOUS to point to a separate directory containing the previous diskpeek.zip.

## Support DiskPeek

If DiskPeek helped you track down a full disk or avoid deleting something important, you can [☕ **buy me a coffee**](https://buycoffee.to/lipskus). All features are available without a donation.

[Sailman IT Studio](https://github.com/Lipskus) · [Mozilla Public License 2.0](LICENSE)
