// Minimal zero-dependency ES module wrapper for terrio-blood WebAssembly (`terrio_wasm`).

const FORMAT_NAMES = [
  "Unknown",
  "GeoTIFF",
  "BigTIFF",
  "GeoJSON",
  "GeoPackage",
  "GeoParquet",
  "Shapefile",
  "FlatGeobuf",
  "LAS",
  "LAZ",
  "Zarr",
  "NetCDF",
  "CSV",
  "KML",
  "GML",
  "MBTiles",
  "PNG",
  "JPEG",
  "WebP",
  "JPEG2000",
  "AAIGrid",
  "SRTMHGT",
  "DTED",
  "ENVI",
  "EHdr",
  "HFA",
  "SAGA",
  "PCRaster",
  "XYZ",
  "VRT",
  "GPX",
  "TopoJSON",
  "EsriJSON",
  "EsriPBF",
  "OSM",
  "OSMPBF",
  "MapInfo",
  "CityJSON",
  "CityGML",
  "DXF",
  "XLSX",
  "PLY",
  "E57",
  "EPT",
  "VPC",
  "HDF5",
  "HDF4",
  "GRIB2",
];

/**
 * Load a compiled `terrio_wasm` binary (built via
 * `blood build terrio_wasm --target wasm32-unknown-unknown --emit cdylib -o terrio.wasm`).
 * Requires zero host imports.
 *
 * @param {string | URL | ArrayBuffer | Uint8Array} source
 */
export async function loadTerrio(source) {
  let bytes;
  if (source instanceof Uint8Array) {
    bytes = source;
  } else if (source instanceof ArrayBuffer) {
    bytes = new Uint8Array(source);
  } else {
    const resp = await fetch(source);
    if (!resp.ok) {
      throw new Error(`Failed to fetch terrio.wasm: ${resp.status} ${resp.statusText}`);
    }
    bytes = new Uint8Array(await resp.arrayBuffer());
  }

  const { instance } = await WebAssembly.instantiate(bytes, {});
  const e = instance.exports;
  const enc = new TextEncoder();

  function withOutF64(len, fn) {
    const byteLen = len * 8;
    const ptr = e.blood_alloc(byteLen, 8) >>> 0;
    if (ptr === 0) throw new Error(`terrio_wasm out of memory (${byteLen} bytes)`);
    try {
      const rc = fn(ptr, len);
      if (rc !== 0) {
        throw new Error(`terrio_wasm returned error code ${rc}`);
      }
      return Array.from(new Float64Array(e.memory.buffer, ptr, len));
    } finally {
      e.blood_free(ptr, byteLen);
    }
  }

  function withInBytes(data, fn) {
    const arr = data instanceof Uint8Array ? data : enc.encode(String(data));
    const allocLen = Math.max(arr.length, 1);
    const ptr = e.blood_alloc(allocLen, 1) >>> 0;
    if (ptr === 0) throw new Error(`terrio_wasm out of memory (${allocLen} bytes)`);
    try {
      new Uint8Array(e.memory.buffer, ptr, arr.length).set(arr);
      return fn(ptr, arr.length);
    } finally {
      e.blood_free(ptr, allocLen);
    }
  }

  return {
    /** Detect format name from the first 4 bytes of a buffer. */
    detectMagic4(bytes4) {
      const b = bytes4 instanceof Uint8Array ? bytes4 : new Uint8Array(bytes4);
      if (b.length < 4) return "Unknown";
      const magicLe = (b[0] | (b[1] << 8) | (b[2] << 16) | (b[3] << 24)) >>> 0;
      const code = e.terrio_detect_magic4(magicLe);
      return FORMAT_NAMES[code] ?? "Unknown";
    },

    /** Reproject a 3D point `(x, y, z)` between two EPSG integer codes. */
    transformEpsg(srcEpsg, dstEpsg, x, y, z = 0) {
      const [ox, oy, oz] = withOutF64(3, (ptr, len) =>
        e.terrio_transform_epsg(srcEpsg >>> 0, dstEpsg >>> 0, x, y, z, ptr, len)
      );
      return { x: ox, y: oy, z: oz };
    },

    /** Reproject a 2D bounding box between two EPSG integer codes. */
    transformBoundsEpsg(srcEpsg, dstEpsg, minX, minY, maxX, maxY) {
      const [x0, y0, x1, y1] = withOutF64(4, (ptr, len) =>
        e.terrio_transform_bounds_epsg(srcEpsg >>> 0, dstEpsg >>> 0, minX, minY, maxX, maxY, ptr, len)
      );
      return { minX: x0, minY: y0, maxX: x1, maxY: y1 };
    },

    /** Compute area, length, bounding box, and validity for an OGC WKT string. */
    wktMetrics(wktText) {
      const vals = withInBytes(wktText, (wPtr, wLen) =>
        withOutF64(7, (oPtr, oLen) => e.terrio_wkt_metrics(wPtr, wLen, oPtr, oLen))
      );
      return {
        area: vals[0],
        length: vals[1],
        bounds: [vals[2], vals[3], vals[4], vals[5]],
        valid: vals[6] !== 0,
      };
    },

    /** Inspect an in-memory GeoTIFF / BigTIFF `Uint8Array`. */
    probeGeoTiff(buf) {
      const vals = withInBytes(buf, (bPtr, bLen) =>
        withOutF64(9, (oPtr, oLen) => e.terrio_geotiff_probe(bPtr, bLen, oPtr, oLen))
      );
      return {
        width: vals[0],
        height: vals[1],
        bands: vals[2],
        epsg: vals[3] > 0 ? vals[3] : null,
        bounds: [vals[4], vals[5], vals[6], vals[7]],
        isCog: vals[8] !== 0,
      };
    },

    /** Summarize a GeoJSON UTF-8 string or byte array. */
    summarizeGeoJson(textOrBytes) {
      const vals = withInBytes(textOrBytes, (bPtr, bLen) =>
        withOutF64(5, (oPtr, oLen) => e.terrio_geojson_summary(bPtr, bLen, oPtr, oLen))
      );
      return {
        featureCount: vals[0],
        bounds: [vals[1], vals[2], vals[3], vals[4]],
      };
    },
  };
}
