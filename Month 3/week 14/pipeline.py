
from pathlib import Path
import logging

from ward_tools import (
    load_boundary,
    load_facilities,
    prepare_layer,
    count_facilities,
    nearest_facility_distance,
    calculate_population,
    calculate_facility_density,
    run_checks,
    export_results,
    create_map
)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "month-03" / "week-14" / "data"
OUTPUT = ROOT / "month-03" / "week-14" / "outputs"

BOUNDARY_FILE = DATA / "Ogbomoso_Boundary.gpkg"
FACILITY_FILE = DATA / "NGA_health_facility.csv"
POPULATION_FILE = DATA / "nga_pop_2026.tif"

# Change these to match your actual CSV headers.
LONGITUDE_COLUMN = "x"
LATITUDE_COLUMN = "y"

# A projected CRS suitable for Ogbomoso.
WORKING_CRS = "EPSG:32631"


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

OUTPUT.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=OUTPUT / "pipeline.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filemode="w"
)


def main():

    logging.info("WEEK 14 PIPELINE STARTED")

    # ----------------------------------------------
    # STAGE 1: LOAD
    # ----------------------------------------------

    logging.info("STAGE 1: Loading datasets.")

    boundaries = load_boundary(BOUNDARY_FILE)

    facilities = load_facilities(
        FACILITY_FILE,
        LONGITUDE_COLUMN,
        LATITUDE_COLUMN
    )

    logging.info("Boundary polygons: %s", len(boundaries))
    logging.info("Valid facility coordinates: %s", len(facilities))

    # ----------------------------------------------
    # STAGE 2: PREPARE
    # ----------------------------------------------

    logging.info("STAGE 2: Preparing datasets.")

    boundaries = prepare_layer(
        boundaries,
        WORKING_CRS
    )

    facilities = facilities.to_crs(WORKING_CRS)

    # Keep facilities within the overall study boundary.
    study_area = boundaries.geometry.union_all()

    facilities = facilities[
        facilities.geometry.within(study_area)
    ].copy()

    logging.info(
        "Facilities within study area: %s",
        len(facilities)
    )

    # ----------------------------------------------
    # STAGE 3: ANALYSE
    # ----------------------------------------------

    logging.info("STAGE 3: Performing spatial analysis.")

    results = count_facilities(
        boundaries,
        facilities
    )

    results = nearest_facility_distance(
        results,
        facilities
    )

    results = calculate_population(
        results,
        POPULATION_FILE
    )

    results = calculate_facility_density(results)

    # ----------------------------------------------
    # STAGE 4: CHECK
    # ----------------------------------------------

    logging.info("STAGE 4: Checking analysis results.")

    run_checks(
        results,
        len(facilities)
    )

    # ----------------------------------------------
    # STAGE 5: EXPORT
    # ----------------------------------------------

    logging.info("STAGE 5: Exporting outputs.")

    gpkg, csv = export_results(
        results,
        OUTPUT
    )

    map_file = create_map(
        results,
        OUTPUT
    )

    logging.info("GeoPackage: %s", gpkg)
    logging.info("CSV: %s", csv)
    logging.info("Map: %s", map_file)

    logging.info("WEEK 14 PIPELINE COMPLETED SUCCESSFULLY")

    print("\nPIPELINE COMPLETED SUCCESSFULLY")
    print(f"GeoPackage: {gpkg}")
    print(f"CSV: {csv}")
    print(f"Map: {map_file}")
    print(f"Log: {OUTPUT / 'pipeline.log'}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.exception("PIPELINE FAILED")
        raise
