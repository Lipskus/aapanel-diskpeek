# Using DiskPeek

[Installation](../README.md#install-or-update) · [Screenshots](gallery.md) · [Recovery](recovery.md)

## Overview

**Scan now** starts a full scan of the displayed scope. The arrow beside it (**Scan options**) opens the scope selector and quick scan. If you have an active selection, review the warning before starting a new scan. Scanning does not run cleanup.

**0 B** means the displayed analysis found no estimated savings. Check the partial analysis notice before drawing conclusions. Open **Largest areas → View all** to see protected or ineligible data. Select the recovery estimate to review cleanup options. A completed scan with no eligible items also lets you open the review by clicking the recovery text.

The five overview tiles use a fixed layout for readability. Read their byte counts for usage. **Expand** or **Other categories** opens the proportional disk map. Select any category in its size list to inspect the files, including categories too small to label on the map.

The bars in **Largest areas** compare each row with the largest area. These service groups can use a different classification from the disk map. Do not add the two totals. Select a row to inspect that area.

Open **View result** to revisit the latest cleanup. Its measured change in free space can also reflect other activity on the disk. Expand the scan details at the bottom to see errors, skips, reserved space and a comparison with an earlier scan if available.

## Read the first scan

1. Choose the mount or directory. A quick scan is a limited preview. A completed full scan builds the index used by cleanup. Choose the root scope for Docker and local journal checks.
2. Compare **Disk usage** with **Areas**. Filesystem usage, indexed blocks and recoverable space answer different questions. Separate mounts, symbolic links, duplicate hard links, open deleted files and reserved space can affect the totals. Avoid adding directory sizes to the files they already include.
3. Look at scan status, skipped paths and errors. A cancellation or a partial index can still be useful for inspection. Run another successful full scan for a new plan.
4. Use **History** to compare full scans of the same scope and device. The first reading has no previous change. A baseline can retain a particular scan for comparison.

## Investigate a file

Open **Analyzer → Files**, filter by name or path, then select a row. Check the path, size, owner and modification time. Use **Check this file** for a candidate outside the loaded cleanup page. The plugin checks the indexed ID. A file can be large while remaining ineligible for removal. Use **Reset filters** to recover an empty search.

Directory and site views help locate a large subtree. The duplicate tool first groups equal sizes. Comparing contents requires explicit permission to read the selected files. Matching bytes alone do not prove that removing either copy is appropriate.

## Check the cleanup plan

**Estimated recovery** shows candidate space until an item is selected. The total then reflects the selection. A partial analysis covers loaded results. Review additional pages before drawing conclusions. A plan accepts up to 500 selected items.

| Group | What to check |
| --- | --- |
| Standard candidates | Local APT installers, APT cache and temporary files, expired Nginx cache, cached manual pages, pip HTTP wheels and Composer metadata. Cached content may need to be downloaded again. |
| Other caches and dumps | Confirm you no longer need package archives, account caches, npm logs or crash evidence. |
| Archived logs | Confirm retention obligations. Active web logs and live database files are outside normal archive rules. |
| Website backups | Check the series, age and retained count. Test restoration from a newer backup before approving. Archive checks cannot establish whether the application can be restored. |
| Journal | Review the retention period. DiskPeek delegates cleanup to journalctl. Recovery can only be measured afterwards. |
| Docker | Review the immutable image ID, references, tags, digest and unique size. Confirm that each manually reviewed image can be restored or rebuilt. |

1. Select candidates and expand **Selected items**. Standard selection never adds a Docker image.
2. Click **Check plan**. The checks do not delete data. Review the paths and estimates. Approval expires after 15 minutes. A changed scan, file or setting can invalidate it earlier.
3. If writes are disabled, enable them only if appropriate. Review the plan again. Use the exact confirmation requested on screen, including uppercase tokens such as `ENABLE` or `EXECUTE`.
4. During cleanup, stopping takes effect between actions. Completed actions remain in effect. Check the operation history before retrying an interrupted action.
5. Run a fresh full scan to refresh the analyzer. Free space can also change because other services continue writing.

## Docker

The integration queries the local Docker socket. Names inferred for untagged images are clues. Verify the digest and dependencies. A stopped container can still reference an image. An unavailable inventory or unknown reference count must be investigated before proceeding. The full image size includes shared layers. Recoverable space is based on the known unique portion on the selected disk.

DiskPeek requests removal of the selected image without force or parent pruning. This workflow does not delete containers or volumes. A plugin rollback cannot restore an image.

## Scheduling and privacy

Scan scheduling and updates use separate timers. Set daily quick scans and weekly full scans at different times. If a scheduled mount disappears, verify the intended path before changing the schedule. Automatic scanning does not approve any cleanup.

The plugin stores state in `/var/lib/diskpeek`. Treat the directory as private. Scans inspect metadata. Cleanup validation can read file headers and retained archives. Reading a log sample and comparing duplicate contents are separate actions.

- **Anonymous** replaces paths with object identifiers. Review timestamps, sizes, categories and diagnostic text before sharing.
- **Smart** keeps recognizable system prefixes and masks other path components.
- **Full local** can contain paths, service names and identifiers. Keep this export private.

The update checker contacts GitHub. Scan results are not uploaded as part of the update check. Reopen DiskPeek after changing the panel language. The app follows the host theme.
