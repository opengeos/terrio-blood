# WebAssembly (Browser)

The `wasm/` workspace member (`terrio_wasm`) compiles to a standalone `wasm32-unknown-unknown` binary with **zero host imports**. It bundles the CRS projection engine (all 13,922 CRSs and 41 projections), GeoTIFF/COG probing, WKT geometry measurement, and GeoJSON inspection.

## Build

```sh
blood build terrio_wasm --target wasm32-unknown-unknown --emit cdylib -o web/terrio.wasm
```

Typical binary size: **1.0 MiB** raw (**505 KiB** gzipped), with **0 WebAssembly imports**.

## Exported C ABI Functions

| Export | Arguments | Output Buffer |
| --- | --- | --- |
| `terrio_detect_magic4` | `(magic_le: u32) -> i32` | Format ID code (`1` GeoTIFF, `2` BigTIFF, `3` GeoJSON, ..., `0` Unknown) |
| `terrio_transform_epsg` | `(src, dst, x, y, z, out_ptr, out_len) -> i32` | `[x, y, z]` (`out_len >= 2`) |
| `terrio_transform_bounds_epsg` | `(src, dst, min_x, min_y, max_x, max_y, out_ptr, out_len) -> i32` | `[min_x, min_y, max_x, max_y]` (`out_len >= 4`) |
| `terrio_wkt_metrics` | `(wkt_ptr, wkt_len, out_ptr, out_len) -> i32` | `[area, length, min_x, min_y, max_x, max_y, valid_flag]` (`out_len >= 7`) |
| `terrio_geotiff_probe` | `(buf_ptr, buf_len, out_ptr, out_len) -> i32` | `[width, height, bands, epsg_or_0, min_x, min_y, max_x, max_y, is_cog_flag]` (`out_len >= 9`) |
| `terrio_geojson_summary` | `(json_ptr, json_len, out_ptr, out_len) -> i32` | `[feature_count, min_x, min_y, max_x, max_y]` (`out_len >= 5`) |

Memory management uses the Blood runtime exports `blood_alloc(size, align)` and `blood_free(ptr, size)`.

## Live Playground

Try the compiled zero-import WebAssembly module directly in your browser at **[blood.terrio.dev/playground/](https://blood.terrio.dev/playground/)**. The `terrio.wasm` artifact is compiled from source in GitHub Actions and verified to have 0 WebAssembly host imports on every deployment.

## JavaScript Wrapper & Local Development

See `web/terrio.js` for a zero-dependency ES module wrapper and `web/index.html` for a local browser playground:

```js
import { loadTerrio } from "./web/terrio.js";

const terrio = await loadTerrio("./web/terrio.wasm");
const pt = terrio.transformEpsg(4326, 3857, -122.4194, 37.7749, 0);
const metrics = terrio.wktMetrics("POLYGON ((0 0, 10 0, 10 5, 0 5, 0 0))");
```

Run the playground locally:

```sh
blood build terrio_wasm --target wasm32-unknown-unknown --emit cdylib -o web/terrio.wasm
python3 -m http.server -d web 8080
```
