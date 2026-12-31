# Command Line (CLI)

The CLI lives in `crates/terrio_cli` (`terrio_cli.main`). Run it directly with `blood run terrio_cli.main -- ...` or compile a standalone native binary with `blood build terrio_cli.main -o terrio`.

## Usage

```text
terrio <COMMAND> [ARGS...]

Commands:
  crs ...                     Transform coordinates/bounds, inspect, identify, or export CRS
  info <PATH|URL>             Inspect local or remote (http/s3/gs/az) raster, vector, MBTiles, LAS/LAZ/COPC, Zarr, or NetCDF
  stats <PATH>                Compute per-band raster statistics
  convert <SRC> <DST>         Convert raster (GeoTIFF/COG, `--overviews N`) or vector (GeoJSON/Shapefile/CSV/GeoParquet/FlatGeobuf/KML/GML/GeoPackage)
  clip <SRC> <DST>            Geometrically clip raster or vector to `--bounds <MIN_X> <MIN_Y> <MAX_X> <MAX_Y>`
  buffer <SRC> <DST>          Buffer vector geometries (`--distance <D> [--segments N]`)
  warp <SRC> <DST>            Reproject GeoTIFF (`--to <CRS>`, `--width`, `--height`, `--resampling`, `--cog`)
  mosaic <IN...> -o <OUT>     Mosaic multiple GeoTIFFs (`--to <CRS>`, `--resampling`, `--cog`)
  reproject <SRC> <DST>       Reproject vector layer (`--to <CRS>`)
  filter <SRC> <DST>          Filter vector features (`--where KEY=VALUE`)
  dem <MODE> <SRC> <DST>      DEM derivatives (hillshade, slope, aspect, tri, tpi, roughness, color-relief, contours)
  calc ...                    Band math expressions (`--expr`, `-A`, `-B`, `-o`)
  rasterize / polygonize / footprint / pixel-info / compare / fill-nodata / sieve / proximity / viewshed / pansharpen / enhance / raster-tile / raster-retile / tile-index
  overlay / dissolve / spatial-join / singlepart / vertices / lineref
  gpkg-validate / gpkg-tables / gpkg-repack / gpkg-edit
  wfs / ogc-api               Live WFS 2.0 and OGC API Features vector clients
  pc-info / pc-convert / pc-filter / pc-grid / pc-query
  mdinfo / mdread / mdconvert / mdmosaic / mdcreate / mdwrite / mdappend
  hsinfo / hsextract / hsexport
  vsi <ls|stat|cat|cp|rm>     Virtual filesystem & chained archives (`/vsizip/`, `/vsitar/`, `/vsigzip/`, `/vsicurl/`)
  identify / check / dataset-files / dataset-copy / dataset-rename / dataset-delete
  ui [--port 8765]            Interactive web inspector and JSON API (`--dataset`, `--print-html`, `--route`)
  cog validate <PATH>         Validate Cloud-Optimized GeoTIFF layout
  stac info <FILE|URL>        Inspect a STAC Item or FeatureCollection JSON
  stac search <API_URL>       Query a STAC API endpoint (`--collections`, `--bbox`, `--datetime`, `--limit`)
  mcp                         Run Model Context Protocol (MCP 2024-11-05) stdio JSON-RPC server
  bench [--quick]             Run built-in CRS, GeoTIFF, vector, and LAS benchmarks
  formats                     List recognized geospatial formats
  --version                   Print terrio-blood version
  --help                      Show this help message
```

## Examples

### Coordinate Reference Systems

```sh
terrio crs EPSG:4326 --to EPSG:3857 -122.4194 37.7749
terrio crs --info EPSG:32610
terrio crs --identify "+proj=utm +zone=10 +datum=WGS84 +units=m"
terrio crs --catalog-stats
```

### Raster (GeoTIFF & COG)

```sh
terrio info dem.tif
terrio stats dem.tif
terrio convert dem.tif dem_cog.tif --cog --compress zstd --tile-size 256
terrio clip dem.tif sub.tif --bounds -122.5 37.5 -122.0 38.0
terrio warp dem.tif dem_3857.tif --to EPSG:3857 --resampling bilinear
terrio cog validate dem_cog.tif
```

### Vector (GeoJSON, Shapefile, CSV, GeoParquet, FlatGeobuf, KML, GML, GeoPackage)

```sh
terrio info parcels.gpkg
terrio convert parcels.geojson parcels.parquet
terrio convert parcels.parquet parcels.fgb
terrio convert parcels.fgb parcels.gpkg
terrio reproject parcels.geojson parcels_3857.fgb --to EPSG:3857
terrio clip parcels.geojson sub.geojson --bounds -122.5 37.5 -122.0 38.0
terrio buffer points.geojson zones.gpkg --distance 0.1 --segments 8
terrio filter parcels.geojson residential.geojson --where zone=R1
```

### Point Clouds, Zarr, NetCDF, Remote VFS, STAC & Benchmarks

```sh
terrio info lidar.las
terrio info scan.copc.laz
terrio info cube.zarr
terrio info climate.nc
terrio info https://example.org/scene.tif
terrio info s3://public-bucket/dem.tif
terrio stac info items.json
terrio stac search https://earth-search.aws.element84.com/v1/search --collections sentinel-2-l2a --bbox -122.5,37.5,-122.0,38.0 --limit 5
terrio mcp
terrio bench
```

### MCP Server Configuration

`terrio mcp` speaks newline-delimited JSON-RPC 2.0 (MCP `2024-11-05`) over stdio and exposes `terrio_formats`, `terrio_crs_info`, `terrio_crs_transform`, `terrio_wkt_metrics`, `terrio_info`, and `terrio_convert`. `terrio_convert` uses lexical path normalization (collapsing `.` and `..`, without resolving symlinks or relative-vs-absolute working-directory aliases) to catch obvious in-place overwrites and refuses to overwrite existing files unless `overwrite: true` is passed (failing closed if destination existence cannot be determined). `terrio_info` applies a syntactic host filter that rejects IP literals (IPv4/IPv6), URL userinfo, backslashes, and `localhost`/`.local`/`.internal` names on MCP remote fetches; this is not a DNS-level SSRF firewall (wildcard DNS hostnames, DNS rebinding, and redirects are resolved by the host network stack), and local tools run with the host process's filesystem privileges, so run `terrio mcp` only with trusted MCP clients.

```json
{
  "mcpServers": {
    "terrio-blood": {
      "command": "/path/to/terrio-blood",
      "args": ["mcp"]
    }
  }
}
```

> **Note on HTTPS TLS:** Remote `https://`, `s3://`, `gs://`, and `az://` requests use Blood's pure-Blood `tls.Unaudited` layer (with system trust-store certificate and hostname verification enabled, pending an independent third-party cryptographic audit). Local file commands never open network connections.
