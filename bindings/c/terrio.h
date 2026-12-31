/*
 * terrio.h - C ABI header for terrio-blood (`terrio_wasm` cdylib / staticlib).
 *
 * Build a native shared library with:
 *   blood build terrio_wasm --emit cdylib -o libterrio_blood.so
 * Or a zero-import browser/WASI WebAssembly module with:
 *   blood build terrio_wasm --target wasm32-unknown-unknown --emit cdylib
 */

#ifndef TERRIO_BLOOD_H
#define TERRIO_BLOOD_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Format codes returned by terrio_detect_magic4 (0 = Unknown, 1..47 = FormatId). */
enum TerrioFormatCode {
    TERRIO_FMT_UNKNOWN     = 0,
    TERRIO_FMT_GEOTIFF     = 1,
    TERRIO_FMT_BIGTIFF     = 2,
    TERRIO_FMT_GEOJSON     = 3,
    TERRIO_FMT_GEOPACKAGE  = 4,
    TERRIO_FMT_GEOPARQUET  = 5,
    TERRIO_FMT_SHAPEFILE   = 6,
    TERRIO_FMT_FLATGEOBUF  = 7,
    TERRIO_FMT_LAS         = 8,
    TERRIO_FMT_LAZ         = 9,
    TERRIO_FMT_ZARR        = 10,
    TERRIO_FMT_NETCDF      = 11,
    TERRIO_FMT_CSV         = 12,
    TERRIO_FMT_KML         = 13,
    TERRIO_FMT_GML         = 14,
    TERRIO_FMT_MBTILES     = 15,
    TERRIO_FMT_PNG         = 16,
    TERRIO_FMT_JPEG        = 17,
    TERRIO_FMT_WEBP        = 18,
    TERRIO_FMT_JP2         = 19,
    TERRIO_FMT_AAIGRID     = 20,
    TERRIO_FMT_SRTMHGT     = 21,
    TERRIO_FMT_DTED        = 22,
    TERRIO_FMT_ENVI        = 23,
    TERRIO_FMT_EHDR        = 24,
    TERRIO_FMT_HFA         = 25,
    TERRIO_FMT_SAGA        = 26,
    TERRIO_FMT_PCRASTER    = 27,
    TERRIO_FMT_XYZ         = 28,
    TERRIO_FMT_VRT         = 29,
    TERRIO_FMT_GPX         = 30,
    TERRIO_FMT_TOPOJSON    = 31,
    TERRIO_FMT_ESRIJSON    = 32,
    TERRIO_FMT_ESRIPBF     = 33,
    TERRIO_FMT_OSM         = 34,
    TERRIO_FMT_OSMPBF      = 35,
    TERRIO_FMT_MAPINFO     = 36,
    TERRIO_FMT_CITYJSON    = 37,
    TERRIO_FMT_CITYGML     = 38,
    TERRIO_FMT_DXF         = 39,
    TERRIO_FMT_XLSX        = 40,
    TERRIO_FMT_PLY         = 41,
    TERRIO_FMT_E57         = 42,
    TERRIO_FMT_EPT         = 43,
    TERRIO_FMT_VPC         = 44,
    TERRIO_FMT_HDF5        = 45,
    TERRIO_FMT_HDF4        = 46,
    TERRIO_FMT_GRIB2       = 47
};

/* Detect a format code from its first 4 magic bytes packed little-endian into a u32. */
int32_t terrio_detect_magic4(uint32_t magic_le);

/*
 * Transform a 3D coordinate (x, y, z) between two EPSG codes in GIS (x/lon, y/lat) order.
 * Writes [x, y] (or [x, y, z] when out_len >= 3) into out_ptr.
 * Returns 0 on success, -1 if out_len < 2, -2 on CRS/domain error, -3 on non-finite input.
 */
int32_t terrio_transform_epsg(
    uint32_t src_epsg,
    uint32_t dst_epsg,
    double x,
    double y,
    double z,
    double *out_ptr,
    size_t out_len
);

/*
 * Transform a 2D bounding box (min_x, min_y, max_x, max_y) between two EPSG codes.
 * Writes [min_x, min_y, max_x, max_y] into out_ptr (out_len >= 4).
 */
int32_t terrio_transform_bounds_epsg(
    uint32_t src_epsg,
    uint32_t dst_epsg,
    double min_x,
    double min_y,
    double max_x,
    double max_y,
    double *out_ptr,
    size_t out_len
);

/*
 * Compute planar metrics for a UTF-8 OGC WKT geometry.
 * Writes [area, length, min_x, min_y, max_x, max_y, is_valid] into out_ptr (out_len >= 7).
 */
int32_t terrio_wkt_metrics(
    const uint8_t *wkt_ptr,
    size_t wkt_len,
    double *out_ptr,
    size_t out_len
);

/*
 * Probe an in-memory GeoTIFF / BigTIFF buffer.
 * Writes [width, height, bands, epsg_or_0, min_x, min_y, max_x, max_y, is_cog] into out_ptr (out_len >= 9).
 */
int32_t terrio_geotiff_probe(
    const uint8_t *data_ptr,
    size_t data_len,
    double *out_ptr,
    size_t out_len
);

/*
 * Summarize an in-memory UTF-8 GeoJSON buffer.
 * Writes [feature_count, min_x, min_y, max_x, max_y] into out_ptr (out_len >= 5).
 */
int32_t terrio_geojson_summary(
    const uint8_t *json_ptr,
    size_t json_len,
    double *out_ptr,
    size_t out_len
);

#ifdef __cplusplus
}
#endif

#endif /* TERRIO_BLOOD_H */
