# Benchmarks & Conformance

Comprehensive three-way benchmarks comparing **terrio-blood** (pure Blood, zero C dependencies), **Rust `terrio` (`0.16.1`)**, and **GDAL (`3.13.3`)** across:

1. **Compile time, build time, binary size, and dependency footprint**
2. **25 real public geospatial dataset workloads** (SRTM 90m DEM, Landsat 4-band imagery, GeoTIFF DEM & COG, US Counties FlatGeobuf, World Countries GeoJSON, Natural Earth 168-field Shapefile, Tennessee Counties, Las Vegas Buildings, and PDAL Autzen 110k-point LiDAR)
3. **18 controlled synthetic workloads** (cold startup, mosaic, band math, contours, 2D EDT proximity, viewshed, polygonize, 10,000-polygon format conversions and reprojection, polygon overlay, point clouds, Zarr v3, and NetCDF-3)
4. **Built-in microbenchmarks** (`terrio bench`) and **three-way cross-format conformance**

Raw machine-readable results (every sample, min/median/max, environment metadata, and validation status) are checked into [benchmark-results.json](benchmark-results.json) and can be reproduced locally with [`scripts/benchmark_vs_terrio.py`](https://github.com/opengeos/terrio-blood/blob/main/scripts/benchmark_vs_terrio.py).

## Executive Summary

| Dimension | `terrio-blood` (1 CPU) | Rust `terrio 0.16.1` | `GDAL 3.13.3` |
| --- | --- | --- | --- |
| **Clean release CLI build** | **12.30 s** (22.4x faster) | 275.26 s | Prebuilt C++ distro |
| **Clean release WASM build** | **1.31 s** | Multi-minute (`wasm-pack`) | Emscripten / `gdal3.js` |
| **Native CLI size (raw / stripped)** | **11.5 MiB / 11.5 MiB** | 175.1 MiB / 132.2 MiB | 38.2 MiB `libgdal.so` (+68 libs = 152.5 MiB) |
| **Browser WASM size (raw / gzip)** | **1.02 MiB / 518 KiB** (`0` imports) | 34 to 49 MiB raw (`terrio-js`, broader JS API) | ~10+ MiB (`gdal3.js`) |
| **CLI cold startup (`--help`)** | **1.4 ms** | 6.6 ms (1c) / 8.2 ms (all) | 19.3 ms (1c) / 18.8 ms (all) |
| **Runtime vs Rust `terrio` (1 CPU, 43 cases)** | **Faster on 29 / 43** (**1.27x** geomean) | Baseline (1.00x) | n/a |
| **Runtime vs Rust `terrio` (all 40 CPUs, 43 cases)** | **Faster on 26 / 43** (**1.13x** geomean) | **Faster on heavy multi-core raster** (0.96x real-data geomean) | n/a |
| **Runtime vs `GDAL 3.13.3` (1 CPU, 35 cases)** | **Faster on 28 / 35** (**2.14x** geomean) | n/a | Baseline (1.00x) |
| **Runtime vs `GDAL 3.13.3` (all 40 CPUs, 35 cases)** | **Faster on 24 / 35** (**1.91x** geomean) | n/a | Baseline (1.00x) |

### Key Takeaways

- **Where `terrio-blood` excels:** Clean compile times (12.3 s native, 1.3 s WASM), tiny single-binary and zero-import WASM footprints, near-instant CLI startup (1.4 ms), metadata inspection, single-threaded COG compression (1.08x to 1.63x faster than Rust 1-CPU and GDAL 1-CPU on 10.5M-pixel SRTM and 4-band Landsat), vector conversions and reprojection (1.5x to 2.7x vs Rust 1-CPU, 1.2x to 5.3x vs GDAL), point cloud gridding/inspection (3.2x to 6.6x vs Rust on 110k-point Autzen LiDAR), and Zarr/NetCDF-3 metadata and conversion (2.3x vs Rust, 8x to 10x vs GDAL).
- **Where Rust `terrio` and GDAL win:** `terrio-blood` is currently single-threaded (`blood 0.0.28`), so on large multi-megapixel rasters with all 40 cores enabled, Rust `terrio`'s Rayon tile parallelism is 4x to 8x faster on SRTM/Landsat COG encoding and warp, and `GDAL_NUM_THREADS=ALL_CPUS` is 2x to 2.5x faster on COG encoding. Even on 1 CPU, Rust `terrio` and GDAL are 2x to 3.3x faster on floating-point terrain kernels (2880x1773 F64 hillshade/slope, warp, 1024x1024 band math, viewshed) and Rust `terrio` is 3x to 4x faster on complex polygon dissolve/difference and GeoPackage writes.

## Test Environment & Methodology

| Parameter | Value |
| --- | --- |
| **CPU** | Intel(R) Xeon(R) w7-3445 (40 logical CPUs) |
| **OS / Kernel** | Linux 7.3.6-1-cachyos x86_64 |
| **`terrio-blood`** | Commit `8a361c9`, compiled with `blood 0.0.28` (`--release`), single-threaded |
| **Rust `terrio`** | `0.16.1` (commit `620c52af5`), compiled with `rustc 1.100.0` (`cargo build --release -p terrio-cli`) |
| **GDAL** | `GDAL 3.13.3 "Iowa City"` (released 2026/08/13, conda-forge binary build) |
| **Timing protocol** | 1 untimed warm-up run + 5 alternating timed runs per case (reversing execution order on odd iterations to eliminate cache bias); median reported |
| **CPU pinning & threading** | 1-CPU runs pinned with `taskset -c 0` plus `RAYON_NUM_THREADS=1` / `TOKIO_WORKER_THREADS=1` (Rust) and `GDAL_NUM_THREADS=1` (GDAL). Multi-CPU runs use default Rayon threads (Rust) and `GDAL_NUM_THREADS=ALL_CPUS` (GDAL). `GDAL_PAM_ENABLED=NO` disables `.aux.xml` sidecar writes. |
| **Output validation** | Every file-producing run verifies that outputs exist and cross-checks dimensions, feature counts, or point counts with Rust `terrio info` (plus GDAL `gdalinfo`/`ogrinfo` spot checks). |

Speed ratios in all tables are `competitor_median / terrio_blood_median`: values **> 1.00x** (bolded) mean `terrio-blood` is faster; values `< 1.00x` mean the other tool is faster.

---

## Compile Time, Build Time, Binary Size & Footprint

| Metric | `terrio-blood` (`blood 0.0.28`) | Rust `terrio 0.16.1` (`rustc 1.100.0`) | `GDAL 3.13.3` (conda-forge) |
| --- | ---: | ---: | ---: |
| **Clean release CLI build** | **12.30 s** | 275.26 s (22.4x slower) | n/a (C++ CMake build) |
| **Warm no-op release CLI rebuild** | 2.15 s | **0.21 s** | n/a |
| **Clean release WASM build** | **1.31 s** | n/a (separate `wasm-pack` workspace) | n/a |
| **Warm release WASM rebuild** | **1.46 s** | n/a | n/a |
| **Type-check (`blood check` vs `cargo check -p terrio-cli`)** | **7.02 s** | 51.78 s (cold debug) / < 1 s (no-op) | n/a |
| **Linter (`blood lint`)** | **0.74 s** | n/a (`cargo clippy` not timed) | n/a |
| **Full test suite (`blood test`, 56 tests)** | **6.19 s** | n/a | n/a |
| **Native CLI binary (raw)** | **11.5 MiB** (`12,032,976 B`) | 175.1 MiB (`183,623,024 B`) | 52 KiB wrapper + 38.2 MiB `libgdal.so` |
| **Native CLI binary (stripped)** | **11.5 MiB** (`12,032,968 B`) | 132.2 MiB (`138,664,872 B`) | 38.2 MiB `libgdal.so.39.3.13.3` |
| **Dynamic library closure (`ldd`)** | `libc`, `libm` only (0 C deps) | `libc`, `libm`, `libgcc_s` | **68 shared C/C++ libs (152.5 MiB total)** |
| **Browser WASM (raw / gzipped)** | **1.02 MiB / 518 KiB** (`0` imports) | 34 to 49 MiB raw (`terrio-js` pkgs) | ~10+ MiB (`gdal3.js`) |
| **Build artifact cache on disk** | **649.8 MiB** (clean Blood store) | 2,621.5 MiB (2.56 GiB, release `target/`) | n/a |
| **First-party codebase size** | **38,757 LOC** (Blood) | 632,262 LOC (Rust) | > 2,000,000 LOC (C/C++) |
| **Locked package / crate dependencies** | **16 packages** (15 Blood std + `terrio-crs-blood`) | 372 crates (`Cargo.lock`) | 68 runtime C/C++ libraries |

!!! note "Why is `terrio-blood`'s clean compile 22.4x faster and its binary 11.5x smaller?"
    Codebase scope and dependency graph are a major part of the difference, not compiler speed alone. Rust `terrio 0.16.1` has **16.3x more first-party code** (632,262 vs 38,757 LOC) plus **372 locked crates** (including `arrow`/`parquet`, `tokio`/`reqwest`/`rustls`, `rayon`, `serde`, `zarrs`, and broader per-driver edge-case coverage, SQL engines, and cloud SDKs). Similarly, `terrio-js` WASM builds expose a wider multi-format JS API than `terrio-blood`'s 1.02 MiB core zero-import WASM module. Conversely, Cargo's fine-grained crate caching beats Blood on warm no-op rebuilds (0.21 s vs 2.15 s).

---

## Real Public Geospatial Dataset Benchmarks (25 Cases)

All datasets below are real public geospatial files (from `opengeos/datasets` and PDAL sample data) verified to open cleanly across the compared tools:

| Dataset | Source / Specs | Size |
| --- | --- | ---: |
| `srtm90.tif` | SRTM 90m DEM, `4269 x 2465`, `Int16`, `EPSG:4326`, 10.5M px, 3 overviews | 16.0 MB |
| `dem.tif` | Elevation DEM, `2880 x 1773`, `Float64`, `EPSG:3857`, 5.1M px, 2 overviews | 5.8 MB |
| `landsat.tif` | 4-band Landsat imagery, `2127 x 1564 x 4`, `UInt8`, `EPSG:3857`, 13.3M samples | 9.7 MB |
| `cog.tif` | Cloud-Optimized GeoTIFF, `343 x 206 x 4`, `Float64`, `EPSG:4326` | 597 KB |
| `UScounties.fgb` | US Counties FlatGeobuf, 3,221 MultiPolygons, `EPSG:4269` (NAD83) | 14.0 MB |
| `countries.geojson` | World Countries GeoJSON, 176 MultiPolygons, `EPSG:4326` | 678 KB |
| `ne_110m_admin_0_countries.shp` | Natural Earth 110m Shapefile, 177 MultiPolygons, 168 attribute fields | 177 KB |
| `TN_Counties.geojson` | Tennessee Counties GeoJSON, 95 MultiPolygons, `EPSG:4326` | 184 KB |
| `las_vegas_buildings.geojson` | Las Vegas Building Footprints GeoJSON, 540 Polygons, `EPSG:4326` | 260 KB |
| `autzen_trim.las` | PDAL Autzen Stadium LiDAR, 110,000 points, LAS 1.2 format 3, `EPSG:2994` | 3.6 MB |

### Real Rasters (11 Cases)

| Benchmark | `terrio-blood` (1 CPU) | Rust `terrio` (1 CPU) | Rust `terrio` (all CPUs) | `GDAL 3.13.3` (1 CPU) | `GDAL 3.13.3` (all CPUs) | vs Rust (1c / all) | vs GDAL (1c / all) | Validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| SRTM 90m info (4269x2465 I16, 16 MB) | 9.7 ms | 9.4 ms | 12.9 ms | 38.3 ms | 35.3 ms | 0.96x / **1.33x** | **3.93x** / **3.62x** | pass |
| SRTM 90m full band stats (10.5M px) | 119.3 ms | 136.8 ms | 105.2 ms | 109.5 ms | 71.1 ms | **1.15x** / 0.88x | 0.92x / 0.60x | pass |
| SRTM 90m -> COG DEFLATE (4269x2465) | 290.4 ms | 465.1 ms | 66.9 ms | 379.9 ms | 115.7 ms | **1.60x** / 0.23x | **1.31x** / 0.40x | pass (4269x2465) |
| SRTM 90m -> COG ZSTD (4269x2465) | 265.9 ms | 287.6 ms | 65.0 ms | 434.6 ms | 119.3 ms | **1.08x** / 0.24x | **1.63x** / 0.45x | pass (4269x2465) |
| SRTM 90m bbox clip (1 deg x 1 deg) | 48.4 ms | 35.3 ms | 33.2 ms | 46.4 ms | 35.6 ms | 0.73x / 0.69x | 0.96x / 0.73x | pass (1238x1238) |
| SRTM 90m warp -> EPSG:3857 (1024x1024 bilinear) | 205.9 ms | 111.2 ms | 24.4 ms | 98.4 ms | 101.2 ms | 0.54x / 0.12x | 0.48x / 0.49x | pass (1024x1024) |
| DEM hillshade (2880x1773 F64 EPSG:3857) | 280.0 ms | 85.1 ms | 45.4 ms | 108.1 ms | 136.3 ms | 0.30x / 0.16x | 0.39x / 0.49x | pass (2880x1773) |
| DEM slope (2880x1773 F64 EPSG:3857) | 280.5 ms | 106.6 ms | 60.9 ms | 113.4 ms | 138.6 ms | 0.38x / 0.22x | 0.40x / 0.49x | pass (2880x1773) |
| Landsat 4-band stats (2127x1564x4 U8, 10 MB) | 107.9 ms | 130.5 ms | 114.3 ms | 82.1 ms | 76.9 ms | **1.21x** / **1.06x** | 0.76x / 0.71x | pass |
| Landsat 4-band -> COG DEFLATE (2127x1564x4) | 246.3 ms | 365.1 ms | 48.4 ms | 308.6 ms | 107.1 ms | **1.48x** / 0.20x | **1.25x** / 0.43x | pass (2127x1564) |
| Real COG validation (`cog.tif`, 343x206x4) | 1.9 ms | 5.9 ms | 7.4 ms | 28.8 ms | 31.8 ms | **3.03x** / **3.80x** | **14.82x** / **16.40x** | pass |

*Notes:* GDAL COG commands pass `-co OVERVIEWS=NONE` to match the base-resolution tiled COG written by `terrio-blood` and Rust `terrio` (without generating overview pyramids). For `cog.tif`, GDAL runs `gdalinfo` because GDAL's standalone `validate_cloud_optimized_geotiff.py` is a Python script rather than a native C++ subcommand.

### Real Vectors (10 Cases)

| Benchmark | `terrio-blood` (1 CPU) | Rust `terrio` (1 CPU) | Rust `terrio` (all CPUs) | `GDAL 3.13.3` (1 CPU) | `GDAL 3.13.3` (all CPUs) | vs Rust (1c / all) | vs GDAL (1c / all) | Validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| US Counties info (`UScounties.fgb`, 3,221 feat, 14 MB) | 24.5 ms | 42.1 ms | 39.9 ms | 29.4 ms | 26.2 ms | **1.72x** / **1.63x** | **1.20x** / **1.07x** | pass (3221 features) |
| US Counties FlatGeobuf -> GeoPackage (3,221 feat) | 81.1 ms | 67.4 ms | 52.6 ms | 65.4 ms | 64.9 ms | 0.83x / 0.65x | 0.81x / 0.80x | pass (3221 features) |
| US Counties FlatGeobuf -> Shapefile (3,221 feat) | 49.5 ms | 80.9 ms | 82.4 ms | 60.4 ms | 61.5 ms | **1.63x** / **1.66x** | **1.22x** / **1.24x** | pass (3221 features) |
| US Counties reproject NAD83 -> EPSG:3857 (`.fgb`) | 128.9 ms | 193.6 ms | 113.5 ms | 340.0 ms | 335.1 ms | **1.50x** / 0.88x | **2.64x** / **2.60x** | pass (3221 features) |
| World Countries GeoJSON -> Shapefile (176 feat) | 10.4 ms | 28.2 ms | 25.4 ms | 49.3 ms | 50.4 ms | **2.72x** / **2.44x** | **4.74x** / **4.85x** | pass (176 features) |
| World Countries GeoJSON -> FlatGeobuf (176 feat) | 9.3 ms | 20.1 ms | 20.6 ms | 46.4 ms | 49.2 ms | **2.17x** / **2.22x** | **5.00x** / **5.31x** | pass (176 features) |
| Natural Earth 110m SHP (168 fields) -> GeoPackage | 33.0 ms | 18.4 ms | 25.1 ms | 43.6 ms | 45.3 ms | 0.56x / 0.76x | **1.32x** / **1.37x** | pass (177 features) |
| TN Counties rasterize (95 counties -> 512x512 TIF) | 25.4 ms | 22.2 ms | 27.5 ms | 33.8 ms | 34.6 ms | 0.87x / **1.08x** | **1.33x** / **1.36x** | pass (512x512) |
| TN Counties dissolve (95 counties -> state) | 38.8 ms | 9.8 ms | 16.1 ms | 74.6 ms | 75.2 ms | 0.25x / 0.42x | **1.92x** / **1.94x** | pass (1 features) |
| Las Vegas buildings buffer (540 polygons) | 8.6 ms | 25.3 ms | 18.2 ms | 107.3 ms | 113.6 ms | **2.95x** / **2.13x** | **12.53x** / **13.27x** | pass (540 features) |

### Real Point Cloud (4 Cases, PDAL Autzen LiDAR)

GDAL 3.13.3 does not include native LAS/LAZ/COPC point cloud drivers (point cloud workflows in the C++ ecosystem use PDAL), so these cases compare `terrio-blood` directly against Rust `terrio 0.16.1`:

| Benchmark | `terrio-blood` (1 CPU) | Rust `terrio` (1 CPU) | Rust `terrio` (all CPUs) | vs Rust (1c / all) | Validation |
| --- | ---: | ---: | ---: | ---: | --- |
| PDAL Autzen LiDAR info (110,000 pts, LAS 1.2 fmt 3) | 4.0 ms | 26.6 ms | 33.5 ms | **6.58x** / **8.28x** | pass (110000 pts) |
| PDAL Autzen LAS -> LAZ compression (110,000 pts) | 38.6 ms | 68.7 ms | 75.5 ms | **1.78x** / **1.95x** | pass (110000 pts)* |
| PDAL Autzen LAS -> COPC (`.copc.laz`, 110,000 pts) | 34.8 ms | 112.2 ms | 116.9 ms | **3.23x** / **3.36x** | pass (110000 pts)* |
| PDAL Autzen LiDAR -> DEM grid (mean, 5 ft, 110k pts) | 9.2 ms | 53.5 ms | 63.2 ms | **5.80x** / **6.85x** | pass (236x113) |

*\*Note on LAZ/COPC validation:* Both tools produce valid LAS/LAZ headers matching 110,000 points and round-trip their own compressed LAZ streams cleanly, but cross-tool LASzip bitstream decompression between `terrio-blood` and Rust `terrio` is an open compatibility item (see [Conformance & Known Interoperability Differences](#conformance-known-interoperability-differences)). Uncompressed LAS 1.2 and PLY interoperate 100% identically in both directions.

---

## Controlled Synthetic Workload Benchmarks (18 Cases)

### Startup, Raster & DEM Processing (7 Cases)

| Benchmark | `terrio-blood` (1 CPU) | Rust `terrio` (1 CPU) | Rust `terrio` (all CPUs) | `GDAL 3.13.3` (1 CPU) | `GDAL 3.13.3` (all CPUs) | vs Rust (1c / all) | vs GDAL (1c / all) | Validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CLI cold startup (`--help`) | 1.4 ms | 6.6 ms | 8.2 ms | 19.3 ms | 18.8 ms | **4.67x** / **5.78x** | **13.59x** / **13.23x** | pass |
| Mosaic 4x 512x512 tiles -> 1024x1024 GeoTIFF | 56.0 ms | 24.2 ms | 32.7 ms | 56.5 ms | 49.7 ms | 0.43x / 0.58x | **1.01x** / 0.89x | pass (1024x1024) |
| Band math calc `A * 2.0 + 10.0` (1024x1024 F32) | 64.9 ms | 22.6 ms | 32.3 ms | 65.0 ms | 67.2 ms | 0.35x / 0.50x | **1.00x** / **1.03x** | pass (1024x1024) |
| DEM contours (interval=100, 256x256 -> FlatGeobuf) | 14.6 ms | 16.9 ms | 27.8 ms | 38.6 ms | 35.8 ms | **1.16x** / **1.90x** | **2.65x** / **2.45x** | 88 vs 82 lines* |
| Proximity 2D EDT (512x512) | 14.2 ms | 17.6 ms | 27.2 ms | 45.7 ms | 43.9 ms | **1.24x** / **1.91x** | **3.21x** / **3.09x** | pass (512x512) |
| Viewshed line-of-sight (256x256) | 28.7 ms | 9.1 ms | 11.9 ms | 37.9 ms | 43.0 ms | 0.32x / 0.41x | **1.32x** / **1.50x** | pass (256x256) |
| Polygonize 256x256 classified raster -> FlatGeobuf | 5.4 ms | 7.9 ms | 14.8 ms | 36.7 ms | 36.4 ms | **1.45x** / **2.74x** | **6.78x** / **6.73x** | pass (256 features) |

*\*Note on contour line count:* `terrio-blood`'s marching-squares contour tracer emits 88 polyline features vs 82 in Rust `terrio` on the same 256x256 surface due to saddle-point disambiguation and open-chain stitching differences.

### Vector Format Conversions (10,000 Polygons, 5 Cases)

| Benchmark | `terrio-blood` (1 CPU) | Rust `terrio` (1 CPU) | Rust `terrio` (all CPUs) | `GDAL 3.13.3` (1 CPU) | `GDAL 3.13.3` (all CPUs) | vs Rust (1c / all) | vs GDAL (1c / all) | Validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| GeoJSON -> Shapefile (`.shp`, 10,000 polygons) | 36.5 ms | 77.4 ms | 48.2 ms | 107.1 ms | 109.5 ms | **2.12x** / **1.32x** | **2.94x** / **3.00x** | pass (10000 features) |
| GeoJSON -> FlatGeobuf (`.fgb`, 10,000 polygons) | 34.6 ms | 63.3 ms | 48.1 ms | 111.2 ms | 110.0 ms | **1.83x** / **1.39x** | **3.22x** / **3.18x** | pass (10000 features) |
| GeoJSON -> GeoParquet (`.parquet`, 10,000 polygons) | 42.9 ms | 72.2 ms | 42.9 ms | n/a* | n/a* | **1.68x** / **1.00x** | n/a | pass (10000 features) |
| GeoJSON -> GeoPackage (`.gpkg`, 10,000 polygons) | 81.5 ms | 57.6 ms | 38.2 ms | 124.2 ms | 122.1 ms | 0.71x / 0.47x | **1.52x** / **1.50x** | pass (10000 features) |
| GeoPackage -> GeoJSON (10,000 polygons) | 23.7 ms | 35.8 ms | 24.1 ms | 112.5 ms | 113.2 ms | **1.51x** / **1.02x** | **4.75x** / **4.78x** | pass (10000 features) |

*\*Note:* The conda-forge `GDAL 3.13.3` environment tested here was built without the optional Arrow/Parquet plugin driver. Note also that Rust `terrio`'s GeoParquet writer populates a GeoParquet 1.1 covering `bbox` struct column and its FlatGeobuf writer builds a packed Hilbert R-tree spatial index, so per-format work differs slightly.

### Vector Spatial Ops, Point Clouds & Multidimensional (6 Cases)

| Benchmark | `terrio-blood` (1 CPU) | Rust `terrio` (1 CPU) | Rust `terrio` (all CPUs) | `GDAL 3.13.3` (1 CPU) | `GDAL 3.13.3` (all CPUs) | vs Rust (1c / all) | vs GDAL (1c / all) | Validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Reproject 10,000 polygons (EPSG:4326 -> 3857) | 25.0 ms | 39.0 ms | 36.5 ms | 63.1 ms | 64.8 ms | **1.56x** / **1.46x** | **2.52x** / **2.59x** | pass (10000 features) |
| Overlay intersection (64 x 64 polygons) | 3.4 ms | 7.5 ms | 12.7 ms | n/a | n/a | **2.23x** / **3.76x** | n/a | pass (225 features) |
| Overlay difference (64 x 64 polygons) | 31.8 ms | 7.2 ms | 13.4 ms | n/a | n/a | 0.22x / 0.42x | n/a | pass (64 features) |
| LAS 1.2 -> PLY conversion (50,000 points) | 14.1 ms | 40.4 ms | 46.9 ms | n/a | n/a | **2.86x** / **3.32x** | n/a | pass (50000 pts) |
| Zarr v3 metadata info (256x256 F32) | 2.7 ms | 6.3 ms | 11.6 ms | 22.0 ms | 21.4 ms | **2.34x** / **4.30x** | **8.17x** / **7.98x** | pass |
| NetCDF-3 -> Zarr conversion (256x256 F32) | 3.2 ms | 7.6 ms | 10.5 ms | 33.0 ms | 30.4 ms | **2.34x** / **3.26x** | **10.20x** / **9.39x** | pass |

---

## Built-In Microbenchmarks (`terrio bench`)

Measured with the same `--release` `terrio-blood` binary on the Intel Xeon w7-3445 host (in-process loops, no CLI startup overhead):

| Workload | Items | Elapsed | Throughput |
| --- | ---: | ---: | ---: |
| `crs 4326->3857` | 100,000 pts | 10.20 ms | 9.80M pts/s |
| `crs 4326->32610 (UTM)` | 100,000 pts | 12.16 ms | 8.22M pts/s |
| `geotiff cog 256x256 f32` (DEFLATE write + read + stats) | 65,536 px | 1.81 ms | 36.02M px/s |
| `geojson+wkb polygons` (round-trip) | 1,000 features | 1.68 ms | 591.9k feat/s |
| `las 1.2 round-trip` (write + read) | 10,000 pts | 0.31 ms | 31.34M pts/s |

---

## Conformance & Known Interoperability Differences

### Verified Three-Way Interoperability

- **GeoTIFF & COG (`terrio-blood` <-> Rust `terrio 0.16.1` <-> `GDAL 3.13.3`):** Real SRTM 90m (`4269x2465`), 4-band Landsat (`2127x1564`), DEM (`2880x1773`), and synthetic rasters written by `terrio-blood` (DEFLATE, ZSTD, hillshade, slope, warp, clip, mosaic, calc, proximity, viewshed, rasterize) open cleanly in both Rust `terrio info` and GDAL `gdalinfo` with matching pixel dimensions, band counts, CRS, and geographic extents.
- **Vector formats (`terrio-blood` <-> Rust `terrio 0.16.1` <-> `GDAL 3.13.3`):** Shapefile (`.shp`), FlatGeobuf (`.fgb`), GeoPackage (`.gpkg`), GeoJSON (`.geojson`), KML (`.kml`), and GML (`.gml`) outputs from `terrio-blood` read back with identical feature counts and spatial extents in both Rust `terrio info` and GDAL `ogrinfo` (tested on US Counties 3,221 features, World Countries 176 features, Natural Earth 177 features with 168 fields, and 10,000-polygon synthetic sets).
- **GeoParquet (`terrio-blood` -> Rust `terrio 0.16.1`):** 10,000-polygon GeoParquet files written by `terrio-blood` read back cleanly in Rust `terrio info` with matching feature counts, geometry types, and CRS.
- **Point clouds (`terrio-blood` <-> Rust `terrio 0.16.1`):** Uncompressed LAS 1.2 (`autzen_trim.las`, 110,000 points) and binary PLY outputs round-trip in both directions with identical point counts and 3D bounds (`[636001.76, 848935.2, 406.26]` to `[637179.22, 849497.9, 520.51]`).
- **Multidimensional (`terrio-blood` <-> Rust `terrio 0.16.1` <-> `GDAL 3.13.3`):** Zarr v3 stores created by `terrio-blood mdcreate` and standard NetCDF-3 classic files read and convert cleanly across all three tools.
- **MCP Server:** End-to-end JSON-RPC 2.0 `initialize` + `tools/call` (`terrio_info`) verified over stdio by `./scripts/benchmark_compare.sh`.

### Known Interoperability Differences (Transparently Documented)

Testing against real public datasets and strict cross-tool validation also surfaced four concrete compatibility edges that are worth knowing before adopting `terrio-blood` in mixed pipelines:

1. **HDF5 superblock v0 / NetCDF-4 interoperability:** `terrio-blood`'s pure-Blood HDF5 reader supports superblock versions 2 and 3. Legacy HDF5 superblock v0 files (such as `wind_global.nc` from `opengeos/datasets`) report `Unsupported { feature: HDF5 superblock version 0 (v2 and v3 supported) }`. In addition, NetCDF-4 files written by `terrio-blood mdconvert` and by GDAL 3.13.3 do not yet round-trip across tools cleanly; use **Zarr v3** or **NetCDF-3 classic** when exchanging multidimensional arrays with Rust `terrio` or GDAL.
2. **GeoParquet 1.1 nested `bbox` structs:** `terrio-blood`'s flat GeoParquet reader reads standard GeoParquet files (and its own output is readable by Rust `terrio`), but rejects GeoParquet 1.1 files written with a nested `bbox` struct column (which Rust `terrio` writes by default).
3. **Cross-tool LASzip bitstream alignment:** `terrio-blood` and Rust `terrio` each round-trip their own `.laz` / `.copc.laz` streams cleanly, but cross-decompressing a `.laz` file written by one tool in the other currently hits arithmetic-coder / point-delta mismatches on LAS 1.2 format 3 streams. Use uncompressed `.las` or `.ply` for cross-tool point cloud exchange until LASzip cross-conformance is aligned.
4. **Strict RFC 7946 GeoJSON CRS enforcement:** `terrio-blood` refuses to write projected coordinates (such as `EPSG:32617` UTM contours or polygonized polygons) to `.geojson` unless reprojected to WGS 84 (`EPSG:4326`), whereas Rust `terrio` and GDAL allow non-WGS84 GeoJSON. Target `.fgb`, `.gpkg`, or `.shp` for projected vector outputs.

---

## Reproduce Locally

### Quick conformance & 2,000-polygon check

```sh
./scripts/benchmark_compare.sh
```

### Full 43-case three-way suite (real datasets + synthetic + GDAL)

```sh
# 1. Build release terrio-blood CLI and zero-import WASM
blood build terrio_cli.main --release -o /tmp/terrio-blood
blood build terrio_wasm --release --target wasm32-unknown-unknown --emit cdylib -o /tmp/terrio.wasm

# 2. Download public real-world datasets (optional; omit --real-data to run the 18 synthetic cases only)
mkdir -p /tmp/real_data
for f in srtm90.tif dem.tif landsat.tif cog.tif UScounties.fgb countries.geojson TN_Counties.geojson las_vegas_buildings.geojson; do
  curl -fsSL "https://github.com/opengeos/datasets/releases/download/raster/$f" -o "/tmp/real_data/$f" 2>/dev/null \
    || curl -fsSL "https://github.com/opengeos/datasets/releases/download/vector/$f" -o "/tmp/real_data/$f"
done
curl -fsSL "https://github.com/PDAL/data/raw/master/autzen/autzen_trim.las" -o /tmp/real_data/autzen_trim.las

# 3. Run the three-way benchmark harness
python3 scripts/benchmark_vs_terrio.py \
  --tb-bin /tmp/terrio-blood \
  --wasm-bin /tmp/terrio.wasm \
  --rs-bin "$(command -v terrio)" \
  --gdal-bin-dir "$(dirname "$(command -v gdalinfo)")" \
  --real-data /tmp/real_data \
  --runs 5 \
  --out-json docs/benchmark-results.json
```
