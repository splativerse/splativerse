# Compare mineral blocks at equal population

Build the sibling Bodies checkout with Life enabled, Ray with its land
library and the usual application launcher. Use a C++17 compiler, Qt 6,
NumPy, SciPy and Matplotlib. From the application checkout choose new
directories for the recording and the survey.

```sh
./splat journey woodland --output /tmp/block-walk
sh tests/block_field/run.sh /tmp/block-study ../ray /tmp/block-walk
```

The second argument is the Ray source directory with its build in
`build/`. Omit the last argument to measure the provider without a
display. Run `./splat journey fragments` separately for the dry world
and frozen control, including a light on the ground and ascent.

[Compare the recorded views and map](../../docs/reference/milestone-6.md#where-do-boulders-collect).
The [sampler](terrain.cpp) uses the plate terrain library to read five
by five level-zero pages on one cube face per site. The extra ring supplies
plant contacts. [The comparison](measure.py) sends the same centre, sea
level, wet taps, grade, host, epoch and halo to the ordinary surface
worker twice. The second request adds four edge heights. It checks area
limits on instance counts, plant totals and wet exclusions.

- `cells.csv` records height, grade, wet fraction and mean edge elevation
  minus central elevation. Positive differences indicate local hollows.
- `blocks.csv` records proposed centres and IDs before Ray checks support.
  Rejection can leave room for a later candidate. New blocks can appear.
- `summary.csv` compares site totals and adjacent occupied dry cells
  against 1,000 shuffles within each window.
- [The plotter](population.py) produces `pairs.csv` and `population.png`.
  Each unordered pair counts once, including across page edges.
  Compare 1,000 uniformly sampled subsets without replacement at the new
  population size. The middle panel uses a draw with a median pair count.
  Distances are planar in nominal chart metres and ignore elevation.
- [The walk check](check_walk.py) compares three central page totals and
  two complete nearby searches with the wider chart. Counts for chips can
  change when Ray checks individual placements.

The fixed windows test reproducibility and local concentration. They do
not establish a universal frequency of boulders or a transport history.
