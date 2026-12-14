# Trading Desk

A desktop app for testing trading strategies: backtest a strategy on historical data, then paper-trade the same code on live prices.

![Strategy Lab showing the result of an SMA cross backtest on BTCUSDT from January 2023 to October 2025: the return, CAGR, Sharpe and drawdown, the equity curve against buy and hold, and the metrics table](assets/lab-result.png)

![Choosing SMA cross in Strategy Lab, starting the run and watching it go through its steps until the result appears](assets/lab-run.gif)

The recording shows the data-loading wait at double speed.

It covers crypto spot and perpetuals on Binance and Bybit, FX history from OANDA, and daily US stocks and ETFs from Alpaca.

## Install

On Windows, download `Trading.Desk.Setup.<version>.exe` from the [latest release](https://github.com/GabrielEzerzer/trading-desk/releases/latest). The installer is unsigned, so SmartScreen asks once: choose "More info", then "Run anyway".

To build from source you need the Rust toolchain in `rust-toolchain.toml`, Node 24 and pnpm 10:

```
cd gui
pnpm install
pnpm dev      # builds the engine and opens the app; the first build takes a few minutes
```

## Quickstart

1. Open Strategy Lab and choose **SMA cross**, one of the example strategies.
2. Run it. A run downloads any history it is missing before it starts.
3. Open **Trading** to watch a live chart and paper-trade the same strategy.

![Trading showing the live one-minute BTCUSDT chart on Binance spot with the last few hours of history, a running Manual paper session, and the paper order panel with a 0.01 BTC market order ready to send](assets/trading.png)

History can also be downloaded ahead of time from the command line:

```
cargo run --release -p td-data -- download --venue binance --kind spot --symbol BTCUSDT --from 2023-01-01 --to 2025-01-01
```

## How it works

- A Rust engine runs as a sidecar process, and the Electron app talks to it over localhost.
- A strategy is one Rust file behind the `Strategy` trait, with its own test plan and verdict rule. The same file runs in backtests, sweeps, walk-forward tests and paper sessions.
- Market data is stored in a local folder outside the repo (`%LOCALAPPDATA%\trading-desk` on Windows, or `TD_DATA_DIR`).

## Status and limits

- Backtesting and paper trading only. The app never sends an order. The `td-live` command sends orders only to a venue's demo-trading environment, and that is fixed in code.
- Backtests fill orders from bars, not from an order book.
- FX and US stocks (daily bars) are history only: no live chart, paper or live sessions.
- A personal project that changes often. Nothing in it is financial advice.

## Docs

- [Building and installing](docs/install.md)
- [Market data](docs/market-data.md): downloads, data sources, FX and stock history, holding back recent data
- [Writing a strategy](docs/writing-a-strategy.md)
- [Live sessions on a demo account](docs/live-sessions.md)
- [Checks](docs/checks.md)
- [GUI commands](gui/README.md)

## License

GPL-3.0-only. See [LICENSE](LICENSE).
