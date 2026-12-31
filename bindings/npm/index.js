// Zero-import WebAssembly ESM wrapper for terrio-blood (`terrio_wasm.wasm`).

export async function loadTerrioWasm(wasmBytesOrResponse) {
  const bytes =
    wasmBytesOrResponse instanceof ArrayBuffer || ArrayBuffer.isView(wasmBytesOrResponse)
      ? wasmBytesOrResponse
      : await wasmBytesOrResponse.arrayBuffer();
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const exports = instance.exports;
  const memory = exports.memory;

  function detectMagic4(headBytes) {
    if (headBytes.length < 4) return 0;
    const magic =
      (headBytes[0] | (headBytes[1] << 8) | (headBytes[2] << 16) | (headBytes[3] << 24)) >>> 0;
    return exports.terrio_detect_magic4(magic);
  }

  function transformEpsg(srcEpsg, dstEpsg, x, y, z = 0) {
    const ptr = 1024;
    const rc = exports.terrio_transform_epsg(srcEpsg, dstEpsg, x, y, z, ptr, 3);
    if (rc !== 0) throw new Error(`terrio_transform_epsg failed with code ${rc}`);
    const out = new Float64Array(memory.buffer, ptr, 3);
    return { x: out[0], y: out[1], z: out[2] };
  }

  function transformBoundsEpsg(srcEpsg, dstEpsg, minX, minY, maxX, maxY) {
    const ptr = 1024;
    const rc = exports.terrio_transform_bounds_epsg(
      srcEpsg,
      dstEpsg,
      minX,
      minY,
      maxX,
      maxY,
      ptr,
      4
    );
    if (rc !== 0) throw new Error(`terrio_transform_bounds_epsg failed with code ${rc}`);
    const out = new Float64Array(memory.buffer, ptr, 4);
    return { minX: out[0], minY: out[1], maxX: out[2], maxY: out[3] };
  }

  return {
    exports,
    memory,
    detectMagic4,
    transformEpsg,
    transformBoundsEpsg,
  };
}
