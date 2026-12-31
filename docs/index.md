# terrio-blood

**terrio-blood** is a pure-[Blood](https://github.com/anomalyco/blood) (`v0.0.28`) port of [terrio](https://github.com/opengeos/terrio): geospatial raster, vector, point cloud, and multidimensional I/O with zero C dependencies, targeting native binaries and zero-import browser WebAssembly.

## Highlights

- **Coordinate Reference Systems**: powered by [opengeos/terrio-crs-blood](https://github.com/opengeos/terrio-crs-blood) ([crs-blood.terrio.dev](https://crs-blood.terrio.dev)) with 41 `+proj=` methods, 13,922 embedded EPSG/ESRI/IAU 2015 CRSs, WKT1/WKT2/PROJJSON/GeoKeys, and NTv2/GeoTIFF shift grids.
- **Raster Core (GeoTIFF & COG)**: pure-Blood Classic TIFF and BigTIFF reader/writer supporting stripped and tiled layouts, Uncompressed, DEFLATE, LZW, ZSTD, and PackBits compression, predictors 1/2/3, GeoKeys, COG validation, clipping, resampling, and CRS warping.
- **Vector Drivers & Geometry Ops**: OGC WKT and ISO/EWKB WKB codecs, GeoJSON and GeoJSONSeq, ESRI Shapefile (`.shp`/`.shx`/`.dbf`/`.prj`), geospatial CSV, plus planar area, length, centroid, Ramer-Douglas-Peucker simplify, validity checks, spatial clipping, attribute filtering, and reprojection.
- **Point Clouds, Zarr & STAC**: LAS 1.2-1.4 header/VLR CRS/point reader and writer, Zarr v2/v3 metadata and ZSTD/zlib chunk I/O, and STAC 1.0/1.1 Item/ItemCollection inspection.
- **Zero-Import Browser WebAssembly**: `wasm/` compiles to a `1.1 MiB` (`532 KiB` gzipped) `wasm32-unknown-unknown` module with zero host imports.

## Quick Example

```sh
blood check
blood lint
blood test

blood run terrio_cli.main -- info sample.tif
blood run terrio_cli.main -- warp sample.tif out_3857.tif --to EPSG:3857 --cog
blood run terrio_cli.main -- convert parcel.geojson parcel.shp
blood run terrio_cli.main -- bench
```

## Documentation

- [Installation](installation.md): install Blood (`v0.0.28`), build the CLI, and build WebAssembly.
- [Command Line (CLI)](cli.md): complete CLI command reference and examples.
- [Formats & Drivers](formats.md): supported raster, vector, point cloud, Zarr, and STAC formats.
- [WebAssembly](wasm.md): zero-import browser WebAssembly API and interactive playground.
- [Architecture](architecture.md): workspace layout and Blood capability boundaries.
- [Roadmap](roadmap.md): phased porting milestones from `terrio`.
