# Current-state inventory (as is)

Status: read-only survey, 2026-12-08. No code, contract, test or data changed. No solutions or renames proposed: this is the map to compare
against the target model (Catalog, Project, Datum, Transformer, Provenance). Project values are never listed here, only names, counts and shapes.

Method: names come from the 85 `exchange.json` files of the sample projects, the `manifest.json` of every module (`requires`, `optional`,
`may_omit`, `publishes`), every `Output(...)` in the source, the handoff profiles and the input schemas. Reads and writes come from a search
of every file operation in `src/` of both harnesses and the coordinator. The 13 other `291-*-module` harnesses have the same skeleton and no modules yet.

## 0. Scope in numbers

| Item | Count |
|---|---|
| Distinct data names (pv + modeler3d) | 181 |
| Names in the low-voltage harness (`291-lv-module`, 23 modules, not run in any sample project) | 35 |
| Modules with a manifest | pv 25, modeler3d 3, lv 23 |
| Handoff profiles | 4 (pv `cad-bim`, modeler3d `analysis` and `photovoltaic`, lv `cad-bim`) |
| Input fields in schemas | pv 1299 across 25 schemas, modeler3d 92 across 3 |
| Sample projects | 13 (1 real, 1 real variant, 1 plant, 10 invented) |

## 1. Data names

### 1.1 What the current naming looks like
- Names are dotted `lower_snake_case`, checked by `NAME` in `envelope.py` (same regex in every harness and in the coordinator).
- The first segment mixes four things: information (`site`, `solar`, `wind`), technology (`pv_module`, `array`, `tracker`, `layout`), a method or tool
  (`wallace`, `solid`), and a document stage (`report`, `specification`, `bom`, `basis`, `compliance`).
- Each name has one publishing module in its harness (manifest `publishes`). No name is published by both pv and modeler3d.
- One name is published by pv and by lv with possibly different meaning: `design.conditions`. It is the only exact overlap; `protection.*` and `earthing.*` share a first segment in both families with different names.
- Needed but published by nobody in the same harness: pv needs `installation.connection`, `installation.mounting`, `installation.phases`, `system.type` (these are
  project inputs, not outputs), `support.panel_count`, `support.panel_tilt` (modeler3d publishes both through its `photovoltaic` profile); modeler3d needs
  `array.azimuth`, `array.tilt`, `layout.areas`, `layout.frame`, `layout.placements`, `pv_module.datasheet`, `site.mount_height` (pv publishes all)
  and `structure.posts`, which nobody publishes today (a gap).
- Names renamed or removed on purpose between contract revisions are recorded in code: `RENAMED` (6 names) and `REMOVED` (5 names) in `simulation.py`.

### 1.2 First-pass classification by information domain
Judgement of the surveyor, to be validated. A name can arguably sit in two domains; the first one that fits the described datum is used.

| Domain | Names (pv + modeler3d) |
|---|---|
| geometry | 50 |
| electrical | 26 |
| equipment | 23 |
| energy | 20 |
| structure | 18 |
| shading | 14 |
| site | 11 |
| document | 6 |
| weather | 6 |
| cost | 5 |
| compliance | 2 |

### 1.3 Names whose first segment is not a domain
Indicator only (no renames proposed): the segment names a technology, a method, a tool, a consumer's view or a document stage.

| Segment kind | Names | Examples |
|---|---|---|
| technology | 49 | array.albedo, array.azimuth, array.configuration, array.dc_power |
| stage | 13 | basis.settings, bom.cables, bom.materials, bom.pending_count |
| producer-view | 8 | model.element_count, model.height, model.length, model.neutral |
| consumer-view | 4 | support.module_orientation, support.panel_count, support.panel_projected_width, support.panel_tilt |
| tool | 3 | solid.expected, solid.measured, solid.script |
| method | 2 | wallace.height_losses, wallace.validation |
| none of the above | 102 | |

### 1.4 Value shapes the current contract carries
From the values of the published outputs in the 85 exchange files: number 88, structure 44, text 16, table 9, mixed list 5, boolean 3, series 2, empty list 1.
Not carried as a value today: document, file, and geometry as such. Geometry travels inside a *structure* or a *table* (`layout.frame`, `layout.placements`,
`structure.geometry`, `model.neutral`, `solid.script`); documents and files (reports, exports) are written next to the envelope, outside the contract. Units are
a string per output (`-` for dimensionless); there is no unit vocabulary.

### 1.5 Coordinator-owned names
- Envelope fields: `contract_version`, `discipline`, `project`, `module`, `revision`, `outputs`, `requests` (`name`, `from_discipline`, `reason`).
- Output fields: `name`, `value`, `unit`, `origin` (`input`, `calculated`, `declared`), `status` (`preliminary`, `verified`).
- Root `project.json`: `id`, `kind` (`real`, `fictitious`), `languages`, `links` (`from`, `to`, `profile`).
- Discipline `project.json` (owned by each harness): `id`, `discipline`, `system_type`, `modules`, `publish`, `installation{...}`, `deliver`, `imports`, `synthetic_data`,
  `language`, `template_prefix`, `plugin_directories`.
