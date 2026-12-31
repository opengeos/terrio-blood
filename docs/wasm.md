# WebAssembly & Language Bindings

The `wasm/` workspace member (`terrio_wasm`) compiles to a standalone `wasm32-unknown-unknown` binary with **zero host imports** (and can also be built as a native C ABI shared library). It bundles the CRS projection engine (all 13,922 CRSs and 41 projections), 47-format magic-byte detection, GeoTIFF/COG probing, WKT geometry measurement, and GeoJSON inspection.

## Build

```sh
# Browser / WASI zero-import WebAssembly (~1.0 MiB raw, 0 imports)
blood build terrio_wasm --target wasm32-unknown-unknown --emit cdylib -o web/terrio.wasm

# Native shared library for C / Python ctypes bindings
blood build terrio_wasm --emit cdylib -o libterrio_blood.so
```

## Exported C ABI Functions

| Export | Arguments | Output Buffer |
| --- | --- | --- |
| `terrio_detect_magic4` | `(magic_le: u32) -> i32` | Format ID code (`1`..`47` matching `bindings/c/terrio.h`, `0` Unknown) |
| `terrio_transform_epsg` | `(src, dst, x, y, z, out_ptr, out_len) -> i32` | `[x, y, z]` (`out_len >= 2`) |
| `terrio_transform_bounds_epsg` | `(src, dst, min_x, min_y, max_x, max_y, out_ptr, out_len) -> i32` | `[min_x, min_y, max_x, max_y]` (`out_len >= 4`) |
| `terrio_wkt_metrics` | `(wkt_ptr, wkt_len, out_ptr, out_len) -> i32` | `[area, length, min_x, min_y, max_x, max_y, valid_flag]` (`out_len >= 7`) |
| `terrio_geotiff_probe` | `(buf_ptr, buf_len, out_ptr, out_len) -> i32` | `[width, height, bands, epsg_or_0, min_x, min_y, max_x, max_y, is_cog_flag]` (`out_len >= 9`) |
| `terrio_geojson_summary` | `(json_ptr, json_len, out_ptr, out_len) -> i32` | `[feature_count, min_x, min_y, max_x, max_y]` (`out_len >= 5`) |

Memory management uses the Blood runtime exports `blood_alloc(size, align)` and `blood_free(ptr, size)`.

## Language Bindings (`bindings/`)

- **C (`bindings/c/terrio.h`)**: C99/C11 header defining all `TERRIO_FMT_*` constants (codes 0 through 47) and exported function prototypes.
- **Python (`bindings/python/`)**: `TerrioNative` `ctypes` wrapper over `libterrio_blood.so`/`.dylib`/`.dll` plus CLI helpers (`info`, `check`, `run_cli`).
- **JavaScript / TypeScript (`bindings/npm/`)**: `@opengeos/terrio-blood` ESM wrapper (`index.js`, `index.d.ts`) loading `terrio.wasm` with zero runtime dependencies.

## Live Playground

Try the compiled zero-import WebAssembly module directly in your browser at **[blood.terrio.dev/playground/](https://blood.terrio.dev/playground/)**. The `terrio.wasm` artifact is compiled from source in GitHub Actions and verified to have 0 WebAssembly host imports on every deployment.

```js
import { loadTerrio } from "./web/terrio.js";

const terrio = await loadTerrio("./web/terrio.wasm");
const pt = terrio.transformEpsg(4326, 3857, -122.4194, 37.7749, 0);
const metrics = terrio.wktMetrics("POLYGON ((0 0, 10 0, 10 5, 0 5, 0 0))");
```
