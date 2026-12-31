# Formats & Drivers

`terrio-blood` implements pure-Blood geospatial parsers and writers reusing Blood's standard library (`std.compress.{zstd,deflate,gzip}`, `std.json`, `std.sys.Fs` / `std.sys.MemFs`).

## Supported Formats

| Category | Format | Read | Write | Notes |
| --- | --- | :---: | :---: | --- |
| **Raster** | GeoTIFF (Classic 42 & BigTIFF 43) | Yes | Yes | Little/big endian, stripped and tiled, chunky and planar, Uncompressed/DEFLATE/LZW/ZSTD/PackBits/JPEG/WebP, predictors 1/2/3, ColorMap, RAT/histograms, GeoKeys, nodata, streaming (`--streaming`) |
| **Raster** | Cloud-Optimized GeoTIFF (COG) | Yes | Yes | Layout validator (`terrio cog validate`), overview pyramids, internal masks, and tiled COG writer |
| **Raster** | MBTiles (`.mbtiles`) | Yes | No | SQLite tile archive metadata, tile count, zoom range, and bounds via `bsqlite` |
| **Vector** | GeoJSON & GeoJSONSeq (`.geojson`, `.geojsonl`) | Yes | Yes | Parsed via `std.json.Cursor` |
| **Vector** | GeoParquet v1.1.0 (`.parquet`, `.geoparquet`) | Yes | Yes | WKB geometry column, `"geo"` metadata, Snappy/ZSTD/GZIP/Uncompressed codecs via `parquet` + `snappy` |
| **Vector** | FlatGeobuf v3 (`.fgb`) | Yes | Yes | FlatBuffers Header and Features with CRS, typed properties, and R-tree index skip on read |
| **Vector** | OGC GeoPackage (`.gpkg`) | Yes | Yes | Pure-Blood SQLite via `bsqlite` (`gpkg_spatial_ref_sys`, `gpkg_contents`, `gpkg_geometry_columns`, `GP` WKB blobs) |
| **Vector** | ESRI Shapefile (`.shp`, `.shx`, `.dbf`, `.prj`) | Yes | Yes | Pure-Blood geometry, index, dBASE attributes, and WKT1 `.prj` (`GeometryCollection` returns `Unsupported`) |
| **Vector** | KML 2.2 (`.kml`) & GML 3.2 (`.gml`) | Yes | Yes | Streaming XML parser and escaped serializer via `xml` (supports `MultiGeometry` and heterogeneous/nested `GeometryCollection`; top-level single-child or homogeneous KML `<MultiGeometry>` collapses to its inner or `Multi*` type) |
| **Vector** | CSV (WKT or `lon`/`lat` columns) | Yes | Yes | Automatic coordinate or WKT column detection |
| **Geometry** | OGC WKT & ISO/EWKB WKB | Yes | Yes | Point, LineString, Polygon, MultiPoint, MultiLineString, MultiPolygon, GeometryCollection |
| **Raster** | PNG, JPEG, WebP, JPEG2000 (JP2) | Yes | Yes | Pure-Blood image codecs with world files (`.pgw`/`.jgw`/`.wld`) and GeoJP2 CRS box |
| **Raster** | AAIGrid, SRTM HGT, DTED, ENVI, EHdr, HFA, SAGA, PCRaster, XYZ, VRT | Yes | Yes | Pure-Blood scientific and GIS grid drivers with sidecar `.hdr`/`.sgrd` handling |
| **Vector** | GPX, TopoJSON, EsriJSON, EsriPBF, OSM XML/PBF, MapInfo, CityJSON, CityGML, DXF, XLSX | Yes | Yes | Extended pure-Blood vector format parity (zero WASM imports) |
| **Point Cloud** | LAS 1.2 to 1.4 & LAZ / COPC | Yes | Yes | Formats 0 to 10 (GPS time, RGB, NIR, extra bytes), LASzip 1.2 and 1.4 layered selective decode, COPC octree writer and bbox queries |
| **Point Cloud** | PLY (ASCII & binary LE), E57, EPT JSON, VPC JSON | Yes | Yes | Pure-Blood point cloud formats plus 3D KD-tree, voxel thinning, and DEM gridding |
| **Multidim** | Zarr v2 (`.zarray`) & Zarr v3 (`zarr.json`) | Yes | Yes | General N-D arrays, `sharding_indexed` (CRC32C), `zstd`, `zlib`, `gzip`, `blosc`, `lz4`, `bz2`, `bitround` |
| **Multidim** | NetCDF-3/4, HDF5, HDF4, WMO GRIB2 | Yes | Yes | Pure-Blood NetCDF-3 Classic/64-bit, NetCDF-4/HDF5 (Shuffle+Deflate), HDF4 SDS, and GRIB2 Sections 0 to 8 |
| **Hyperspectral** | ENVI Hyperspectral Cubes | Yes | Yes | Wavelength, FWHM, bad-band list (`bbl`), subsetting, spectral profiles, RGB composites, NDVI/NDWI/NBR/NDRE |
| **Catalog / VFS** | STAC 1.0/1.1, Cloud VFS (S3/GCS/Azure), VSI Archives | Yes | No | AWS SigV4, GCS Bearer, Azure SAS/SharedKey, remote listing, and chained `/vsizip/`, `/vsitar/`, `/vsigzip/`, `/vsicurl/` |

## Cross-Verification Against Rust `terrio`

Outputs from `terrio-blood` have been cross-verified against Rust `terrio v0.16.1`:

- **GeoTIFF COG & Warp**: converting and warping Albers Equal Area (`aea.tif`) to `EPSG:3857` produced identical CRS metadata and WGS 84 geographic bounds matching to 14 significant digits.
- **Vector Shapefile**: Shapefiles written by `terrio-blood` from GeoJSON opened cleanly in Rust `terrio info` with identical CRS, feature count, attribute schema, and spatial extent.
- **Zarr v3**: Zarr v3 array stores created by `terrio-blood` inspected identically in Rust `terrio info`.

## Native Benchmarks

Measured on Linux x86-64 via `terrio bench` (native Blood binary built with `blood build terrio_cli.main`):

| Workload | Items | Elapsed | Throughput |
| --- | ---: | ---: | ---: |
| `crs 4326->3857` | 100,000 pts | ~11.7 ms | ~8.5M pts/s |
| `crs 4326->32610 (UTM)` | 100,000 pts | ~14.0 ms | ~7.1M pts/s |
| `geotiff cog 256x256 f32` (DEFLATE write + read + stats) | 65,536 px | ~1.9 ms | ~34.5M px/s |
| `geojson+wkb polygons` (round-trip) | 1,000 features | ~2.1 ms | ~487k feat/s |
| `las 1.2 round-trip` (write + read) | 10,000 pts | ~0.3 ms | ~36.7M pts/s |
