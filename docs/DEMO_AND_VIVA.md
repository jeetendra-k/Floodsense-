# Demo script and viva preparation

This guide is for a presenter who has not written every line of the implementation. Explain the project using the working Blender file, the model limitations and the traceable results. Do not memorize the detailed code. Understand what enters the calculation, what happens at each stage and what the output means.

## 1. Before the presentation

1. Install Blender 4.5 LTS or newer, or use the installed portable Blender executable.
2. Open [Aurora_FloodSafe.blend](../project/Aurora_FloodSafe.blend) in Blender.
3. Check that the default scene selector reads **02 | FloodSafe / Incident command map**.
4. Verify that frames 1, 121, 241 and 361 display the corresponding stages. Enter numbers in the **Current Frame** field in the Timeline header. Click the field, type the number and press Enter.
5. Change to **01 | Flood emergency / 3D city** once to confirm the city scene loads. On switching scenes, enter the same frame again because each scene has its own Timeline.
6. Keep the supplied [city render](../results/FloodSafe_3D_City.png), [command-map render](../results/FloodSafe_4m_Command_Map.png) and [results CSV](../results/scenario_results.csv) ready for reference. The finished .blend works offline.
7. Return to frame 1 in the 3D city scene for the start of the demonstration.

### Blender controls

| Action | Control |
|---|---|
| Switch between city and analytical map | Scene selector at the top right, choose scene 01 or 02 |
| Jump between flood stages | Type 1, 121, 241 or 361 in the Timeline frame field |
| Start/pause animation | Spacebar while the mouse is over the viewport or Timeline |
| Orbit the city | Middle mouse button drag |
| Pan the city | Shift + middle mouse button drag |
| Zoom | Mouse wheel |
| Return to camera view | NumPad 0 |
| Render active scene at the current frame | F12 |
| Leave the render window | Esc |

The animation displays four precomputed independent stage tests. The model is rebuilt using the source scripts, rather than recomputing when the Timeline is scrubbing.

## 2. Five-minute presentation

### 0:00–0:45 — Introduction and problem

Say:

> Good morning. Our experiential learning project is FloodSense, also called Aurora FloodSafe. It is an adaptive flood evacuation and vertical-refuge planning prototype implemented in Blender using Python.
>
> During flooding, the shortest road route may no longer be available. Residents may become disconnected from shelters, and shelter capacity is limited. Our objective is to visualize these changing urban conditions and compare different destination assignment strategies in one large interactive 3D environment.

Show the city at **frame 1**. Point out the terrain, roads, river, buildings and the wider town. Mention that the inherited city generator is Procgen Maps, and that the original project was customized into the Aurora environment.

### 0:45–1:30 — How flooding is calculated

Change the city to **frame 121 (+2 m)**.

Say:

> The city terrain is divided into a grid of 5-metre cells. Each cell has an elevation. Our river-connected priority-flood algorithm calculates the minimum rise needed for floodwater to reach a cell through adjacent terrain. The corresponding blue areas are generated from the calculated depths.
>
> We sample water depths along the roads. In our synthetic scenario, a road link is closed if its maximum modeled depth reaches 0.25 metres. At the two-metre rise, 41 of the 287 analyzed road links are closed.

Show where the blue flood surfaces and red lines appear. Explain that 0.25 m is a chosen model parameter, rather than a general public-safety rule.

### 1:30–2:15 — Adaptive route planning

Change to the command map and set **frame 241 (+4 m)**.

Say:

> Each intersection is a graph node and each road segment is an edge. For the fixed comparison, the initial plan uses distance-only shortest paths. After flooding, our adaptive method excludes closed edges and unavailable shelters. It then uses Dijkstra's algorithm with a route cost based on distance, modeled depth and assigned demand.
>
> The allocation tracks the remaining capacity of every shelter. It processes origins with fewer reachable shelters first and can split cohorts when capacity is insufficient.

Point to green road routes and red blocked links. Show the 216/287 closure count and the six available shelters at this stage. Explain that a shelter being available does not guarantee a route from every neighborhood.

### 2:15–3:10 — Explain the real novelty

Stay on **frame 241**.

Say:

> The additional novelty is how we address occupants who cannot be allocated to ordinary shelters. We evaluate hypothetical upper-floor refuge candidates. The program estimates candidate elevation from the procedural building, assigns a modeled capacity from its footprint and selects up to three additional sites that cover residual demand.
>
> Amber markers R1, R2 and R3 show the selected candidates. This is a greedy coverage strategy subject to the model's height, capacity, reachability and separation conditions. It gives each candidate an estimated occupant assignment, while retaining existing allocations.

Point to the amber rings. The numbers beside the refuge list show assigned count / capacity. You can briefly switch to the city scene at frame 241 and point to the amber markers on selected buildings.

### 3:10–4:10 — Results

