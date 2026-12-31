# Architecture

`terrio-blood` is structured as a multi-member Blood workspace (`workspace.blood`) mirroring the crate split of [opengeos/terrio](https://github.com/opengeos/terrio).

## Workspace Layout

```text
terrio-blood/
├── workspace.blood                 # Workspace members: crates/terrio, crates/terrio_cli, wasm
├── crates/
│   ├── terrio/                     # Core geospatial library (`terrio`)
│   │   ├── package.blood
│   │   └── src/
│   │       ├── error.blood         # TerrioError enum
│   │       ├── types.blood         # Bounds2, GeoTransform, PixelType, DriverKind, DatasetInfo
│   │       ├── crs.blood           # terrio_crs integration (parse, reproject point/bounds/layer)
│   │       ├── format.blood        # Magic-byte & extension detection + Fs probe
│   │       ├── raster.blood        # RasterBand, Window, RasterDataset
│   │       ├── geotiff.blood       # Classic TIFF / BigTIFF / COG reader & writer
│   │       ├── raster_ops.blood    # Band stats, clip, resample, and CRS warp
│   │       ├── vector.blood        # Geometry, Feature, VectorLayer, planar ops
│   │       ├── wkb_wkt.blood       # OGC WKT and ISO/EWKB WKB codecs
│   │       ├── geojson.blood       # GeoJSON and GeoJSONSeq reader & writer
│   │       ├── shapefile.blood     # ESRI Shapefile (.shp/.shx/.dbf/.prj) reader & writer
│   │       ├── csv_geo.blood       # Geospatial CSV + unified vector I/O dispatch
│   │       ├── las.blood           # LAS 1.2-1.4 header, VLR CRS, and point cloud I/O
│   │       ├── zarr.blood          # Zarr v2/v3 metadata and ZSTD/zlib chunk I/O
│   │       ├── stac.blood          # STAC 1.0/1.1 Item & ItemCollection parser
│   │       └── terrio_tests.blood  # Unit, property, and MemFs tests
│   └── terrio_cli/                 # Command-line interface (`terrio_cli`)
│       ├── package.blood
│       └── src/
│           ├── main.blood          # CLI dispatch & usage
│           ├── crs_cmd.blood       # `terrio crs` subcommand
│           ├── raster_cmd.blood    # `info`, `stats`, `convert`, `clip`, `warp`, `cog`
│           ├── vector_cmd.blood    # `reproject`, `filter`, and vector formatting
│           ├── extra_cmd.blood     # LAS, Zarr, and `terrio stac info`
│           ├── bench_cmd.blood     # `terrio bench` native benchmark suite
│           └── cli_tests.blood
├── wasm/                           # Zero-import browser WebAssembly package (`terrio_wasm`)
│   ├── package.blood
│   └── src/
│       └── wasm.blood
├── web/                            # Zero-dependency JS wrapper & interactive HTML playground
│   ├── terrio.js
│   └── index.html
└── docs/                           # Zensical documentation source (blood.terrio.dev)
```

## Design Principles

- **Explicit capability boundaries**: filesystem I/O is isolated behind Blood's `needs { std.sys.Fs }` effect, and timing uses `needs { std.sys.Clock }`, keeping format parsers pure and testable in-memory via `provide { std.sys.MemFs }`.
- **Zero-import WebAssembly**: `crates/terrio` avoids host-only FFI so `wasm/` compiles cleanly to `wasm32-unknown-unknown --emit cdylib` with zero host imports.
- **Modular CRS engine**: coordinate reference system transforms live in [opengeos/terrio-crs-blood](https://github.com/opengeos/terrio-crs-blood) and are pinned via Blood's `package.lock`.
