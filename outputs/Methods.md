# APEX | Walk-forward forecast audit

47 Grands Prix, 52,515 consecutive driver laps and 2,783 field snapshots. Each season uses identical races, drivers, forecast cutoffs and target laps in both versions. The [race-by-race comparison](Comparison.csv) gives training cutoffs, picks and paired errors. The [original audit](Original-methods.md) documents the frozen reference model and data repairs.

## Results

| 2026 measure | Original | Upgraded |
|---|---:|---:|
| Winner at halfway | 13/23 (56.5%) | 16/23 (69.6%) |
| Winner Brier score | 0.531 | 0.451 |
| Winner log loss | 0.905 | 0.820 |
| Laps within 1 s | 71.8% | 74.1% |
| Median absolute error | 0.364 s | 0.342 s |
| Mean absolute error | 9.027 s | 8.067 s |
| 90th percentile error | 12.556 s | 5.472 s |
| 80% interval coverage | 77.2% | 78.8% |
| Mean interval width | 6.540 s | 5.239 s |
| Five-lap dry total MAE | 2.829 s | 2.468 s |

Winners are picked once at the halfway checkpoint, 22 seconds after the leader completes floor(actual race laps / 2). The eventual distance is used to locate the scoring checkpoint. The forecast uses scheduled distance. This is an in-race forecast. Simply picking the halfway leader got 12 of 23 right. The upgrade corrected Suzuka, Silverstone and Mexico City. Both versions missed Yas Island with different picks. Multiclass Brier sums squared probability errors across entrants and log loss uses the natural logarithm. Lower is better for both.

On 26,323 driver laps, paired resampling of whole 2026 races 5,000 times gave a 95% percentile interval of 0.659 to 1.327 seconds for the MAE reduction and 1.81 to 2.70 percentage points for the gain within one second. The corresponding winner accuracy interval runs from 0 to 26.1 percentage points. The race sample is small. Both seasons were inspected during development, including a filter correction after the first upgraded run. Treat these results as historical comparisons. They do not establish prospective accuracy or isolate the effect of one library.

The 79 laps longer than 300 seconds remain in the headline. Removing only those targets for sensitivity gives 2.378 s upgraded MAE against 3.332 s before. The upgraded model reaches 0.925 s MAE on 21,571 ordinary dry laps. In flagged windows it gets only 14.0% within a second and the nominal 80% band covers only 63.6%. Flagged conditions, compound and pit categories in the report are assigned retrospectively.

| Additional backtest | Original | Upgraded |
|---|---:|---:|
| 2025 winners at halfway | 20/24 | 22/24 |
| 2025 within 1 s | 78.4% | 79.5% |
| 2025 MAE | 2.580 s | 1.863 s |
| 2025 median error | 0.281 s | 0.267 s |
| Both seasons, winners | 33/47 | 38/47 |
| Both seasons, within 1 s | 75.1% | 76.8% |
| Both seasons, MAE | 5.812 s | 4.973 s |

## Evaluation protocol

The original system froze its models after 2024. The upgraded system starts with the same 45 historical weekends and expands its training window at rounds 1, 5, 9, 13, 17 and 21 of each season. No current block outcomes enter fitting. The last eight available races before each block calibrate the lap intervals and conditional logit temperature. The ranker and hazard estimators can use all earlier races. Consequently the pace point models learn from early 2026 races beginning in the fourth 2026 block. The system cannot react to regulation changes before observing them.

The timing features in `events.py` use the same timing-line cutoffs as the baseline. `pace.py` adds recent peer crossings, completed sectors, race-control state from messages timestamped by the cutoff, and a filtered pace and slope. Three equal-weight absolute-loss tree models from CatBoost, LightGBM and XGBoost predict a residual around capped recent pace. Training omits pairs with a duration of at least 300 s and clips residual targets to ±60 s. Two additional LightGBM quantile fits at 10% and 90% use an empirical 80th percentile calibration correction. The intervals are empirical and repeated laps are correlated. Archive corrections may differ from information available during a live broadcast.

## Tyres and strategy

The two-state Gaussian filter predicts pace level and its slope, with process noise, a robust observation variance and slope shrinkage towards the original compound and fuel trend. It resets on stint changes and large sustained deviations. It skips standing starts, pit exits and flagged observations. Wear subtracts the shared fitted trend from the slope and is bounded from 0.001 to 0.15 seconds per lap of tyre age. This is an approximate Bayesian state estimate. Driver management, fuel, weather and traffic remain confounded.

