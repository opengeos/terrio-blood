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

## Phase 6: Raster Processing & Analysis (Done)

- [x] DEM derivatives (`crates/terrio/src/dem.blood`): hillshade (standard, multidirectional, combined), slope, aspect, TRI, TPI, roughness, color-relief, and marching-squares contours
- [x] Band math expression engine (`crates/terrio/src/calc.blood`) and `terrio calc`
- [x] Rasterization, polygonization, valid-data footprint (with holes and convex hull), pixel sampling, raster comparison, IDW nodata fill, connected-component sieve, exact 2D Euclidean proximity, line-of-sight viewshed, Brovey pansharpening, radiometric enhancement, XYZ/TMS tiling, retiling, and tile index (`crates/terrio/src/raster_analysis.blood`)
- [x] CLI subcommands: `dem`, `calc`, `rasterize`, `polygonize`, `footprint`, `pixel-info`, `compare`, `fill-nodata`, `sieve`, `proximity`, `viewshed`, `pansharpen`, `enhance`, `raster-tile`, `raster-retile`, `tile-index`

## Phase 7: Additional Raster Drivers, Codecs & Streaming (Done)

- [x] 14 pure-Blood raster drivers (`crates/terrio/src/raster_drivers.blood`, `crates/terrio/src/jpeg_enc.blood`): PNG, JPEG, WebP, JPEG2000 (JP2 + GeoJP2), AAIGrid, SRTM HGT, DTED, ENVI, EHdr, HFA (`.img`), SAGA, PCRaster CSF 2.0, XYZ, and VRT XML with world-file support
- [x] GeoTIFF JPEG and WebP compression/decompression, ColorMap palettes (tag 320), RAT, and histogram metadata preservation
- [x] Tile-by-tile streaming GeoTIFF engine (`crates/terrio/src/raster_stream.blood`): online Welford stats, streaming clip, convert, and warp (`--streaming`)

## Phase 8: Vector Parity, Geometry Overlay & GeoPackage Maintenance (Done)

- [x] 11 additional pure-Blood vector drivers (`crates/terrio/src/vector_drivers.blood`): GPX, TopoJSON, EsriJSON, EsriPBF, OSM XML, OSM PBF, MapInfo MIF/MID, CityJSON, CityGML, DXF/CAD, and XLSX
- [x] 3D Z/M/ZM coordinates, circular arc stroking, ISO WKT/WKB curved geometry codecs, and streaming `VectorCursor` with FlatGeobuf R-tree predicate pushdown (`crates/terrio/src/geom_3d_curve.blood`)
- [x] Exact planar boolean polygon overlay (`clip`, `intersection`, `union`, `difference`, `dissolve`), spatial join, singlepart, vertices, and linear referencing (`crates/terrio/src/vector_overlay.blood`)
- [x] GeoPackage maintenance (`gpkg-validate`, `gpkg-tables`, `gpkg-repack`, in-place `gpkg-edit`) and live WFS 2.0 / OGC API Features clients (`wfs`, `ogc-api`)

## Phase 9: Full LASzip, COPC & Point Cloud Ecosystem (Done)

- [x] LAS 1.2-1.4 formats `0..=10` (GPS time, RGB, NIR, extra bytes) and spec-compliant LASzip 1.2 (`Point10` v2, `GPSTime11`, `RGB12`, `Byte`) and LASzip 1.4 layered selective channel decompression (`crates/terrio/src/laszip_full.blood`)
- [x] COPC `.copc.laz` writer and octree spatial bounding-box queries
- [x] PLY (ASCII and binary LE), E57 (ASTM E2807), EPT JSON, VPC JSON, balanced 3D KD-tree, point filtering/voxel thinning, and DEM gridding (`crates/terrio/src/pointcloud_ext.blood`)
- [x] Point cloud CLI: `pc-info`, `pc-convert`, `pc-filter`, `pc-grid`, `pc-query`

## Phase 10: Multidimensional N-D, NetCDF-4/HDF5 & Hyperspectral (Done)

- [x] General N-D (`>2D`) named-dimension array model with hyperslab slicing, axis transposition, and N-D mosaicking (`crates/terrio/src/multidim.blood`)
- [x] Zarr v3 `sharding_indexed` codec (CRC32C index footer) plus Blosc1, LZ4, BZ2, and IEEE-754 `bitround` codecs
- [x] Pure-Blood NetCDF-4/HDF5 (Superblock v2/v3, OHDR v2, Shuffle+Deflate), HDF4 (DD/DDH SDS), and WMO GRIB2 (Sections 0-8) readers and writers (`crates/terrio/src/hdf5_grib.blood`)
- [x] Hyperspectral ENVI cube support (`crates/terrio/src/hyperspectral.blood`): wavelength/FWHM/bad-band parsing, subsetting, spectral profiles, RGB composites, and narrowband indices (`ndvi`, `ndwi`, `nbr`, `ndre`)
- [x] Multidimensional and hyperspectral CLI: `mdinfo`, `mdread`, `mdconvert`, `mdmosaic`, `mdcreate`, `mdwrite`, `mdappend`, `hsinfo`, `hsextract`, `hsexport`

## Phase 11: Cloud VFS Auth, Virtual Archives, Expanded MCP, UI & Bindings (Done)

- [x] Pure-Blood SHA-256 / HMAC-SHA256 cloud authentication (AWS SigV4, GCS OAuth2 Bearer, Azure SAS and SharedKey) and S3/GCS/Azure remote listing (`vfs_list`)
- [x] Chained virtual archive paths (`/vsizip/`, `/vsitar/`, `/vsigzip/`, `/vsicurl/`) and `terrio vsi ls|stat|cat|cp|rm`
- [x] Dataset management and validation CLI: `identify`, `check`, `dataset-files`, `dataset-copy`, `dataset-rename`, `dataset-delete`
- [x] Expanded MCP server (`terrio_raster_stats`, `terrio_pixel_info`, `terrio_dem`, `terrio_overlay`, `terrio_dissolve`, `terrio_pc_info`, `terrio_mdinfo`, `terrio_check`)
- [x] Interactive web inspector (`terrio ui`) and language bindings (`bindings/c/terrio.h`, `bindings/python/`, `bindings/npm/`)
