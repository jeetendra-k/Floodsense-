# FloodSense — Aurora FloodSafe

**Adaptive evacuation and vertical-refuge planning in an interactive Blender city**

FloodSense is an experiential-learning project for Computer Graphics and Virtual Reality. It combines a procedural 3D city, a terrain-connected flood model, road-closure analysis, capacity-aware evacuation routing and hypothetical upper-floor refuge placement. The demonstrator turns the computed scenarios into an animated 3D environment and an incident command map.

![Flooded Aurora city, rendered in Blender](results/FloodSafe_3D_City.png)

## Problem addressed

A flood can make existing evacuation routes unusable, disconnect neighborhoods from shelters and prevent access to facilities with available capacity. The project investigates how the **same 3D city data** can be used to identify inundated terrain, update the road network and allocate synthetic resident cohorts to reachable destinations.

FloodSense extends the procedurally generated city from the open-source [Procgen Maps](https://github.com/Beneking102/bene-proggen-maps) Blender add-on. Its original contribution is the integration of a connected-inundation model, dynamic road restrictions, capacity-aware routing, an additional refuge allocation strategy and linked visualizations. The city, algorithms, scene data and results are editable and reproducible.

## New: progressive flooding and street-level evacuation

![Evacuation beside the flood edge](results/Flood_Edge_Evacuation.png)

The city water surface now rises continuously with Blender Scene Time. Forty-two animated representative pedestrians and sixteen moving cars follow model-feasible road segments. Two additional linked camera scenes show the evacuation at street level and beside the flood edge. [See the animation guide and test results](docs/ANIMATION_GUIDE.md).

## Quick demonstration

Download or clone this repository. Install [Blender 4.5 LTS or newer](https://www.blender.org/download/) and open [project/Aurora_FloodSafe.blend](project/Aurora_FloodSafe.blend). On Windows, [Open_FloodSafe.cmd](Open_FloodSafe.cmd) can launch the project using a standard Blender installation or a portable executable specified through the BLENDER_PATH environment variable.

1. Use the **Scene selector** at the top right of Blender to choose the **01 | Flood emergency / 3D city**, **02 | FloodSafe / Incident command map**, **03 | Street-level evacuation**, or **04 | Flood-edge evacuation**.
2. Use the current-frame number field in the Timeline at the bottom to jump between scenarios. The four scenes have the same stage markers. The 3D water rises continuously between them, while the command map retains the exact four comparison scenarios. If switching scenes, set the chosen scene to the same frame.
3. Press **Spacebar** while the pointer is over the viewport or Timeline to play the animation. Select a particular frame again to pause for explanation.
4. Use middle-mouse orbit, Shift + middle-mouse pan and scroll to zoom in the 3D city. Press NumPad 0 to return to its camera view.
5. Press F12 to render the current scene and frame. The included PNGs are actual Cycles outputs, so rendering is optional for a live demonstration.

| Timeline frame | Modeled rise | Scenario |
|---:|---:|---|
| 1 | +0 m | Low water, baseline |
| 121 | +2 m | Rising flood |
| 241 | +4 m | Severe flood |
| 361 | +6 m | Extreme flood |

The updated project opens at frame 241 in the 3D city. Switch to scene 03 or 04 for close-up evacuation footage. Its four scenarios are independent tests with the same initial modeled population. They do not represent a cumulative evacuation history.

![Command map at the severe flood stage](results/FloodSafe_4m_Command_Map.png)

### Map legend

- **Blue** — three classes of modeled inundation depth.
- **Red** — closed road links or origins with remaining unassigned occupants.
- **Green** — allocated routes and available shelters.
- **Amber** — selected hypothetical vertical-refuge locations.
- **Bars** — comparison of the fixed routing plan, flood-aware road routing and the plan including proposed refuges.

Small animated tokens represent sample allocated cohorts moving along their computed routes. The actual assignments are contained in the source model data.

## Implemented novelty

| Module | Approach |
|---|---|
| Terrain-aware flooding | 137 × 137 terrain raster, 5 m spacing and a river-connected minimax priority flood |
| Dynamic road network | 287 non-country road links with scenario-dependent depth and closure status |
| Risk-aware evacuation | Dijkstra search using distance, modeled shallow-water depth and assigned demand |
| Shelter allocation | Six hypothetical shelter capacities and priority for origins with fewer reachable destinations |
| Upper-floor refuge placement | Greedy maximum-coverage site selection for residual demand, subject to height, capacity and separation rules |
| Graphics and visualization | Four linked Blender views with continuous water meshes, road overlays, articulated pedestrians, vehicles, stage indicators and comparison charts |

## Measured results

The modeled city has **3,209 synthetic occupants**. The fixed plan is computed at the initial condition, then its paths and destination availability are checked at each flood stage. The adaptive strategy recomputes allocations for the new road state.

| Rise | Road links closed | Fixed plan | Adaptive routes | Routes + proposed refuges | Remaining unassigned |
|---:|---:|---:|---:|---:|---:|
| 0 m | 0 | 3,209 | 3,209 | 3,209 | 0 |
| 2 m | 41 | 2,811 | 2,811 | 3,029 | 180 |
| 4 m | 216 | 730 | 1,053 | 1,436 | 1,773 |
| 6 m | 264 | 283 | 518 | 901 | 2,308 |

At +4 m, adaptive road routing adds 323 assignments, proposed upper-floor refuge sites add another 383, and the combined strategy adds **706 assignments** relative to the fixed plan. This is a **96.7% increase in modeled destination assignments**. It does not represent measured real-world evacuations.

See [scenario_results.csv](results/scenario_results.csv), [scenario_results.json](results/scenario_results.json), [validation.txt](results/validation.txt) and the [extreme-flood render](results/FloodSafe_6m_Command_Map.png).

## How to understand and present the project

- [Detailed project explanation](docs/PROJECT_EXPLANATION.md) — problem, scope, modules, calculations and interpretation in beginner-friendly language.
- [Demonstration and viva guide](docs/DEMO_AND_VIVA.md) — presentation script, live demonstration sequence and likely questions with answers.
- [Technical architecture and algorithms](docs/TECHNICAL_DESIGN.md) — data definitions, formulas, pseudocode, computational complexity and limitations.
- [Reproducible build instructions](docs/REPRODUCE.md) — generate the city, compute the flood cases, create the Blender project, validate and render.
- [Editable project report](docs/FloodSafe_Project_Report.docx) — submission-ready report with placeholders for student details.

## Repository layout

```text
Floodsense-/
├── README.md
├── LICENSE
├── THIRD_PARTY_NOTICES.md
├── Open_FloodSafe.cmd
├── project/
│   └── Aurora_FloodSafe.blend
├── docs/
│   ├── PROJECT_EXPLANATION.md
│   ├── DEMO_AND_VIVA.md
│   ├── TECHNICAL_DESIGN.md
│   ├── REPRODUCE.md
│   └── FloodSafe_Project_Report.docx
├── results/
│   ├── FloodSafe_3D_City.png
│   ├── FloodSafe_4m_Command_Map.png
│   ├── FloodSafe_6m_Command_Map.png
│   ├── scenario_results.csv
│   ├── scenario_results.json
│   └── validation.txt
└── source/
    ├── aurora/                 # Base city customization and infrastructure
    ├── flood/                  # Flood solver, routing, data, visualization and tests
    ├── bene-proggen-maps/      # Bundled upstream add-on at a pinned commit
    ├── BUILD.md
    └── FLOOD_BUILD.md
```

## Tools and verification

- Blender 4.5.14 LTS with the bundled Python and NumPy.
- Cycles rendering, tested using NVIDIA RTX 3050 OptiX.
- City layout, geometry and materials generated procedurally.
- All four scenarios passed route connectivity, closed-link exclusion, capacity accounting, population conservation, monotonic flood area and Blender visibility checks.

The 3D-animation extension additionally verifies intermediate water extent, the four anchor cell counts, camera scenes, and 9,828 representative actor-frame depth samples. See [animation_validation.json](results/animation_validation.json).

The .blend is self-contained for viewing. There is no separate Python installation or additional Blender add-on requirement for opening the completed project. Rebuilding the scene uses the bundled source.

## Scope and academic honesty

FloodSense uses a fictional city, synthetic river stages, estimated occupant cohorts and hypothetical shelter/refuge capacities. The simplified terrain model does not simulate hydraulic velocity or flood arrival time and does not establish structural refuge safety. Proposed assignments are for an educational experiment. Real emergency planning requires validated geographic, hydraulic, population and building data and review by the responsible authorities. Physical VR headset playback has not been tested.

The techniques of flood-inundation visualization and roadway exposure analysis are established. The novelty claim is the integrated implementation and evaluated comparison in this project. Relevant context is available from the [USGS Flood Inundation Mapping Program](https://www.usgs.gov/mission-areas/water-resources/science/flood-inundation-mapping-fim-program) and [FEMA guidance on at-risk roadways and evacuation routes](https://www.fema.gov/sites/default/files/documents/fema_Identifying-at-risk-roadways-evacuation-routes_region-three_06-2021.pdf).

## License and credits

The bundled Procgen Maps foundation is GPL-3.0-or-later, pinned at commit [f883ddb59eadcff319d3b28eee59da90d7c8c21f](https://github.com/Beneking102/bene-proggen-maps/tree/f883ddb59eadcff319d3b28eee59da90d7c8c21f). The Aurora and FloodSense extension scripts are distributed under GPL-3.0-or-later. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