- Registry keys: `discipline`, `folder`, `questionnaire_dir`, `path`, `entry`, `contract_file`, `handoff_dir`, `profiles_dir`.
- Question fields: `id`, `label`, `type`, `expert`, `path` (a file path into a harness's inputs, e.g. `<module>.<json path>`), `unit`, `proposed`, `min`, `max`, `options`, `status`.

### 1.6 Full table (pv + modeler3d)
`Published by` and `Needed by` come from manifests (`harness:module`). `In profile` lists the handoff profile (`harness/consumer`) that exports the name.

| Name | Domain | Segment kind | Published by | Needed by | In profile | Shape | Unit |
|---|---|---|---|---|---|---|---|
| `ac.ct_ratio` | electrical | - | pv:ac-design | pv:consolidated-report, pv:equipment-lists, pv:technical-specification | pv/cad-bim | text | A |
| `ac.drop_max_pct` | electrical | - | pv:ac-design | pv:consolidated-report, pv:regulatory-compliance | - | number | % |
| `ac.feeder` | electrical | - | pv:ac-design | pv:consolidated-report, pv:equipment-lists, pv:regulatory-compliance, pv:technical-specification | pv/cad-bim | structure | - |
| `ac.loss_pct` | electrical | - | pv:ac-design | pv:sizing-production | - | number | % |
| `ac.max_earth_resistance` | electrical | - | - | - | - | number | ohm |
| `array.albedo` | geometry | technology | pv:solar-resource | pv:consolidated-report, pv:inverter-selection, pv:row-shading, pv:shading, pv:site-losses, pv:sizing-production, pv:surface-planes, pv:tracker-geometry | - | number | - |
| `array.azimuth` | geometry | technology | pv:solar-resource | m3d:intake, pv:array-layout, pv:consolidated-report, pv:design-basis, pv:inverter-selection, pv:module-selection, pv:row-shading, pv:shading, pv:shading-wallace, pv:site-losses, pv:sizing-production, pv:surface-planes, pv:technical-specification, pv:tracker-geometry, pv:wind-action | pv/cad-bim | number | deg |
| `array.configuration` | geometry | technology | - | - | - | text | - |
| `array.dc_power` | geometry | technology | - | - | - | number | kWp |
| `array.end_clearance` | geometry | technology | - | - | - | number | m |
| `array.module_count` | geometry | technology | - | - | - | number | - |
| `array.module_mass` | geometry | technology | - | - | - | number | kg |
| `array.overhang_per_side` | geometry | technology | - | - | - | number | m |
| `array.string_plan` | geometry | technology | - | - | - | list(mixed) | - |
| `array.tilt` | geometry | technology | pv:solar-resource | m3d:intake, pv:array-layout, pv:consolidated-report, pv:inverter-selection, pv:module-fit, pv:module-selection, pv:row-shading, pv:shading, pv:shading-wallace, pv:site-losses, pv:sizing-production, pv:surface-planes, pv:technical-specification, pv:tracker-geometry, pv:wind-action | pv/cad-bim | number | deg |
| `basis.settings` | document | stage | m3d:model-basis | m3d:intake | - | structure | - |
| `battery.cable` | electrical | - | pv:battery-circuit | pv:battery-circuit | - | - | - |
| `battery.controller_current` | electrical | - | pv:battery-circuit | - | - | - | - |
| `battery.current` | electrical | - | pv:battery-circuit | - | - | - | - |
| `battery.protection` | electrical | - | pv:battery-circuit | - | - | - | - |
| `bom.cables` | cost | stage | pv:equipment-lists | - | - | table | m |
| `bom.materials` | cost | stage | pv:equipment-lists | - | - | table | - |
| `bom.pending_count` | cost | stage | pv:equipment-lists | pv:technical-specification | - | number | - |
| `catalogue.modules` | equipment | stage | pv:module-fit | pv:module-selection | - | table | - |
| `compliance.counts` | compliance | stage | pv:regulatory-compliance | - | - | structure | - |
| `compliance.open_items` | compliance | stage | pv:regulatory-compliance | pv:technical-specification | - | table | - |
| `corrosion.declared` | structure | - | pv:site-loads-foundations | - | - | structure | - |
| `dc.checks` | electrical | - | pv:dc-design | pv:consolidated-report, pv:regulatory-compliance | - | structure | - |
| `dc.drop_max_pct` | electrical | - | pv:dc-design | pv:consolidated-report | - | number | % |
| `dc.inverter_height` | electrical | - | pv:dc-design | pv:ac-design, pv:consolidated-report | - | number | m |
| `dc.inverter_position` | electrical | - | pv:dc-design | - | pv/cad-bim | structure | m |
| `dc.loss_pct` | electrical | - | pv:dc-design | pv:sizing-production | - | number | % |
| `dc.section` | electrical | - | pv:dc-design | pv:consolidated-report, pv:equipment-lists, pv:regulatory-compliance, pv:technical-specification | pv/cad-bim | number | mm2 |
| `dc.string_count` | electrical | - | pv:dc-design | pv:technical-specification | - | number | - |
| `dc.string_plan` | electrical | - | pv:dc-design | pv:ac-design, pv:consolidated-report | - | list(mixed) | - |
| `dc.strings` | electrical | - | pv:dc-design | pv:equipment-lists | pv/cad-bim | table | - |
| `dc.voc_cold_max` | electrical | - | pv:dc-design | pv:consolidated-report, pv:regulatory-compliance, pv:technical-specification | - | number | V |
| `design.conditions` | site | - | pv:design-basis | pv:consolidated-report, pv:dc-design, pv:inverter-selection, pv:module-selection, pv:regulatory-compliance, pv:site-loads-foundations, pv:sizing-production, pv:technical-specification, pv:wind-action | - | structure | - |
| `dynamic.check` | structure | - | pv:site-loads-foundations | - | - | structure | - |
| `earthing.family` | electrical | - | pv:earthing-protection | - | - | text | - |
| `earthing.max_resistance` | electrical | - | pv:earthing-protection | pv:consolidated-report, pv:earthing-protection, pv:regulatory-compliance, pv:technical-specification | - | number | ohm |
| `earthing.system` | electrical | - | pv:earthing-protection | pv:ac-design | - | text | - |
| `economics.evaluated` | cost | - | pv:economic-evaluation | pv:consolidated-report | - | bool | - |
| `economics.indicators` | cost | - | pv:economic-evaluation | - | - | structure | - |
| `energy.curtailed` | energy | - | pv:sizing-production | pv:economic-evaluation, pv:sizing-production | - | structure | kWh/year |
| `fit.modules` | equipment | stage | pv:module-fit | pv:module-selection | - | structure | - |
| `foundation.checks` | structure | - | pv:site-loads-foundations | - | - | structure | - |
| `grid.country` | electrical | - | pv:design-basis | pv:design-basis, pv:inverter-selection | - | text | - |
| `grid.profile` | electrical | - | pv:design-basis | pv:ac-design, pv:consolidated-report, pv:design-basis, pv:inverter-selection, pv:technical-specification | pv/cad-bim | structure | - |
| `installation.connection` | site | - | - | pv:ac-design, pv:consolidated-report, pv:inverter-selection | - | - | - |
| `installation.mounting` | site | - | - | pv:module-fit, pv:module-selection | - | - | - |
| `installation.phases` | site | - | - | pv:ac-design, pv:inverter-selection | - | - | - |
| `inverter.ac_power` | equipment | - | pv:inverter-selection | pv:ac-design, pv:consolidated-report, pv:sizing-production, pv:technical-specification | - | number | kW |
| `inverter.clipping` | equipment | - | pv:inverter-selection | pv:consolidated-report, pv:sizing-production | - | structure | % |
| `inverter.dc_ac_ratio` | equipment | - | pv:inverter-selection | pv:consolidated-report, pv:sizing-production | - | number | - |
| `inverter.dc_power` | equipment | - | pv:inverter-selection | pv:consolidated-report, pv:regulatory-compliance, pv:technical-specification | - | number | kWp |
| `inverter.efficiency` | equipment | - | pv:inverter-selection | pv:sizing-production | - | number | - |
| `inverter.export_curtailment` | equipment | - | pv:inverter-selection | pv:inverter-selection, pv:sizing-production | - | structure | % |
| `inverter.modules` | equipment | - | pv:inverter-selection | pv:ac-design, pv:consolidated-report, pv:dc-design, pv:regulatory-compliance, pv:sizing-production, pv:technical-specification | - | number | - |
| `inverter.unit` | equipment | - | pv:inverter-selection | pv:ac-design, pv:consolidated-report, pv:dc-design, pv:earthing-protection, pv:equipment-lists, pv:regulatory-compliance, pv:sizing-production, pv:technical-specification | pv/cad-bim | structure | - |
| `inverter.units` | equipment | - | pv:inverter-selection | pv:ac-design, pv:consolidated-report, pv:dc-design, pv:earthing-protection, pv:equipment-lists, pv:regulatory-compliance, pv:sizing-production, pv:technical-specification | pv/cad-bim | number | - |
| `layout.areas` | geometry | technology | pv:array-layout, pv:tracker-geometry | m3d:intake, pv:dc-design, pv:row-shading, pv:surface-planes, pv:tracker-geometry | pv/cad-bim | table | - |
| `layout.configuration` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:consolidated-report, pv:shading, pv:wind-action | pv/cad-bim | text | - |
| `layout.dc_power` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:battery-circuit, pv:consolidated-report, pv:economic-evaluation, pv:energy-storage, pv:equipment-lists, pv:regulatory-compliance | pv/cad-bim | number | kWp |
| `layout.frame` | geometry | technology | pv:array-layout, pv:tracker-geometry | m3d:intake, pv:dc-design, pv:shading | pv/cad-bim | structure | - |
| `layout.high_edge_rise` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:shading, pv:tracker-geometry | pv/cad-bim | number | m |
| `layout.inverter_position` | geometry | technology | pv:array-layout | pv:array-layout, pv:dc-design | - | structure | - |
| `layout.module_area` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:tracker-geometry, pv:wind-action | - | number | m2 |
| `layout.module_count` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:consolidated-report, pv:equipment-lists, pv:inverter-selection, pv:regulatory-compliance, pv:shading, pv:shading-wallace, pv:wind-action | pv/cad-bim | number | - |
| `layout.occupied_length` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:shading, pv:shading-wallace, pv:tracker-geometry | - | number | m |
| `layout.option` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:consolidated-report, pv:tracker-geometry | - | text | - |
| `layout.overhang_per_side` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:consolidated-report, pv:tracker-geometry, pv:wind-action | - | number | m |
| `layout.pitch` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:dc-design, pv:wind-action | - | number | m |
| `layout.placements` | geometry | technology | pv:array-layout, pv:tracker-geometry | m3d:intake, pv:dc-design, pv:row-shading, pv:shading, pv:tracker-geometry | pv/cad-bim | table | m |
| `layout.projected_width` | geometry | technology | pv:array-layout, pv:tracker-geometry | pv:tracker-geometry, pv:wind-action | - | number | m |
| `layout.row_pitch` | geometry | technology | pv:array-layout | - | - | number | m |
| `layout.rows` | geometry | technology | pv:array-layout | - | - | number | - |
| `load.profile` | energy | - | pv:design-basis | pv:ac-design, pv:consolidated-report, pv:design-basis, pv:inverter-selection, pv:regulatory-compliance, pv:sizing-production | pv/cad-bim | structure | kW |
| `model.element_count` | geometry | producer-view | m3d:intake | - | modeler3d/analysis | number | - |
| `model.height` | geometry | producer-view | m3d:intake | - | modeler3d/analysis | number | m |
| `model.length` | geometry | producer-view | m3d:intake | - | modeler3d/analysis | number | m |
| `model.neutral` | geometry | producer-view | m3d:intake | m3d:solidcraft-script | - | structure | - |
| `model.open_matters` | geometry | producer-view | m3d:intake | - | modeler3d/analysis | list(empty)/list(mixed) | - |
| `model.part_count` | geometry | producer-view | m3d:intake | - | modeler3d/analysis | number | - |
| `model.volume` | geometry | producer-view | m3d:intake | - | modeler3d/analysis | number | m3 |
| `model.width` | geometry | producer-view | m3d:intake | - | modeler3d/analysis | number | m |
| `planes.loss` | energy | technology | pv:surface-planes, pv:tracker-geometry | pv:sizing-production | - | number | % |
| `planes.monthly_ratio` | energy | technology | pv:surface-planes, pv:tracker-geometry | pv:sizing-production | - | series | - |
| `production.accumulated` | energy | - | pv:sizing-production | - | - | number | kWh |
| `production.annual` | energy | - | pv:sizing-production | pv:consolidated-report, pv:economic-evaluation | - | number | kWh/year |
| `production.degradation` | energy | - | pv:sizing-production | pv:consolidated-report, pv:economic-evaluation | - | structure | % |
| `production.effective_ac` | energy | - | pv:sizing-production | pv:consolidated-report | - | number | kW |
| `production.exceedance` | energy | - | pv:sizing-production | - | - | structure | kWh/year |
| `production.losses` | energy | - | pv:sizing-production | - | - | structure | % |
| `production.monthly` | energy | - | pv:sizing-production | pv:consolidated-report | - | series | kWh |
| `production.p90` | energy | - | pv:sizing-production | pv:consolidated-report | - | number | kWh/year |
| `production.performance_ratio` | energy | - | pv:sizing-production | pv:consolidated-report | - | number | - |
| `production.self_use` | energy | - | pv:sizing-production | pv:consolidated-report, pv:sizing-production | - | structure | - |
| `production.specific_yield` | energy | - | pv:sizing-production | pv:consolidated-report | - | number | kWh/kWp.year |
| `protection.rcd_ma` | electrical | - | pv:earthing-protection | pv:ac-design | - | number | mA |
| `protection.touch_voltage` | electrical | - | pv:earthing-protection | - | - | number | V |
| `pv_module.checks` | equipment | technology | pv:module-selection | pv:consolidated-report, pv:regulatory-compliance | - | structure | - |
| `pv_module.datasheet` | equipment | technology | pv:module-selection | m3d:intake, pv:ac-design, pv:consolidated-report, pv:dc-design, pv:equipment-lists, pv:inverter-selection, pv:regulatory-compliance, pv:sizing-production, pv:technical-specification | pv/cad-bim | structure | - |
| `pv_module.electrical` | equipment | technology | pv:module-selection | pv:dc-design, pv:inverter-selection | - | structure | - |
| `pv_module.id` | equipment | technology | pv:module-selection | - | - | text | - |
| `pv_module.length` | equipment | technology | pv:module-selection | pv:array-layout, pv:shading, pv:tracker-geometry, pv:wind-action | - | number | m |
| `pv_module.mechanical` | equipment | technology | pv:module-selection | pv:consolidated-report, pv:site-loads-foundations, pv:wind-action | - | structure | Pa |
| `pv_module.model` | equipment | technology | pv:module-selection | pv:array-layout, pv:site-loads-foundations, pv:wind-action | - | text | - |
| `pv_module.power` | equipment | technology | pv:module-selection | pv:array-layout, pv:tracker-geometry | - | number | Wp |
| `pv_module.test_load` | equipment | technology | pv:module-selection | - | - | text | - |
| `pv_module.voc_cold` | equipment | technology | pv:module-selection | - | - | number | V |
| `pv_module.weight` | equipment | technology | pv:module-selection | pv:wind-action | - | number | kg |
| `pv_module.width` | equipment | technology | pv:module-selection | pv:array-layout, pv:shading, pv:tracker-geometry, pv:wind-action | - | number | m |
| `report.electrical_ok` | document | stage | pv:consolidated-report | - | - | bool | - |
| `report.pending_items` | document | stage | pv:consolidated-report | - | - | list(mixed) | - |
| `rows.basis` | shading | technology | pv:row-shading | pv:sizing-production | - | text | - |
| `rows.loss` | shading | technology | pv:row-shading | pv:row-shading, pv:sizing-production | - | number | % |
| `shading.affected_modules` | shading | - | pv:shading | - | - | number | - |
| `shading.height_losses` | shading | - | pv:shading | pv:shading-wallace | - | structure | % |
| `shading.incidence_loss` | shading | - | pv:shading, pv:site-losses | pv:consolidated-report, pv:sizing-production | - | number | % |
| `shading.obstacle_basis` | shading | - | pv:site-losses | pv:sizing-production | - | text | - |
| `shading.obstacle_loss` | shading | - | pv:shading, pv:site-losses | pv:site-losses, pv:sizing-production | - | number | % |
| `shading.obstacle_loss_max` | shading | - | pv:shading | pv:consolidated-report | - | number | % |
| `shading.obstacle_loss_min` | shading | - | pv:shading | pv:consolidated-report | - | number | % |
| `shading.obstacles` | shading | - | pv:shading | pv:shading-wallace | pv/cad-bim | table | m |
| `shading.rows_basis` | shading | - | - | - | - | text | - |
| `shading.rows_loss` | shading | - | - | - | - | number | % |
| `site.country` | site | - | - | - | - | text | - |
| `site.grid` | site | - | - | - | - | structure | - |
| `site.latitude` | site | - | pv:solar-resource | pv:array-layout, pv:consolidated-report, pv:design-basis, pv:inverter-selection, pv:module-selection, pv:row-shading, pv:shading, pv:shading-wallace, pv:site-losses, pv:sizing-production, pv:surface-planes, pv:tracker-geometry | pv/cad-bim | number | deg |
| `site.longitude` | site | - | pv:solar-resource | pv:array-layout, pv:consolidated-report | pv/cad-bim | number | deg |
| `site.mount_height` | site | - | pv:solar-resource | m3d:intake, pv:consolidated-report, pv:dc-design, pv:regulatory-compliance, pv:technical-specification | pv/cad-bim | number | m |
| `site.project` | site | - | pv:solar-resource | pv:consolidated-report, pv:regulatory-compliance, pv:technical-specification | pv/cad-bim | structure | - |
| `snow.check` | structure | - | pv:site-loads-foundations | - | - | structure | - |
| `solar.ghi_daily` | weather | - | pv:solar-resource | - | - | number | kWh/m2.day |
| `solar.monthly` | weather | - | pv:solar-resource | pv:energy-storage, pv:inverter-selection, pv:row-shading, pv:shading, pv:site-losses, pv:sizing-production, pv:surface-planes, pv:tracker-geometry | - | table | - |
| `solar.optimum_tilt` | weather | - | pv:solar-resource | pv:wind-action | - | number | deg |
| `solar.poa_annual` | weather | - | pv:solar-resource | - | - | number | kWh/m2.year |
| `solar.poa_daily` | weather | - | pv:solar-resource | pv:sizing-production | - | number | kWh/m2.day |
| `solar.summary` | weather | - | pv:solar-resource | pv:consolidated-report | - | structure | - |
| `solid.expected` | geometry | tool | m3d:solidcraft-script | - | - | structure | mm3 |
| `solid.measured` | geometry | tool | m3d:solidcraft-script | - | - | structure | mm3 |
| `solid.script` | geometry | tool | m3d:solidcraft-script | - | - | structure | - |
| `specification.earth_limit` | document | stage | pv:technical-specification | pv:technical-specification | - | number | ohm |
| `specification.issue_state` | document | stage | pv:technical-specification | - | - | text | - |
| `specification.open_conditions` | document | stage | pv:technical-specification | - | - | list(mixed) | - |
| `storage.balance` | energy | - | pv:energy-storage | - | - | - | - |
| `storage.battery` | energy | - | pv:energy-storage | - | - | - | - |
| `storage.demand` | energy | - | pv:energy-storage | pv:battery-circuit | - | - | - |
| `storage.inverter_power` | energy | - | pv:energy-storage | pv:battery-circuit | - | - | - |
| `storage.pv_required_kwp` | energy | - | pv:energy-storage | - | - | - | - |
| `structure.geometry` | geometry | - | pv:design-basis | pv:array-layout, pv:consolidated-report, pv:dc-design, pv:equipment-lists, pv:module-fit, pv:module-selection, pv:shading, pv:shading-wallace, pv:technical-specification, pv:wind-action | pv/cad-bim | structure | - |
| `structure.posts` | geometry | - | - | m3d:intake | - | - | - |
| `support.module_orientation` | geometry | consumer-view | m3d:intake | m3d:intake | modeler3d/photovoltaic | text | - |
| `support.panel_count` | geometry | consumer-view | m3d:intake | m3d:intake, pv:array-layout | modeler3d/photovoltaic | number | - |
| `support.panel_projected_width` | geometry | consumer-view | m3d:intake | m3d:intake | modeler3d/photovoltaic | number | m |
| `support.panel_tilt` | geometry | consumer-view | m3d:intake | m3d:intake, pv:array-layout | modeler3d/photovoltaic | number | deg |
| `system.type` | site | - | - | pv:energy-storage | - | - | - |
| `tracker.dc_power` | geometry | technology | pv:tracker-geometry | - | - | number | kWp |
| `tracker.gcr` | geometry | technology | pv:tracker-geometry | - | - | number | - |
| `tracker.max_rotation` | geometry | technology | pv:tracker-geometry | - | - | number | deg |
| `tracker.module_count` | geometry | technology | pv:tracker-geometry | - | - | number | - |
| `tracker.modules_per_tracker` | geometry | technology | pv:tracker-geometry | - | - | number | - |
| `tracker.pitch` | geometry | technology | pv:tracker-geometry | - | - | number | m |
| `tracker.tracking` | geometry | technology | pv:tracker-geometry | pv:inverter-selection | - | structure | - |
| `wallace.height_losses` | shading | method | pv:shading-wallace | - | - | structure | % |
| `wallace.validation` | shading | method | pv:shading-wallace | - | - | structure | % |
| `water.check` | structure | - | pv:site-loads-foundations | - | - | structure | - |
| `wind.design_basis` | structure | - | pv:wind-action | pv:consolidated-report, pv:regulatory-compliance, pv:technical-specification | - | structure | - |
| `wind.fastener_suction_max` | structure | - | pv:wind-action | - | - | number | kPa |
| `wind.global_downforce` | structure | - | pv:wind-action | pv:consolidated-report, pv:technical-specification | - | number | kN |
| `wind.global_uplift` | structure | - | pv:wind-action | pv:consolidated-report, pv:regulatory-compliance, pv:site-loads-foundations, pv:technical-specification | pv/cad-bim | number | kN |
| `wind.horizontal_force` | structure | - | pv:wind-action | - | - | number | kN |
| `wind.local_pressure_max` | structure | - | pv:wind-action | - | - | number | kPa |
| `wind.local_suction_max` | structure | - | pv:wind-action | pv:consolidated-report, pv:regulatory-compliance, pv:technical-specification | - | number | kPa |
| `wind.module_capacity_ok` | structure | - | pv:wind-action | pv:consolidated-report, pv:regulatory-compliance, pv:technical-specification | - | bool | - |
| `wind.module_rating` | structure | - | pv:wind-action | pv:consolidated-report, pv:regulatory-compliance | - | structure | kPa |
| `wind.required_rear_test_load` | structure | - | pv:wind-action | pv:technical-specification | - | number | kPa |
| `wind.self_weight` | structure | - | pv:wind-action | pv:consolidated-report, pv:regulatory-compliance | pv/cad-bim | number | kN |
| `wind.velocity_pressure` | structure | - | pv:wind-action | pv:consolidated-report | - | number | N/m2 |
| `wind.zones` | structure | - | pv:wind-action | pv:consolidated-report | pv/cad-bim | structure | kPa |

### 1.7 Low-voltage harness names (from manifests and its profile)

| Name | Domain | Published by | In profile | Note |
|---|---|---|---|---|
| `boards.thermal` | electrical | lv:board-thermal | - |  |
| `cables.schedule` | equipment | lv:cable-list | 291/cad-bim |  |
| `compensation.banks` | electrical | lv:reactive-compensation | 291/cad-bim |  |
| `design.conditions` | site | lv:design-basis | - | SHARED-NAME |
| `design.criteria` | site | lv:design-basis | - |  |
| `earthing.checks` | electrical | lv:earthing-arrangement | 291/cad-bim |  |
| `earthing.main_bonding_mm2` | electrical | lv:earthing-arrangement | - |  |
| `electrification.degree` | electrical | lv:electrification | - |  |
| `equipment.schedule` | equipment | lv:equipment-list | 291/cad-bim |  |
| `fault_generator.origin` | electrical | lv:generator-fault-level | 291/cad-bim |  |
| `fault_thermal.origin` | electrical | lv:fault-thermal | - |  |
| `fault_transformer.origin` | electrical | lv:transformer-fault-level | 291/cad-bim |  |
| `feeders.sections` | electrical | lv:feeder-sizing | 291/cad-bim |  |
| `incomers.sections` | electrical | lv:board-incomers | 291/cad-bim |  |
| `loads.boards` | electrical | lv:load-schedule | 291/cad-bim |  |
| `loads.circuits` | electrical | lv:load-schedule | 291/cad-bim |  |
| `loads.total_demand_kva` | electrical | lv:load-schedule | - |  |
| `loads.total_required_kva` | electrical | lv:load-schedule | - |  |
| `motors.circuits` | electrical | lv:motor-circuits | 291/cad-bim |  |
| `protection.devices` | electrical | lv:protection-selectivity | 291/cad-bim |  |
| `raceways.fill` | electrical | lv:raceway-fill | 291/cad-bim |  |
| `short_circuit.circuits` | electrical | lv:short-circuit | - |  |
| `short_circuit.origin` | electrical | lv:short-circuit | 291/cad-bim |  |
| `sockets.rooms` | electrical | lv:socket-outlets | - |  |
| `special.locations` | electrical | lv:special-locations | 291/cad-bim |  |
| `standby.generator` | electrical | lv:standby-supply | 291/cad-bim |  |
| `standby.transfer_current_a` | electrical | lv:standby-supply | - |  |
| `standby.ups` | electrical | lv:standby-supply | 291/cad-bim |  |
| `summary.project` | document | lv:project-summary | - |  |
| `supply.short_circuit_ka` | electrical | lv:design-basis | - |  |
| `supply.short_circuit_origin` | electrical | lv:design-basis | - |  |
| `supply.system` | electrical | lv:design-basis | 291/cad-bim |  |
| `transformer.rating` | electrical | lv:transformer-sizing | 291/cad-bim |  |
| `voltage_drop.circuits` | electrical | lv:voltage-drop | 291/cad-bim |  |
| `voltage_drop.worst_pct` | electrical | lv:voltage-drop | - |  |

## 2. Profiles

| Harness | File | `consumer` | Outputs | Optional |
|---|---|---|---|---|
| pv-harness | `handoffs/cad-bim.json` | cad-bim | 23 | 5 |
| modeler3d-harness | `handoffs/analysis.json` | analysis | 7 | 0 |
| modeler3d-harness | `handoffs/photovoltaic.json` | photovoltaic | 4 | 0 |
| 291-lv-module | `handoffs/cad-bim.json` | cad-bim | 20 | 0 |
| 13 other modules | `handoffs/` empty | - | - | - |

- A profile is named after the consumer (`cad-bim`, `analysis`, `photovoltaic`). The producer knows who is asking.
- The pv and lv profiles share the consumer name `cad-bim` with different content; modeler3d consumes pv's `cad-bim` and publishes `photovoltaic` back to pv.
- Profile fields: `consumer`, `description`, `outputs`, `optional` (pv only). Each harness has `schemas/handoff-profile.schema.json`.
- The coordinator reads profile files as text (`registry.catalog`) to answer `questions`; it reads the contract version from `envelope.py` as text.

## 3. Handoffs and exchange

| Where | What exists today |
|---|---|
| Harness side | `<discipline>/.<harness>/build/handoff/<consumer>.json`, written by `handoff` (`handover.write_handover`). Found in samples: pv `cad-bim.json` ×10, modeler3d `photovoltaic.json` ×8 |
| Project side | `<language>/exchange/<source-harness>-to-<target-harness>/<project>.json` (names the two harnesses in the folder name). Found: `pv-harness-to-modeler3d-harness` ×10, `modeler3d-harness-to-pv-harness` ×4 |
| Import | `imports` in the target discipline's `project.json` holds the relative path `../exchange/<a>-to-<b>/<file>.json`; the harness reads it in `pipeline._imported_values` |
| Links | `links[{from,to,profile}]` in the root `project.json`, names two disciplines explicitly; `sync` runs them, `link` records them |
| Mailbox | `coordinator-harness/mailbox/` (transient, `route` copies there when the project is not inside `00-projects`) |
| Envelope | `revision` = hash of the sorted outputs; `route` copies only when it changed. Each module also keeps a `fingerprint.json` (hash of its inputs, template and installation) |
| Requests | `requests` in the envelope (`name`, `from_discipline`, `reason`), transported and validated, answered by nobody automatically |

## 4. Forms and questionnaires

| Piece | Where it lives today | Coupling observed |
|---|---|---|
| Question definitions | each harness: `<discipline>/.<harness>/questionnaire/questions.json` (written by the harness's `questionnaire add`, by its experts) | questions are authored per harness; 5 questions in the real project, with `expert` and `system` fields |
| Answers | `<discipline>/.<harness>/questionnaire/answers.json`, `applied.json`, `notes.json` | the coordinator **writes** `answers.json` inside the harness folder (`forms.py:131`) then runs the harness's own `questionnaire apply` |
| Target of an answer | the question's `path` field is `<module-id>.<json path>` into the harness's `inputs/<module>.json` | the question names the physical input file of one module |
| Form | `<language>/formulario-multidisciplinario.html` (es), `multidisciplinary-form.html` (en); one per language folder, all disciplines inside | wording in `forms.LANGUAGES` (coordinator); the old per-harness forms exist only as migration cleanup (`OLD_FORMS`) |
| Registry hook | `questionnaire_dir` in `harnesses.json`: set only for pv; modeler3d and the 14 modules have none, so the coordinator skips them | which harness has a form is registry data |
| Pending data | `pending-data.md` in each harness's project (`scaffold.py`), a Markdown checklist of blank inputs | a second, informal list of what is missing |
| Language sync | answers mirrored between language folders by the coordinator (numbers, lists, choices); free text stays | the structure of the project is duplicated per language, so answers must be copied |

## 5. Deliverables

| Kind | Produced by | Where | Shape |
|---|---|---|---|
| Calculation report per module | every module (`report.md` from `template.<lang>.md`) | `build/<module>/report.md`, and in view `<NN_Folder>/<code>.md` for each language when `deliver` is set | document |
| Module results and outputs | every module | `build/<module>/results.json`, `outputs.json`, `run.json`, `fingerprint.json` | structure, file |
| Consolidated report (`FV-MC-12`), technical specification (`FV-PET-01`), equipment and cable lists (`FV-LM-01`) | pv `consolidated-report`, `technical-specification`, `equipment-lists` | delivery folders `12_…`, `14_…`, `13_…` | document, table |
| Figures and diagrams | pv `shared/charts`, `diagrams`, `single_line` | `assets/` and the delivery folder's `assets/` | file (image) |
| Status of the design | pipeline | `build/status.json` (`state`: draft or issuable, `blockers`) | structure |
| Exchange of the run | pipeline | `build/exchange.json` (every module's envelope) | structure |
| Simulation snapshot | `simulate` | `simulations/sim-NNN/{es,en}/…` with `brief.md`, summary, `rounds.json`, copy of inputs and project file | folder of documents |
| Council records | `council propose/decide` | `decisions` file and `council/proposal.md` in the project | document |
| 3D model, neutral | modeler3d `model-basis`, `intake` | `build/…/outputs.json` (`model.neutral`) | geometry in a structure |
| 3D model, native formats | modeler3d `export` | `exports/` (or `exportaciones/`): `model*.solidcraft.json`, `model*.bimcraft.txt`, STEP, IFC | file, geometry |
| Parts | modeler3d `export` | `parts/<id>.solidcraft.json` (and `piezas/`), one per part | file, geometry |
| Component library | modeler3d | `components/` in the harness, an index of component files | file |
| Questionnaire form | coordinator | root of each language folder | document (HTML) |
| Handoff and exchange envelopes | harnesses and coordinator | `build/handoff/`, `exchange/` | structure, file |

Bilingual naming: delivery folder and document names are fixed per language in each manifest `delivery` (e.g. `00_Bases_de_Diseno` / `00_Design_Basis`); a project with two
languages holds both sets of folders side by side.

## 6. Where a harness reads the project directly

Same code in both harnesses (and in the lv skeleton); pv paths shown, modeler3d is the same with `modeler3d.core`.

| # | File:line | What is read |
|---|---|---|
| R1 | `core/project.py:49` | `<discipline>/.<h>/project.json` (or in view, old layout) through `home()`; the harness decides where the project file lives |
| R2 | `core/pipeline.py:181,258,292` | `inputs/<module>.json` via `inputs_path`; `inputs/provenance/<module>.json`; `inputs/i18n/<lang>/<module>.json` |
| R3 | `core/pipeline.py:201` | every envelope path listed in `imports` (paths into `../exchange/<a>-to-<b>/`) |
| R4 | `core/pipeline.py:299-305` | `assets/<module>/` and `assets/i18n/<lang>/<module>/` copied into the build |
| R5 | `core/pipeline.py:175,228,231` | `build/<module>/outputs.json`, `fingerprint.json`, `run.json` of earlier runs (cache) |
| R6 | `core/handover.py:32` | `build/exchange.json` of the last run |
| R7 | `core/questionnaire.py:70,89,115,164` | `questionnaire/questions.json`, `answers.json`, and the input files an answer targets |
| R8 | `core/feedback.py:54,70,78` | `inputs/<module>.json` and the `decisions` history |
| R9 | `core/council.py:102` | council proposals file in the project |
| R10 | `core/simulation.py:101,119,301` | `build/status.json`, `build/exchange.json`, the whole `inputs/` folder, `project.json`, earlier `sim-NNN` records |
| R11 | `core/scaffold.py:75-89` | a source project's `project.json` and inputs, to create a blank one |
| R12 | `cli.py:267,278,284` | `build/status.json`, inputs (to infer schemas), an arbitrary file for `validate` |
| R13 | `core/exporting.py:31,70` (modeler3d) | `build/exchange.json` to build the exports |
| R14 | `core/services.py:66`  | the web-response cache in the project's cache folder |

Coordinator reads of harness-owned files:

| # | File:line | What is read |
|---|---|---|
| CR1 | `registry.py:37,50` | each harness's `src/<pkg>/contracts/envelope.py` (version, as text) and `handoffs/*.json` |
| CR2 | `forms.py:62-63,47` | each discipline's `.<h>/questionnaire/questions.json` and `answers.json` |
| CR3 | `questions.py:68` | each discipline's `.<h>/exchange.json` (path derived from `handoff_dir`) |
| CR4 | `projects.py` (`find_config`) | each discipline's `project.json`, in the hidden folder or in view |
| CR5 | `router.py:19` | runs `harness.py handoff` with the harness directory as working directory and reads the file it wrote |

## 7. Where a harness writes the project directly

| # | File:line | What is written |
|---|---|---|
| W1 | `core/pipeline.py:171,251,275-277` | `build/<module>/report.md`, `results.json`, `outputs.json`; the folder is deleted before each run (`rmtree`) |
| W2 | `core/pipeline.py:236-238,313,318` | `run.json`, `fingerprint.json`, `build/status.json`, `build/exchange.json` (overwritten each run) |
| W3 | `core/publishing.py:33-75` | delivery folders in view: copies `report.md` and assets, deletes files listed in an old manifest |
| W4 | `core/handover.py:35` | `build/handoff/<consumer>.json` |
| W5 | `core/feedback.py:73,79` | **overwrites** `inputs/<module>.json` in place (council feedback loop); appends to the decisions history |
| W6 | `core/questionnaire.py:108,170-179` | `questions.json`, `.gitignore`, **overwrites** input files with accepted answers; `notes.json`, `applied.json` |
| W7 | `core/scaffold.py:58-68` | `project.json`, `inputs/*.json`, `inputs/i18n/<lang>/*.json`, `pending-data.md` |
| W8 | `core/simulation.py:115-387` | `simulations/sim-NNN/…`, `brief.md`, summaries, `rounds.json`; moves old layout to `archive-old-layout`; `rmtree` and `os.replace` of staging folders |
| W9 | `core/migration.py:17-35` | moves `project.json`, inputs and questionnaire data into the hidden folder; deletes old forms |
| W10 | `core/derived_cache.py:33-38` | creates and deletes files in the cache folder |
| W11 | `core/services.py:68` | web-response cache |
| W12 | `core/exporting.py:25-134` (modeler3d) | `exports/` model files, per-part scripts, component index; `unlink` of replaced scripts |
| W13 | `core/hidden.py:12` | creates the hidden folder and hides it (Windows attribute) |

Coordinator writes into the project and into harness-owned areas:

| # | File:line | What is written |
|---|---|---|
| CW1 | `projects.py:65,101,125` | root `project.json` (`id`, `kind`, `languages`, `links`) |
| CW2 | `projects.py:119-125` (`add_import`) | **the harness's own `project.json`**: appends to `imports` (a write inside harness territory, against rule 2 of its `CLAUDE.md`) |
| CW3 | `forms.py:131` | **`answers.json` inside the harness's hidden questionnaire folder**, then runs the harness's `questionnaire apply` |
| CW4 | `forms.py:97` | the multidisciplinary HTML at each language root |
| CW5 | `shared.py:38-86` | junctions or symlinks, moves and copies of hidden folders (`.project/<folder>`, `separate`) |
| CW6 | `router.py:32-36` | `exchange/<a>-to-<b>/<file>.json` in the project, or `mailbox/` |
| CW7 | `projects.py:64` | `new-project`: `<language>/00_inputs/` |

## 8. Other couplings seen while surveying (listed, not judged)

- Project layout known by harnesses: `.pvharness`/`.modeler3d` (`hidden.INTERNAL`), `inputs/`, `build/`, `cache/`, `assets/`, `questionnaire/`, `simulations/`, and `../exchange/<a>-to-<b>/` inside `imports`.
- Harness names appear in project folders: `exchange/pv-harness-to-modeler3d-harness`. Disciplines appear in `links` (`from`, `to`) and in `requests.from_discipline`.
- Discipline names in coordinator code: none in logic; `photovoltaic` appears only in help text and docstrings. In harness code: `scaffold.create(discipline="photovoltaic")` default in pv.
- The 3D model folder exists in up to four places in one project (`.project/3d_model`, `3d_model`, `<language>/3d_model`, and a manual copy), the duplication that backlog CHG-005 describes.
- Registry `folder` (`3d_model` vs the discipline name) is the only per-harness exception in project layout.
- Language lives in the structure: one folder per language with full copies, bilingual delivery folders, translated input overlays under `inputs/i18n/<lang>/`.

## 9. Check requested on destructive overwrites (incremental flows)

| Flow | Behaviour today | Destructive? |
|---|---|---|
| Module run | `build/<module>/` deleted and rewritten (`pipeline.py:171,251`); `exchange.json`, `status.json` overwritten | yes: only the latest run is kept; a `fingerprint.json` (inputs hash) and the envelope `revision` (outputs hash) exist |
| Council feedback | inputs overwritten in place; previous value recorded in the decisions history with date and requester | partly: previous value kept, but the earlier input file is not |
| Questionnaire apply | answers overwrite the targeted input; `applied.json` keeps date and answers | partly |
| Delivery publishing | files listed in an earlier manifest are deleted before new ones are copied | yes, but only generated files |
| Simulation | each run is a numbered snapshot `sim-NNN` with a copy of inputs; `rounds.json` keeps the history; `archive-old-layout` keeps moved files | no |
| Handoff and routing | handoff file rewritten; `route` copies only when `revision` changed; the old copy is overwritten | yes (one version) |
| Contract names | `RENAMED` / `REMOVED` in `simulation.py` map old names to new ones for comparison across runs | names changed in place |
| Modeler3d layers | `model-base` and `model-con-panel` are separate files in the same folder; base untouched, panel layer added | no |
| Export | model files replaced on each export; per-part scripts unlinked when replaced | yes |

Observation: provenance primitives already exist in pieces (`origin` per output, `fingerprint` per module run, `revision` per envelope, `decisions`/`applied`/`rounds` histories,
`sim-NNN` snapshots, `provenance` input files for critical inputs) but no flow records, per datum, which transformer version and which input data produced it.

## 10. Existing declarations that already look like Transformer declarations

Every module `manifest.json` has `requires`, `optional`, `may_omit`, `publishes`, `version`, `delivery`, `template`, `systems`, `installation`. Counts per module (requires / publishes):

| Harness | Module | Requires | Optional | May omit | Publishes |
|---|---|---|---|---|---|
| pv | ac-design | 11 | 2 | 0 | 4 |
| pv | array-layout | 9 | 2 | 1 | 16 |
| pv | battery-circuit | 3 | 0 | 1 | 4 |
| pv | consolidated-report | 43 | 16 | 0 | 2 |
| pv | dc-design | 11 | 2 | 0 | 10 |
| pv | design-basis | 0 | 2 | 3 | 5 |
| pv | earthing-protection | 1 | 1 | 1 | 5 |
| pv | economic-evaluation | 3 | 1 | 0 | 2 |
| pv | energy-storage | 3 | 0 | 0 | 5 |
| pv | equipment-lists | 10 | 0 | 0 | 3 |
| pv | inverter-selection | 12 | 3 | 1 | 9 |
| pv | module-fit | 2 | 1 | 0 | 2 |
| pv | module-selection | 5 | 3 | 0 | 12 |
| pv | regulatory-compliance | 17 | 7 | 0 | 2 |
| pv | row-shading | 7 | 0 | 1 | 2 |
| pv | shading | 12 | 2 | 0 | 7 |
| pv | shading-wallace | 8 | 0 | 0 | 2 |
| pv | site-loads-foundations | 3 | 1 | 0 | 5 |
| pv | site-losses | 5 | 0 | 1 | 3 |
| pv | sizing-production | 18 | 8 | 2 | 12 |
| pv | solar-resource | 0 | 0 | 0 | 13 |
| pv | surface-planes | 6 | 0 | 0 | 2 |
| pv | technical-specification | 18 | 9 | 1 | 3 |
| pv | tracker-geometry | 8 | 0 | 8 | 22 |
| pv | wind-action | 16 | 0 | 0 | 13 |
| m3d | intake | 1 | 8 | 4 | 12 |
| m3d | model-basis | 0 | 0 | 0 | 1 |
| m3d | solidcraft-script | 1 | 0 | 0 | 3 |

The declaration exists at module level inside each harness; at harness level only the profile (outputs) exists, and nothing declares what a harness requires from outside.

## 11. Items not inventoried

- Contents of the knowledge bases, standards library and `library/` folders (private documents, not project data).
- The 13 other `291-*-module` harnesses beyond their skeleton: they have `registry`, `handover`, `questionnaire`, `hidden` with the same code as above and no modules or profiles; their read and write points are the same R/W entries.
- Values of any project datum.
