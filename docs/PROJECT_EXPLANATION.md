# Detailed project explanation

## 1. Project identity

**Project title:** FloodSense — Aurora FloodSafe: Adaptive Evacuation and Vertical Refuge Planning in a 3D City

**Subject:** Computer Graphics and Virtual Reality / Experiential Learning

**Project aim.** Build a navigable and editable 3D simulation in Blender that shows how flooding changes the accessibility of a city, computes alternate evacuation assignments under capacity constraints, and visualizes an additional upper-floor refuge strategy.

### One-sentence explanation

FloodSense converts a procedural Blender city into an educational flood emergency decision-support model that connects terrain analysis, graph routing, shelter allocation and 3D visualization.

## 2. What real problem does the project address?

A regular evacuation plan may direct people to a nearby shelter along roads that later become flooded. A road graph changes when parts of the road network are unusable. Some shelters may become unavailable, while others may have available capacity but cannot be reached from a neighborhood.

There are three related questions in the project.

1. **Where could inundation extend at different water levels?** The model uses terrain elevation and connectivity to the river.
2. **Which residents can be allocated to destinations using the remaining road network?** The model excludes closed road links and applies shelter capacity constraints.
3. **Where could additional refuge candidates be proposed for residual demand?** The model evaluates the estimated elevation and capacity of candidate upper-floor sites and selects up to three using a greedy coverage strategy.

