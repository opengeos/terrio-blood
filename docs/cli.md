# Command Line (CLI)

The CLI lives in `crates/terrio_cli` (`terrio_cli.main`). Run it directly with `blood run terrio_cli.main -- ...` or compile a standalone native binary with `blood build terrio_cli.main -o terrio`.

## Command Reference

### Core & CRS
- `terrio crs ...`: transform coordinates/bounds, inspect, identify, or export CRS definitions.
- `terrio info <PATH|URL>`: inspect local or remote (`http`/`https`/`s3`/`gs`/`az`) raster, vector, MBTiles, point cloud, or multidimensional datasets.
- `terrio stats <PATH> [--streaming]`: compute per-band raster statistics (supports out-of-core tile-by-tile streaming on GeoTIFF).
- `terrio formats`: list all 47 recognized geospatial formats.
- `terrio bench [--quick]`: run built-in CRS, GeoTIFF, vector, and LAS benchmarks.

### Raster I/O & Processing
- `terrio convert <SRC> <DST> [--cog] [--compress ...] [--streaming]`: convert between GeoTIFF/COG and 14 additional raster drivers (or between vector formats).
- `terrio clip <SRC> <DST> --bounds MINX MINY MAXX MAXY [--streaming]`: clip raster or vector to a bounding box.
- `terrio warp <SRC> <DST> --to <CRS> [--width W] [--height H] [--resampling ...] [--cog] [--streaming]`: reproject rasters.
- `terrio mosaic <IN...> -o <DST> [--to <CRS>] [--resampling ...] [--cog]`: mosaic multiple GeoTIFFs.
- `terrio cog validate <PATH>`: validate Cloud-Optimized GeoTIFF layout.
- `terrio dem <MODE> <SRC> <DST>`: compute `hillshade`, `slope`, `aspect`, `tri`, `tpi`, `roughness`, `color-relief`, or `contours`.
- `terrio calc --expr <EXPR> -A <SRC> [-B <SRC>] -o <DST>`: evaluate band math expressions.
- `terrio rasterize <SRC> <DST>` / `terrio polygonize <SRC> <DST>` / `terrio footprint <SRC> <DST>`.
- `terrio pixel-info <SRC> (--x X --y Y | --col C --row R)` / `terrio compare <A> <B>`.
- `terrio fill-nodata <SRC> <DST>` / `terrio sieve <SRC> <DST>` / `terrio proximity <SRC> <DST>` / `terrio viewshed <SRC> <DST>`.
- `terrio pansharpen <PAN> <MS> <DST>` / `terrio enhance <SRC> <DST>`.
- `terrio raster-tile <SRC> <DIR>` / `terrio raster-retile <SRC> <DIR>` / `terrio tile-index <IN...> -o <DST>`.

### Vector Processing, GeoPackage & OGC Services
- `terrio reproject <SRC> <DST> --to <CRS>` / `terrio filter <SRC> <DST> --where KEY=VALUE` / `terrio buffer <SRC> <DST> --distance D`.
- `terrio overlay <clip|intersection|union|difference> <A> <B> <DST>`: exact planar polygon boolean overlay.
- `terrio dissolve <SRC> <DST> [--field NAME]` / `terrio spatial-join <L> <R> <DST> [--predicate intersects|contains|within|nearest] [--left]`.
- `terrio singlepart <SRC> <DST>` / `terrio vertices <SRC> <DST>` / `terrio lineref <locate|interpolate|substring> <SRC>`.
- `terrio gpkg-validate <PATH>` / `terrio gpkg-tables <PATH>` / `terrio gpkg-repack <PATH>` / `terrio gpkg-edit <PATH>`.
- `terrio wfs <URL> --type-name <NAME> [-o DST]` / `terrio ogc-api <URL> --collection <NAME> [-o DST]`.

