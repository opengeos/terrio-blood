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

- [x] Classic TIFF and BigTIFF reader/writer (stripped and tiled, Uncompressed, DEFLATE, LZW, ZSTD, PackBits, horizontal and floating-point predictors, nodata)
- [x] GeoTIFF GeoKeys (`34735`/`34736`/`34737`), `ModelPixelScale`, `ModelTiepoint`, and `ModelTransformation` integration with `terrio-crs-blood`
- [x] Cloud-Optimized GeoTIFF (COG) layout validation, windowed/bounds clipping, resampling (`nearest`, `bilinear`), and COG writing
- [x] `terrio info`, `terrio stats`, `terrio convert`, `terrio clip`, `terrio warp`, and `terrio cog validate` cross-verified against `terrio` v0.16.1

## Phase 3: Vector Drivers & Geometry Ops (In Progress)

- [x] OGC Well-Known Text (WKT) and Well-Known Binary (WKB/EWKB) 2D geometry codecs
- [x] GeoJSON and GeoJSONSeq (`.geojson`, `.geojsonl`) reader and writer via `std.json.Cursor`
- [x] ESRI Shapefile (`.shp`/`.shx`/`.dbf`/`.prj`) pure-Blood reader and writer
- [x] CSV geospatial reader and writer (WKT geometry or `lon`/`lat` columns)
- [x] Planar geometry operations: bounding box, area, length, centroid, Ramer-Douglas-Peucker simplify, structural validity, spatial clip, attribute filter, and CRS reprojection
- [x] Vector CLI operations: `terrio info`, `terrio convert`, `terrio reproject`, `terrio clip`, `terrio filter`
- [ ] GeoParquet (`parquet`/`arrow`), GeoPackage (`bsqlite`), FlatGeobuf, and KML/GML (`xml`) drivers

## Phase 4: Point Clouds, Multidimensional & Remote I/O

- [ ] LAS 1.2-1.4, LAZ, and COPC point cloud inspection and reading
- [ ] Zarr v2/v3 and NetCDF multidimensional raster support
- [ ] HTTP range requests and S3/GCS/Azure virtual filesystem (`http`, `tls`) with block caching
- [ ] STAC catalog search and item loading

## Phase 5: Interfaces & Ecosystem

- [ ] Expanded zero-import browser WebAssembly bindings (`wasm/`) and interactive web playground on `blood.terrio.dev`
- [ ] MCP server (`mcp`) for AI agent geospatial inspection and conversion
- [ ] Cross-verification conformance and benchmark suite against `terrio` and GDAL