Point to the three comparison bars.

Say:

> This is the experimental result at a four-metre modeled rise. The fixed plan retains destination assignments for 730 of 3,209 synthetic occupants. Adaptive road routing reaches 1,053. After adding the proposed upper-floor refuge strategy the total rises to 1,436 assignments.
>
> That represents 706 additional modeled assignments, or approximately a 96.7 percent relative increase compared with the fixed plan. We still report 1,773 unassigned occupants. The solution exposes unresolved demand instead of hiding it.

Show **frame 361 (+6 m)**. Explain that the model then closes 264 links and only two regular shelters remain available. The combined strategy assigns 901 modeled occupants, compared with 283 under the fixed plan. The remaining 2,308 are unassigned.

### 4:10–5:00 — Graphics, verification, conclusion

Say:

> The Computer Graphics contribution includes procedural polygon meshes, terrain interpolation, depth-color mapping, perspective and orthographic cameras, keyframed cohort markers, line overlays and Cycles rendering. Both scenes visualize the same algorithm-generated scenario data.
>
> The code passed checks for route connectivity, avoidance of closed links, destination capacity, accurate population accounting, nondecreasing flooded area and correct visibility at the four Timeline stages.
>
> This is an educational digital-city prototype. The environment, water rises, population and capacities are synthetic. We do not predict real flood hydraulics, structural safety or actual rescue outcomes. The work demonstrates a reproducible way to integrate graphics with decision-support algorithms.

Finish on **frame 241**, where the complete comparison is easy to see.

## 3. A short backup explanation (60–90 seconds)

> FloodSense is a 3D flood emergency decision-support prototype made in Blender. We extended an open-source procedural city generator with a terrain-connected flood model and adaptive evacuation planning.
>
> The terrain is sampled on a five-metre grid. A priority-flood algorithm detects river-connected inundation at different water levels. Street depths determine which graph links are closed. Dijkstra's algorithm recomputes routes from modeled resident cohorts to shelters while respecting available capacity.
>
> Our strongest contribution is a second allocation stage that proposes up to three hypothetical upper-floor refuge sites for remaining demand. Both the city and the orthographic command map visualize the same calculations.
>
> At the four-metre scenario, the fixed shortest-path plan assigns 730 of 3,209 modeled occupants. Adaptive routing assigns 1,053, and the addition of refuge candidates increases that to 1,436. We verify that closed routes are excluded and capacity and population accounting are consistent. These are simulated assignments in a fictional city.

## 4. Numbers worth memorizing

- **137 × 137** raster, **5 m** spacing, **18,769** sample cells.
- **287** analyzed urban road links, **3,209** synthetic occupants.
- **6** hypothetical permanent shelters, **616** modeled capacity per shelter.
- **4** independent scenarios (0, 2, 4 and 6 m rises).
- **+4 m**: 216 closures, 730 fixed, 1,053 adaptive, 1,436 combined, 1,773 unassigned.
- **+706** additional assignments, **96.7%** relative increase at +4 m.

## 5. Likely viva questions and answers

### Q1. What is the problem statement?

Flooding can block previously planned roads and separate neighborhoods from available shelters. The project investigates evacuation accessibility and allocation under progressively disrupted roads and finite destination capacities.

### Q2. What exactly is original in your project?

The base code generates a procedural city. The FloodSense extension adds the terrain-connected inundation calculation, road-depth and closure analysis, capacity-aware route allocation, greedy selection of hypothetical upper-floor refuge sites for residual demand, and linked analytical and 3D Blender views. The project compares the results quantitatively at four modeled stages.

### Q3. Why did you use Blender?

Blender supplies a complete 3D modeling and rendering environment and a Python API. We can generate the city and the analytical meshes procedurally, build cameras, animate scenario layers and inspect the scene interactively. Blender's bundled Python and NumPy also run the modeling and solver scripts.

### Q4. Which GitHub project was used?

