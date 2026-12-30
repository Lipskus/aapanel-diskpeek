<p align="center"><img src="diskpeek/icon.png" width="72" alt="DiskPeek"></p>
<h1 align="center">DiskPeek for aaPanel</h1>
<p align="center">Find what fills a Linux server, inspect files and Docker images, and approve a cleanup plan before anything is removed.</p>
<p align="center">
  <strong><a href="https://github.com/Lipskus/aapanel-diskpeek/releases/latest/download/diskpeek.zip">Latest stable ZIP</a></strong> ·
  <a href="dist/diskpeek.zip">ZIP from this branch</a> ·
  <a href="docs/guide.md">User guide</a> ·
  <a href="docs/recovery.md">Recovery</a> ·
  <a href="https://buycoffee.to/lipskus">Buy me a coffee</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/overview-dark.png">
  <img src="docs/images/overview-light.png" width="100%" alt="DiskPeek 1.0.0 showing a completed scan, disk usage, seven-day trend, category tiles and the latest cleanup">
</picture>

<p align="center"><sub>DiskPeek 1.0.0 · Demo data · <a href="docs/gallery.md">16 screenshots in both themes</a></sub></p>

## DiskPeek 1.0.0

[Release notes](docs/releases/1.0.0.md) · [Download the installer](https://github.com/Lipskus/aapanel-diskpeek/releases/download/v1.0.0/diskpeek.zip)

**Scan now** starts a full scan on the displayed scope. Use the arrow beside **Scan now** to choose a different location or a quick scan.

## Install or update

**[1.0.1 compatibility check](docs/releases/1.0.1.md)** — If DiskPeek reports incompatible versions, use **Home → Restart → Restart Panel** in aaPanel. Reload the page and reopen DiskPeek. No server reboot is needed. If the warning persists, check the installed ZIP before retrying.

1. Download **diskpeek.zip**. Use the stable link for production or open the [branch ZIP](dist/diskpeek.zip) and choose **Download raw file** to test this build. The GitHub source archive has a different layout.
2. Sign in as the main aaPanel administrator. Open **App Store → Third-party Plug-ins** and upload the unopened ZIP using the local import option. The package includes the compiled interface and uses aaPanel’s Python runtime.
3. Open DiskPeek, select a scan scope and run a full scan. Choose `/` to include Docker analysis when available. Start with **Cleanup disabled**.
4. Open **Analyzer** to inspect a large file or **Cleanup** to choose candidates. Check the plan before enabling writes. Permanent deletion cannot be undone.

**Upgrading an existing installation?** Keep a copy of the previous ZIP and a protected backup of the plugin state. Check the version after reopening. If the panel offers only uninstall, stop and read the [recovery guide](docs/recovery.md) before proceeding.

## What you can do

| Task | Where to go |
| --- | --- |
| Identify a growing directory or a large file | Analyzer → Directories or Files |
| Investigate an untagged image | Analyzer → Docker → image details |
| Inspect eligible files without deleting anything | Cleanup → select items → Check plan |
| Compare disk usage over time | History → Comparison |
| Schedule scans and protect paths | Settings → Schedules or Exclusions |
| Control updates and retention of plugin backups | Click the version number beside the logo |

## Screenshots

| Inspect disk usage | Review cleanup candidates |
| --- | --- |
| [![Disk map](docs/images/disk-map-dark.png)](docs/images/disk-map-dark.png) | [![Cleanup selection](docs/images/cleanup-light.png)](docs/images/cleanup-light.png) |
| [![Docker size and estimated recovery](docs/images/docker-image-dark.png)](docs/images/docker-image-dark.png) | [![Plan before confirmation](docs/images/review-plan-light.png)](docs/images/review-plan-light.png) |

[Open the full gallery](docs/gallery.md) · [Read the 1.0 changes](docs/releases/1.0.0.md)

## Compatibility

**Target environment** — aaPanel 8.0.x on Ubuntu 24.04 LTS. Earlier builds were used on aaPanel 8.0.9. Version 1.0.0 was verified with Linux test fixtures, simulated service responses and Chromium. Live installation and unattended cron execution still need verification on a real panel.

DiskPeek follows the panel theme and language. The interface includes 17 local dictionaries, with right-to-left layout for Arabic and Persian. Unsupported locales fall back to English. Some detailed explanations, diagnostics and reports remain in English. Typed confirmation tokens stay unchanged.

## Before enabling writes

- Cleanup is disabled on a fresh install. Enabling writes persists across sessions. Approval applies to a particular checked plan.
- DiskPeek measures allocated blocks. Shared image layers, open files and concurrent writes can change the eventual gain.
- Existing quarantine records can be reviewed. New cleanup actions are permanent. A plugin update backup protects code and cannot recover deleted files.
- Automatic plugin updates have their own permission. **Manual** checks only on request. **Ask on startup** checks at most once a day. **Automatic updates** allows installation of newer stable GitHub releases as root every day at 04:17 server time through cron.

See [operation and privacy details](docs/guide.md) and [update recovery](docs/recovery.md).

## Development and support

[Architecture and tests](docs/development.md) · [Report a bug](https://github.com/Lipskus/aapanel-diskpeek/issues) · [Release history](https://github.com/Lipskus/aapanel-diskpeek/releases)

Report the plugin version, panel version, OS, scan scope and steps to reproduce. Review an anonymous report before sharing. Keep full local exports private.

DiskPeek is free to use. If it helped you recover space, you can [buy me a coffee](https://buycoffee.to/lipskus).

[Sailman IT Studio](https://github.com/Lipskus) · [Mozilla Public License 2.0](LICENSE)
