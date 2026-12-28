# Compare open and sheltered water

At a liquid coast, run `tool wind-fetch 9 65 0`. This compares a 9 m/s
wind blowing toward 65° with calm at the same simulated time. Open the
HTML reports and scroll to **Saved comparison**. The table stays fixed
when you explore a different bearing on the map.

The diagnostic follows a straight line parallel to the wind through
Ray’s initial water probe. In the central 60% of the grid, it stops at the
first dry cell in either direction. It takes points 10% and 90% along
that wet stretch, rounded to the nearest half-cell. Both speeds use these
same two locations.

Each point must have a measured upwind shore on all five bearings. The
shorter direct and Gaussian-weighted distances must each span four cells
or more, and both longer distances must be at least twice their shorter
counterparts. This tests **fetch** under a common wind. Actual wind
blocking by terrain, swell from outside the map and sub-cell shoals are
outside the model.

In `wind-fetch.json`, each `details.results[].contrast` has either
`status: "available"` with `sheltered` and `open`, or `status: "unavailable"`
with a reason. Coordinates are signed metres east and north from
`details.inputs.address`. Ray evaluates the spectrum
directly at all three measured fetches on the same grid. Only interactive
map exploration uses table interpolation. Slope variances are dimensionless
and can respond differently from RMS height in metres.

An older sampler may supply just the initial `probe`. Its report keeps
the original measurement and identifies the comparison as unavailable.
Rebuild Ray’s `wind_fetch` target to enable the comparison.

See the [programming guide](../programs/README.md#tool-registration-and-composition)
for setup, replay and output paths. The standalone Ray report supplies
the map and wave table. Splativerse adds the saved comparison.