[Procgen Maps by Beneking102](https://github.com/Beneking102/bene-proggen-maps), licensed GPL-3.0-or-later. Its terrain, building plans and road graph were reused. The exact commit and original license are included in the repository.

### Q5. What is the input to the flood model?

A sampled terrain elevation grid, a synthetic river reference surface, a river-cell mask, and a scenario rise in metres. The model uses a 137 × 137 grid with 5 m spacing.

### Q6. What is priority flood?

It is a priority-queue traversal of the elevation grid. In this implementation, each cell stores the minimum flood rise needed to connect it to a river source through four-connected neighbors. Lower-cost paths are processed first. The path cost depends on its highest required elevation relative to the river reference.

### Q7. Why do you need connectivity? Why not simply fill every low area?

A low depression can be separated from a river by higher terrain. Connectivity requires a path across neighboring cells whose elevation thresholds can be reached at the selected stage, before classifying the depression as inundated.

### Q8. How is road depth calculated?

We sample points along each street at intervals of up to 2.5 m. For wet connected terrain, the program compares the water surface to the approximate road elevation and records the segment's maximum depth. In the academic model, a maximum depth of at least 0.25 m marks the street as closed.

### Q9. What is Dijkstra's algorithm?

Dijkstra's algorithm finds shortest paths from a source to reachable nodes in a graph with nonnegative edge costs. Here the intersections are nodes and the street sections are edges. Flood-closed roads are removed from the adaptive search.

### Q10. How is your shortest path different from simple distance?

The adaptive edge cost increases with the road length, modeled shallow-water depth and currently allocated demand. This makes the route search responsive to scenario conditions and the modeled distribution of assignments.

### Q11. Why do you consider capacity?

A nearby shelter can fill up. The solver tracks remaining capacity, prioritizes origins with fewer reachable options and assigns or splits resident cohorts across available destinations. This avoids assigning more modeled occupants than a shelter can hold.

### Q12. What is the refuge algorithm?

After regular shelter assignment, it evaluates additional upper-floor candidates and selects up to three. Each candidate has a hypothetical capacity based on its footprint and eligibility based on estimated elevation. The greedy strategy chooses sites with the largest reachable residual demand, then uses weighted route cost for ties. Selected sites must also be separated in space.

### Q13. Is this optimization globally optimal?

The route solver finds minimum-cost paths for the current graph weights. The capacity allocation and additional refuge-site selection are greedy heuristics. Those higher-level decisions aim to improve modeled coverage, without a guarantee of the global optimum.

### Q14. What do the different colors mean?

Blue shows three inundation-depth ranges, red indicates blocked road links or unassigned origins, green indicates assigned route segments and available shelters, and amber indicates proposed upper-floor refuge candidates.

### Q15. How are the results computed?

The fixed plan assigns cohorts at the initial stage and later tests the assigned shelter and route against the current scenario. Adaptive routing recalculates the paths with the updated road state and capacities. The combined method adds destination assignments from the extra refuge strategy. Each stage reports the number assigned, unassigned and the road and area metrics.

### Q16. Does the 97% improvement mean that you actually saved 97% of people?

No. It is a relative increase in modeled destination assignments at +4 m: (1,436 − 730) / 730 × 100 = 96.7%. The total modeled assigned fraction is 1,436 / 3,209, approximately 44.7%. Real evacuation outcomes were not measured.

### Q17. How did you test the system?

We checked that every allocated route is connected, excludes closed links, and terminates at the recorded destination. We checked shelter/refuge capacity, origin population conservation, monotonic flood area, and the four Blender stage visibility transitions. Cycles renders and desktop viewport demonstrations were also tested.

### Q18. What are the graphics concepts?

Procedural geometry, vertex and mesh generation, elevation interpolation, coordinate mapping, material and color encoding, perspective and orthographic projection, keyframed animation, and rendering.

### Q19. Is this real-time hydraulic simulation or a fully validated evacuation system?

No. The four scenes visualize precomputed terrain-connected static inundation cases. There is no time-dependent fluid dynamics, calibrated traffic flow, actual occupant movement validation, or building structural safety assessment. This is an experiential learning prototype in a fictional city.

### Q20. How is this related to VR?

The 3D city can be explored interactively through Blender's viewport and multiple cameras. The project demonstrates virtual city exploration and spatial interpretation. Physical headset playback has not been tested.

### Q21. What kind of future improvements are possible?

Integrate actual GIS elevations, real road and building footprints, calibrated hydraulic forecasts, accessible walking routes, verified population and destination capacity data, time-dependent graph changes, traffic simulation, and validated XR interaction.

## 6. Where to find the code if the teacher asks

- [source/flood/flood_solver.py](../source/flood/flood_solver.py) — priority flood, road states, Dijkstra, allocations and refuge selection.
- [source/flood/compute_model.py](../source/flood/compute_model.py) — terrain sampling, synthetic cohorts, shelter selection and scenario metrics.
- [source/flood/visualize_model.py](../source/flood/visualize_model.py) — both Blender scenes, color overlays, charts and animated tokens.
- [source/flood/verify_flood.py](../source/flood/verify_flood.py) — model and scene validation.
- [results/scenario_results.csv](../results/scenario_results.csv) — quantitative results.
- [TECHNICAL_DESIGN.md](TECHNICAL_DESIGN.md) — formulas and technical details.

## Progressive animation update

The newer Blender file includes scene 03 (street-level evacuation) and scene 04 (flood-edge evacuation). Show those scenes after the analytical scenario comparison. In scene 01, press Spacebar at frame 1 to show continuous water growth between milestones. In scene 04, frame 235 gives a close view of evacuees and cars beside the flooded district. See [ANIMATION_GUIDE.md](ANIMATION_GUIDE.md).
