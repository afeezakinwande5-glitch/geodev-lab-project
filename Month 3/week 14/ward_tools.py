
from pathlib import Path
import logging
import re

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask
from shapely.geometry import mapping


def load_boundary(path, layer=None):
    """Load and validate the administrative boundary."""
    gdf = gpd.read_file(path, layer=layer)

    if gdf.empty:
        raise ValueError("Boundary layer is empty.")

    if gdf.crs is None:
        raise ValueError("Boundary layer has no CRS.")

    gdf = gdf[gdf.geometry.notna()].copy()
    gdf = gdf[~gdf.geometry.is_empty].copy()

    if gdf.empty:
        raise ValueError("No valid boundary geometries found.")

    return gdf.reset_index(drop=True)


def load_facilities(path, lon_col, lat_col):
    """Load health facility coordinates from CSV."""
    df = pd.read_csv(path)

    required = [lon_col, lat_col]
    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(
            f"Missing coordinate columns: {missing}. "
            f"Available columns: {list(df.columns)}"
        )

    df[lon_col] = pd.to_numeric(df[lon_col], errors="coerce")
    df[lat_col] = pd.to_numeric(df[lat_col], errors="coerce")

    df = df.dropna(subset=[lon_col, lat_col]).copy()

    # Remove impossible longitude and latitude values.
    df = df[
        df[lon_col].between(-180, 180)
        & df[lat_col].between(-90, 90)
    ].copy()

    if df.empty:
        raise ValueError("No valid facility coordinates found.")

    facilities = gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df[lon_col], df[lat_col]),
        crs="EPSG:4326"
    )

    return facilities


def prepare_layer(gdf, target_crs):
    """Reproject and repair geometries."""
    result = gdf.to_crs(target_crs).copy()

    result["geometry"] = result.geometry.make_valid()

    result = result[
        result.geometry.notna() & ~result.geometry.is_empty
    ].copy()

    return result.reset_index(drop=True)


def count_facilities(polygons, facilities):
    """Count facilities within each polygon."""
    joined = gpd.sjoin(
        facilities,
        polygons[["geometry"]],
        how="left",
        predicate="within"
    )

    counts = joined.groupby("index_right").size()

    result = polygons.copy()
    result["facility_count"] = (
        result.index.to_series().map(counts).fillna(0).astype(int).values
    )

    return result


def nearest_facility_distance(polygons, facilities):
    """Calculate distance from each polygon centroid to nearest facility."""
    result = polygons.copy()

    if facilities.empty:
        result["nearest_facility_km"] = np.nan
        return result

    centroids = result[["geometry"]].copy()
    centroids.geometry = centroids.geometry.centroid

    nearest = gpd.sjoin_nearest(
        centroids,
        facilities[["geometry"]],
        how="left",
        distance_col="distance_m"
    )

    distances = nearest.groupby(level=0)["distance_m"].min()

    result["nearest_facility_km"] = (
        result.index.to_series().map(distances).values / 1000
    )

    return result


def calculate_population(polygons, raster_path):
    """Calculate population sum and mean for each polygon."""
    result = polygons.copy()

    population_sums = []
    population_means = []

    with rasterio.open(raster_path) as src:

        if src.crs is None:
            raise ValueError("Population raster has no CRS.")

        raster_polygons = result.to_crs(src.crs)

        for geom in raster_polygons.geometry:
            try:
                image, _ = mask(
                    src,
                    [mapping(geom)],
                    crop=True,
                    filled=False
                )

                values = image[0].compressed()

                values = values[
                    np.isfinite(values)
                ]

                if len(values) == 0:
                    population_sums.append(np.nan)
                    population_means.append(np.nan)
                else:
                    population_sums.append(float(values.sum()))
                    population_means.append(float(values.mean()))

            except ValueError:
                population_sums.append(np.nan)
                population_means.append(np.nan)

    result["population_sum"] = population_sums
    result["population_mean"] = population_means

    return result


def calculate_facility_density(gdf):
    """Calculate facilities per square kilometre."""
    result = gdf.copy()

    area_km2 = result.geometry.area / 1_000_000

    result["area_km2"] = area_km2

    result["facility_density"] = np.where(
        area_km2 > 0,
        result["facility_count"] / area_km2,
        np.nan
    )

    return result


def run_checks(gdf, facility_count):
    """Perform quality checks and log warnings."""
    logging.info("Running data quality checks.")

    if gdf.empty:
        raise ValueError("Analysis result is empty.")

    if gdf.geometry.isna().any():
        logging.warning("Some polygons have missing geometry.")

    if (~gdf.geometry.is_valid).any():
        logging.warning("Some geometries remain invalid.")

    if (gdf["facility_count"] < 0).any():
        logging.warning("Negative facility counts detected.")

    missing_population = gdf["population_sum"].isna().sum()

    if missing_population:
        logging.warning(
            "%s polygons have missing population statistics.",
            missing_population
        )

    counted = int(gdf["facility_count"].sum())

    if counted != facility_count:
        logging.warning(
            "Facilities counted inside polygons (%s) differ from "
            "valid input facilities (%s). Some facilities may be "
            "outside the boundary or on polygon boundaries.",
            counted,
            facility_count
        )

    logging.info("Quality checks completed.")


def export_results(gdf, output_dir):
    """Export GeoPackage and CSV results."""
    output_dir.mkdir(parents=True, exist_ok=True)

    gpkg_path = output_dir / "ogbomoso_analysis.gpkg"
    csv_path = output_dir / "ogbomoso_analysis.csv"

    if gpkg_path.exists():
        gpkg_path.unlink()

    gdf.to_file(
        gpkg_path,
        layer="analysis",
        driver="GPKG"
    )

    gdf.drop(columns="geometry").to_csv(
        csv_path,
        index=False
    )

    return gpkg_path, csv_path


def create_map(gdf, output_dir):
    """Create a population map."""
    import matplotlib.pyplot as plt

    output_path = output_dir / "population_map.png"

    fig, ax = plt.subplots(figsize=(10, 8))

    gdf.plot(
        column="population_sum",
        cmap="YlOrRd",
        legend=True,
        edgecolor="black",
        linewidth=0.4,
        ax=ax,
        missing_kwds={
            "color": "lightgrey",
            "label": "No population data"
        },
        legend_kwds={"label": "Estimated population"}
    )

    ax.set_title(
        "Population Distribution and Health Facilities in Ogbomoso"
    )
    ax.set_axis_off()

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    return output_path
