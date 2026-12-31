// Zero-import WebAssembly ESM wrapper for terrio-blood (`terrio_wasm.wasm`).

export const FORMAT_NAMES = [
  "Unknown", "GeoTIFF", "BigTIFF", "GeoJSON", "GeoPackage", "GeoParquet",
  "Shapefile", "FlatGeobuf", "LAS", "LAZ", "Zarr", "NetCDF", "CSV", "KML",
  "GML", "MBTiles", "PNG", "JPEG", "WebP", "JPEG2000", "AAIGrid", "SRTMHGT",
  "DTED", "ENVI", "EHdr", "HFA", "SAGA", "PCRaster", "XYZ", "VRT", "GPX",
  "TopoJSON", "EsriJSON", "EsriPBF", "OSM", "OSMPBF", "MapInfo", "CityJSON",
  "CityGML", "DXF", "XLSX", "PLY", "E57", "EPT", "VPC", "HDF5", "HDF4", "GRIB2",
];

export async function loadTerrioWasm(wasmBytesOrResponse) {
  const bytes =
    wasmBytesOrResponse instanceof ArrayBuffer || ArrayBuffer.isView(wasmBytesOrResponse)
      ? wasmBytesOrResponse
      : await wasmBytesOrResponse.arrayBuffer();
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const exports = instance.exports;
  if (typeof exports.__wasm_call_ctors === "function") {
    exports.__wasm_call_ctors();
  }
  const memory = exports.memory;
  const enc = new TextEncoder();

  function allocChecked(byteLen, align) {
    const ptr = exports.blood_alloc(byteLen, align) >>> 0;
    if (ptr === 0) throw new Error(`terrio_wasm allocation failed (${byteLen} bytes)`);
    return ptr;
  }

  function withOutF64(len, fn) {
    const byteLen = len * 8;
    const ptr = allocChecked(byteLen, 8);
    try {
      const rc = fn(ptr, len);
      if (rc !== 0) throw new Error(`terrio_wasm returned error code ${rc}`);
      return Array.from(new Float64Array(memory.buffer, ptr, len));
    } finally {
      exports.blood_free(ptr, byteLen);
    }
  }

  function withInBytes(data, fn) {
    const arr = data instanceof Uint8Array ? data : enc.encode(String(data));
    const allocLen = Math.max(arr.length, 1);
    const ptr = allocChecked(allocLen, 1);
    try {
      new Uint8Array(memory.buffer, ptr, arr.length).set(arr);
      return fn(ptr, arr.length);
    } finally {
      exports.blood_free(ptr, allocLen);
    }
  }

  function detectMagic4(headBytes) {
    if (headBytes.length < 4) return 0;
    const magic =
      (headBytes[0] | (headBytes[1] << 8) | (headBytes[2] << 16) | (headBytes[3] << 24)) >>> 0;
    return exports.terrio_detect_magic4(magic);
  }

  function transformEpsg(srcEpsg, dstEpsg, x, y, z = 0) {
    const out = withOutF64(3, (ptr, len) =>
      exports.terrio_transform_epsg(srcEpsg >>> 0, dstEpsg >>> 0, x, y, z, ptr, len)
    );
    return { x: out[0], y: out[1], z: out[2] };
  }

  function transformBoundsEpsg(srcEpsg, dstEpsg, minX, minY, maxX, maxY) {
    const out = withOutF64(4, (ptr, len) =>
      exports.terrio_transform_bounds_epsg(
        srcEpsg >>> 0, dstEpsg >>> 0, minX, minY, maxX, maxY, ptr, len
      )
    );
    return { minX: out[0], minY: out[1], maxX: out[2], maxY: out[3] };
  }

  function wktMetrics(wkt) {
    const out = withInBytes(wkt, (wPtr, wLen) =>
      withOutF64(7, (oPtr, oLen) => exports.terrio_wkt_metrics(wPtr, wLen, oPtr, oLen))
    );
    return {
      area: out[0], length: out[1],
      bounds: [out[2], out[3], out[4], out[5]],
      valid: out[6] !== 0,
    };
  }

  function geotiffProbe(buf) {
    const bytesU8 = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
    const out = withInBytes(bytesU8, (dPtr, dLen) =>
      withOutF64(9, (oPtr, oLen) => exports.terrio_geotiff_probe(dPtr, dLen, oPtr, oLen))
    );
    return {
      width: out[0], height: out[1], bands: out[2],
      epsg: out[3] || null,
      bounds: [out[4], out[5], out[6], out[7]],
      isCog: out[8] !== 0,
    };
  }

  function geojsonSummary(json) {
    const out = withInBytes(json, (jPtr, jLen) =>
      withOutF64(5, (oPtr, oLen) => exports.terrio_geojson_summary(jPtr, jLen, oPtr, oLen))
    );
    return { featureCount: out[0], bounds: [out[1], out[2], out[3], out[4]] };
  }

  return {
    exports,
    memory,
    FORMAT_NAMES,
    detectMagic4,
    transformEpsg,
    transformBoundsEpsg,
    wktMetrics,
    geotiffProbe,
    geojsonSummary,
  };
}
