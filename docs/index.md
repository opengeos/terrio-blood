# terrio-blood

**terrio-blood** is a pure-[Blood](https://github.com/anomalyco/blood) (`v0.0.28`) port of [terrio](https://github.com/opengeos/terrio): geospatial raster, vector, point cloud, multidimensional, and hyperspectral I/O and processing with zero C dependencies, targeting native binaries and zero-import browser WebAssembly.

## Highlights

- **Coordinate Reference Systems**: powered by [opengeos/terrio-crs-blood](https://github.com/opengeos/terrio-crs-blood) ([crs-blood.terrio.dev](https://crs-blood.terrio.dev)) with 41 `+proj=` methods, 13,922 embedded EPSG/ESRI/IAU 2015 CRSs, WKT1/WKT2/PROJJSON/GeoKeys, and NTv2/GeoTIFF shift grids.
- **Raster Processing, Drivers & Streaming**: Classic TIFF, BigTIFF, and COG (DEFLATE, LZW, ZSTD, PackBits, JPEG, WebP, ColorMap, RAT/histograms, tile-by-tile streaming), 14 additional pure-Blood raster drivers (PNG, JPEG, WebP, JP2, AAIGrid, SRTM HGT, DTED, ENVI, EHdr, HFA, SAGA, PCRaster, XYZ, VRT), plus DEM terrain analysis, band math (`calc`), rasterize/polygonize/footprint, viewshed, exact 2D proximity, pansharpening, and XYZ/TMS tiling.
- **Vector Parity, Overlay & GeoPackage Maintenance**: 19 vector formats (GeoJSON, GeoParquet, FlatGeobuf with R-tree pushdown, GeoPackage, Shapefile, KML, GML, CSV, GPX, TopoJSON, EsriJSON, EsriPBF, OSM XML/PBF, MapInfo, CityJSON, CityGML, DXF, XLSX), 3D Z/M/ZM and curved geometries, exact planar boolean overlay (`clip`, `intersection`, `union`, `difference`, `dissolve`), spatial join, linear referencing, in-place GeoPackage maintenance, and WFS 2.0 / OGC API Features clients.
- **Point Clouds**: LAS 1.2 to 1.4 (formats 0 to 10 with GPS time, RGB, NIR, extra bytes), LASzip 1.2 and 1.4 layered selective channel decompression, COPC `.copc.laz` writer and octree spatial queries, PLY, E57, EPT, VPC, 3D KD-tree, voxel thinning, and DEM gridding.
- **Multidimensional & Hyperspectral**: general N-D named-dimension arrays (slicing, transposition, N-D mosaicking), Zarr v2/v3 with `sharding_indexed` (CRC32C) and `blosc`/`lz4`/`bz2`/`bitround` codecs, NetCDF-3/4, HDF5, HDF4, WMO GRIB2, and hyperspectral ENVI cubes (wavelengths, profiles, RGB, NDVI/NDWI/NBR/NDRE).
- **Cloud VFS, Chained VSI, MCP, Web UI & Bindings**: authenticated S3 (SigV4), GCS (OAuth2 Bearer), and Azure (SAS/SharedKey) VFS with remote listing, chained `/vsizip/`, `/vsitar/`, `/vsigzip/`, `/vsicurl/` archives, 14-tool MCP server (`terrio mcp`), interactive web inspector (`terrio ui`), zero-import browser WebAssembly ([Live Playground](https://blood.terrio.dev/playground/)), and C / Python / npm bindings (`bindings/`).

## Quick Example

```sh
blood check
blood lint
blood test

blood run terrio_cli.main -- info sample.tif
blood run terrio_cli.main -- dem hillshade dem.tif hillshade.tif
blood run terrio_cli.main -- overlay intersection a.geojson b.geojson out.gpkg
blood run terrio_cli.main -- pc-grid scan.copc.laz dem.tif --resolution 1.0 --stat idw
blood run terrio_cli.main -- mdconvert era5.nc4 era5.zarr --codec sharded
blood run terrio_cli.main -- hsexport scene.bsq ndvi.tif --mode ndvi
blood run terrio_cli.main -- vsi ls /vsizip//vsicurl/https://example.org/bundle.zip
blood run terrio_cli.main -- mcp
blood run terrio_cli.main -- ui --port 8765
```

## Documentation

- [Installation](installation.md): install Blood (`v0.0.28`), build the CLI, WebAssembly, and C/Python/npm bindings.
- [Command Line (CLI)](cli.md): complete CLI, VSI, MCP server, and UI reference.
- [Formats & Drivers](formats.md): all 47 supported raster, vector, point cloud, multidimensional, hyperspectral, and catalog formats.
- [WebAssembly](wasm.md): zero-import browser WebAssembly API, C/Python/npm bindings, and [Live Playground](https://blood.terrio.dev/playground/).
- [Benchmarks & Conformance](benchmarks.md): side-by-side timings, binary sizes, and cross-verification against Rust `terrio`.
- [Architecture](architecture.md): workspace layout and Blood capability boundaries.
- [Roadmap](roadmap.md): completed porting milestones from `terrio` (Phases 0 through 11).
