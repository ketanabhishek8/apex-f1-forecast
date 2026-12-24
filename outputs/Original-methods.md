# Archived baseline report

This document describes the previous model and its original source tree. For current build commands and scores see [the upgraded audit](Methods.md).

# APEX | Formula 1 race simulation and forecast audit

Historical replay • 2025 and 2026 • 47 Grands Prix • 52,515 scored driver laps

## What the evidence supports

**Use the model to estimate short-run pace and examine uncertainty.** A circuit-specific estimate of time lost in the pits also improved on a single value across tracks. The tyre slope alone failed a five-lap test. The strongest practical use is to compare the cost of pitting a lap earlier or later and check whether the preference survives a small change to assumptions.

Try the 2026 Japanese GP at lap 16. Select Piastri, then open Strategy lab. Compare the fastest schedule with a first stop on lap 18. Increase degradation to 1.5× and repeat. Return to replay to see the recorded events. You can check the forecast for a lap that actually happened. Nobody observed the race with your alternative stop, so the difference between those two schedules remains a simulation.

## Season transfer

All times below are seconds. The development backtest uses 2025. I examined its outputs during development. The 2026 test applies the same fitted models and calibration under a new technical regime. Both are retrospective. The [2025](https://www.formula1.com/en/results/2025/races) and [2026](https://www.formula1.com/en/results/2026/races) results agree with the winner and distance used for every replay. Cancelled sessions and sprints are excluded.

| Measure | 2025 | 2026 |
|---|---:|---:|
| Races | 24 | 23 |
| Driver-lap forecasts | 26,192 | 26,323 |
| Median absolute error | 0.281 | 0.364 |
| 90th percentile absolute error | 6.504 | 12.556 |
| Mean absolute error (MAE) | 2.580 | 9.027 |
| Repeat previous lap MAE | 3.009 | 14.960 |
| Median of up to three recent laps MAE | 3.664 | 10.429 |
| Mean absolute error per km | 0.513 | 1.981 |
| Root mean squared error | 7.504 | 105.886 |
| Within one second | 78.4% | 71.8% |
| Coverage of nominal 80% band | 81.7% | 77.2% |
| Mean band width | 5.490 | 6.540 |
| Races beating previous lap on MAE | 22 / 24 | 19 / 23 |
| Halfway winner picks | 20 / 24 | 13 / 23 |
| Halfway leader wins | 18 / 24 | 12 / 23 |
| Multiclass Brier, model | 0.269 | 0.531 |
| Multiclass Brier, leader prior | 0.448 | 0.840 |
| Winner log loss in nats | 0.560 | 0.905 |

**Why the mean jumped.** In 2026, 79 timed laps took over five minutes, including suspension time and extended garage visits. Those targets alone account for about 63% of total absolute error. Excluding only those targets for a sensitivity check gives 3.332 s MAE. The headline retains all 79. On the 21,571 laps tagged as ordinary dry running, median error was 0.276 s and MAE was 1.172 s. During flagged safety car, virtual safety car and red flag windows, just 7.2% were within a second. An 80% band covered only 46.0% there. Avoid interpreting the overall interval as a guarantee in those conditions.

**Two instructive misses.** At halfway in the 2026 Italian GP the model gave Russell about 81% and Antonelli 6.5%. Antonelli won. In Japan it gave Piastri about 37% and Antonelli 35%. Antonelli won there too. Top-pick accuracy treats these equally. Log loss penalises the first miss much more. The extra correct winner versus backing the leader in 2026 is a single race. This sample does not establish a durable advantage.

## Research and design decisions

- [Aston Martin's account of race strategy](https://www.astonmartinf1.com/en-GB/news/feature/strategically-speaking-f1-strategy-explained-with-tom-mccullough) and the [TUM race simulator](https://github.com/TUMFTM/race-simulation) motivate separate pace, stop loss and opponent state estimates. Real pit timing also depends on the traffic gap after rejoining. APEX shows the approximate rejoin rank at current gaps. It cannot project how rivals will respond.
- [TUM's Monte Carlo work](https://portal.fis.tum.de/en/publications/application-of-monte-carlo-methods-to-consider-probabilistic-effe/) motivates running the same choice under many conditions. APEX uses paired sensitivity trials so both schedules face identical wear rates and pit costs. The ranges are explicit assumptions. A team's forecast would require empirically estimated event, traffic and pit delay distributions.
- [Formula 1's 2026 terminology](https://corp.formula1.com/f1-2026-regulations-terminology-update/) separates Straight Mode, Overtake Mode and Boost. [The FIA's in-season changes](https://www.fia.com/news/refinements-2026-fia-formula-1-regulations-agreed-all-stakeholders) show why even one season may contain different energy rules. An available Straight Mode zone tells us where a system can be used. It does not reveal state of charge, energy targets or actual activation. Changes in circuits, weather and interruptions also confound the season comparison. The backtest cannot assign the drop to a single rule change.
- [2026 strategy benchmarking](https://www.sciencedirect.com/science/article/pii/S2666691X2600045X) jointly considers energy, tyres and pit timing. A [2026 multi-agent study](https://arxiv.org/abs/2602.23056) explores adaptive responses to other cars. Both are useful directions once a simulator reproduces measured pace, overtaking and pit effects. Training an agent against the current clear-air model would reward assumptions that have already failed the five-lap check.
- [State-space tyre modelling](https://arxiv.org/abs/2512.00640) motivates separating latent wear from noisy lap times. Fuel burn, temperature, traffic and driver management can all look like wear. A sensible next experiment is a partially pooled, circuit-specific degradation model that updates during a stint. Compare it against rolling pace on future weekends before adopting it.
- The evaluation follows the time ordering in [Forecasting Principles and Practice](https://otexts.com/fpptr/tscv.html) and reports probability scores following [scikit-learn's guidance](https://scikit-learn.org/stable/modules/calibration.html). These are standard forecasting tools. There is no single official F1 accuracy threshold claimed here.

## Forecast protocol

1. Order the 45 completed 2023–24 races by date. Fit on the first 37 and reserve the last eight for interval and probability calibration. Freeze the model before the two test seasons. No random lap split. Only the driver's own recorded history and field timing already available at the prediction cutoff enter pace features. Replay interpolation and outcome labels are excluded. The archive may contain post-race timing and stint corrections unavailable in a real broadcast.
2. For consecutive driver laps, estimate the next time using three histogram gradient boosted regressors with quantile losses at 0.1, 0.5 and 0.9. Predict the change from the median of up to three recent times, each capped at 1.45× the best so far. Inputs include recent pace, best, spread, tyre age and compound, stint, out-lap indicator, lap count, timing-line position and available field pace. Training excludes pairs with either duration ≥300 s and clips residuals to ±30 s. This limits learning extreme delays. Test scoring includes all consecutive observed pairs. Laps with no following recorded time cannot score a next-lap forecast.
3. Adjust the band using the empirical 80th percentile of the larger lower or upper boundary violation on 8,303 calibration pairs. The 40,271 fitting pairs and the calibration pairs are correlated within races. This is empirical calibration without an exchangeability guarantee. Compare both coverage and width. Error displayed in replay equals forecast minus recorded time. The app computes scaled MAE as the average of absolute error divided by circuit length in kilometres.
4. Estimate race winners 22 seconds after each leader crossing through the penultimate lap. Use the latest complete lap for each driver. Approximate gaps with field pace, and drop stale crossings after the larger of 170 s or 2.1 times recent pace. A driver can reappear after a delay. A regularised conditional logit considers order, gap, first-lap position, relative speed, tyres and race progress. Training uses first across the final timing line as a proxy. Temperature is fitted on the eight calibration races. Test labels use classified winners. The probability mass sums to one at each of 2,783 snapshots, to rounding precision.
5. Score the winner once per GP at floor(completed race distance in laps / 2). This retrospective checkpoint uses actual distance for reporting. The model uses nominal race length for progress. Brier is the sum across drivers of squared probability errors averaged across races, on a 0–2 scale. Log loss is mean negative natural log probability of the winner, with a 1e−12 floor. The leader baseline puts 32/37 on the leader and divides the balance across other entrants. This is the training leader win rate. The small race count makes fine-grained winner calibration claims unreliable.
6. Bootstrap 5,000 paired resamples of whole GPs within each season, recalculating lap-weighted MAE differences. The 95% percentile intervals for improvement over last lap are 0.247–0.585 s in 2025 and 1.698–10.823 s in 2026. Uncertainty is conditional on these seasons. Calendar and team effects may persist between races.
7. Segment targets retrospectively by duration over 300 s, race-control messages, pit in/out, wet tyres, other known dry tyres and unknown. The first match wins. Race-control lap numbers approximate the affected period through one lap after the ending message. Lapped cars and incomplete messages can be mislabelled. These categories are diagnostic and never supplied as advance information.

## Strategy engine

**Pit loss.** Sum the in-lap and out-lap, then subtract the median pace before and after, one reference lap on each side. Require two dry reference laps in each adjacent three-lap window. For fitting, take the circuit median of estimates between 12 and 40 s. Use the pooled 22.57 s if unavailable. Score eligible test stops without trimming the outcome. This is a proxy for net time loss, including tyre warm-up and traffic. It differs from stationary service time.

| Measured component | 2025 | 2026 |
|---|---:|---:|
| Eligible pit cycles | 493 | 403 |
| Circuit estimate MAE | 2.211 s | 3.245 s |
| Pooled estimate MAE | 2.501 s | 3.457 s |
| Five-lap dry windows | 14,396 | 12,248 |
| Tyre trend MAE over five laps | 2.2976 s | 2.8287 s |
| Constant recent pace MAE over five laps | 2.2973 s | 2.8036 s |

**Tyres.** Fit a robust Huber regression on 33,758 dry laps after removing the opening lap, flagged intervals, pit cycles and laps 7% or more above the driver's best eligible time. Demean within driver and GP. The shared track/fuel trend is −0.05238 s per lap. Additional slope per lap of age is 0.04553 s for soft, 0.04637 for medium and 0.04131 for hard. These associations do not establish causal compound performance. Test the summed next five laps on uninterrupted dry stints using the last three laps' median plus the fitted net trend. Restricting to uninterrupted windows is an easier retrospective test, and the trend still failed to improve on constant pace. Windows overlap.

**Comparison.** Enumerate zero, one and two more stops, from the next lap through the penultimate lap. Sum compound offsets, accumulated age penalties and pit loss. Common base pace and track evolution cancel in differences. The menu selects an alternative first stop and minimises the remaining cost. In 1,500 seeded trials vary each compound's degradation independently and uniformly from 70% to 130% of its selected value, and net loss by ±2 seconds. Report the fraction favouring the reference and 10th–90th percentiles of alternative minus reference cost. This is a stress test under those assumptions. A displayed 100% means all sampled variations agreed. It is not a measured probability of success. No forecast of future weather, pit queue, safety cars, collisions, undercut traffic, actual tyre inventory, energy deployment or opponent reactions enters this comparison.

**Constraints.** Apply the two-compound dry rule unless wet or intermediate tyres have been used, with medium or hard assumed to cover the mandatory race specification. The lab assumes fresh replacement sets. It requires three sets for Monaco in 2025, removed for 2026. Qatar uses approximate per-set caps of 25 laps for 2025 and 27 for 2026 with reported starting tyre age. Formation, deleted or exceptional laps and event-specific inventory cannot be adjudicated here. Stint changes can include red-flag changes. See [FIA 2025 Article 30.5](https://www.fia.com/system/files/documents/fia_2025_formula_1_sporting_regulations_-_issue_4_-_2025-02-26.pdf#page=38), [FIA 2026 Section B](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_b_sporting_-_iss_06_-_2026-04-28.pdf#page=57), [Pirelli on Monaco](https://press.pirelli.com/the-jewel-of-formula-1-history-and-glamour-at-the-monaco-gp/), [Qatar 2025](https://press.pirelli.com/a-maximum-of-25-laps-per-tyre-set-in-qatar/) and [Qatar 2026](https://press.pirelli.com/antonelli-claims-tenth-win-of-the-season-in-qatar).

## Timing and mapping provenance

- [OpenF1](https://openf1.org/docs/) supplies sessions, results, drivers, laps, tyre stints and race control. [FastF1](https://docs.fastf1.dev/) is useful for higher-resolution telemetry when the upstream archive is available. Its upstream historical index returned HTTP 401 in this environment. No FastF1 software was installed. Public timing does not supply team-private telemetry.
- [Jolpica](https://github.com/jolpica/jolpica-f1/blob/main/docs/endpoints/laps.md) supplied 1,002 Miami 2025 driver laps after OpenF1 returned 559 rows. The timeline accumulates durations from a common origin. Sector readings are blank. Targeted fixes cover Lindblad L3–4 in Zandvoort 2026, Lawson L1 in Las Vegas and eight drivers L21–22 in Qatar. Missing starts use the next recorded start minus elapsed lap time. An extra Sainz lap in Silverstone 2026 beyond his classified 51 laps is dropped. Repaired timing is retrospective and can differ slightly from a live feed.
- [f1data](https://github.com/martintxortiz/f1data) provides reference coordinates, lap lengths, speed profile, turns, boundaries and aero zones, with inputs including MultiViewer, OpenF1 and FIA maps. Reference geometry uses 2025 layouts plus Madrid and Sepang in 2026. The viewer preserves aspect ratio and rotates to fit. Sector timing anchors movement along a reference speed curve. Where sectors are missing, it uses the entire lap. Marker locations use recorded outcomes for animation only. Actual GPS, pit lanes, precise stops during red flags and year-specific layout revisions are not reconstructed. The Straight Mode layer is available for 16 races in 2026. Zone endpoints may be approximated by turns.
- This is an independent local research build. Check source terms before redistributing timing or circuit data.

## Reproduce locally

Open **Apex.html** directly in a modern browser. No server or software installation is needed for playback. Use the Grand Prix name to switch races. Select a driver, drag the timeline or use arrow keys. The accuracy page can export each year's forecast rows.

The project retains the data cache locally. Tested with Python 3.13.3, NumPy 2.3.2, SciPy 1.16.1, scikit-learn 1.7.1 and requests 2.32.4. The source bundle includes the recorded input manifest. To rebuild from the cache, run these commands in the project directory.

```sh
python3 -B model.py
python3 -B score.py
python3 -B pack.py
python3 -B verify.py
```

The source archive omits the raw cache. To populate an empty cache from public services, the optional network steps are `fetch.py`, `extend.py`, `miami.py` and `repair.py` in that order. Use them only when a data download is intended. Upstream revisions may change scores. The historical result checks are in `official.json`. The optional `check.py` browser test uses the installed macOS Google Chrome and websocket-client.

## Reading the circuit and driver graphics

Circuit and Sectors share the same reference line. A turn label reports the sector, distance along the lap scaled to the published length and interpolated reference speed. The speed belongs to the reference lap. Vehicle positions between timing points are estimates. Contours, kerbs, trees and buildings are illustrative and carry no surveyed elevation or location information. These graphics do not enter the model.

The interface embeds [Formula 1 team marks](https://www.formula1.com/en/teams) and [driver portraits](https://www.formula1.com/en/drivers) for offline viewing. The source archive records individual URLs in `assets/sources.json`. The archive also includes the SIL Open Font License texts for Inter and Barlow Condensed. Check the original media terms before redistribution.
