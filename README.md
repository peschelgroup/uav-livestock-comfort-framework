# Computational supplement

## [Open the interactive model explorer →](https://peschelgroup.github.io/uav-livestock-comfort-framework/)

Compare grouped and solitary encounters, adjust model inputs, and watch the UAV approach, retreat, and retry. The explorer runs in your browser with no installation.

This package accompanies *A Comfort-Based Decision Framework for Autonomous UAV Approach to Livestock* by Lainey M. Graff and Joshua M. Peschel.

The model uses a 0.60 m approach endpoint, distance-based speed regulation, an acoustic contribution estimated from separation, a position-based downwash boundary, and a context contribution combining handling tolerance, enclosure, clutter, and changes in companion distance. The controller simulates braking, outward retreat, observation, and retry along the approach corridor. Both initially grouped and confirmed solitary animals are included. The baseline uses a five-meter companion-separation scale and coefficient of 0.25. G is zero for an unchanged grouped encounter or an animal that starts alone. An increase in neighbor distance produces a negative context contribution. Confirmed loss of all companions after a grouped start gives G=1.

Read `supplementary/Supplementary_Material_S1.pdf` for equations, settings, scenarios, figures, and numerical results. The equation numbers match the manuscript.

## Reproduction

Use Python 3.12 and install the dependencies in `requirements.txt`. From the package root, run:

```sh
python source/run_tests.py
python source/run_monte_carlo.py
python source/build_figures.py
python source/build_supplement.py
python source/validate_package.py
```

The Monte Carlo study varies the social coefficient over 0 to 1 alongside the other listed parameters. The baseline coefficient remains 0.25. The Monte Carlo script runs four worker processes. It regenerates two Latin hypercube blocks of 4,096 configurations using seeds 271828 and 314159. The supplied parameter file in `inputs/` provides the corresponding design for comparison.

## Results

- Structured evaluation: 136 simulations in 25 families, with 1,048 checks passing.
- Monte Carlo evaluation: 8,192 configurations, 40,960 trajectory cases, and 65,536 endpoint-score calculations.
- Every sampled configuration admits the 0.60 m endpoint.
- All undisturbed and temporary calmness-loss cases complete approach or retreat and retry.
- Persistent companion absence triggers retreat and waiting in 7,537 grouped configurations. The other 655 complete approach.
- The median completion times are 74.0 s without interruption and 131.5 s with one retreat and retry.

The 51 named trajectory CSVs include signed motion, score contributions, validity flags, controller modes, and clearance reserves. JSON files retain the complete structured configurations, events, and braking records. `docs/data_dictionary.md` defines units and fields. `docs/model_scope.md` describes the simulated task. `docs/provenance.md` identifies the model inputs and figure sources.

`SHA256SUMS.txt` lists the distributed file hashes. Regenerated PDFs can have different file hashes because of PDF metadata. Numerical checks compare the result values.
