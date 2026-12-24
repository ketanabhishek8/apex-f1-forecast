# APEX · F1 Race Forecast

[Launch the simulator](https://ketanabhishek8.github.io/apex-f1-forecast/) · [Forecast audit](outputs/Methods.md) · [Race-by-race results](outputs/Comparison.csv)

Replay 47 Grands Prix from 2025 and 2026. Follow a driver, compare pit windows and see how the predicted finishing order changes lap by lap.

![APEX replay at Suzuka with simulated finishing positions](outputs/Forecast.png)

## Offline use

Download and open [Apex.html](outputs/Apex.html) in a browser. All timing data and graphics are embedded.

## Walk-forward forecasts

The accuracy page compares the upgraded models with the frozen baseline. [Comparison.csv](outputs/Comparison.csv) contains the race-level scores and the session cutoffs. In 2026 the halfway pick matched 16 of 23 winners and 74.1% of next laps were within one second. These are historical results. See [the audit](outputs/Methods.md) for assumptions, uncertainty and the full training sequence.

## Replay

- The theme follows the system until you select the sun or moon button. The browser remembers your choice when local storage is available.
- Choose Finish in the chart panel to inspect the selected driver's simulated positions and near-term event risks. Full order opens all active drivers. The leaderboard also offers a Finish column. The position forecast ranks mean sampled places, so it can differ from the most likely winner.

- Select the event name to change the season or Grand Prix. The outlines show the actual reference layouts.
- Click a driver in the running order, on the map or in the probability list. On a phone, tap the current driver's name to pick a different car. The timing tower, driver portrait and team badge follow the entry for that race, including mid-season team changes.
- Use the timeline, arrow keys or lap number to move through the race. Click the pace chart to jump to a recorded lap. The solid trace is recorded time and the dashed trace is the preceding forecast.
- Select Sectors to see the timing splits. Tap or hover over a turn number to check the distance and reference speed. Use T1 to toggle turn numbers. Enlarge the circuit and zoom in to inspect a specific corner. Drag the zoomed map to pan. The aero switch is available for events with a mapped zone.

## Strategy lab

The current stint uses a filtered wear estimate. Change pit loss or tyre wear, then select an alternative first stop using a bar or the menu. Red marks the reference pit lap when the quickest plan includes a stop. The bar height shows additional simulated time, and the dark bar marks the comparison when it includes a stop. The models assume dry conditions and clear air. A close result can reverse in traffic.

## Model accuracy

Switch seasons independently of the replay. Select a race to open it or export the individual predictions as CSV. Mean absolute error and median absolute error describe different parts of the error distribution.

## Graphics

The track follows a recorded reference lap. The scenery is illustrative. Cars move between recorded timing points by interpolation. See [Design](DESIGN.md) for the display conventions.

Team marks and driver portraits come from Formula 1. [Asset sources](assets/sources.json) records the source URLs. Inter and Barlow Condensed are bundled with the SIL Open Font License texts in `assets`. The build embeds the assets locally and verifies driver and constructor coverage for every race. Rebuilding requires no asset downloads.

## Build

This source package contains the scored replay dataset. Run `python3 -B pack.py` and `python3 -B verify.py` from its root to generate and check the standalone file with the Python standard library. The raw input cache for retraining is separate and documented in the methods report. The optional UI regression test in `check.py` uses Chrome on macOS and Python websocket-client.

Independent analysis, unaffiliated with Formula 1. For personal use. Review upstream timing and circuit data terms before sharing.
