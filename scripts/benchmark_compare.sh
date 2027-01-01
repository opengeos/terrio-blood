#!/usr/bin/env bash
# Quick end-to-end conformance and side-by-side benchmark harness comparing:
#   - terrio-blood (pure Blood native CLI + zero-import WASM)
#   - Rust terrio (if installed in PATH)
#   - GDAL (if gdalinfo/ogr2ogr installed in PATH)
#
# For the full 43-case three-way suite (real public datasets + synthetic workloads
# + JSON output), run scripts/benchmark_vs_terrio.py instead.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TMP_DIR="$(mktemp -d /tmp/terrio-blood-bench.XXXXXX)"
trap 'rm -rf "$TMP_DIR"' EXIT

export PATH="$HOME/.blood/bin:$HOME/.local/bin:$PATH"

echo "=== 1. Build Native CLI and Zero-Import WebAssembly ==="
(cd "$ROOT_DIR/crates/terrio_cli" && blood build -o "$TMP_DIR/terrio-blood")
(cd "$ROOT_DIR" && blood build terrio_wasm --target wasm32-unknown-unknown --emit cdylib -o "$TMP_DIR/terrio.wasm")
gzip -kf "$TMP_DIR/terrio.wasm"

NATIVE_BYTES=$(wc -c < "$TMP_DIR/terrio-blood")
WASM_BYTES=$(wc -c < "$TMP_DIR/terrio.wasm")
WASM_GZ_BYTES=$(wc -c < "$TMP_DIR/terrio.wasm.gz")
WASM_IMPORTS=$(python3 -c '
data = open("'"$TMP_DIR/terrio.wasm"'", "rb").read()
assert data[:4] == b"\x00asm"
pos = 8; imports = 0
while pos < len(data):
    sec = data[pos]; pos += 1
    size = 0; shift = 0
    while True:
        b = data[pos]; pos += 1
        size |= (b & 0x7f) << shift
        if not (b & 0x80): break
        shift += 7
    if sec == 2:
        cnt = 0; shift = 0; p = pos
        while True:
            b = data[p]; p += 1
            cnt |= (b & 0x7f) << shift
            if not (b & 0x80): break
            shift += 7
        imports = cnt
    pos += size
print(imports)
')

echo "terrio-blood native binary: $NATIVE_BYTES bytes"
echo "terrio-blood wasm (raw):    $WASM_BYTES bytes (imports=$WASM_IMPORTS)"
echo "terrio-blood wasm (gzip):   $WASM_GZ_BYTES bytes"
if [ "$WASM_IMPORTS" != "0" ]; then
    echo "FAIL: expected 0 WebAssembly imports, got $WASM_IMPORTS" >&2
    exit 1
fi

echo ""
echo "=== 2. Built-in Microbenchmarks (terrio-blood bench) ==="
"$TMP_DIR/terrio-blood" bench

echo ""
echo "=== 3. Cross-Format Conformance & Timing vs Rust terrio ==="
# Generate a 2,000-feature GeoJSON polygon dataset
python3 -c '
import json
feats = []
for i in range(2000):
    x = -120.0 + (i % 50) * 0.1
    y = 35.0 + (i // 50) * 0.1
    feats.append({
        "type": "Feature",
        "properties": {"id": i, "name": f"parcel_{i}", "score": round(i * 0.25, 2)},
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[x, y], [x + 0.05, y], [x + 0.05, y + 0.05], [x, y + 0.05], [x, y]]]
        }
    })
open("'"$TMP_DIR/parcels.geojson"'", "w").write(json.dumps({"type": "FeatureCollection", "features": feats}))
'

time_cmd() {
    local label="$1"
    shift
    python3 -c '
import subprocess, time, sys
t0 = time.perf_counter()
r = subprocess.run(sys.argv[2:], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
dt_ms = (time.perf_counter() - t0) * 1000.0
if r.returncode != 0:
    print(f"FAIL [{sys.argv[1]}]: {r.stderr.strip()}", file=sys.stderr)
    sys.exit(r.returncode)
print(f"{sys.argv[1]:<42} {dt_ms:8.2f} ms")
' "$label" "$@"
}

for ext in shp parquet fgb gpkg kml gml; do
    time_cmd "terrio-blood convert geojson->$ext" "$TMP_DIR/terrio-blood" convert "$TMP_DIR/parcels.geojson" "$TMP_DIR/tb.$ext"
done

if command -v terrio >/dev/null 2>&1; then
    RUST_BIN=$(command -v terrio)
    echo ""
    echo "Rust terrio binary: $(wc -c < "$RUST_BIN") bytes ($(terrio --version))"
    for ext in shp parquet fgb gpkg; do
        time_cmd "rust terrio  convert geojson->$ext" terrio convert "$TMP_DIR/parcels.geojson" "$TMP_DIR/rs.$ext"
    done
    echo ""
    echo "=== 4. Cross-Verification (Rust terrio inspecting terrio-blood outputs) ==="
    for ext in shp parquet fgb gpkg kml gml; do
        OUT=$(terrio info "$TMP_DIR/tb.$ext")
        echo "$OUT" | grep -q "Features: 2000" || { echo "FAIL: feature count mismatch on tb.$ext"; echo "$OUT"; exit 1; }
        echo "OK: Rust terrio verified tb.$ext (2000 features)"
    done
    for ext in shp fgb gpkg; do
        OUT=$("$TMP_DIR/terrio-blood" info "$TMP_DIR/rs.$ext")
        echo "$OUT" | grep -q "Features:   2000" || { echo "FAIL: feature count mismatch on rs.$ext"; echo "$OUT"; exit 1; }
        echo "OK: terrio-blood verified rs.$ext (2000 features)"
    done
else
    echo "Note: Rust terrio not found in PATH; skipping side-by-side comparison."
fi

if command -v ogr2ogr >/dev/null 2>&1; then
    echo ""
    echo "=== 5. GDAL Side-by-Side Comparison ==="
    for ext in gpkg fgb; do
        time_cmd "gdal ogr2ogr convert geojson->$ext" ogr2ogr "$TMP_DIR/gdal.$ext" "$TMP_DIR/parcels.geojson"
    done
fi

echo ""
echo "=== 6. MCP JSON-RPC End-to-End Smoke Test ==="
MCP_OUT=$(printf '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"terrio_info","arguments":{"path":"%s"}}}\n' "$TMP_DIR/tb.gpkg" | "$TMP_DIR/terrio-blood" mcp)
echo "$MCP_OUT" | grep -q '"protocolVersion":"2024-11-05"'
echo "$MCP_OUT" | grep -q 'Features:   2000'
echo "OK: MCP stdio server verified on 2000-feature GeoPackage"
