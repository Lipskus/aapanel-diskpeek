# DiskPeek for aaPanel

DiskPeek 0.19.0 analyzes disk usage, compares scans and helps administrators review cleanup candidates, including Docker images. Inspect the proposed actions before enabling writes. Permanent deletion cannot be undone. Moving files to quarantine on the same filesystem does not free space.

## Install or update

Download [diskpeek.zip](dist/diskpeek.zip) using the raw download button. Upload that file in aaPanel's third-party plugin installer. The GitHub source archive has a different layout. The plugin includes the compiled UI and uses the panel's Python runtime. No Node installation is needed on the server.

After upgrading from 0.18, reopen the plugin and run a full scan to refresh category labels. Existing history may retain old labels. Recheck the cleanup selection before confirming any action. Uninstall retains settings, history and quarantine in /var/lib/diskpeek.

## Panel integration

The UI follows the host panel's light or dark appearance. It watches the panel document and ignores browser preferences and earlier DiskPeek theme overrides. The scan status shows the scope alongside the result.

The backend reads BTPanel/languages/language.pl and falls back to the default in [aaPanel language settings](https://github.com/aaPanel/aaPanel/blob/master/BTPanel/languages/settings.json) if the selection is missing. Reopen DiskPeek after changing languages. Unsupported selections use English.

The navigation, dashboard and common actions have localized labels for English, German, French, Spanish, Portuguese, Vietnamese, Indonesian, Russian, Korean, Ukrainian, Italian, Turkish, Simplified Chinese, Traditional Chinese, Persian, Arabic and Lao. Arabic and Persian use right-to-left layout. Localization is partial. Detailed explanations, diagnostics, reports and confirmation words still use English. The plugin bundles local dictionaries and does not send text to a translation service.

## Build and test

Use Linux with Node.js, npm and Python 3. Run the following in a disposable development environment as an unprivileged user.

```sh
npm ci
npm run build
python3 -m pip install playwright
python3 -m playwright install chromium
cd tests
mkdir -p artifacts
python3 locales.py
python3 ui18.py
python3 wizard_test.py
```

The build generates diskpeek/index.html and dist/diskpeek.zip. Tests use synthetic data and a local HTTP server. Set CHROMIUM to override the browser executable. The migration test update16.py expects DISKPEEK_PREVIOUS to point to a separate directory containing the previous diskpeek.zip.