The USGS Flood Inundation Mapping Program describes mapping the extent and depth of flooding for a range of water levels. FEMA has also published an approach to identifying at-risk roadways and evacuation routes. These establish the relevance of combining inundation and transport accessibility. This academic project uses a synthetic city and independent scenarios to explore that relationship. [USGS flood mapping](https://www.usgs.gov/mission-areas/water-resources/science/flood-inundation-mapping-fim-program), [FEMA roadway exposure guidance](https://www.fema.gov/sites/default/files/documents/fema_Identifying-at-risk-roadways-evacuation-routes_region-three_06-2021.pdf).

## 3. Original GitHub project and modifications

The base repository is [Procgen Maps](https://github.com/Beneking102/bene-proggen-maps), an open-source Blender add-on licensed GPL-3.0-or-later. Its generated city includes streets, terrain, buildings, a river, bridges, parks, vegetation and procedural materials. It exposes a structured road graph and building plans in Python.

The Aurora extension uses a customized Metropole preset and seed 38 to produce the demonstrator. It adds an elevated maglev railway, animated trains, solar rooftops, the Helios renewable campus and a wind farm. These assets give the project a substantial urban environment. The flood experiment evaluates the road graph and buildings; it does not model emergency transport on the railway or real energy systems.

The strongest new contribution is FloodSense. It transforms the upstream layout into input data for an inundation and evacuation experiment.

| Inherited from the base | Custom FloodSense contribution |
|---|---|
| Procedural terrain and meandering river | Elevation raster, river-connected flood extent and depth classes at four water levels |
| Road graph and street meshes | Road-depth samples, blocked-link detection and dynamic weighted routing |
| Buildings and city blocks | Synthetic resident cohorts and additional upper-floor refuge candidates |
| Procedural materials and render setup | Colored flood overlays, route ribbons, marked destinations and two synchronized-by-stage scene representations |
| Camera and world generation | Decision-support visualization, animated cohort tokens, quantitative comparisons and exported result files |

There is no claim that priority-flood, Dijkstra or greedy coverage are new algorithms themselves. The contribution is the integration, custom modeling pipeline, scenario analysis and implementation within a single Blender project.

## 4. The virtual environment

The city covers approximately 640 m in urban diameter and sits on terrain approximately 1,344 m wide. The central flood study raster covers coordinates from -340 to +340 m along both axes. It has 137 sample positions across each axis at 5 m spacing, for 18,769 cells.

The underlying city has 72 building shells and 293 road graph edges. Six countryside links are excluded from the evacuation calculation, giving 287 analyzed urban links. The simulation has six permanent hypothetical shelters and 3,209 synthetic occupants.

### Two Blender scenes

**01 | Flood emergency / 3D city**

This scene shows the complete urban environment. Colored flood surfaces appear in the affected areas, road closures are marked in red, routes are marked in green, and proposed upper-floor refuge roofs have amber markers. The scene is editable in Blender. The viewpoint uses a perspective camera and can be changed by orbiting or zooming.

![Severe scenario in the city](../results/FloodSafe_3D_City.png)

**02 | FloodSafe / Incident command map**

This scene uses an orthographic camera and editable map geometry. It visualizes the same scenario data as the city, with depth colors, road links, available shelters, proposed refuges, demand origins, animated sample cohorts, and comparison bars.

![Command map with the +4 m scenario](../results/FloodSafe_4m_Command_Map.png)

## 5. How the algorithm works in simple language

### A. Generate the virtual city

The upstream generator constructs terrain, roads, building footprints and a river. The extension uses the generated terrain mesh and the road graph as its data inputs.

### B. Make an elevation map

The terrain is sampled at regular 5 m intervals. Every cell stores an elevation. The solver also defines an artificial low-water reference surface along the river. It checks flood rises of 0, 2, 4 and 6 metres relative to that reference.

Imagine a valley separated from the river by a ridge. Just because the valley is below the river level, it should not automatically be filled if there is no path through sufficiently low terrain. The algorithm therefore begins at river cells and propagates flood connectivity across the four neighboring grid cells. It records the lowest rise needed for water to reach each cell.

For each stage, a cell has a positive modeled depth only when it connects to the river and the water surface is above its elevation. The visualization uses three visible depth classes, starting above 0.05 m.

### C. Evaluate roads

A street is represented as a graph edge joining two intersection nodes. The program samples points along every urban street segment at intervals of up to 2.5 m. It compares the model's water surface with the approximate road surface elevation. The maximum depth on that road is recorded.

If this depth is at least 0.25 m, the link is classified as closed for the educational experiment. This configurable threshold is a model assumption. It is not a general public safety recommendation.

### D. Allocate residents to shelters

The program creates cohorts from building floor counts and groups them at nearby graph nodes. This makes 3,209 synthetic occupants across the city. Six hypothetical shelter locations are selected from high-lying, geographically separated street nodes. Each starts with capacity 616.

The fixed comparison plan is allocated at low water using distance-only shortest paths. Its assigned paths are subsequently checked against each scenario's road closures and shelter availability.

The adaptive plan first removes closed edges and unavailable shelters. Dijkstra's algorithm searches the remaining graph for routes. The route weight increases with length, shallow-water depth and currently assigned demand. Origins with fewer choices are processed first. Cohorts can be divided across destinations when a shelter has insufficient remaining capacity.

### E. Propose vertical refuges for residual demand

After regular shelter allocation, some cohorts remain unmatched. The project identifies buildings with at least three floors, estimates an upper-floor elevation from the procedural building height, and estimates a hypothetical capacity from the footprint. A site must be high enough relative to the modeled flood surface.

For residual demand, the program repeatedly evaluates reachable candidate sites through open road links. It chooses a candidate with the greatest modeled coverage, breaks ties using weighted route cost and maintains spacing between selected locations. It adds up to three sites and preserves the earlier regular assignments.

Some isolated origins can receive a same-node refuge assignment. That is an abstract in-place or local-destination option within the model. The solver does not determine indoor walking paths or certify the safety of a real building.

### F. Convert calculations into visible graphics

The numerical flood raster becomes blue mesh surfaces in the map and 3D city. The graph edges become color-coded road ribbons. Shelter and refuge points become green and amber markers. Stage-specific statistics become labels and bar charts. Some allocated cohorts become animated markers using keyframed positions along the route.

The Timeline changes visibility between independent stages at frames 1, 121, 241 and 361. The model computations are performed beforehand and stored as scenario data so the finished Blender file can demonstrate the results offline.

## 6. Results and interpretation

| Modeled rise | Closed links | Inundated area | Fixed routes | Adaptive routes | With proposed refuges | Unassigned after both interventions |
|---:|---:|---:|---:|---:|---:|---:|
| 0 m | 0 | 0.00 ha | 3,209 | 3,209 | 3,209 | 0 |
| 2 m | 41 | 7.37 ha | 2,811 | 2,811 | 3,029 | 180 |
| 4 m | 216 | 34.66 ha | 730 | 1,053 | 1,436 | 1,773 |
| 6 m | 264 | 42.19 ha | 283 | 518 | 901 | 2,308 |

At the 4 m stage:

- 216 of 287 links are classified as closed, leaving 71 modeled road links open.
- The fixed strategy retains feasible paths for 730 people.
- Adaptive road routing assigns 1,053 people to available shelters, increasing assignments by 323.
- Three proposed upper-floor refuge sites assign another 383 people, increasing the combined total to 1,436.
- The difference from the fixed plan is 706 modeled destination assignments, or 706 / 730 × 100 = 96.7%.
- 1,773 of the modeled 3,209 occupants are still unassigned.

This final point is especially important. The result demonstrates that the algorithm improves modeled accessibility under constraints, while showing remaining unmet demand. The method does not establish actual evacuation or rescue outcomes.

At +6 m, only two permanent shelters remain available. The combined plan reaches 901 assignments, compared with 283 under the fixed plan. The severe disruption also demonstrates why additional capacity and emergency response would still be needed beyond the modeled options.

## 7. Why this is a Computer Graphics and VR project

| Graphics concept | Application |
|---|---|
| Procedural geometry | Generate a city from a deterministic layout and terrain rather than manually modeling every asset |
| Coordinate transformations | Translate model coordinates into world positions, using graph node positions and scene elevations |
| Mesh generation | Construct 3D flood quads and line ribbons from raster cells and graph edges |
| Color mapping | Encode flood depth, closed roads, feasible routes and different destination types |
| Perspective projection | Present the 3D urban environment using a perspective camera |
| Orthographic projection | Present the incident command map with no perspective distortion |
| Keyframe animation | Animate a subset of cohort route markers and switch scenario layer visibility |
| Real-time viewport interaction | Orbit, pan, zoom, change scenes and scrub the Timeline |
| Rendering | Cycles produces the supplied high-resolution visual results with materials and scene lighting |

The project supports interactive exploration using Blender's viewport. A physical VR headset demonstration has not been tested.

## 8. What was validated?

The program and scene verifier checked all stages for:

- Graph path connectivity from each assigned origin to its recorded destination.
- Exclusion of closed road links from the adaptive assignments.
- Preservation of the total number of modeled occupants, including residual demand.
- No allocation beyond shelter or proposed refuge capacity.
- Nondecreasing flooded area as the modeled water rises.
- Correct scenario-layer visibility at the four Blender Timeline markers.

The final Blender scene was opened in Blender 4.5.14 LTS, and the three supplied renders were generated using Cycles with NVIDIA RTX 3050 OptiX. The validation summary is in [results/validation.txt](../results/validation.txt).

## 9. Limitations and future extension

The terrain is generated procedurally and the occupants, flood stages and destination capacities are synthetic. The flood solver estimates terrain-connected inundation rather than velocity, time, drainage or fluid dynamics. Road closure is based on a simplified model threshold. Buildings are represented by footprints and floor heights, without indoor evacuation, structural assessment or verified refuge suitability. The route weights are a congestion proxy, without a calibrated traffic simulation.

A future research extension could use validated GIS terrain and road data, observed flood forecasts, accessibility and refuge safety data, or explicitly simulated floodwater and traffic dynamics. Those additions would require domain-specific verification before use in real emergency decisions.

## 10. What to remember for the oral presentation

The project transforms a visible urban environment into a numerical decision system. The flood calculation determines which roads can still be used. The road algorithm computes where groups can be assigned. Shelter capacity and residual demand determine whether additional sites are proposed. Both Blender scenes visualize the results of these calculations.

The central evidence is the +4 m comparison of **730 → 1,053 → 1,436** modeled assignments, with all constraints checked and unassigned demand explicitly reported.

For the actual live steps and likely viva questions, read [DEMO_AND_VIVA.md](DEMO_AND_VIVA.md). For exact formulas and implementation, read [TECHNICAL_DESIGN.md](TECHNICAL_DESIGN.md).
