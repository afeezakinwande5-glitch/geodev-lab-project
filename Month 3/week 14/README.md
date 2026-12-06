
# Week 14: Reproducible Geospatial Analysis Pipeline

## Study Area
Ogbomoso, Oyo State, Nigeria.

## Objective
To develop a reproducible geospatial analysis pipeline that evaluates population distribution and healthcare facility accessibility across administrative boundary polygons.

## Input Datasets

1. Ogbomoso_Boundary.gpkg
2. NGA_health_facility.csv
3. nga_pop_2026.tif

## Analysis Indicators

- Health facility count per polygon
- Distance to nearest health facility
- Population statistics per polygon
- Polygon area
- Health facility density

## Pipeline Stages

1. Load datasets
2. Prepare and reproject datasets
3. Perform spatial analysis
4. Run quality checks
5. Export results

## Outputs

- ogbomoso_analysis.gpkg
- ogbomoso_analysis.csv
- population_map.png
- pipeline.log

## Run Instructions

From the repository root:

```bash
uv run month-03/week-14/pipeline.py
```

## Reproducibility

Delete the outputs folder and rerun the pipeline to regenerate the results.
