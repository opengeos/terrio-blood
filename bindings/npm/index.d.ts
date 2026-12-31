export const FORMAT_NAMES: readonly string[];

export interface TerrioWasmInstance {
  exports: WebAssembly.Exports;
  memory: WebAssembly.Memory;
  FORMAT_NAMES: readonly string[];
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
  wktMetrics(wkt: string | Uint8Array): {
    area: number;
    length: number;
    bounds: [number, number, number, number];
    valid: boolean;
  };
  geotiffProbe(buf: ArrayBuffer | Uint8Array): {
    width: number;
    height: number;
    bands: number;
    epsg: number | null;
    bounds: [number, number, number, number];
    isCog: boolean;
  };
  geojsonSummary(json: string | Uint8Array): {
    featureCount: number;
    bounds: [number, number, number, number];
  };
}

export function loadTerrioWasm(
  wasmBytesOrResponse: ArrayBuffer | ArrayBufferView | Response
): Promise<TerrioWasmInstance>;
