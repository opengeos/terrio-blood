export interface TerrioWasmInstance {
  exports: WebAssembly.Exports;
  memory: WebAssembly.Memory;
  detectMagic4(headBytes: Uint8Array): number;
  transformEpsg(
    srcEpsg: number,
    dstEpsg: number,
    x: number,
    y: number,
    z?: number
  ): { x: number; y: number; z: number };
  transformBoundsEpsg(
    srcEpsg: number,
    dstEpsg: number,
    minX: number,
    minY: number,
    maxX: number,
    maxY: number
  ): { minX: number; minY: number; maxX: number; maxY: number };
}

export function loadTerrioWasm(
  wasmBytesOrResponse: ArrayBuffer | ArrayBufferView | Response
): Promise<TerrioWasmInstance>;
