# Formats & Drivers

`terrio-blood` implements pure-Blood geospatial parsers and writers reusing Blood's standard library (`std.compress.{zstd,deflate,gzip}`, `std.json`, `std.sys.Fs` / `std.sys.MemFs`).

## Supported Formats

| Category | Format | Read | Write | Notes |
| --- | --- | :---: | :---: | --- |
| **Raster** | GeoTIFF (Classic 42 & BigTIFF 43) | Yes | Yes | Little/big endian, stripped and tiled, chunky and planar, Uncompressed/DEFLATE/LZW/ZSTD/PackBits, predictors 1/2/3, GeoKeys, nodata |
| **Raster** | Cloud-Optimized GeoTIFF (COG) | Yes | Yes | Layout validator (`terrio cog validate`) and tiled COG writer |
| **Vector** | GeoJSON & GeoJSONSeq (`.geojson`, `.geojsonl`) | Yes | Yes | Parsed via `std.json.Cursor` |
| **Vector** | ESRI Shapefile (`.shp`, `.shx`, `.dbf`, `.prj`) | Yes | Yes | Pure-Blood geometry, index, dBASE attributes, and WKT1 `.prj` |
| **Vector** | CSV (WKT or `lon`/`lat` columns) | Yes | Yes | Automatic coordinate or WKT column detection |
| **Geometry** | OGC WKT & ISO/EWKB WKB | Yes | Yes | Point, LineString, Polygon, MultiPoint, MultiLineString, MultiPolygon |
| **Point Cloud** | LAS 1.2 to 1.4 | Yes | Yes | Header, VLR CRS (WKT 2112 & GeoKeys 34735-34737), uncompressed points, `LasCloud.to_vector_layer` |
| **Multidim** | Zarr v2 (`.zarray`) & Zarr v3 (`zarr.json`) | Yes | Yes | Array metadata inspection plus ZSTD and zlib chunk I/O |
| **Catalog** | STAC 1.0 / 1.1 (`Feature` / `FeatureCollection`) | Yes | No | Item metadata, `bbox`, `proj:code`/`proj:epsg`, and asset listings |

## Cross-Verification Against Rust `terrio`

Outputs from `terrio-blood` have been cross-verified against Rust `terrio v0.16.1`:

- **GeoTIFF COG & Warp**: converting and warping Albers Equal Area (`aea.tif`) to `EPSG:3857` produced identical CRS metadata and WGS 84 geographic bounds matching to 14 significant digits.
- **Vector Shapefile**: Shapefiles written by `terrio-blood` from GeoJSON opened cleanly in Rust `terrio info` with identical CRS, feature count, attribute schema, and spatial extent.
- **Zarr v3**: Zarr v3 array stores created by `terrio-blood` inspected identically in Rust `terrio info`.

## Native Benchmarks

Measured on Linux x86-64 via `terrio bench` (native Blood binary built with `blood build terrio_cli.main`):

| Workload | Items | Elapsed | Throughput |
| --- | ---: | ---: | ---: |
| `crs 4326->3857` | 100,000 pts | ~11.7 ms | ~8.5M pts/s |
| `crs 4326->32610 (UTM)` | 100,000 pts | ~14.0 ms | ~7.1M pts/s |
| `geotiff cog 256x256 f32` (DEFLATE write + read + stats) | 65,536 px | ~1.9 ms | ~34.5M px/s |
| `geojson+wkb polygons` (round-trip) | 1,000 features | ~2.1 ms | ~487k feat/s |
| `las 1.2 round-trip` (write + read) | 10,000 pts | ~0.3 ms | ~36.7M pts/s |
