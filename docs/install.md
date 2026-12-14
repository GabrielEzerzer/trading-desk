# Building and running

You need:

- the Rust toolchain named in `rust-toolchain.toml` (rustup installs it on the first build),
- Node 24 and pnpm 10.

Then, from `gui/`:

- `pnpm install` installs the GUI workspace.
- `pnpm dev` builds the engine optimised (`cargo build --release -p td-server --bin td-server`) and opens the app with hot reload. The first build takes several minutes; later ones rebuild only what changed.
- `pnpm build` makes the production bundle in `app/out`, and `pnpm test` runs the GUI tests.

The engine's own tests run with `cargo test --workspace` from the repository root. `gui/README.md` has the rest of the GUI commands, including `pnpm serve`, which opens the renderer in a browser tab on stand-in data.

## Installing

There is an installer for Windows: download `Trading.Desk.Setup.<version>.exe` from the latest [GitHub release](https://github.com/GabrielEzerzer/trading-desk/releases/latest). To build it yourself, run `pnpm dist` from `gui/`, which builds the engine, the app and the installer and writes `gui/app/dist/Trading Desk Setup <version>.exe`. The installer ships the engine built from your checkout, so if `crates/td-engine/src/strategies/private/` exists, your private strategies are compiled into it: do not share an installer built that way. Release installers are built from a clean checkout with no private folder.

The installer installs the app for the current Windows user only, so it needs no administrator rights. It puts the app, with the engine beside it, in `%LOCALAPPDATA%\Programs\trading-desk`, and adds a Start menu entry and a desktop shortcut. The installer is not signed, so the first time it runs Windows SmartScreen says it protected your PC; choose "More info", then "Run anyway". The app does not update itself: to update, run a newer installer.

The installed app keeps downloaded market data and saved runs in the data folder described in [Market data](market-data.md), `%LOCALAPPDATA%\trading-desk` unless `TD_DATA_DIR` is set, and creates what it needs there on first use. Its browser profile (caches and local storage) is in `%APPDATA%\Trading Desk`. For FX downloads, the app needs `OANDA_API_TOKEN` in its own environment. Set it only for the app's process. In PowerShell, run `$env:OANDA_API_TOKEN = [Net.NetworkCredential]::new('', (Read-Host 'OANDA token' -AsSecureString)).Password` and paste the token, which is not shown. Then start the app from that same window with `& "$env:LOCALAPPDATA\Programs\trading-desk\Trading Desk.exe"`, or start it through your secrets manager. Do not save the token as a persistent user environment variable (with `setx` or the Settings dialog): every program you start afterwards would get it, including the build scripts of every crate and npm package you build.

Uninstall it from Settings > Apps > Installed apps. Uninstalling removes the app but leaves both folders, so your data is still there after a reinstall. To remove the data as well, delete `%LOCALAPPDATA%\trading-desk` and `%APPDATA%\Trading Desk` after uninstalling.
