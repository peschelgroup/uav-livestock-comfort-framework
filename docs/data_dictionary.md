# Data dictionary

## Structured runs

`deterministic_runs.json` contains 136 objects. Each object retains the complete configuration, scenario, event sequence, stopping records, outcome, and numerical checks. `structured_runs.csv` provides a flat index of the same runs.

- `id`, `name`, `scenario`: run identifiers and scenario labels.
- `solitary`: true for an animal confirmed solitary at encounter start. The initial classification is retained throughout an encounter. A grouped encounter with subsequent confirmed companion absence is represented by its scenario inputs and G=1, rather than changing the recorded initial classification.
- `success`, `end_reason`, `final_state`: completion outcome, reason, and final controller mode.
- `completion_s`, `first_hold_s`: seconds from simulation start. Completion includes the final two-second hold. A terminated run continues through braking and the terminal reporting interval.
- `retreats`, `retries`, `attempts`: completed retreats, retries started, and approach attempts.
- `final_d`: final radial separation in meters.
- `minimum_surface_gap`: minimum reserve beyond the required surface clearance, in meters. Add the configured `margin` to obtain the available surface gap after allowances.
- `minimum_wake_gap`: horizontal distance outside the configured wake boundary, in meters.
- `minimum_endpoint_gap`: radial distance remaining above the endpoint separation, in meters.
- `max_acceleration`: maximum absolute horizontal acceleration in m/s².
- `max_inward_speed`, `max_outward_speed`: realized radial speed magnitudes in m/s.
- `min_score`, `max_score`, `max_D`: dimensionless score and adverse-change extrema.
- `config`: complete parameter values. Lengths are meters, times seconds, velocities m/s, accelerations m/s², and reference sound levels dB(A).
- `events`: mode changes and their times, separations, reasons, and retry counts.
- `retreat_records`: request, braking, destination, and completed-withdrawal records.
- `stop_records`: stop-request time, stop time, horizontal travel, and stopping-distance bound.

`test_checks.json` stores 1,048 named assertions with pass flags and details. `test_summary.json` reports case, family, check, and saved-trace counts.

## Named trajectory CSVs

The 51 named CSVs, such as `calm_grouped.csv` and `nominal_solitary_5_1.csv`, contain one row per update.

- `time`: seconds from encounter start.
- `d`, `rho`: radial and horizontal UAV-to-animal separation in meters.
- `velocity`: signed horizontal speed in m/s, positive inward.
- `closing_speed`: realized radial closing speed in m/s, positive inward.
- `desired_closing`: signed radial speed request before the motion bounds, in m/s. Negative values request withdrawal.
- `desired_horizontal`: horizontal request after the stopping-path calculation, in m/s.
- `applied_horizontal`: delayed horizontal request applied to the bounded-motion calculation, in m/s.
- `score`, `p_S`, `B`, `G`, `D`: dimensionless Comfort Score, acoustic contribution, context contribution, companion-separation contribution, and adverse-change quantity. Unavailable score inputs are written as nan and read as missing values.
- `state`: OBSERVE, APPROACH, HOLD, RETREAT, or END.
- `phase`: BRAKE or WITHDRAW during retreat.
- `retry`, `attempt`: retry and approach-attempt counters.
- `valid`, `calm`, `hazard`: prescribed input-validity, calmness, and hazard flags.
- `surface_gap`: reserve beyond the required surface margin, in meters.
- `wake_gap`: distance beyond the configured wake boundary, in meters.
- `corridor_denied_steps` (run summary): number of observation updates where the outward corridor prevents starting an approach.
- `reference_established` (run summary): whether the initial encounter reference was captured.
- `observation_target`: selected radial retreat destination in meters, nan before selection.

## Monte Carlo records

`monte_carlo_parameters.csv` contains 8,192 configurations. `sample` is the shared identifier and `batch` identifies one of the two seeded blocks. `contour` is the selected mean-downwash fraction and `wake` is the resulting total screening radius in meters. `cap`, `slow`, `brake`, `delay`, `error`, `extra`, `transfer`, `ell_g`, `neighbor`, and `level_ref` correspond to the parameter ranges in Supplementary Table S6. `neighbor` is the initial nearest-companion distance d_NN,0. `ell_g` is the increase in companion distance required for G to reach one. `H` is integer handling tolerance. Coefficients and direction strength are dimensionless.

`monte_carlo_runs.csv` contains five rows per configuration. `solitary` and `scenario` identify the social setting and disturbance. Scenarios are `nominal`, `calm`, and the grouped-only `absence`. `completion_s` is seconds. `retreat_count` and `retries` are counts. `surface_reserve_m` is reserve beyond the required clearance. `wake_gap_m` and `endpoint_gap_m` are distances in meters. `endpoint_score`, `B`, and `G` describe the initial context at the configured 0.60 m endpoint, rather than the final disturbed state. Consequently G=0 in these reference-score columns for both social settings. A persistent companion-absence trajectory can still reach G=1 during the run. `max_D` is the trajectory maximum. `physical_checks` combines clearance, endpoint, acceleration, and stopping-bound checks.

`monte_carlo_scores.csv` contains eight rows per configuration, crossing both social settings with all four enclosure and clutter combinations. `score` is the Comfort Score at the configured endpoint. `index`, `B`, `G`, and `p_S` are dimensionless. `monte_carlo_summary.json` reports extrema, quantiles, block comparisons, and completion counts.

## Inputs and equations

`inputs/near_wake_boundaries.csv` retains the candidate contour transfers. Radius and allowance columns are meters, mean vertical-flow screening levels are m/s, and `threshold` is a dimensionless fraction of the hover-velocity scale. The generator reconstructs the contour radius, adds the sampled allowances, and rounds upward to centimeters.

`inputs/monte_carlo_parameters.csv` is the reference draw set. The regenerated copy is written to `data/monte_carlo_parameters.csv`. `supplementary/equations.tex` contains the exact manuscript equations. The matching high-resolution typeset panels are in `source/assets/`.
