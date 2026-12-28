# Showcase resources

[The catalog](catalog.json) maps logical asset IDs to trusted native scene files and the top-level Ray forms each one needs.
The application selects this directory. An instance can request only an ID in the catalog.
An ID stays the same when a file moves. Different instances can refer to the same asset.

Five of the example scenes and their local includes come from [Ray at 46f71555](https://github.com/splativerse/ray/tree/46f71555/scenes), under the accompanying [license](LICENSE).
They form an independent set of application examples. The original Ray scenes remain available as standalone renderer tests.
The Utah teapot uses Martin Newell's 1975 patch data.
Keep authored assets and includes here. Generated caches and user output belong outside this tree.

- `showcase/minimal` is native to this application. It uses a camera, one sphere and one point light.
- `showcase/cornell` exercises an emissive room and mirror spheres.
- `optics/gem-spectrum` exercises faceted gems and dispersion.
- `showcase/basic` exercises analytic shapes, a patch mesh and reflections.
- `showcase/lighting` exercises point and spot lights, patterned illumination and glass.
- `showcase/teapot` exercises transmission and caustics through tessellated patches.

The catalog format `ray.scene/1` selects a complete local scene. A future adapter for composable instances will need explicit bounds and policies for floors, cameras and global lights.

## Rooms on terrain

The [assembly catalog](assemblies/catalog.json) lists local Ray includes,
their camera offsets in metres and focal lengths in millimetres. Each
[placement](placements/190/1-plates-sea0.11.jsonl) is a geographic scene
node. Bodies resolves the named instance for the active terrain and
provides the floor centre to the include. The planet supplies light, sky
and gravity. An assembly owns its local geometry and clearings.

On kept system 190 try `go p12 meadow` or `go p12 annex`. Both instantiate
the same [Cornell room](assemblies/cornell.inc) at different surveyed
locations. Walk east through the opening. Only the chosen room loads.
The adapter currently uses the original tangent axes and accepts sites
within 50 km of the drawing origin. Recheck the floor height when the
terrain generator changes.

The room and its brilliant cut mesh come from Ray's
[planet examples](https://github.com/splativerse/ray/tree/main/scenes/planet)
under the accompanying license. The room leaves a clear aisle through its
centre and measures every offset from its own floor.
