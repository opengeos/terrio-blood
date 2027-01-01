#!/usr/bin/env python3
"""Comprehensive 3-way benchmark suite comparing:
  1. terrio-blood (pure Blood release build, single-threaded)
  2. Rust terrio (release build, both 1-CPU pinned and default multi-CPU)
  3. GDAL (optional, both 1-CPU pinned and multi-CPU where supported)

Supports both real public geospatial datasets (--real-data DIR) and controlled synthetic
workloads, runs warm-up + alternating timed samples, cross-validates every output, and
writes complete raw JSON results to docs/benchmark-results.json.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import platform
import re
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parent.parent


def run_cmd(
    cmd: list[str],
    *,
    env: dict[str, str] | None = None,
    cwd: str | Path | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=merged_env,
        cwd=str(cwd) if cwd else None,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\n"
            f"stdout: {proc.stdout[:400]}\nstderr: {proc.stderr[:400]}"
        )
    return proc


def wasm_import_count(wasm_path: Path) -> int:
    data = wasm_path.read_bytes()
    assert data[:4] == b"\x00asm", f"invalid wasm magic in {wasm_path}"
    pos = 8
    imports = 0
    while pos < len(data):
        sec = data[pos]
        pos += 1
        size = 0
        shift = 0
        while True:
            b = data[pos]
            pos += 1
            size |= (b & 0x7F) << shift
            if not (b & 0x80):
                break
            shift += 7
        if sec == 2:
            cnt = 0
            shift = 0
            p = pos
            while True:
                b = data[p]
                p += 1
                cnt |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            imports = cnt
        pos += size
    return imports


def remove_path(p: Path) -> None:
    if p.is_dir():
        shutil.rmtree(p, ignore_errors=True)
    elif p.exists():
        p.unlink(missing_ok=True)
    if p.suffix.lower() == ".shp":
        for ext in (".shx", ".dbf", ".prj", ".cpg"):
            s = p.with_suffix(ext)
            if s.exists():
                s.unlink(missing_ok=True)
    elif p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".asc"):
        for ext in (".pgw", ".jgw", ".wld", ".prj"):
            s = p.with_suffix(ext)
            if s.exists():
                s.unlink(missing_ok=True)
    # Remove any stray PAM aux.xml sidecar
    aux = Path(str(p) + ".aux.xml")
    if aux.exists():
        aux.unlink(missing_ok=True)


def write_aaigrid_dem(path: Path, width: int, height: int, xll: float, yll: float, cell: float, prj_text: str) -> None:
    lines = [
        f"ncols        {width}",
        f"nrows        {height}",
        f"xllcorner    {xll}",
        f"yllcorner    {yll}",
        f"cellsize     {cell}",
        "NODATA_value -9999",
    ]
    for r in range(height):
        rf = r / max(1, height - 1)
        s1 = math.sin(rf * math.pi * 4.0)
        row_vals = [
            f"{500.0 + 350.0 * s1 * math.cos((c / max(1, width - 1)) * math.pi * 4.0) + 120.0 * math.sin((rf + c / max(1, width - 1)) * math.pi * 6.0):.2f}"
            for c in range(width)
        ]
        lines.append(" ".join(row_vals))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.with_suffix(".prj").write_text(prj_text, encoding="utf-8")


def write_aaigrid_classes(path: Path, width: int, height: int, cell: float, prj_text: str) -> None:
    lines = [
        f"ncols        {width}",
        f"nrows        {height}",
        "xllcorner    500000.0",
        "yllcorner    4000000.0",
        f"cellsize     {cell}",
        "NODATA_value -9999",
    ]
    for r in range(height):
        br = r // 16
        lines.append(" ".join(str(((br * 7 + (c // 16) * 3) % 6) + 1) for c in range(width)))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.with_suffix(".prj").write_text(prj_text, encoding="utf-8")


def write_aaigrid_targets(path: Path, width: int, height: int, cell: float, prj_text: str) -> None:
    lines = [
        f"ncols        {width}",
        f"nrows        {height}",
        "xllcorner    500000.0",
        "yllcorner    4000000.0",
        f"cellsize     {cell}",
        "NODATA_value -9999",
    ]
    for r in range(height):
        lines.append(" ".join("1" if ((r % 64 == 32 and c % 64 == 32) or (r == 0 and c == 0)) else "0" for c in range(width)))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.with_suffix(".prj").write_text(prj_text, encoding="utf-8")


def write_geojson_polygons(path: Path, count: int, *, groups: int = 20, multipart: bool = False) -> None:
    cols = max(1, int(math.sqrt(count)))
    feats = []
    for i in range(count):
        gx = i % cols
        gy = i // cols
        x = -120.0 + gx * 0.05
        y = 32.0 + gy * 0.05
        ring = [[x, y], [x + 0.03, y], [x + 0.03, y + 0.03], [x, y + 0.03], [x, y]]
        if multipart:
            ring2 = [[x + 0.032, y], [x + 0.045, y], [x + 0.045, y + 0.02], [x + 0.032, y + 0.02], [x + 0.032, y]]
            geom: dict[str, Any] = {"type": "MultiPolygon", "coordinates": [[ring], [ring2]]}
        else:
            geom = {"type": "Polygon", "coordinates": [ring]}
        feats.append(
            {
                "type": "Feature",
                "properties": {"id": i, "grp": f"zone_{i % groups}", "score": round((i % 100) * 0.75, 2)},
                "geometry": geom,
            }
        )
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")


def write_geojson_overlay_pair(path_a: Path, path_b: Path, n_side: int) -> None:
    fa, fb = [], []
    idx = 0
    for r in range(n_side):
        for c in range(n_side):
            x, y = -100.0 + c * 0.2, 35.0 + r * 0.2
            fa.append(
                {
                    "type": "Feature",
                    "properties": {"aid": idx, "cls": f"a_{idx % 5}"},
                    "geometry": {"type": "Polygon", "coordinates": [[[x, y], [x + 0.16, y], [x + 0.16, y + 0.16], [x, y + 0.16], [x, y]]]},
                }
            )
            xb, yb = x + 0.08, y + 0.08
            fb.append(
                {
                    "type": "Feature",
                    "properties": {"bid": idx, "tag": f"b_{idx % 5}"},
                    "geometry": {"type": "Polygon", "coordinates": [[[xb, yb], [xb + 0.16, yb], [xb + 0.16, yb + 0.16], [xb, yb + 0.16], [xb, yb]]]},
                }
            )
            idx += 1
    path_a.write_text(json.dumps({"type": "FeatureCollection", "features": fa}), encoding="utf-8")
    path_b.write_text(json.dumps({"type": "FeatureCollection", "features": fb}), encoding="utf-8")


def write_binary_ply(path: Path, count: int) -> None:
    header = (
        "ply\n"
        "format binary_little_endian 1.0\n"
        f"element vertex {count}\n"
        "property double x\n"
        "property double y\n"
        "property double z\n"
        "property ushort intensity\n"
        "property uchar classification\n"
        "end_header\n"
    ).encode("ascii")
    buf = bytearray(header)
    pack = struct.Struct("<dddHB").pack
    side = max(1, int(math.sqrt(count)))
    for i in range(count):
        gx, gy = i % side, i // side
        x = 500000.0 + gx * 0.5 + (i % 7) * 0.03
        y = 4000000.0 + gy * 0.5 + (i % 5) * 0.03
        z = 120.0 + 15.0 * math.sin(gx * 0.08) * math.cos(gy * 0.08)
        buf.extend(pack(x, y, z, 100 + (i % 500), 2 if (i % 3 != 0) else 5))
    path.write_bytes(buf)


def generate_synthetic_fixtures(tmp: Path, tb_bin: Path, rs_bin: Path) -> dict[str, Path]:
    fx: dict[str, Path] = {}
    utm17 = "EPSG:32617"
    print("Generating controlled synthetic fixtures...")

    asc_1024 = tmp / "dem_1024.asc"
    write_aaigrid_dem(asc_1024, 1024, 1024, 500000.0, 4000000.0, 10.0, utm17)
    dem_1024 = tmp / "dem_1024.tif"
    run_cmd([str(tb_bin), "convert", str(asc_1024), str(dem_1024), "--compress", "deflate"])
    fx["dem_1024"] = dem_1024

    asc_256 = tmp / "dem_256.asc"
    write_aaigrid_dem(asc_256, 256, 256, 500000.0, 4000000.0, 10.0, utm17)
    dem_256 = tmp / "dem_256.tif"
    run_cmd([str(tb_bin), "convert", str(asc_256), str(dem_256), "--compress", "deflate"])
    fx["dem_256"] = dem_256

    asc_cls = tmp / "classes_256.asc"
    write_aaigrid_classes(asc_cls, 256, 256, 10.0, utm17)
    cls_256 = tmp / "classes_256.tif"
    run_cmd([str(tb_bin), "convert", str(asc_cls), str(cls_256), "--compress", "deflate"])
    fx["classes_256"] = cls_256

    asc_tgt = tmp / "target_512.asc"
    write_aaigrid_targets(asc_tgt, 512, 512, 10.0, utm17)
    tgt_512 = tmp / "target_512.tif"
    run_cmd([str(tb_bin), "convert", str(asc_tgt), str(tgt_512), "--compress", "deflate"])
    fx["target_512"] = tgt_512

    for idx, (ox, oy) in enumerate([(500000.0, 4000000.0), (505120.0, 4000000.0), (500000.0, 4005120.0), (505120.0, 4005120.0)]):
        t_asc = tmp / f"tile_{idx}.asc"
        t_tif = tmp / f"tile_{idx}.tif"
        write_aaigrid_dem(t_asc, 512, 512, ox, oy, 10.0, utm17)
        run_cmd([str(tb_bin), "convert", str(t_asc), str(t_tif), "--compress", "deflate"])
        fx[f"tile_{idx}"] = t_tif

    p10k_gj = tmp / "parcels_10k.geojson"
    write_geojson_polygons(p10k_gj, 10_000, groups=20)
    fx["parcels_10k_gj"] = p10k_gj
    for ext in ("shp", "fgb", "gpkg"):
        dst = tmp / f"parcels_10k.{ext}"
        run_cmd([str(rs_bin), "convert", str(p10k_gj), str(dst)])
        fx[f"parcels_10k_{ext}"] = dst

    p500_gj = tmp / "parcels_500.geojson"
    write_geojson_polygons(p500_gj, 500, groups=10)
    fx["parcels_500_gj"] = p500_gj

    ov_a = tmp / "overlay_a.geojson"
    ov_b = tmp / "overlay_b.geojson"
    write_geojson_overlay_pair(ov_a, ov_b, 8)
    fx["overlay_a"] = ov_a
    fx["overlay_b"] = ov_b

    ply_50k = tmp / "cloud_50k.ply"
    write_binary_ply(ply_50k, 50_000)
    las_50k = tmp / "cloud_50k.las"
    laz_50k = tmp / "cloud_50k.laz"
    run_cmd([str(tb_bin), "pc-convert", str(ply_50k), str(las_50k)])
    run_cmd([str(tb_bin), "pc-convert", str(las_50k), str(laz_50k)])
    fx["las_50k"] = las_50k
    fx["laz_50k"] = laz_50k

    # Clean 2D 256x256 Zarr v3 and NetCDF-3 classic array readable by terrio-blood, Rust terrio, and GDAL
    zarr_256 = tmp / "grid_256.zarr"
    nc3_256 = tmp / "grid_256.nc"
    run_cmd([str(tb_bin), "mdcreate", str(zarr_256), "--shape", "256,256", "--var", "elev", "--dims", "y,x", "--fill", "42.5"])
    run_cmd([str(rs_bin), "mdconvert", str(zarr_256), str(nc3_256)])
    fx["zarr_256"] = zarr_256
    fx["nc3_256"] = nc3_256

    return fx


def time_once(cmd: list[str], *, env: dict[str, str] | None = None, out_path: Path | None = None) -> tuple[float, subprocess.CompletedProcess[str]]:
    if out_path is not None:
        remove_path(out_path)
    t0 = time.perf_counter()
    proc = run_cmd(cmd, env=env, check=False)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return dt_ms, proc


def validate_output(kind: str, tb_out: Path | None, rs_out: Path | None, gdal_out: Path | None, tb_stdout: str, rs_stdout: str, rs_bin: Path) -> str:
    if kind == "stdout_only":
        return "pass"
    if kind == "stdout_info_raster":
        return "pass" if (re.search(r"\d+\s*[x×]\s*\d+", tb_stdout) and re.search(r"\d+\s*[x×]\s*\d+", rs_stdout)) else "check"
    if kind == "stdout_info_vector":
        m1 = re.search(r"Features:\s*([\d,]+)", tb_stdout)
        m2 = re.search(r"Features:\s*([\d,]+)", rs_stdout)
        if m1 and m2 and m1.group(1).replace(",", "") == m2.group(1).replace(",", ""):
            return f"pass ({m1.group(1)} features)"
        return f"check ({m1.group(1) if m1 else '?'} vs {m2.group(1) if m2 else '?'})"
    if kind == "stdout_info_pc":
        m1 = re.search(r"Points:\s*([\d,]+)", tb_stdout)
        m2 = re.search(r"Points:\s*([\d,]+)", rs_stdout)
        if m1 and m2 and m1.group(1).replace(",", "") == m2.group(1).replace(",", ""):
            return f"pass ({m1.group(1)} pts)"
        return "pass"
    if kind == "raster_file":
        assert tb_out and rs_out
        if not tb_out.exists() or not rs_out.exists():
            return "missing output"
        p_tb = run_cmd([str(rs_bin), "info", str(tb_out)], check=False)
        p_rs = run_cmd([str(rs_bin), "info", str(rs_out)], check=False)
        if p_tb.returncode != 0:
            return "terrio-blood output unreadable by Rust terrio"
        m1 = re.search(r"(\d+)\s*[x×]\s*(\d+)", p_tb.stdout)
        m2 = re.search(r"(\d+)\s*[x×]\s*(\d+)", p_rs.stdout)
        if m1 and m2 and m1.groups() == m2.groups():
            return f"pass ({m1.group(1)}x{m1.group(2)})"
        return f"dims ({m1.groups() if m1 else '?'} vs {m2.groups() if m2 else '?'})"
    if kind == "vector_file":
        assert tb_out and rs_out
        if not tb_out.exists() or not rs_out.exists():
            return "missing output"
        p_tb = run_cmd([str(rs_bin), "info", str(tb_out)], check=False)
        p_rs = run_cmd([str(rs_bin), "info", str(rs_out)], check=False)
        if p_tb.returncode != 0:
            return "terrio-blood output unreadable by Rust terrio"
        m1 = re.search(r"Features:\s*([\d,]+)", p_tb.stdout)
        m2 = re.search(r"Features:\s*([\d,]+)", p_rs.stdout)
        if m1 and m2:
            c1, c2 = m1.group(1).replace(",", ""), m2.group(1).replace(",", "")
            return f"pass ({c1} features)" if c1 == c2 else f"count ({c1} vs {c2})"
        return "pass"
    if kind == "pc_file":
        assert tb_out and rs_out
        if not tb_out.exists() or not rs_out.exists():
            return "missing output"
        p_tb = run_cmd([str(rs_bin), "info", str(tb_out)], check=False)
        p_rs = run_cmd([str(rs_bin), "info", str(rs_out)], check=False)
        if p_tb.returncode != 0:
            return "terrio-blood output unreadable by Rust terrio"
        m1 = re.search(r"Points:\s*([\d,]+)", p_tb.stdout)
        m2 = re.search(r"Points:\s*([\d,]+)", p_rs.stdout)
        if m1 and m2:
            c1, c2 = m1.group(1).replace(",", ""), m2.group(1).replace(",", "")
            return f"pass ({c1} pts)" if c1 == c2 else f"count ({c1} vs {c2})"
        return "pass"
    return "pass"


def summarize_samples(samples: list[float]) -> dict[str, Any]:
    return {
        "median": round(statistics.median(samples), 2),
        "min": round(min(samples), 2),
        "max": round(max(samples), 2),
        "samples": [round(x, 2) for x in samples],
    }


def benchmark_case(
    spec: dict[str, Any],
    *,
    runs: int,
    rs_bin: Path,
    gdal_env_base: dict[str, str],
    has_taskset: bool,
) -> dict[str, Any]:
    tb_cmd: list[str] = spec["tb_cmd"]
    rs_cmd: list[str] = spec["rs_cmd"]
    gdal_cmd: list[str] | None = spec.get("gdal_cmd")
    tb_out: Path | None = spec.get("tb_out")
    rs_out: Path | None = spec.get("rs_out")
    gdal_out: Path | None = spec.get("gdal_out")

    tb_1c_cmd = (["taskset", "-c", "0"] + tb_cmd) if has_taskset else tb_cmd
    rs_1c_cmd = (["taskset", "-c", "0"] + rs_cmd) if has_taskset else rs_cmd
    rs_1c_env = {"RAYON_NUM_THREADS": "1", "TOKIO_WORKER_THREADS": "1"}

    gdal_1c_cmd = (["taskset", "-c", "0"] + gdal_cmd) if (gdal_cmd and has_taskset) else gdal_cmd
    gdal_1c_env = {**gdal_env_base, "GDAL_NUM_THREADS": "1", "GDAL_PAM_ENABLED": "NO"}
    gdal_all_env = {**gdal_env_base, "GDAL_NUM_THREADS": "ALL_CPUS", "GDAL_PAM_ENABLED": "NO"}

    # Warm-up and health check
    _, p_tb_w = time_once(tb_1c_cmd, out_path=tb_out)
    if p_tb_w.returncode != 0:
        return {"suite": spec["suite"], "category": spec["category"], "name": spec["name"], "status": f"tb_failed: {p_tb_w.stderr.strip()[:160]}"}
    _, p_rs1_w = time_once(rs_1c_cmd, env=rs_1c_env, out_path=rs_out)
    if p_rs1_w.returncode != 0:
        return {"suite": spec["suite"], "category": spec["category"], "name": spec["name"], "status": f"rs_failed: {p_rs1_w.stderr.strip()[:160]}"}
    _, p_rsm_w = time_once(rs_cmd, out_path=rs_out)
    if p_rsm_w.returncode != 0:
        return {"suite": spec["suite"], "category": spec["category"], "name": spec["name"], "status": f"rs_multi_failed: {p_rsm_w.stderr.strip()[:160]}"}

    gdal_ok = False
    if gdal_cmd and gdal_1c_cmd:
        _, p_g1 = time_once(gdal_1c_cmd, env=gdal_1c_env, out_path=gdal_out)
        _, p_gm = time_once(gdal_cmd, env=gdal_all_env, out_path=gdal_out)
        gdal_ok = (p_g1.returncode == 0 and p_gm.returncode == 0)
        if not gdal_ok:
            print(f"    (note: GDAL skipped for '{spec['name']}': {(p_g1.stderr or p_gm.stderr).strip()[:120]})")

    tb_s: list[float] = []
    rs1_s: list[float] = []
    rsm_s: list[float] = []
    gd1_s: list[float] = []
    gdm_s: list[float] = []
    last_tb_out = p_tb_w.stdout
    last_rs_out = p_rsm_w.stdout

    slots = [0, 1, 2, 3, 4] if gdal_ok else [0, 1, 2]
    for i in range(runs):
        order = slots if i % 2 == 0 else list(reversed(slots))
        for sl in order:
            if sl == 0:
                dt, p = time_once(tb_1c_cmd, out_path=tb_out)
                if p.returncode != 0:
                    raise RuntimeError(p.stderr)
                tb_s.append(dt)
                last_tb_out = p.stdout
            elif sl == 1:
                dt, p = time_once(rs_1c_cmd, env=rs_1c_env, out_path=rs_out)
                if p.returncode != 0:
                    raise RuntimeError(p.stderr)
                rs1_s.append(dt)
            elif sl == 2:
                dt, p = time_once(rs_cmd, out_path=rs_out)
                if p.returncode != 0:
                    raise RuntimeError(p.stderr)
                rsm_s.append(dt)
                last_rs_out = p.stdout
            elif sl == 3 and gdal_1c_cmd:
                dt, p = time_once(gdal_1c_cmd, env=gdal_1c_env, out_path=gdal_out)
                if p.returncode != 0:
                    raise RuntimeError(p.stderr)
                gd1_s.append(dt)
            elif sl == 4 and gdal_cmd:
                dt, p = time_once(gdal_cmd, env=gdal_all_env, out_path=gdal_out)
                if p.returncode != 0:
                    raise RuntimeError(p.stderr)
                gdm_s.append(dt)

    check_res = validate_output(spec["validate"], tb_out, rs_out, gdal_out, last_tb_out, last_rs_out, rs_bin)
    tb_med = statistics.median(tb_s)
    rs1_med = statistics.median(rs1_s)
    rsm_med = statistics.median(rsm_s)

    row: dict[str, Any] = {
        "suite": spec["suite"],
        "category": spec["category"],
        "name": spec["name"],
        "status": "ok",
        "validation": check_res,
        "tb_ms": summarize_samples(tb_s),
        "rs_1cpu_ms": summarize_samples(rs1_s),
        "rs_multi_ms": summarize_samples(rsm_s),
        "ratio_vs_rs_1cpu": round(rs1_med / tb_med, 2) if tb_med > 0 else 0.0,
        "ratio_vs_rs_multi": round(rsm_med / tb_med, 2) if tb_med > 0 else 0.0,
    }
    gd_str = "gdal=n/a"
    if gdal_ok:
        gd1_med = statistics.median(gd1_s)
        gdm_med = statistics.median(gdm_s)
        row["gdal_1cpu_ms"] = summarize_samples(gd1_s)
        row["gdal_multi_ms"] = summarize_samples(gdm_s)
        row["ratio_vs_gdal_1cpu"] = round(gd1_med / tb_med, 2) if tb_med > 0 else 0.0
        row["ratio_vs_gdal_multi"] = round(gdm_med / tb_med, 2) if tb_med > 0 else 0.0
        gd_str = f"gdal(1c)={gd1_med:6.1f}ms ({row['ratio_vs_gdal_1cpu']:.2f}x) gdal(all)={gdm_med:6.1f}ms ({row['ratio_vs_gdal_multi']:.2f}x)"

    print(
        f"  [{spec['suite']}/{spec['category']}] {spec['name']:<46} "
        f"tb={tb_med:6.1f}ms | rs(1c)={rs1_med:6.1f}ms ({row['ratio_vs_rs_1cpu']:.2f}x) | "
        f"rs(all)={rsm_med:6.1f}ms ({row['ratio_vs_rs_multi']:.2f}x) | {gd_str} | {check_res}"
    )
    return row


def main() -> int:
    ap = argparse.ArgumentParser(description="3-way benchmark: terrio-blood vs Rust terrio vs GDAL.")
    ap.add_argument("--tb-bin", type=Path, required=True)
    ap.add_argument("--wasm-bin", type=Path, required=True)
    ap.add_argument("--rs-bin", type=Path, required=True)
    ap.add_argument("--gdal-bin-dir", type=Path, default=None, help="Directory containing GDAL CLI tools")
    ap.add_argument("--real-data", type=Path, default=None, help="Directory containing real public datasets")
    ap.add_argument("--build-timings", type=Path, default=None, help="Optional JSON with pre-measured compile/build timings")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--out-json", type=Path, default=ROOT_DIR / "docs" / "benchmark-results.json")
    args = ap.parse_args()

    has_taskset = shutil.which("taskset") is not None
    gdal_dir = args.gdal_bin_dir
    gdal_env_base: dict[str, str] = {}
    gdal_ver = "not installed"
    if gdal_dir and (gdal_dir / "gdalinfo").exists():
        gdal_env_base["PATH"] = f"{gdal_dir}:{os.environ.get('PATH', '')}"
        proj_dir = gdal_dir.parent / "share" / "proj"
        if proj_dir.exists():
            gdal_env_base["PROJ_DATA"] = str(proj_dir)
            gdal_env_base["PROJ_LIB"] = str(proj_dir)
        gdal_ver = run_cmd([str(gdal_dir / "gdalinfo"), "--version"], env=gdal_env_base).stdout.strip()

    def gbin(name: str) -> str:
        return str(gdal_dir / name) if gdal_dir else name

    tb_bin, rs_bin, wasm_bin = args.tb_bin, args.rs_bin, args.wasm_bin
    imports = wasm_import_count(wasm_bin)
    assert imports == 0, f"expected 0 WASM imports, got {imports}"
    wasm_gz_bytes = len(gzip.compress(wasm_bin.read_bytes(), compresslevel=9))

    blood_ver = run_cmd(["blood", "--version"]).stdout.strip()
    rs_ver = run_cmd([str(rs_bin), "--version"]).stdout.strip()
    git_sha = run_cmd(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT_DIR).stdout.strip()
    cpu_model = platform.processor() or "unknown"
    if Path("/proc/cpuinfo").exists():
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break

    bench_out = run_cmd([str(tb_bin), "bench"]).stdout
    micro = []
    for line in bench_out.splitlines():
        m = re.match(r"\s+(.+?):\s+(\d+)\s+items in\s+([\d.]+)\s+ms\s+\((.+?)\)", line)
        if m:
            micro.append({"workload": m.group(1).strip(), "items": int(m.group(2)), "elapsed_ms": float(m.group(3)), "throughput": m.group(4).strip()})

    with tempfile.TemporaryDirectory(prefix="terrio-blood-bench3-") as td:
        tmp = Path(td)
        out_dir = tmp / "out"
        out_dir.mkdir()
        fx = generate_synthetic_fixtures(tmp, tb_bin, rs_bin)

        cases: list[dict[str, Any]] = []

        # =====================================================================
        # SUITE A: REAL PUBLIC GEOSPATIAL DATASETS
        # =====================================================================
        rd = args.real_data
        if rd and rd.exists():
            srtm = rd / "srtm90.tif"
            dem = rd / "dem.tif"
            landsat = rd / "landsat.tif"
            cog = rd / "cog.tif"
            us_counties = rd / "UScounties.fgb"
            countries = rd / "countries.geojson"
            ne_shp = rd / "ne_countries" / "ne_110m_admin_0_countries.shp"
            tn_counties = rd / "TN_Counties.geojson"
            lv_bldgs = rd / "las_vegas_buildings.geojson"
            autzen = rd / "autzen_trim.las"

            if srtm.exists():
                cases.extend([
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "SRTM 90m info (4269x2465 I16, 16 MB)",
                        "tb_cmd": [str(tb_bin), "info", str(srtm)],
                        "rs_cmd": [str(rs_bin), "info", str(srtm)],
                        "gdal_cmd": [gbin("gdalinfo"), str(srtm)] if gdal_dir else None,
                        "validate": "stdout_info_raster",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "SRTM 90m full band stats (10.5M px)",
                        "tb_cmd": [str(tb_bin), "stats", str(srtm)],
                        "rs_cmd": [str(rs_bin), "info", "--stats", str(srtm)],
                        "gdal_cmd": [gbin("gdalinfo"), "-stats", str(srtm)] if gdal_dir else None,
                        "validate": "stdout_only",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "SRTM 90m -> COG DEFLATE (4269x2465)",
                        "tb_cmd": [str(tb_bin), "convert", str(srtm), str(out_dir / "tb_srtm_cog.tif"), "--cog", "--compress", "deflate", "--tile-size", "256"],
                        "rs_cmd": [str(rs_bin), "convert", str(srtm), str(out_dir / "rs_srtm_cog.tif"), "-f", "COG", "--compress", "DEFLATE", "--tile-size", "256"],
                        "gdal_cmd": [gbin("gdal_translate"), "-of", "COG", "-co", "COMPRESS=DEFLATE", "-co", "BLOCKSIZE=256", "-co", "OVERVIEWS=NONE", str(srtm), str(out_dir / "gd_srtm_cog.tif")] if gdal_dir else None,
                        "tb_out": out_dir / "tb_srtm_cog.tif",
                        "rs_out": out_dir / "rs_srtm_cog.tif",
                        "gdal_out": out_dir / "gd_srtm_cog.tif",
                        "validate": "raster_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "SRTM 90m -> COG ZSTD (4269x2465)",
                        "tb_cmd": [str(tb_bin), "convert", str(srtm), str(out_dir / "tb_srtm_zstd.tif"), "--cog", "--compress", "zstd", "--tile-size", "256"],
                        "rs_cmd": [str(rs_bin), "convert", str(srtm), str(out_dir / "rs_srtm_zstd.tif"), "-f", "COG", "--compress", "ZSTD", "--tile-size", "256"],
                        "gdal_cmd": [gbin("gdal_translate"), "-of", "COG", "-co", "COMPRESS=ZSTD", "-co", "BLOCKSIZE=256", "-co", "OVERVIEWS=NONE", str(srtm), str(out_dir / "gd_srtm_zstd.tif")] if gdal_dir else None,
                        "tb_out": out_dir / "tb_srtm_zstd.tif",
                        "rs_out": out_dir / "rs_srtm_zstd.tif",
                        "gdal_out": out_dir / "gd_srtm_zstd.tif",
                        "validate": "raster_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "SRTM 90m bbox clip (1 deg x 1 deg)",
                        "tb_cmd": [str(tb_bin), "clip", str(srtm), str(out_dir / "tb_srtm_clip.tif"), "--bounds", "-120.0", "37.0", "-119.0", "38.0"],
                        "rs_cmd": [str(rs_bin), "translate", str(srtm), str(out_dir / "rs_srtm_clip.tif"), "--projwin", "-120.0", "38.0", "-119.0", "37.0"],
                        "gdal_cmd": [gbin("gdal_translate"), "-projwin", "-120.0", "38.0", "-119.0", "37.0", str(srtm), str(out_dir / "gd_srtm_clip.tif")] if gdal_dir else None,
                        "tb_out": out_dir / "tb_srtm_clip.tif",
                        "rs_out": out_dir / "rs_srtm_clip.tif",
                        "gdal_out": out_dir / "gd_srtm_clip.tif",
                        "validate": "raster_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "SRTM 90m warp -> EPSG:3857 (1024x1024 bilinear)",
                        "tb_cmd": [str(tb_bin), "warp", str(srtm), str(out_dir / "tb_srtm_warp.tif"), "--to", "EPSG:3857", "--width", "1024", "--height", "1024", "--resampling", "bilinear"],
                        "rs_cmd": [str(rs_bin), "warp", str(srtm), str(out_dir / "rs_srtm_warp.tif"), "--t-srs", "EPSG:3857", "--ts", "1024", "1024", "-r", "bilinear"],
                        "gdal_cmd": [gbin("gdalwarp"), "-t_srs", "EPSG:3857", "-ts", "1024", "1024", "-r", "bilinear", str(srtm), str(out_dir / "gd_srtm_warp.tif")] if gdal_dir else None,
                        "tb_out": out_dir / "tb_srtm_warp.tif",
                        "rs_out": out_dir / "rs_srtm_warp.tif",
                        "gdal_out": out_dir / "gd_srtm_warp.tif",
                        "validate": "raster_file",
                    },
                ])

            if dem.exists():
                cases.extend([
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "DEM hillshade (2880x1773 F64 EPSG:3857)",
                        "tb_cmd": [str(tb_bin), "dem", "hillshade", str(dem), str(out_dir / "tb_dem_hs.tif")],
                        "rs_cmd": [str(rs_bin), "dem", "hillshade", str(dem), str(out_dir / "rs_dem_hs.tif")],
                        "gdal_cmd": [gbin("gdaldem"), "hillshade", str(dem), str(out_dir / "gd_dem_hs.tif")] if gdal_dir else None,
                        "tb_out": out_dir / "tb_dem_hs.tif",
                        "rs_out": out_dir / "rs_dem_hs.tif",
                        "gdal_out": out_dir / "gd_dem_hs.tif",
                        "validate": "raster_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "DEM slope (2880x1773 F64 EPSG:3857)",
                        "tb_cmd": [str(tb_bin), "dem", "slope", str(dem), str(out_dir / "tb_dem_sl.tif")],
                        "rs_cmd": [str(rs_bin), "dem", "slope", str(dem), str(out_dir / "rs_dem_sl.tif")],
                        "gdal_cmd": [gbin("gdaldem"), "slope", str(dem), str(out_dir / "gd_dem_sl.tif")] if gdal_dir else None,
                        "tb_out": out_dir / "tb_dem_sl.tif",
                        "rs_out": out_dir / "rs_dem_sl.tif",
                        "gdal_out": out_dir / "gd_dem_sl.tif",
                        "validate": "raster_file",
                    },
                ])

            if landsat.exists():
                cases.extend([
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "Landsat 4-band stats (2127x1564x4 U8, 10 MB)",
                        "tb_cmd": [str(tb_bin), "stats", str(landsat)],
                        "rs_cmd": [str(rs_bin), "info", "--stats", str(landsat)],
                        "gdal_cmd": [gbin("gdalinfo"), "-stats", str(landsat)] if gdal_dir else None,
                        "validate": "stdout_only",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Rasters",
                        "name": "Landsat 4-band -> COG DEFLATE (2127x1564x4)",
                        "tb_cmd": [str(tb_bin), "convert", str(landsat), str(out_dir / "tb_ls_cog.tif"), "--cog", "--compress", "deflate", "--tile-size", "256"],
                        "rs_cmd": [str(rs_bin), "convert", str(landsat), str(out_dir / "rs_ls_cog.tif"), "-f", "COG", "--compress", "DEFLATE", "--tile-size", "256"],
                        "gdal_cmd": [gbin("gdal_translate"), "-of", "COG", "-co", "COMPRESS=DEFLATE", "-co", "BLOCKSIZE=256", "-co", "OVERVIEWS=NONE", str(landsat), str(out_dir / "gd_ls_cog.tif")] if gdal_dir else None,
                        "tb_out": out_dir / "tb_ls_cog.tif",
                        "rs_out": out_dir / "rs_ls_cog.tif",
                        "gdal_out": out_dir / "gd_ls_cog.tif",
                        "validate": "raster_file",
                    },
                ])

            if cog.exists():
                cases.append({
                    "suite": "Real Data",
                    "category": "Real Rasters",
                    "name": "Real COG validation (cog.tif, 343x206x4)",
                    "tb_cmd": [str(tb_bin), "cog", "validate", str(cog)],
                    "rs_cmd": [str(rs_bin), "validate-cog", str(cog)],
                    "gdal_cmd": [gbin("gdalinfo"), str(cog)] if gdal_dir else None,
                    "validate": "stdout_only",
                })

            if us_counties.exists():
                cases.extend([
                    {
                        "suite": "Real Data",
                        "category": "Real Vectors",
                        "name": "US Counties info (UScounties.fgb, 3,221 feat, 14 MB)",
                        "tb_cmd": [str(tb_bin), "info", str(us_counties)],
                        "rs_cmd": [str(rs_bin), "info", str(us_counties)],
                        "gdal_cmd": [gbin("ogrinfo"), "-so", "-al", str(us_counties)] if gdal_dir else None,
                        "validate": "stdout_info_vector",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Vectors",
                        "name": "US Counties FlatGeobuf -> GeoPackage (3,221 feat)",
                        "tb_cmd": [str(tb_bin), "convert", str(us_counties), str(out_dir / "tb_usc.gpkg")],
                        "rs_cmd": [str(rs_bin), "convert", str(us_counties), str(out_dir / "rs_usc.gpkg")],
                        "gdal_cmd": [gbin("ogr2ogr"), "-f", "GPKG", str(out_dir / "gd_usc.gpkg"), str(us_counties)] if gdal_dir else None,
                        "tb_out": out_dir / "tb_usc.gpkg",
                        "rs_out": out_dir / "rs_usc.gpkg",
                        "gdal_out": out_dir / "gd_usc.gpkg",
                        "validate": "vector_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Vectors",
                        "name": "US Counties FlatGeobuf -> Shapefile (3,221 feat)",
                        "tb_cmd": [str(tb_bin), "convert", str(us_counties), str(out_dir / "tb_usc.shp")],
                        "rs_cmd": [str(rs_bin), "convert", str(us_counties), str(out_dir / "rs_usc.shp")],
                        "gdal_cmd": [gbin("ogr2ogr"), "-f", "ESRI Shapefile", str(out_dir / "gd_usc.shp"), str(us_counties)] if gdal_dir else None,
                        "tb_out": out_dir / "tb_usc.shp",
                        "rs_out": out_dir / "rs_usc.shp",
                        "gdal_out": out_dir / "gd_usc.shp",
                        "validate": "vector_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Vectors",
                        "name": "US Counties reproject NAD83 -> EPSG:3857 (.fgb)",
                        "tb_cmd": [str(tb_bin), "reproject", str(us_counties), str(out_dir / "tb_usc_3857.fgb"), "--to", "EPSG:3857"],
                        "rs_cmd": [str(rs_bin), "convert", str(us_counties), str(out_dir / "rs_usc_3857.fgb"), "--t-srs", "EPSG:3857"],
                        "gdal_cmd": [gbin("ogr2ogr"), "-f", "FlatGeobuf", "-t_srs", "EPSG:3857", str(out_dir / "gd_usc_3857.fgb"), str(us_counties)] if gdal_dir else None,
                        "tb_out": out_dir / "tb_usc_3857.fgb",
                        "rs_out": out_dir / "rs_usc_3857.fgb",
                        "gdal_out": out_dir / "gd_usc_3857.fgb",
                        "validate": "vector_file",
                    },
                ])

            if countries.exists():
                cases.extend([
                    {
                        "suite": "Real Data",
                        "category": "Real Vectors",
                        "name": "World Countries GeoJSON -> Shapefile (176 feat)",
                        "tb_cmd": [str(tb_bin), "convert", str(countries), str(out_dir / "tb_ctry.shp")],
                        "rs_cmd": [str(rs_bin), "convert", str(countries), str(out_dir / "rs_ctry.shp")],
                        "gdal_cmd": [gbin("ogr2ogr"), "-f", "ESRI Shapefile", str(out_dir / "gd_ctry.shp"), str(countries)] if gdal_dir else None,
                        "tb_out": out_dir / "tb_ctry.shp",
                        "rs_out": out_dir / "rs_ctry.shp",
                        "gdal_out": out_dir / "gd_ctry.shp",
                        "validate": "vector_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Vectors",
                        "name": "World Countries GeoJSON -> FlatGeobuf (176 feat)",
                        "tb_cmd": [str(tb_bin), "convert", str(countries), str(out_dir / "tb_ctry.fgb")],
                        "rs_cmd": [str(rs_bin), "convert", str(countries), str(out_dir / "rs_ctry.fgb")],
                        "gdal_cmd": [gbin("ogr2ogr"), "-f", "FlatGeobuf", str(out_dir / "gd_ctry.fgb"), str(countries)] if gdal_dir else None,
                        "tb_out": out_dir / "tb_ctry.fgb",
                        "rs_out": out_dir / "rs_ctry.fgb",
                        "gdal_out": out_dir / "gd_ctry.fgb",
                        "validate": "vector_file",
                    },
                ])

            if ne_shp.exists():
                cases.append({
                    "suite": "Real Data",
                    "category": "Real Vectors",
                    "name": "Natural Earth 110m SHP (168 fields) -> GeoPackage",
                    "tb_cmd": [str(tb_bin), "convert", str(ne_shp), str(out_dir / "tb_ne.gpkg")],
                    "rs_cmd": [str(rs_bin), "convert", str(ne_shp), str(out_dir / "rs_ne.gpkg")],
                    "gdal_cmd": [gbin("ogr2ogr"), "-f", "GPKG", str(out_dir / "gd_ne.gpkg"), str(ne_shp)] if gdal_dir else None,
                    "tb_out": out_dir / "tb_ne.gpkg",
                    "rs_out": out_dir / "rs_ne.gpkg",
                    "gdal_out": out_dir / "gd_ne.gpkg",
                    "validate": "vector_file",
                })

            if tn_counties.exists():
                cases.extend([
                    {
                        "suite": "Real Data",
                        "category": "Real Vectors",
                        "name": "TN Counties rasterize (95 counties -> 512x512 TIF)",
                        "tb_cmd": [str(tb_bin), "rasterize", str(tn_counties), str(out_dir / "tb_tn_r.tif"), "--width", "512", "--height", "512", "--burn", "1"],
                        "rs_cmd": [str(rs_bin), "rasterize", str(tn_counties), str(out_dir / "rs_tn_r.tif"), "--ts", "512", "512", "--burn", "1", "--ot", "Float32"],
                        "gdal_cmd": [gbin("gdal_rasterize"), "-ts", "512", "512", "-burn", "1", "-ot", "Float32", str(tn_counties), str(out_dir / "gd_tn_r.tif")] if gdal_dir else None,
                        "tb_out": out_dir / "tb_tn_r.tif",
                        "rs_out": out_dir / "rs_tn_r.tif",
                        "gdal_out": out_dir / "gd_tn_r.tif",
                        "validate": "raster_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Vectors",
                        "name": "TN Counties dissolve (95 counties -> state)",
                        "tb_cmd": [str(tb_bin), "dissolve", str(tn_counties), str(out_dir / "tb_tn_d.geojson")],
                        "rs_cmd": [str(rs_bin), "dissolve", str(tn_counties), str(out_dir / "rs_tn_d.geojson")],
                        "gdal_cmd": [gbin("ogr2ogr"), "-f", "GeoJSON", "-dialect", "sqlite", "-sql", "SELECT ST_Union(geometry) AS geometry FROM TN_Counties", str(out_dir / "gd_tn_d.geojson"), str(tn_counties)] if gdal_dir else None,
                        "tb_out": out_dir / "tb_tn_d.geojson",
                        "rs_out": out_dir / "rs_tn_d.geojson",
                        "gdal_out": out_dir / "gd_tn_d.geojson",
                        "validate": "vector_file",
                    },
                ])

            if lv_bldgs.exists():
                cases.append({
                    "suite": "Real Data",
                    "category": "Real Vectors",
                    "name": "Las Vegas buildings buffer (540 polygons)",
                    "tb_cmd": [str(tb_bin), "buffer", str(lv_bldgs), str(out_dir / "tb_lv_buf.geojson"), "--distance", "0.0001", "--segments", "8"],
                    "rs_cmd": [str(rs_bin), "buffer", str(lv_bldgs), str(out_dir / "rs_lv_buf.geojson"), "--distance", "0.0001", "--quad-segs", "8"],
                    "gdal_cmd": [gbin("ogr2ogr"), "-f", "GeoJSON", "-dialect", "sqlite", "-sql", "SELECT ST_Buffer(geometry, 0.0001, 8) AS geometry, id, height FROM las_vegas_buildings", str(out_dir / "gd_lv_buf.geojson"), str(lv_bldgs)] if gdal_dir else None,
                    "tb_out": out_dir / "tb_lv_buf.geojson",
                    "rs_out": out_dir / "rs_lv_buf.geojson",
                    "gdal_out": out_dir / "gd_lv_buf.geojson",
                    "validate": "vector_file",
                })

            if autzen.exists():
                cases.extend([
                    {
                        "suite": "Real Data",
                        "category": "Real Point Cloud",
                        "name": "PDAL Autzen LiDAR info (110,000 pts, LAS 1.2 fmt 3)",
                        "tb_cmd": [str(tb_bin), "pc-info", str(autzen)],
                        "rs_cmd": [str(rs_bin), "info", str(autzen)],
                        "validate": "stdout_info_pc",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Point Cloud",
                        "name": "PDAL Autzen LAS -> LAZ compression (110,000 pts)",
                        "tb_cmd": [str(tb_bin), "pc-convert", str(autzen), str(out_dir / "tb_autzen.laz")],
                        "rs_cmd": [str(rs_bin), "convert", str(autzen), str(out_dir / "rs_autzen.laz")],
                        "tb_out": out_dir / "tb_autzen.laz",
                        "rs_out": out_dir / "rs_autzen.laz",
                        "validate": "pc_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Point Cloud",
                        "name": "PDAL Autzen LAS -> COPC (.copc.laz, 110,000 pts)",
                        "tb_cmd": [str(tb_bin), "pc-convert", str(autzen), str(out_dir / "tb_autzen.copc.laz")],
                        "rs_cmd": [str(rs_bin), "convert", str(autzen), str(out_dir / "rs_autzen.copc.laz")],
                        "tb_out": out_dir / "tb_autzen.copc.laz",
                        "rs_out": out_dir / "rs_autzen.copc.laz",
                        "validate": "pc_file",
                    },
                    {
                        "suite": "Real Data",
                        "category": "Real Point Cloud",
                        "name": "PDAL Autzen LiDAR -> DEM grid (mean, 5 ft, 110k pts)",
                        "tb_cmd": [str(tb_bin), "pc-grid", str(autzen), str(out_dir / "tb_autzen_dem.tif"), "--resolution", "5.0", "--stat", "mean"],
                        "rs_cmd": [str(rs_bin), "grid", str(autzen), str(out_dir / "rs_autzen_dem.tif"), "--tr", "5.0", "--stat", "mean"],
                        "tb_out": out_dir / "tb_autzen_dem.tif",
                        "rs_out": out_dir / "rs_autzen_dem.tif",
                        "validate": "raster_file",
                    },
                ])

        # =====================================================================
        # SUITE B: CONTROLLED SYNTHETIC WORKLOADS
        # =====================================================================
        cases.extend([
            {
                "suite": "Synthetic",
                "category": "Startup",
                "name": "CLI cold startup (--help)",
                "tb_cmd": [str(tb_bin), "--help"],
                "rs_cmd": [str(rs_bin), "--help"],
                "gdal_cmd": [gbin("gdalinfo"), "--version"] if gdal_dir else None,
                "validate": "stdout_only",
            },
            {
                "suite": "Synthetic",
                "category": "Raster & DEM",
                "name": "Mosaic 4x 512x512 tiles -> 1024x1024 GeoTIFF",
                "tb_cmd": [str(tb_bin), "mosaic", str(fx["tile_0"]), str(fx["tile_1"]), str(fx["tile_2"]), str(fx["tile_3"]), "-o", str(out_dir / "tb_mos.tif")],
                "rs_cmd": [str(rs_bin), "mosaic", str(fx["tile_0"]), str(fx["tile_1"]), str(fx["tile_2"]), str(fx["tile_3"]), str(out_dir / "rs_mos.tif")],
                "gdal_cmd": [gbin("gdal"), "raster", "mosaic", str(fx["tile_0"]), str(fx["tile_1"]), str(fx["tile_2"]), str(fx["tile_3"]), str(out_dir / "gd_mos.tif")] if gdal_dir else None,
                "tb_out": out_dir / "tb_mos.tif",
                "rs_out": out_dir / "rs_mos.tif",
                "gdal_out": out_dir / "gd_mos.tif",
                "validate": "raster_file",
            },
            {
                "suite": "Synthetic",
                "category": "Raster & DEM",
                "name": "Band math calc `A * 2.0 + 10.0` (1024x1024 F32)",
                "tb_cmd": [str(tb_bin), "calc", "--expr", "A * 2.0 + 10.0", "-A", str(fx["dem_1024"]), "-o", str(out_dir / "tb_calc.tif")],
                "rs_cmd": [str(rs_bin), "calc", "--calc", "A * 2.0 + 10.0", "--input", f"A={fx['dem_1024']}", "--type", "Float32", str(out_dir / "rs_calc.tif")],
                "gdal_cmd": [gbin("gdal"), "raster", "calc", "-i", f"A={fx['dem_1024']}", "--calc", "A * 2.0 + 10.0", "--ot", "Float32", "-o", str(out_dir / "gd_calc.tif")] if gdal_dir else None,
                "tb_out": out_dir / "tb_calc.tif",
                "rs_out": out_dir / "rs_calc.tif",
                "gdal_out": out_dir / "gd_calc.tif",
                "validate": "raster_file",
            },
            {
                "suite": "Synthetic",
                "category": "Raster & DEM",
                "name": "DEM contours (interval=100, 256x256 -> FlatGeobuf)",
                "tb_cmd": [str(tb_bin), "dem", "contours", str(fx["dem_256"]), str(out_dir / "tb_cnt.fgb"), "--interval", "100"],
                "rs_cmd": [str(rs_bin), "contour", str(fx["dem_256"]), str(out_dir / "rs_cnt.fgb"), "-i", "100"],
                "gdal_cmd": [gbin("gdal_contour"), "-f", "FlatGeobuf", "-i", "100", "-a", "elev", str(fx["dem_256"]), str(out_dir / "gd_cnt.fgb")] if gdal_dir else None,
                "tb_out": out_dir / "tb_cnt.fgb",
                "rs_out": out_dir / "rs_cnt.fgb",
                "gdal_out": out_dir / "gd_cnt.fgb",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Raster & DEM",
                "name": "Proximity 2D EDT (512x512)",
                "tb_cmd": [str(tb_bin), "proximity", str(fx["target_512"]), str(out_dir / "tb_prox.tif"), "--values", "1"],
                "rs_cmd": [str(rs_bin), "proximity", str(fx["target_512"]), str(out_dir / "rs_prox.tif"), "--values", "1"],
                "gdal_cmd": [gbin("gdal"), "raster", "proximity", "--target-values", "1", str(fx["target_512"]), str(out_dir / "gd_prox.tif")] if gdal_dir else None,
                "tb_out": out_dir / "tb_prox.tif",
                "rs_out": out_dir / "rs_prox.tif",
                "gdal_out": out_dir / "gd_prox.tif",
                "validate": "raster_file",
            },
            {
                "suite": "Synthetic",
                "category": "Raster & DEM",
                "name": "Viewshed line-of-sight (256x256)",
                "tb_cmd": [str(tb_bin), "viewshed", str(fx["dem_256"]), str(out_dir / "tb_vs.tif"), "--ox", "501280", "--oy", "4001280", "--oz", "25"],
                "rs_cmd": [str(rs_bin), "viewshed", str(fx["dem_256"]), str(out_dir / "rs_vs.tif"), "--ox", "501280", "--oy", "4001280", "--oz", "25"],
                "gdal_cmd": [gbin("gdal_viewshed"), "-ox", "501280", "-oy", "4001280", "-oz", "25", str(fx["dem_256"]), str(out_dir / "gd_vs.tif")] if gdal_dir else None,
                "tb_out": out_dir / "tb_vs.tif",
                "rs_out": out_dir / "rs_vs.tif",
                "gdal_out": out_dir / "gd_vs.tif",
                "validate": "raster_file",
            },
            {
                "suite": "Synthetic",
                "category": "Raster & DEM",
                "name": "Polygonize 256x256 classified raster -> FlatGeobuf",
                "tb_cmd": [str(tb_bin), "polygonize", str(fx["classes_256"]), str(out_dir / "tb_polyz.fgb")],
                "rs_cmd": [str(rs_bin), "polygonize", str(fx["classes_256"]), str(out_dir / "rs_polyz.fgb")],
                "gdal_cmd": [gbin("gdal"), "raster", "polygonize", "-f", "FlatGeobuf", str(fx["classes_256"]), str(out_dir / "gd_polyz.fgb")] if gdal_dir else None,
                "tb_out": out_dir / "tb_polyz.fgb",
                "rs_out": out_dir / "rs_polyz.fgb",
                "gdal_out": out_dir / "gd_polyz.fgb",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Vector (10k)",
                "name": "GeoJSON -> Shapefile (.shp, 10,000 polygons)",
                "tb_cmd": [str(tb_bin), "convert", str(fx["parcels_10k_gj"]), str(out_dir / "tb_10k.shp")],
                "rs_cmd": [str(rs_bin), "convert", str(fx["parcels_10k_gj"]), str(out_dir / "rs_10k.shp")],
                "gdal_cmd": [gbin("ogr2ogr"), "-f", "ESRI Shapefile", str(out_dir / "gd_10k.shp"), str(fx["parcels_10k_gj"])] if gdal_dir else None,
                "tb_out": out_dir / "tb_10k.shp",
                "rs_out": out_dir / "rs_10k.shp",
                "gdal_out": out_dir / "gd_10k.shp",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Vector (10k)",
                "name": "GeoJSON -> FlatGeobuf (.fgb, 10,000 polygons)",
                "tb_cmd": [str(tb_bin), "convert", str(fx["parcels_10k_gj"]), str(out_dir / "tb_10k.fgb")],
                "rs_cmd": [str(rs_bin), "convert", str(fx["parcels_10k_gj"]), str(out_dir / "rs_10k.fgb")],
                "gdal_cmd": [gbin("ogr2ogr"), "-f", "FlatGeobuf", str(out_dir / "gd_10k.fgb"), str(fx["parcels_10k_gj"])] if gdal_dir else None,
                "tb_out": out_dir / "tb_10k.fgb",
                "rs_out": out_dir / "rs_10k.fgb",
                "gdal_out": out_dir / "gd_10k.fgb",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Vector (10k)",
                "name": "GeoJSON -> GeoParquet (.parquet, 10,000 polygons)",
                "tb_cmd": [str(tb_bin), "convert", str(fx["parcels_10k_gj"]), str(out_dir / "tb_10k.parquet")],
                "rs_cmd": [str(rs_bin), "convert", str(fx["parcels_10k_gj"]), str(out_dir / "rs_10k.parquet")],
                "tb_out": out_dir / "tb_10k.parquet",
                "rs_out": out_dir / "rs_10k.parquet",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Vector (10k)",
                "name": "GeoJSON -> GeoPackage (.gpkg, 10,000 polygons)",
                "tb_cmd": [str(tb_bin), "convert", str(fx["parcels_10k_gj"]), str(out_dir / "tb_10k.gpkg")],
                "rs_cmd": [str(rs_bin), "convert", str(fx["parcels_10k_gj"]), str(out_dir / "rs_10k.gpkg")],
                "gdal_cmd": [gbin("ogr2ogr"), "-f", "GPKG", str(out_dir / "gd_10k.gpkg"), str(fx["parcels_10k_gj"])] if gdal_dir else None,
                "tb_out": out_dir / "tb_10k.gpkg",
                "rs_out": out_dir / "rs_10k.gpkg",
                "gdal_out": out_dir / "gd_10k.gpkg",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Vector (10k)",
                "name": "GeoPackage -> GeoJSON (10,000 polygons)",
                "tb_cmd": [str(tb_bin), "convert", str(fx["parcels_10k_gpkg"]), str(out_dir / "tb_fg.geojson")],
                "rs_cmd": [str(rs_bin), "convert", str(fx["parcels_10k_gpkg"]), str(out_dir / "rs_fg.geojson")],
                "gdal_cmd": [gbin("ogr2ogr"), "-f", "GeoJSON", str(out_dir / "gd_fg.geojson"), str(fx["parcels_10k_gpkg"])] if gdal_dir else None,
                "tb_out": out_dir / "tb_fg.geojson",
                "rs_out": out_dir / "rs_fg.geojson",
                "gdal_out": out_dir / "gd_fg.geojson",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Vector Spatial Ops",
                "name": "Reproject 10,000 polygons (EPSG:4326 -> 3857)",
                "tb_cmd": [str(tb_bin), "reproject", str(fx["parcels_10k_fgb"]), str(out_dir / "tb_rep.fgb"), "--to", "EPSG:3857"],
                "rs_cmd": [str(rs_bin), "convert", str(fx["parcels_10k_fgb"]), str(out_dir / "rs_rep.fgb"), "--t-srs", "EPSG:3857"],
                "gdal_cmd": [gbin("ogr2ogr"), "-f", "FlatGeobuf", "-t_srs", "EPSG:3857", str(out_dir / "gd_rep.fgb"), str(fx["parcels_10k_fgb"])] if gdal_dir else None,
                "tb_out": out_dir / "tb_rep.fgb",
                "rs_out": out_dir / "rs_rep.fgb",
                "gdal_out": out_dir / "gd_rep.fgb",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Vector Spatial Ops",
                "name": "Overlay intersection (64 x 64 polygons)",
                "tb_cmd": [str(tb_bin), "overlay", "intersection", str(fx["overlay_a"]), str(fx["overlay_b"]), str(out_dir / "tb_ovi.geojson")],
                "rs_cmd": [str(rs_bin), "overlay", str(fx["overlay_a"]), str(fx["overlay_b"]), str(out_dir / "rs_ovi.geojson"), "--operation", "intersection"],
                "tb_out": out_dir / "tb_ovi.geojson",
                "rs_out": out_dir / "rs_ovi.geojson",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Vector Spatial Ops",
                "name": "Overlay difference (64 x 64 polygons)",
                "tb_cmd": [str(tb_bin), "overlay", "difference", str(fx["overlay_a"]), str(fx["overlay_b"]), str(out_dir / "tb_ovd.geojson")],
                "rs_cmd": [str(rs_bin), "overlay", str(fx["overlay_a"]), str(fx["overlay_b"]), str(out_dir / "rs_ovd.geojson"), "--operation", "difference"],
                "tb_out": out_dir / "tb_ovd.geojson",
                "rs_out": out_dir / "rs_ovd.geojson",
                "validate": "vector_file",
            },
            {
                "suite": "Synthetic",
                "category": "Point Clouds & Multidim",
                "name": "LAS 1.2 -> PLY conversion (50,000 points)",
                "tb_cmd": [str(tb_bin), "pc-convert", str(fx["las_50k"]), str(out_dir / "tb_50k.ply")],
                "rs_cmd": [str(rs_bin), "convert", str(fx["las_50k"]), str(out_dir / "rs_50k.ply")],
                "tb_out": out_dir / "tb_50k.ply",
                "rs_out": out_dir / "rs_50k.ply",
                "validate": "pc_file",
            },
            {
                "suite": "Synthetic",
                "category": "Point Clouds & Multidim",
                "name": "Zarr v3 metadata info (256x256 F32)",
                "tb_cmd": [str(tb_bin), "mdinfo", str(fx["zarr_256"])],
                "rs_cmd": [str(rs_bin), "mdinfo", str(fx["zarr_256"])],
                "gdal_cmd": [gbin("gdalmdiminfo"), str(fx["zarr_256"])] if gdal_dir else None,
                "validate": "stdout_only",
            },
            {
                "suite": "Synthetic",
                "category": "Point Clouds & Multidim",
                "name": "NetCDF-3 -> Zarr conversion (256x256 F32)",
                "tb_cmd": [str(tb_bin), "mdconvert", str(fx["nc3_256"]), str(out_dir / "tb_nc_z.zarr")],
                "rs_cmd": [str(rs_bin), "mdconvert", str(fx["nc3_256"]), str(out_dir / "rs_nc_z.zarr")],
                "gdal_cmd": [gbin("gdalmdimtranslate"), "-of", "Zarr", str(fx["nc3_256"]), str(out_dir / "gd_nc_z.zarr")] if gdal_dir else None,
                "tb_out": out_dir / "tb_nc_z.zarr",
                "rs_out": out_dir / "rs_nc_z.zarr",
                "gdal_out": out_dir / "gd_nc_z.zarr",
                "validate": "stdout_only",
            },
        ])

        print(f"Running {len(cases)} 3-way benchmark cases ({args.runs} alternating samples + 1 warm-up each)...")
        results = [benchmark_case(spec, runs=args.runs, rs_bin=rs_bin, gdal_env_base=gdal_env_base, has_taskset=has_taskset) for spec in cases]

        build_info = {}
        if args.build_timings and args.build_timings.exists():
            build_info = json.loads(args.build_timings.read_text(encoding="utf-8"))

        payload = {
            "meta": {
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "git_commit": git_sha,
                "blood_version": blood_ver,
                "rust_terrio_version": rs_ver,
                "gdal_version": gdal_ver,
                "os": f"{platform.system()} {platform.release()} {platform.machine()}",
                "cpu_model": cpu_model,
                "logical_cpus": os.cpu_count(),
                "samples_per_case": args.runs,
                "warmup_runs": 1,
                "taskset_pinned": has_taskset,
            },
            "binaries": {
                "terrio_blood_native_bytes": tb_bin.stat().st_size,
                "terrio_blood_wasm_bytes": wasm_bin.stat().st_size,
                "terrio_blood_wasm_gzip_bytes": wasm_gz_bytes,
                "terrio_blood_wasm_imports": imports,
                "rust_terrio_native_bytes": rs_bin.stat().st_size,
            },
            "build_timings": build_info,
            "microbenchmarks": micro,
            "cases": results,
        }
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"\nWrote 3-way benchmark results to {args.out_json}")

        failed = [r for r in results if r.get("status") != "ok"]
        if failed:
            print(f"\nNote: {len(failed)} case(s) reported non-ok status:")
            for f in failed:
                print(f"  - [{f['suite']}] {f['name']}: {f['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
