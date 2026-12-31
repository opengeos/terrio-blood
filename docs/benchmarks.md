# Benchmarks & Conformance

All numbers below were measured on Linux x86-64 by running `./scripts/benchmark_compare.sh` (which builds fresh native `terrio-blood` and zero-import `terrio_wasm` binaries, runs built-in microbenchmarks, times 2,000-feature vector conversions side by side against Rust `terrio`, verifies two-way format interoperability, and smoke-tests the MCP stdio server).

## Binary Footprint

| Artifact | Raw Size | Gzipped | Host Imports / C Deps |
| --- | ---: | ---: | --- |
| `terrio-blood` native CLI (`terrio_cli.main`) | 9.0 MiB (9,416,216 B) | n/a | 0 C dependencies |
| `terrio-blood` browser WASM (`terrio_wasm`) | 1.0 MiB (1,039,582 B) | 505 KiB (517,599 B) | **0 WebAssembly imports** |
| Rust `terrio` CLI (`0.10.0`) | 112.7 MiB (118,131,608 B) | n/a | Full multi-driver suite |

## Built-In Microbenchmarks (`terrio bench`)

| Workload | Items | Elapsed | Throughput |
| --- | ---: | ---: | ---: |
| `crs 4326->3857` | 100,000 pts | 11.27 ms | 8.87M pts/s |
| `crs 4326->32610 (UTM)` | 100,000 pts | 13.58 ms | 7.36M pts/s |
| `geotiff cog 256x256 f32` (DEFLATE write + read + stats) | 65,536 px | 1.78 ms | 36.62M px/s |
| `geojson+wkb polygons` (round-trip) | 1,000 features | 3.78 ms | 264k feat/s |
| `las 1.2 round-trip` (write + read) | 10,000 pts | 0.24 ms | 40.27M pts/s |

## Side-by-Side Vector Conversion (2,000 Polygons)

End-to-end CLI wall-clock time converting a 2,000-feature GeoJSON polygon dataset into target formats:

| Conversion | `terrio-blood` | Rust `terrio` (`0.10.0`) |
| --- | ---: | ---: |
| `GeoJSON -> Shapefile (.shp)` | 15.13 ms | 27.65 ms |
| `GeoJSON -> GeoParquet (.parquet)` | 16.36 ms | 26.70 ms |
| `GeoJSON -> FlatGeobuf (.fgb)` | 11.46 ms | 24.44 ms |
| `GeoJSON -> GeoPackage (.gpkg)` | 19.06 ms | 25.75 ms |
| `GeoJSON -> KML (.kml)` | 12.81 ms | n/a |
| `GeoJSON -> GML (.gml)` | 11.71 ms | n/a |

Note that Rust `terrio` includes a broader driver suite (such as spatial-indexed FlatGeobuf and GeoParquet 1.1 covering `bbox` structs), so per-format work differs slightly.

## Cross-Format Conformance Matrix

Verified automatically by `./scripts/benchmark_compare.sh`:

- **terrio-blood -> Rust `terrio info`:** Shapefile (`.shp`), GeoParquet (`.parquet`), FlatGeobuf (`.fgb`), GeoPackage (`.gpkg`), KML (`.kml`), and GML (`.gml`) all read back with identical feature counts (2,000), geometry types, attribute schemas, CRS, and spatial extents.
- **Rust `terrio` -> `terrio-blood info`:** Shapefile (`.shp`), FlatGeobuf (`.fgb`, including Hilbert R-tree index skip), and GeoPackage (`.gpkg`) all read back with identical feature counts and bounds.
- **GeoTIFF / COG / Overviews:** Multi-IFD COGs and warped rasters cross-verified against Rust `terrio info` (`Overviews`, CRS, and geographic bounds matching to 14 significant digits).
- **MCP Server:** End-to-end JSON-RPC 2.0 `initialize` + `tools/call` (`terrio_info`) verified against a 2,000-feature GeoPackage over stdio.

## Reproduce Locally

```sh
./scripts/benchmark_compare.sh
```