### Point Clouds
- `terrio pc-info <PATH>`: inspect LAS, LAZ, COPC, PLY, E57, EPT, or VPC point clouds.
- `terrio pc-convert <SRC> <DST> [--point-format N]`: convert between LAS, LAZ, COPC, PLY, E57, and vector formats.
- `terrio pc-filter <SRC> <DST> [--bounds ...] [--min-z Z] [--max-z Z] [--class C] [--voxel-size V]`.
- `terrio pc-grid <SRC> <DST.tif> [--resolution R] [--stat min|max|mean|idw|count]`.
- `terrio pc-query <SRC> (--bounds ... | --point X Y Z (--radius R | --knn K))`.

### Multidimensional & Hyperspectral
- `terrio mdinfo <PATH>` / `terrio mdread <PATH> [--var NAME] [--slice ...] [--transpose ...] [-o OUT.tif]`.
- `terrio mdconvert <SRC> <DST> [--codec zstd|blosc|lz4|bz2|gzip|sharded]`.
- `terrio mdmosaic <IN...> --dim <NAME> -o <DST>` / `terrio mdcreate` / `terrio mdwrite` / `terrio mdappend`.
- `terrio hsinfo <PATH>` / `terrio hsextract <SRC> (--pixel C R | --min-nm A --max-nm B | --bands ...) [-o DST]`.
- `terrio hsexport <SRC> <DST.tif> --mode <rgb|ndvi|ndwi|nbr|ndre>`.

### Cloud VFS, Virtual Archives, Dataset Management, STAC, MCP & UI
- `terrio vsi <ls|stat|cat|cp|rm> <PATH> [DST]`: operate on local files, cloud URIs (`s3://`, `gs://`, `az://`), and chained `/vsizip/`, `/vsitar/`, `/vsigzip/`, `/vsicurl/` virtual paths.
- `terrio identify <PATHS...>` / `terrio check <PATH>`: batch format identification and deep container/geometry validation.
- `terrio dataset-files <PATH>` / `terrio dataset-copy <SRC> <DST>` / `terrio dataset-rename <SRC> <DST>` / `terrio dataset-delete <PATH>`: manage multi-file datasets together with all sidecar files (`.shp`/`.shx`/`.dbf`/`.prj`, `.tif`/`.tfw`/`.ovr`, `.bsq`/`.hdr`, `.sgrd`/`.sdat`, `.mif`/`.mid`).
- `terrio stac info <FILE|URL>` / `terrio stac search <API_URL> [--collections ...] [--bbox ...] [--datetime ...] [--limit N]`.
- `terrio ui [--port 8765] [--dataset PATH] [--max-requests N] [--print-html] [--route /api/...]`: launch the live loopback HTTP web inspector and JSON API (`/api/health`, `/api/formats`, `/api/info`, `/api/crs`).
- `terrio mcp`: run the pure-Blood Model Context Protocol (`2024-11-05`) stdio JSON-RPC 2.0 server.

## MCP Server Configuration

`terrio mcp` speaks newline-delimited JSON-RPC 2.0 over stdio and exposes 14 tools: `terrio_formats`, `terrio_crs_info`, `terrio_crs_transform`, `terrio_wkt_metrics`, `terrio_info`, `terrio_convert`, `terrio_raster_stats`, `terrio_pixel_info`, `terrio_dem`, `terrio_overlay`, `terrio_dissolve`, `terrio_pc_info`, `terrio_mdinfo`, and `terrio_check`. Write tools refuse to overwrite existing destinations unless `overwrite: true` is passed, and remote inspection rejects IP literals, URL userinfo, and local/internal hostnames.

```json
{
  "mcpServers": {
    "terrio-blood": {
      "command": "/path/to/terrio",
      "args": ["mcp"]
    }
  }
}
```

> **Note on HTTPS TLS:** Remote `https://`, `s3://`, `gs://`, and `az://` requests use Blood's pure-Blood `tls.Unaudited` layer (with system trust-store certificate and hostname verification enabled). Local file commands never open network connections.
