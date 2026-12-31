# Architecture

`terrio-blood` is structured as a multi-member Blood workspace (`workspace.blood`) mirroring the modular architecture of [opengeos/terrio](https://github.com/opengeos/terrio), with a strict separation between pure algorithms/codecs (`crates/terrio`, zero WASM imports) and host-side capabilities (`crates/terrio_cli`).

## Workspace Layout

```text
terrio-blood/
├── workspace.blood                        # Members: crates/terrio, crates/terrio_cli, wasm
├── crates/
│   ├── terrio/                            # Pure-Blood core library (zero WASM imports)
│   │   ├── package.blood
│   │   └── src/
│   │       ├── error.blood                # TerrioError enum
│   │       ├── types.blood                # Bounds2, GeoTransform, PixelType, FormatId (47 formats)
│   │       ├── crs.blood                  # terrio_crs integration (parse, transform, validate)
│   │       ├── format.blood               # Magic-byte & extension detection + Fs probe
│   │       ├── raster.blood               # RasterBand, Window, RasterDataset
│   │       ├── geotiff.blood              # Classic TIFF / BigTIFF / COG (DEFLATE/LZW/ZSTD/JPEG/WebP, ColorMap, RAT)
│   │       ├── jpeg_enc.blood             # Pure-Blood Baseline JPEG encoder
│   │       ├── raster_ops.blood           # Band stats, clip, resample, warp, mosaic
│   │       ├── dem.blood                  # Hillshade, slope, aspect, TRI, TPI, roughness, color-relief, contours
│   │       ├── calc.blood                 # Band math expression lexer, parser, AST evaluator
│   │       ├── raster_analysis.blood      # Rasterize, polygonize, footprint, proximity, viewshed, pansharpen, tiling
│   │       ├── raster_drivers.blood       # PNG, JPEG, WebP, JP2, AAIGrid, HGT, DTED, ENVI, EHdr, HFA, SAGA, PCRaster, XYZ, VRT
│   │       ├── raster_stream.blood        # Tile-by-tile streaming GeoTIFF stats, clip, convert, warp
│   │       ├── vector.blood               # Geometry, Feature, VectorLayer, planar ops
│   │       ├── wkb_wkt.blood              # OGC WKT and ISO/EWKB WKB 2D codecs
│   │       ├── geom_3d_curve.blood        # 3D Z/M/ZM, curved geometries, arc stroking, VectorCursor pushdown
│   │       ├── vector_overlay.blood       # Planar arrangement boolean overlay, dissolve, spatial join, lineref
│   │       ├── geojson.blood              # GeoJSON and GeoJSONSeq reader & writer
│   │       ├── shapefile.blood            # ESRI Shapefile (.shp/.shx/.dbf/.prj)
│   │       ├── geoparquet.blood           # GeoParquet v1.1.0 reader & writer
│   │       ├── flatgeobuf.blood           # FlatGeobuf v3 reader & writer
│   │       ├── kml_gml.blood              # KML 2.2 and GML 3.2 readers & writers
│   │       ├── vector_drivers.blood       # GPX, TopoJSON, EsriJSON/PBF, OSM XML/PBF, MapInfo, CityJSON/GML, DXF, XLSX
│   │       ├── csv_geo.blood              # Geospatial CSV + unified vector I/O dispatch
│   │       ├── las.blood                  # LAS 1.2-1.4 formats 0..=10 reader & writer
│   │       ├── laz_copc.blood             # LASzip VLR, range coder, COPC info & hierarchy parser
│   │       ├── laszip_full.blood          # LASzip 1.2-1.4 Point10/14 layered codecs & COPC writer/bbox query
│   │       ├── pointcloud_ext.blood       # PLY, E57, EPT, VPC, 3D KD-tree, filtering/thinning, DEM gridding
│   │       ├── zarr.blood                 # Zarr v2/v3 metadata & 2D array I/O
│   │       ├── multidim.blood             # General N-D arrays, slicing, transpose, mosaic, Zarr v3 sharding & codecs
│   │       ├── netcdf.blood               # NetCDF-3 Classic and 64-bit Offset reader & writer
│   │       ├── hdf5_grib.blood            # NetCDF-4/HDF5, HDF4, and WMO GRIB2 readers & writers
│   │       ├── hyperspectral.blood        # ENVI hyperspectral cubes, profiles, RGB, narrowband indices
│   │       ├── stac.blood                 # STAC 1.0/1.1 Item & ItemCollection parser
│   │       ├── vsi_archive.blood          # Chained /vsizip/, /vsitar/, /vsigzip/, /vsicurl/ archive unwrapping
│   │       └── *_tests.blood              # Domain test suites (terrio, raster_analysis, raster_drivers, vector_overlay, pointcloud, multidim, vsi)
│   └── terrio_cli/                        # Native CLI binary & host integrations (`terrio_cli`)
│       ├── package.blood
│       └── src/
│           ├── main.blood                 # CLI dispatch & usage
│           ├── crs_cmd.blood              # `terrio crs`
│           ├── raster_cmd.blood           # `info`, `stats`, `convert`, `clip`, `warp`, `mosaic`, `cog`
│           ├── raster_analysis_cmd.blood  # `dem`, `calc`, `rasterize`, `polygonize`, `footprint`, `viewshed`, etc.
│           ├── vector_cmd.blood           # `reproject`, `filter`, `buffer`
│           ├── vector_ops_cmd.blood       # `overlay`, `dissolve`, `spatial-join`, `singlepart`, `vertices`, `lineref`, `wfs`, `ogc-api`
│           ├── gpkg_cmd.blood             # GeoPackage & MBTiles (`bsqlite`), `gpkg-validate/tables/repack/edit`
│           ├── pointcloud_cmd.blood       # `pc-info`, `pc-convert`, `pc-filter`, `pc-grid`, `pc-query`
│           ├── multidim_cmd.blood         # `md*` and `hs*` commands
│           ├── vfs.blood                  # Block-cached HTTP/S3/GCS/Azure VFS, SigV4/Bearer/SAS/SharedKey auth, `vfs_list`
│           ├── vsi_cmd.blood              # `terrio vsi ls|stat|cat|cp|rm`
│           ├── dataset_cmd.blood          # `identify`, `check`, `dataset-files/copy/rename/delete`
│           ├── extra_cmd.blood            # LAS/Zarr/NetCDF formatters & `terrio stac`
│           ├── mcp_cmd.blood              # 14-tool MCP 2024-11-05 stdio JSON-RPC server
│           ├── ui_cmd.blood               # Interactive web inspector (`terrio ui`)
│           ├── bench_cmd.blood            # `terrio bench` native benchmark suite
│           └── cli_tests.blood
├── wasm/                                  # Zero-import browser WebAssembly package (`terrio_wasm`)
├── bindings/                              # C header (`bindings/c/`), Python (`bindings/python/`), npm (`bindings/npm/`)
├── web/                                   # Zero-dependency JS wrapper & interactive HTML playground
└── docs/                                  # Zensical documentation site (`blood.terrio.dev`)
```

## Design Principles

- **Explicit capability boundaries**: filesystem I/O is isolated behind Blood's `needs { std.sys.Fs }` effect, HTTP behind `needs { http.Client }`, and timing behind `needs { std.sys.Clock }`, keeping format parsers pure and testable in-memory via `provide { std.sys.MemFs }` and `http.Client.Stub`.
- **Zero-import WebAssembly**: all pure format codecs and algorithms stay in `crates/terrio` while SQLite (`bsqlite`) and HTTP/TLS stay in `crates/terrio_cli`, so `wasm/` always compiles cleanly to `wasm32-unknown-unknown --emit cdylib` with 0 host imports.
- **Modular CRS engine**: coordinate reference system transforms live in [opengeos/terrio-crs-blood](https://github.com/opengeos/terrio-crs-blood) and are pinned via `package.lock`.
