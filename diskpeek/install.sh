#!/bin/bash
case "$1" in
  install|update) echo "DiskPeek 0.20.0 installed" ;;
  uninstall)
    updater=/etc/cron.d/diskpeek_updates
    if [ -f "$updater" ] && [ ! -L "$updater" ] && [ "$(head -n 1 "$updater")" = '# DiskPeek updates v1' ]; then
        rm -- "$updater" || exit 1
    fi
    timer=/etc/cron.d/diskpeek_scans
    if [ -f "$timer" ] && [ ! -L "$timer" ] && [ "$(head -n 1 "$timer")" = '# DiskPeek scan timer v1' ]; then
        rm -- "$timer" || exit 1
    fi
    echo "Quarantine, settings and scan history retained in /var/lib/diskpeek" ;;
esac
exit 0
