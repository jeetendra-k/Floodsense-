# Third-party notices

## Procgen Maps

- Upstream project: [Beneking102/bene-proggen-maps](https://github.com/Beneking102/bene-proggen-maps)
- Pinned commit: f883ddb59eadcff319d3b28eee59da90d7c8c21f
- License: GPL-3.0-or-later
- Source included under [source/bene-proggen-maps](source/bene-proggen-maps), with its [original license](source/bene-proggen-maps/LICENSE).

The upstream add-on supplies the procedural terrain, urban road graph, building footprints and meshes, river, bridges, parks, countryside and base material system. The Aurora extension customizes the city and introduces additional transport and renewable infrastructure. The FloodSense extension adds the inundation model, graph-based evacuation planning, refuge selection, scene overlays, analytical map and scenario validation.

The new Aurora and FloodSense Python scripts are licensed GPL-3.0-or-later. The full GPL version 3 text is included as [LICENSE](LICENSE).

## Blender and NumPy

Blender and its bundled Python/NumPy environment are runtime prerequisites. They are not redistributed in this repository. Blender's procedural modeling, camera, animation and Cycles rendering capabilities are used to produce the scene and render outputs.

## Reference material

USGS and FEMA documents are referenced as background for the use of inundation maps and road exposure information. They are not project data sources or endorsements.

- [USGS Flood Inundation Mapping Program](https://www.usgs.gov/mission-areas/water-resources/science/flood-inundation-mapping-fim-program)
- [FEMA Identifying At-Risk Roadways and Evacuation Routes](https://www.fema.gov/sites/default/files/documents/fema_Identifying-at-risk-roadways-evacuation-routes_region-three_06-2021.pdf)
