# terrio-blood Roadmap

Phased porting plan from [opengeos/terrio](https://github.com/opengeos/terrio) (Rust) to pure Blood (`v0.0.28`), reusing Blood's first-party standard library (`std.compress.{zstd,deflate,gzip}`, `std.json`, `std.sys.Fs` / `std.sys.MemFs`) and official packages (`parquet`, `arrow`, `bsqlite`, `csv`, `xml`, `http`, `zip`, `lz4`, `snappy`, `brotli`, `image`).

## Phase 0: Workspace Scaffold (Done)

- [x] Multi-member Blood workspace (`crates/terrio`, `crates/terrio_cli`, `wasm`)
- [x] Core data model (`TerrioError`, `Bounds2`, `GeoTransform`, `PixelType`, `RasterDataset`, `Geometry`, `Feature`, `VectorLayer`)
- [x] Format detection by magic bytes and file extension across raster, vector, point cloud, and multidimensional formats
- [x] CLI skeleton (`terrio info`, `terrio formats`, `--version`, `--help`) with `std.sys.MemFs` tests
- [x] Zero-import browser WebAssembly scaffold (`wasm/`)
- [x] Zensical docs site (`blood.terrio.dev`), GitHub Pages workflow, Claude Code Review workflow, and `.pre-commit-config.yaml`

## Phase 1: Coordinate Reference Systems (Done)

- [x] Integrate [opengeos/terrio-crs-blood](https://github.com/opengeos/terrio-crs-blood) (`terrio_crs`) as a dependency for `crates/terrio`, `crates/terrio_cli`, and `wasm/`
- [x] Wire `terrio crs <SRC> --to <DST>` subcommand, bounds/layer reprojection, CRS inspection/identification/export, and WASM EPSG exports

## Phase 2: Raster Core (GeoTIFF & COG) (Done)

- [x] Classic TIFF and BigTIFF reader/writer (stripped and tiled, Uncompressed, DEFLATE, LZW, ZSTD, PackBits, horizontal and floating-point predictors, nodata, overview pyramids, internal mask bands)
- [x] GeoTIFF GeoKeys (`34735`/`34736`/`34737`), `ModelPixelScale`, `ModelTiepoint`, and `ModelTransformation` integration with `terrio-crs-blood`
- [x] Cloud-Optimized GeoTIFF (COG) layout validation, windowed/bounds clipping, resampling (`nearest`, `bilinear`, `cubic`, `average`), multi-IFD COG writing, and mosaicking
- [x] `terrio info`, `terrio stats`, `terrio convert`, `terrio clip`, `terrio warp`, `terrio mosaic`, and `terrio cog validate` cross-verified against `terrio` v0.16.1

## Phase 3: Vector Drivers & Geometry Ops (Done)

- [x] OGC Well-Known Text (WKT) and Well-Known Binary (WKB/EWKB) 2D geometry codecs
- [x] GeoJSON and GeoJSONSeq (`.geojson`, `.geojsonl`) reader and writer via `std.json.Cursor`
- [x] ESRI Shapefile (`.shp`/`.shx`/`.dbf`/`.prj`) pure-Blood reader and writer
- [x] CSV geospatial reader and writer (WKT geometry or `lon`/`lat` columns)
- [x] GeoParquet v1.1.0 (`.parquet`, `.geoparquet`) pure-Blood reader and writer via `parquet` + `snappy` (zero host imports)
- [x] FlatGeobuf v3 (`.fgb`) pure-Blood reader and writer (including Hilbert R-tree index skip on read)
- [x] KML 2.2 (`.kml`) and GML 3.2 (`.gml`) pure-Blood readers and writers via `xml`
- [x] OGC GeoPackage (`.gpkg`) and MBTiles (`.mbtiles`) pure-Blood SQLite drivers via `bsqlite`
- [x] Planar geometry operations: bounding box, area, length, centroid, Ramer-Douglas-Peucker simplify, structural validity, true geometric clipping (Liang-Barsky + Sutherland-Hodgman), planar buffer (point, line, positive/negative polygon), attribute filter, and CRS reprojection
- [x] Vector CLI operations: `terrio info`, `terrio convert`, `terrio reproject`, `terrio clip`, `terrio buffer`, `terrio filter`

## Phase 4: Point Clouds, Multidimensional & STAC (Done)

- [x] LAS 1.2-1.4 binary header, VLR CRS (WKT / GeoKeys), and uncompressed point reader/writer (`crates/terrio/src/las.blood`) + `LasCloud.to_vector_layer`
- [x] LAZ Point10 arithmetic range-coded compression/decompression, LASzip VLR (22204) + chunk table, and COPC octree info (VLR 1) & hierarchy (EVLR 1000) (`crates/terrio/src/laz_copc.blood`)
- [x] Multi-chunk 2D Zarr v2 (`.zarray`) and Zarr v3 (`zarr.json`) reader and writer across `zstd`, `zlib`, `gzip`, and `bytes`/`none` codecs and `float32`/`float64`/`int16`/`uint16`/`uint8` dtypes (`crates/terrio/src/zarr.blood`)
- [x] NetCDF-3 Classic (`CDF\x01`) and 64-bit Offset (`CDF\x02`) header, dimension, attribute, and numeric variable reader/writer (`crates/terrio/src/netcdf.blood`)
- [x] Block-cached HTTP/HTTPS, S3, GCS, and Azure Blob Virtual Filesystem (`crates/terrio_cli/src/vfs.blood` using `http`, `tls`, and `cache.Lru`) + remote `terrio info <URL>`
- [x] STAC 1.0/1.1 Item and ItemCollection parser (`crates/terrio/src/stac.blood`) + `terrio stac info` and live `terrio stac search`

## Phase 5: Interfaces & Ecosystem (Done)

- [x] Expanded zero-import browser WebAssembly bindings (`wasm/`: magic detection, EPSG point/bounds transforms, WKT metrics, GeoTIFF/COG probe, GeoJSON summary) and live interactive web playground deployed on [blood.terrio.dev/playground/](https://blood.terrio.dev/playground/) (`web/terrio.js`, `web/index.html`, built in `.github/workflows/docs.yml`)
- [x] Pure-Blood Model Context Protocol (MCP 2024-11-05) stdio JSON-RPC 2.0 server (`terrio mcp` in `crates/terrio_cli/src/mcp_cmd.blood`) exposing `terrio_formats`, `terrio_crs_info`, `terrio_crs_transform`, `terrio_wkt_metrics`, `terrio_info`, and `terrio_convert`
- [x] Built-in benchmark suite (`terrio bench`) plus end-to-end conformance and side-by-side benchmark harness (`scripts/benchmark_compare.sh`, `docs/benchmarks.md`) cross-verified against Rust `terrio`
- [x] Complete Zensical documentation site (`blood.terrio.dev`: CLI, formats, WebAssembly, live playground, benchmarks, architecture, roadmap)
