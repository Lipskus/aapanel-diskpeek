#!/bin/bash
case "$1" in
  install|update) echo "DiskPeek 0.19.0 installed" ;;
  uninstall)
    timer=/etc/cron.d/diskpeek_scans
    if [ -f "$timer" ] && [ ! -L "$timer" ] && [ "$(head -n 1 "$timer")" = '# DiskPeek scan timer v1' ]; then
        rm -- "$timer" || exit 1
    fi
    echo "Quarantine, settings and scan history retained in /var/lib/diskpeek" ;;
esac
exit 0
