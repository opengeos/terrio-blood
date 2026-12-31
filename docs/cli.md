# Command Line (CLI)

The CLI lives in `crates/terrio_cli` (`terrio_cli.main`). Run it with `blood run terrio_cli.main -- ...` or compile a standalone binary with `blood build terrio_cli.main -o terrio`.

## Usage

```text
terrio <COMMAND> [ARGS...]

Commands:
  crs ...         Transform coordinates/bounds, inspect, identify, or export CRS
  info <PATH>     Inspect a file's detected format, driver kind, and size
  formats         List recognized geospatial formats (raster, vector, point cloud, multidim)
  --version       Print terrio-blood version
  --help          Print usage help
```

## Examples

```sh
blood run terrio_cli.main -- --version
blood run terrio_cli.main -- formats
blood run terrio_cli.main -- info sample.tif
blood run terrio_cli.main -- crs EPSG:4326 --to EPSG:3857 -122.4194 37.7749
blood run terrio_cli.main -- crs --identify "+proj=utm +zone=10 +datum=WGS84 +units=m"
blood run terrio_cli.main -- crs --catalog-stats
```
