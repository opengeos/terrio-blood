# terrio-blood

**terrio-blood** is a pure-[Blood](https://github.com/anomalyco/blood) (`v0.0.28`) port of [terrio](https://github.com/opengeos/terrio): geospatial raster, vector, point cloud, and multidimensional I/O with zero C dependencies, targeting native binaries and zero-import browser WebAssembly.

## Highlights

- **Coordinate Reference Systems**: powered by [opengeos/terrio-crs-blood](https://github.com/opengeos/terrio-crs-blood) ([crs-blood.terrio.dev](https://crs-blood.terrio.dev)) with 41 `+proj=` methods, 13,922 embedded EPSG/ESRI/IAU 2015 CRSs, WKT1/WKT2/PROJJSON/GeoKeys, and NTv2/GeoTIFF shift grids.
- **Raster Core (GeoTIFF & COG)**: pure-Blood Classic TIFF and BigTIFF reader/writer supporting stripped and tiled layouts, Uncompressed, DEFLATE, LZW, ZSTD, and PackBits compression, predictors 1/2/3, GeoKeys, overview pyramids, internal transparency masks, COG validation, clipping, resampling (`nearest`, `bilinear`, `cubic`, `average`), CRS warping, and mosaicking.
- **Vector Drivers & Geometry Ops**: OGC WKT and ISO/EWKB WKB codecs, GeoJSON/GeoJSONSeq, GeoParquet v1.1.0, FlatGeobuf v3, OGC GeoPackage (`.gpkg`), MBTiles (`.mbtiles`), ESRI Shapefile, KML 2.2, GML 3.2, and CSV, plus planar area, length, centroid, Ramer-Douglas-Peucker simplify, validity checks, true geometric clipping, planar buffer, attribute filtering, and reprojection.
- **Point Clouds, Multidimensional, VFS & STAC**: LAS 1.2-1.4, chunked Point10 LAZ, COPC octree info/hierarchy, multi-chunk 2D Zarr v2/v3 (`zstd`, `zlib`, `gzip`), NetCDF-3 Classic/64-bit Offset, LRU block-cached HTTP/S3/GCS/Azure VFS, and STAC info + live `/search`.
- **Zero-Import Browser WebAssembly & MCP Server**: `wasm/` compiles to a `~1.0 MiB` (`~505 KiB` gzipped) `wasm32-unknown-unknown` module with zero host imports ([Live Playground](https://blood.terrio.dev/playground/)), and `terrio mcp` provides a pure-Blood MCP stdio server for AI agents.

## Quick Example

```sh
blood check
blood lint
blood test

blood run terrio_cli.main -- info sample.tif
blood run terrio_cli.main -- warp sample.tif out_3857.tif --to EPSG:3857 --cog
blood run terrio_cli.main -- convert parcel.geojson parcel.gpkg
blood run terrio_cli.main -- buffer points.geojson zones.parquet --distance 0.1
blood run terrio_cli.main -- mcp
blood run terrio_cli.main -- bench
```

## Documentation

- [Installation](installation.md): install Blood (`v0.0.28`), build the CLI, and build WebAssembly.
- [Command Line (CLI)](cli.md): complete CLI and MCP server command reference.
- [Formats & Drivers](formats.md): supported raster, vector, point cloud, multidimensional, and catalog formats.
- [WebAssembly](wasm.md): zero-import browser WebAssembly API and [Live Playground](https://blood.terrio.dev/playground/).
- [Benchmarks & Conformance](benchmarks.md): side-by-side timings, binary sizes, and cross-verification against Rust `terrio`.
- [Architecture](architecture.md): workspace layout and Blood capability boundaries.
- [Roadmap](roadmap.md): completed porting milestones from `terrio`.
