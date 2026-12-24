# APEX design

## Following the race

The circuit takes the largest area. On wide screens the leaderboard stays on the left, so drivers can be compared while the map moves. Playback sits below the track. The lower panel connects the selected driver to the next forecast and its recent errors.

On phones the map and playback come first. The selected driver's name opens the driver picker without a scroll through the standings. The forecast, chart and full running order follow in reading order.

## Visual language

- Use Inter with tabular numerals for comparisons. Reserve Barlow Condensed for circuit names, driver names, positions and the predicted lap time.
- Use white surfaces, ink text and restrained grey dividers. Reserve red for the main playback control, active navigation, forecast trace and fastest strategy. Pair the forecast colour with a dashed line.
- Keep the selected driver's code and race position visible against a dark label. Tie portraits and team marks to the constructor entered at that event. Keep tyre letters readable independently of the ring colour.

## Reading the map

Use the same reference geometry for the map and calendar outlines. Draw scenery beneath the road and keep turn labels, selection and controls above it. Keep the scale and interpolation disclosure visible. Corner speeds describe the reference lap. The surrounding terrain has no role in the prediction model.

## Checks

Run `python3 -B pack.py` and `python3 -B verify.py` after changing the interface. Run `python3 -B check.py` on the configured test machine for browser checks. Inspect the phone and laptop captures, especially names, control spacing, chart labels and crowded turns.

## Dark mode and finish distributions

The theme uses graphite surfaces and light text for timing, track controls and tables. Repaint the terrain palette when changing themes. Keep the red dashed forecast distinct from the solid recorded trace. Keep team colours consistent across themes and brighten dark marks for contrast.

The Finish panel shows a distribution for the selected driver. The separate order table makes it possible to compare every active driver. Label near-term hazards separately from whole-race podium probabilities.
