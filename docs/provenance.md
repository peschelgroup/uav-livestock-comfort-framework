# Model inputs and figure sources

The supplement uses the current 0.60 m endpoint controller and the manuscript equations. The structured suite and Monte Carlo study were rerun for this package. `data/manuscript_comparison.json` records agreement with the main-paper computational records.

## Published inputs

- DJI (2013), *Phantom 2 User Manual V1.00*, and DJI (2014), *Phantom 2 Series Upgrade and New Spare Parts*: reference platform dimensions.
- Hui et al. (2021), DOI 10.3390/ijerph18178893: Phantom 3 sound-level graph used for the 59.7 dB(A) reference at 10√2 m.
- Wolf et al. (2024), DOI 10.1007/s00348-024-03880-3: measured near-wake contours used in the lateral screening-boundary transfer.
- Kondo et al. (1989), https://hdl.handle.net/2115/48928: observations of nearest-neighbor spacing in cattle, cited as context for the measured distance input.
- Reynolds (1999), https://www.red3d.com/cwr/steer/gdc99/: arrival behavior underlying the distance-based speed rule.
- Young et al. (2022), DOI 10.1007/s12369-021-00783-9: underbody arm arrangement.

The numerical direction weights, separation scale, companion-separation coefficient, scoring references, observation criteria, and controller settings follow the manuscript configuration. The baseline social coefficient is 0.25. The initial neighbor-distance reference is recorded before approach. The sound transfer, free-field correction, and wake-contour transfer use the assumptions described in Sections 3.2 and 5 of the main paper.

## Figures

The framework, geometry, direction, and endpoint figures reproduce the manuscript artwork. The controller figure omits the redundant notes below the sequence. `source/build_figures.py` regenerates the trajectory and Monte Carlo figures from the current data and adds the social-context and interruption comparisons. All use grayscale, distinct line styles, and readable labels.

`source/assets/equation-*.png` retains the manuscript's typeset equations as high-resolution panels. The editable equation source is `supplementary/equations.tex`. `source/build_supplement.py` combines those panels with regenerated tables and figures.

Figure 6 and Supplementary Figure S3 compare a calmness interruption with an imposed three-second companion-distance increase. The companion-distance change directly causes the score dip. Calmness triggers retreat without directly altering the score. Both interrupted runs have the same separation trajectory under the baseline settings.
