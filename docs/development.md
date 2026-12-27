# Development

## Layout

| Module | Responsibility |
| --- | --- |
| `diskpeek/diskpeek_main.py` | aaPanel session, administrator and request checks, request dispatch |
| `diskpeek/diskpeek_runtime/engine.py` | Indexing, scan lifecycle, read queries and API routing |
| `diskpeek/diskpeek_runtime/common.py` | Private JSON storage, SQLite connection handling and nonblocking file locks |
| `wizard.py`, `operations.py`, `integrity.py` | Candidate checks, approval, execution, interruption recovery and archive validation |
| `areas.py`, `services.py`, `identity.py`, `diagnostics.py` | Storage classification, service inventories and image hints |
| `updates.py` | Release checks, staging, directory exchange and retention |
| `src/panel-api.ts`, `src/window.ts`, `src/i18n.ts` | Panel transport, window lifecycle, theme and language |
| `src/app.ts`, `src/wizard.ts`, `src/*.html` | Vue views and interaction state |
| `tests/fixture_*.py` | Disposable plugin copies, fake session, sample data and local HTTP host |
| `tests/run.py` | Isolated test processes used locally and in the release workflow |

The Python runtime modules above live under `diskpeek/diskpeek_runtime/`. To reuse the client in another plugin, supply a plugin name, request header, bootstrap callback and translation function. Review its method allowlist before reuse. Only known read operations are retried after explicit busy responses. Closing an instance aborts outstanding transports. Cleanup, updates and approval must never be replayed automatically.

## Build

Use an unprivileged user on a disposable Linux development machine. CI uses Node 24 and Python 3.12. End users need only the installer ZIP.

```sh
npm ci
npm run build
python3 tests/verify_build.py
unzip -tq dist/diskpeek.zip
```

The build checks package versions and compiles the interface. It assembles the installer in a temporary directory, then replaces the previous ZIP. Generated UI files and dependency folders stay out of version control. The distributable ZIP is tracked so branch testers can install it.

## Test

Install the Python dependencies in a virtual environment. Use the previous stable release ZIP for migration tests. The example assumes a checkout containing release tags.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m playwright install --with-deps chromium
mkdir -p tests/previous
git show v0.23.0:dist/diskpeek.zip > tests/previous/diskpeek.zip
python tests/run.py
```

Set `DISKPEEK_PREVIOUS` to an absolute directory containing another previous installer to test it. Set `CHROMIUM` to an existing browser executable to override Playwright’s default. Select individual suites by filename.

```sh
python tests/run.py install29.py lifecycle29.py locales.py
DISKPEEK_BENCH=100000 python tests/run.py bench27.py
python tests/screenshots.py
```

The runner discovers test scripts, excluding fixture modules, itself, screenshot generation and the separate rebuild check. Each test has its own process and a timeout. The screenshot script opens the bundled interface in Chromium with synthetic files, Docker inventory, usage history and a simulated update. It captures the actual plugin element in each host theme.

## Release checks

Synchronize the version in the plugin metadata and npm manifests. Update the release notes, rebuild the ZIP and review the documentation and screenshot changes. Stable releases require main. The workflow rejects release candidates on main. A future pre-release requires an explicitly enabled release branch matching its version. The workflow downloads both assets again for byte comparison. The previous stable tagged ZIP is loaded from Git history, and publication follows the build comparison, isolated tests, archive validation and creation of SHA256SUMS.

Before marking a build production-ready, test an empty installation on a disposable aaPanel server. Record panel version, OS, Python version, scan root and starting plugin version. Check a full scan, a dry plan, settings persistence, theme and language, manual update and automatic update from a previous version. Confirm the scheduled update actually ran, the panel remained responsive, and the next scheduled check skipped reinstallation. Repeat normal use across several days. Isolated tests do not cover the live panel scheduler or network.