The replay strategy lab uses filtered wear for the current stint and historical compound priors on fresh sets. It retains the separate 1,500 paired sensitivity trials, pit-loss estimator and dry tyre constraints from the original audit. Five-lap scoring compares the predicted total of the next five laps with their recorded sum in uninterrupted dry windows. The filter's 2.468 s MAE in 2026 beats holding recent pace fixed at 2.804 s over 12,248 windows. In 2025 the corresponding errors are 1.891 s and 2.297 s over 14,396 windows. These overlapping windows cannot establish that an alternative pit stop would have won a race.

## Field forecasts and event risk

The LightGBM LambdaRank model groups drivers by snapshot, taking every third training snapshot to limit repetition. It learns relative finish order from current order, gaps, filtered speed, tyre state and a circuit-specific allowance for unserved stops. A regularised conditional logit estimates winner strength with temperature calibration. Classified finishers are followed by unclassified drivers ordered by laps and time. The 2023–24 races use timing order as a proxy where results are absent.

Two regularised logistic discrete-time survival models estimate one-step hazards. One targets a new safety car or virtual safety car deployment by the next snapshot. The other labels the last active snapshot of a recorded non-finisher, with a more-than-two-laps-short proxy in the early historical training set. A temporary disappearance or incomplete feed can bias retirement timing. In 2026 the one-step Brier scores were 0.03080 over 1,363 field observations with 43 deployments and 0.00159 over 26,733 driver observations with 85 events. These rare-event scores are similar to constant-frequency predictions. Treat the hazards as experimental.

Each snapshot has 2,048 seeded Monte Carlo draws, 5,699,584 overall. The simulation samples geometric event times with current hazards held constant, compresses strength differences for a shared neutralisation and perturbs blended win and ranking scores with Gumbel noise scaled by remaining distance. Retirements sort behind survivors. Finish histograms count sampled positions among currently active cars. Projected order sorts by mean sampled position. Win probabilities add a 0.05-count smoothing term per driver. The simulation models final order directly. It does not resolve overtakes, detailed future pit responses, battery deployment or physical car trajectories.

The 2026 mean absolute position error at halfway, averaging races equally, was 2.062 places for the simulation, 2.036 for LambdaRank alone and 2.134 for keeping the current order. The ranker had slightly lower point error. The simulation supplies distributions and podium estimates. The 2025 figures were 2.103, 2.099 and 2.482 places.

## Reproduction

Open `Apex.html` for offline playback. With the source archive, `python3 -B pack.py` followed by `python3 -B verify.py` rebuilds the standalone page and checks the scored replay with the standard library. `python3 -B audit.py` compares both versions, including all finish count totals. The raw training cache and installed libraries are separate. See the original audit for data sources.

Full training requires the local data cache, Python 3.13, NumPy, SciPy, scikit-learn, CatBoost 1.2.10, LightGBM 4.7.0 and XGBoost 3.0.4. The two newly added libraries are in `work/ml` on the development machine. Run the following from the project root. Only use the intermediate pickle from your own training run.

```sh
python3 -B model.py
python3 -B score.py --baseline
python3 -B pace.py
python3 -B upgrade.py
python3 -B score.py --upgraded
python3 -B pack.py
python3 -B verify.py
python3 -B audit.py
python3 -B test_cutoff.py
python3 -B check.py
```

The cutoff test withholds later driver rows, classification and subsequent race-control messages when rebuilding the new features at three checkpoints per replay. All 141 comparisons passed. It reuses the baseline timing features and does not verify the upstream publication time of archived records. The browser tests require the existing local Chrome and websocket-client setup.

## Reading the circuit and driver graphics

Circuit and Sectors share the same reference line. A turn label reports the sector, distance along the lap scaled to the published length and interpolated reference speed. The speed belongs to the reference lap. Vehicle positions between timing points are estimates. Contours, kerbs, trees and buildings are illustrative and carry no surveyed elevation or location information. These graphics do not enter the model.

The interface embeds [Formula 1 team marks](https://www.formula1.com/en/teams) and [driver portraits](https://www.formula1.com/en/drivers) for offline viewing. The source archive records individual URLs in `assets/sources.json`. The archive also includes the SIL Open Font License texts for Inter and Barlow Condensed. Check the original media terms before redistribution.
