# terrio-blood

A pure-[Blood](https://github.com/anomalyco/blood) (`v0.0.28`) port of [terrio](https://github.com/opengeos/terrio): geospatial raster, vector, point cloud, multidimensional, and hyperspectral I/O and processing with zero C dependencies and zero-import browser WebAssembly builds.

Documentation: **[https://blood.terrio.dev](https://blood.terrio.dev)** | Live Playground: **[https://blood.terrio.dev/playground/](https://blood.terrio.dev/playground/)**

## Capabilities

- **47 Geospatial Formats**: 17 raster formats, 19 vector formats, 6 point cloud formats, and 5 multidimensional/scientific formats, all implemented in pure Blood with zero native C libraries.
- **Coordinate Reference Systems**: powered by [opengeos/terrio-crs-blood](https://github.com/opengeos/terrio-crs-blood) (41 `+proj=` methods, 13,922 embedded EPSG / ESRI / IAU 2015 CRSs, WKT1/WKT2/PROJJSON/GeoKeys, and NTv2/GeoTIFF shift grids).
- **Raster Processing, Drivers & Streaming**:
  - Classic TIFF, BigTIFF, and Cloud-Optimized GeoTIFF (COG) with Uncompressed, DEFLATE, LZW, ZSTD, PackBits, JPEG, and WebP codecs, predictors 1/2/3, ColorMap palettes, RAT/histograms, overview pyramids, internal masks, and tile-by-tile streaming (`--streaming`).
  - 14 additional pure-Blood raster drivers: PNG, JPEG, WebP, JPEG2000 (JP2 + GeoJP2), AAIGrid, SRTM HGT, DTED, ENVI, EHdr, HFA (`.img`), SAGA, PCRaster CSF 2.0, XYZ, and VRT XML with world-file support.
  - Terrain & analysis suite: `dem` (hillshade, slope, aspect, TRI, TPI, roughness, color-relief, contours), `calc` (band math expressions), `rasterize`, `polygonize`, `footprint`, `pixel-info`, `compare`, `fill-nodata`, `sieve`, `proximity` (exact 2D EDT), `viewshed`, `pansharpen` (Brovey), `enhance`, `raster-tile` (XYZ/TMS), `raster-retile`, and `tile-index`.
- **Vector Drivers, Geometry Overlay & GeoPackage Maintenance**:
  - 19 vector formats: GeoJSON/GeoJSONSeq, GeoParquet v1.1.0, FlatGeobuf v3 (with R-tree spatial pushdown), OGC GeoPackage (`.gpkg` via `bsqlite`), ESRI Shapefile, KML 2.2, GML 3.2, CSV, GPX, TopoJSON, EsriJSON, EsriPBF, OSM XML, OSM PBF, MapInfo MIF/MID, CityJSON, CityGML, DXF/CAD, and XLSX.
  - 3D Z/M/ZM coordinates, circular arc stroking, ISO WKT/WKB curved geometry codecs, exact planar boolean polygon overlay (`clip`, `intersection`, `union`, `difference`, `dissolve`), `spatial-join`, `singlepart`, `vertices`, `lineref`, in-place GeoPackage maintenance (`gpkg-validate`, `gpkg-tables`, `gpkg-repack`, `gpkg-edit`), and live `wfs` / `ogc-api` clients.
- **Point Clouds (LAS/LAZ/COPC/PLY/E57/EPT/VPC)**:
  - LAS 1.2 to 1.4 formats 0 through 10 (GPS time, RGB, NIR, extra bytes), LASzip 1.2 (`Point10` v2, `GPSTime11`, `RGB12`, `Byte`) and LASzip 1.4 layered selective channel decompression, COPC `.copc.laz` writer and octree bbox queries.
  - PLY (ASCII & binary LE), ASTM E2807 E57, EPT JSON, VPC JSON, balanced 3D KD-tree, filtering/voxel thinning, DEM gridding, and CLI (`pc-info`, `pc-convert`, `pc-filter`, `pc-grid`, `pc-query`).
- **Multidimensional & Hyperspectral**:
  - General N-D (`>2D`) named-dimension arrays with hyperslab slicing, axis transposition, and N-D mosaicking.
  - Zarr v2/v3 with `sharding_indexed` (CRC32C index footer) plus `zstd`, `zlib`, `gzip`, `blosc`, `lz4`, `bz2`, and `bitround` codecs.
  - Pure-Blood NetCDF-3/4, HDF5 (Superblock v2/v3, Shuffle+Deflate), HDF4 (DD/DDH SDS), and WMO GRIB2 (Sections 0 to 8).
  - Hyperspectral ENVI cubes (`hsinfo`, `hsextract`, `hsexport`: wavelengths, FWHM, bad-band lists, spectral profiles, RGB composites, NDVI/NDWI/NBR/NDRE).
- **Cloud VFS, Chained Virtual Archives, MCP, UI & Bindings**:
  - Authenticated cloud VFS (AWS SigV4, GCS OAuth2 Bearer, Azure SAS & SharedKey), S3/GCS/Azure remote listing, and chained `/vsizip/`, `/vsitar/`, `/vsigzip/`, `/vsicurl/` virtual archives (`terrio vsi`).
  - Dataset file management (`identify`, `check`, `dataset-files`, `dataset-copy`, `dataset-rename`, `dataset-delete`), 14-tool MCP stdio server (`terrio mcp`), interactive web inspector (`terrio ui`), zero-import browser WebAssembly (`wasm/`), and C / Python / npm bindings (`bindings/`).

## Workspace Layout

- `crates/terrio`: core pure-Blood geospatial library (all codecs, algorithms, and archive unwrapping; zero host imports).
- `crates/terrio_cli`: native CLI binary (`terrio`), SQLite GeoPackage/MBTiles (`bsqlite`), HTTP/TLS cloud VFS, MCP server, and web UI.
- `wasm/`: zero-import `wasm32-unknown-unknown` cdylib target (`terrio_wasm`, `~1.0 MiB`, `imports=0`).
- `bindings/`: C header (`bindings/c/terrio.h`), Python `ctypes`/CLI package (`bindings/python/`), and npm ESM/TypeScript WASM wrapper (`bindings/npm/`).
- `web/`: zero-dependency browser JS wrapper and live playground.
- `docs/`: Zensical documentation site deployed to `https://blood.terrio.dev`.

## Quick Start

```sh
blood check
blood lint
blood test

# Build native CLI and zero-import WebAssembly
blood build terrio_cli.main -o terrio
blood build terrio_wasm --target wasm32-unknown-unknown --emit cdylib -o terrio.wasm

# Run CLI examples
./terrio --help
./terrio formats
./terrio dem hillshade dem.tif hillshade.tif
./terrio overlay intersection parcels.gpkg flood.geojson clipped.fgb
./terrio pc-grid scan.copc.laz surface.tif --resolution 1.0 --stat idw
./terrio mdconvert climate.nc4 climate.zarr --codec sharded
./terrio vsi ls /vsizip//vsicurl/https://example.org/bundle.zip
./terrio ui --port 8765
./terrio mcp
```

## Benchmarks

Three-way benchmarks comparing `terrio-blood` against Rust `terrio 0.16.1` and `GDAL 3.13.3` across compile/build times, binary/WASM footprint, 25 real public geospatial datasets (SRTM 90m, Landsat, US Counties, Natural Earth, PDAL Autzen LiDAR), and 18 controlled synthetic workloads are published in [docs/benchmarks.md](docs/benchmarks.md) (raw JSON in [docs/benchmark-results.json](docs/benchmark-results.json), reproducible via `scripts/benchmark_vs_terrio.py`).

## Roadmap

All planned milestones (Phases 0 through 11) are implemented. See [ROADMAP.md](ROADMAP.md) for the complete checklist.

## License

MIT (see [LICENSE](LICENSE) and [NOTICE](NOTICE)).
