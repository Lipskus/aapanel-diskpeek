# Updates and recovery

[User guide](guide.md) · [Update screenshots](gallery.md#updates)

## Version warnings

DiskPeek blocks incompatible requests before running the operation. Do not retry a write until you have checked its status.

- Missing or invalid `info.json` or conflicting files — compare the installation with the verified ZIP. Restore the complete package if necessary.
- Stale interface or unknown older backend — reload the page and reopen DiskPeek. If the warning persists, compare installed files and the loaded module.
- Cached Python adapter — after confirming the installation and waiting for active work to finish, use **Home → Restart → Restart Panel** in aaPanel and reopen DiskPeek. A server reboot is unnecessary.

The 1.0.2 updater checks all three version declarations before and after the directory swap. If restoring the previous directory fails, preserve the staging directory and follow the manual recovery procedure below.

## Before updating

Keep the previous installer and a private snapshot of the plugin code and state. Finish active scans and cleanup first. Note the version and the last action. Choose **Manual** in **Settings → Updates · About DiskPeek** if you want to test a specific build without scheduled installation. A branch ZIP is not offered by the stable updater.

| Setting | What happens |
| --- | --- |
| Manual | **Check for updates** contacts GitHub on demand. Installation requires confirmation. |
| Ask on startup | At most one startup check per day. **Remind me tomorrow** defers the prompt in the current browser. |
| Automatic updates | Cron runs as root at 04:17 server time and may install a newer stable release without another prompt. Switching to Manual removes the DiskPeek update schedule. |

The updater uses GitHub release metadata, the asset named `diskpeek.zip` and its SHA-256 digest. The digest comes from the same publishing account. It checks the archive structure and Python startup, then exchanges the installation and staging directories on Linux. A failed post-install startup check triggers a reverse exchange. Scheduled updates need cron, outbound HTTPS, a standard root-owned installation, Linux directory exchange support and at least 64 MiB free on the plugin filesystem.

## A check timed out or the panel became slow

1. Avoid repeatedly clicking install or cleanup. A timed-out browser request does not prove that the server stopped.
2. Reopen DiskPeek. Click the version number and use **Refresh status**. Compare the installed version, latest version, last check and last automatic check.
3. Review the current scan and operation history. If an action is marked uncertain, verify the specific file or image before preparing another plan. Run a fresh full scan.
4. Check outbound access to GitHub and release assets, cron availability, available space and aaPanel logs around the incident. A panel marketplace download error alone does not establish a failure of the DiskPeek updater.
5. If the panel remains inaccessible, use a separate administrative session. Record relevant processes and logs before following your server’s panel recovery procedure. Avoid deleting lock files or interrupting an active directory exchange.

## If DiskPeek no longer opens

Prefer reinstalling a previously verified ZIP through the panel if the local installer supports replacement. Keep the failed installation for inspection. Do not remove the plugin state. If panel replacement is unavailable, an administrator with filesystem access can restore the previous code in a maintenance window.

1. Pause the DiskPeek update and scan schedules. If the UI is unavailable, inspect the two cron files below and move only verified DiskPeek entries outside the cron directory. Record their original permissions and location.
2. Confirm that no DiskPeek update, scan or cleanup is active. Back up the current code and state separately. Inspect the installation and retained backups with read-only commands.

```sh
cd /www/server/panel/plugin
ls -ld diskpeek .diskpeek-backup-*
cat diskpeek/info.json
df -h . /var/lib/diskpeek
ls -l /etc/cron.d/diskpeek_updates /etc/cron.d/diskpeek_scans
```

3. Inspect the desired backup’s inner `diskpeek/info.json`. Check its version, ownership and completeness against a trusted copy. The outer backup directory is not the plugin. Use a known-good installer instead if there is any uncertainty.
4. With the panel and workers quiescent, move the failed `diskpeek` directory to a private location outside the plugin directory. Restore a copy of the verified inner `diskpeek` directory in its place, preserving ownership and permissions. If restoration fails, restore the saved directory before restarting the panel. Never overlay mixed versions.
5. Reopen the panel, confirm the version and settings, then run a read-only scan. Check the latest operation and confirm that the expected history is present. If an older version cannot read current state, stop and use the matching protected snapshot with administrator review. Re-enable the desired schedules only after verification.

## Files and retention

| Location | Purpose |
| --- | --- |
| `/www/server/panel/plugin/diskpeek` | Installed code and compiled interface |
| `/www/server/panel/plugin/.diskpeek-backup-*/diskpeek` | Previous installations from successful built-in updates |
| `/var/lib/diskpeek` | Private settings, indexes, operation history and legacy quarantine |
| `/etc/cron.d/diskpeek_updates` | Optional update timer |
| `/etc/cron.d/diskpeek_scans` | Optional scan timer |

**Keep two update backups** is off by default. When enabled, a successful built-in update can remove older unchanged registered copies. Older unregistered, altered or unrecognized folders require manual review. Manual ZIP replacement may not create an updater backup.

Uninstalling via the plugin script retains private state and removes recognized DiskPeek cron entries. Restoring plugin code cannot restore deleted files, images or journal entries. Use independent service or data backups for those.

## Low space and index repair

A full scan needs at least 128 MiB free on the index filesystem. Quick scans require at least 48 MiB and sufficient index budget. A full disk can still interrupt an operation. Free space outside DiskPeek first if necessary. Use Settings to check SQLite indexes. Isolation moves damaged index files aside and can clear the selected baseline. It does not repair underlying storage or automatically reclaim the isolated space.
