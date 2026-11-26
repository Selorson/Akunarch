"""
Akunarch v2.1 — Canonical AAA Monument Baker (Blender 5.2 + Cycles OptiX + Draco GLB).

Law #7 Compliance:
  - Strictly BANS all 12 deprecated archived scripts in `E:\\Tools-3D\\scripts\\archived_selorson_monuments\\`.
  - Retains ONLY the author-approved `assemble_temple_zyberon.py` (+ shared `_aaa_monument_kit.py`),
    and dispatches all newly engineered 1:1 concept-faithful monuments from `E:\\Akunarch\\bin\\scripts\\monuments\\`.

Usage:
  blender.exe --background --python E:\\Akunarch\\bin\\scripts\\bake_canonical_monument.py -- <slug> <out_glb>
"""

import shutil
import sys
import tempfile
from pathlib import Path

KIT_AND_ZYBERON_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
AKUNARCH_MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
DEFAULT_BAKED_DIR = Path(r"E:\Tools-3D\baked_pbr")

# Law #7: ONLY `temple-of-zyberon` from the legacy folder + clean v2.1 scripts in `E:\Akunarch\bin\scripts\monuments\`
SLUG_TO_SCRIPT: dict[str, Path] = {
    "temple-of-zyberon": AKUNARCH_MONUMENTS_DIR / "assemble_temple_of_zyberon.py",
    "singularity-stonehenge-avalon": AKUNARCH_MONUMENTS_DIR / "assemble_singularity_stonehenge_avalon.py",
    "avalon-mage-sanctum": AKUNARCH_MONUMENTS_DIR / "assemble_avalon_mage_sanctum.py",
    "singularity-samos-olympus": AKUNARCH_MONUMENTS_DIR / "assemble_samos_olympus.py",
    "eryndor-clocktower-concept": AKUNARCH_MONUMENTS_DIR / "assemble_eryndor_clocktower.py",
    "eldarin-sanctuary-village": AKUNARCH_MONUMENTS_DIR / "assemble_eldarin_sanctuary_village.py",
    "crescent-ward-altar": AKUNARCH_MONUMENTS_DIR / "assemble_crescent_ward_altar.py",
    "behadona-nilanda": AKUNARCH_MONUMENTS_DIR / "assemble_behadona_nilanda.py",
    "sky-sanctum-spire": AKUNARCH_MONUMENTS_DIR / "assemble_sky_sanctum_spire.py",
    "singularity-kyoto-sanctuary": AKUNARCH_MONUMENTS_DIR / "assemble_singularity_kyoto_sanctuary.py",
    "singularity-nam-bo-forest": AKUNARCH_MONUMENTS_DIR / "assemble_singularity_nam_bo_forest.py",
    "eryndor-spiral-city": AKUNARCH_MONUMENTS_DIR / "assemble_eryndor_spiral_city.py",
    "singularity-ganges-kalyan": AKUNARCH_MONUMENTS_DIR / "assemble_singularity_ganges_kalyan.py",
    "singularity-mount-meru": AKUNARCH_MONUMENTS_DIR / "assemble_singularity_mount_meru.py",
    "singularity-dun-scaith": AKUNARCH_MONUMENTS_DIR / "assemble_singularity_dun_scaith.py",
    "singularity-grey-ash-buffer": AKUNARCH_MONUMENTS_DIR / "assemble_singularity_grey_ash_buffer.py",
    "khu9-futuristic-laser-lab": AKUNARCH_MONUMENTS_DIR / "assemble_khu9_futuristic_laser_lab.py",
    "khu9-underground-lab": AKUNARCH_MONUMENTS_DIR / "assemble_khu9_underground_lab.py",
}


def parse_blender_cli_args() -> tuple[str, Path]:
    argv = sys.argv
    if "--" not in argv:
        raise SystemExit("Usage: blender --background --python bake_canonical_monument.py -- <slug> <out_glb>")
    tail = argv[argv.index("--") + 1 :]
    if len(tail) < 2:
        raise SystemExit("Expected <slug> and <out_glb> after '--'")
    slug = tail[0].strip()
    out_glb = Path(tail[1]).resolve()
    return slug, out_glb


def main() -> None:
    slug, out_glb = parse_blender_cli_args()
    script_path = SLUG_TO_SCRIPT.get(slug)
    if not script_path:
        raise SystemExit(
            f"Unknown canonical monument slug '{slug}'. Supported canonical recipes: {sorted(SLUG_TO_SCRIPT)}"
        )

    if not script_path.is_file():
        raise SystemExit(f"Canonical recipe script not found: {script_path}")

    out_glb.parent.mkdir(parents=True, exist_ok=True)
    tmp_baked = Path(tempfile.mkdtemp(prefix=f"akunarch_bake_{slug}_"))

    for extra_path in (str(AKUNARCH_MONUMENTS_DIR), str(KIT_AND_ZYBERON_DIR)):
        if extra_path not in sys.path:
            sys.path.insert(0, extra_path)

    try:
        import _aaa_monument_kit as kit

        kit.BAKED_DIR = tmp_baked
        kit.MODELS_OUT_DIR = out_glb.parent

        source_code = script_path.read_text(encoding="utf-8")

        if slug == "temple-of-zyberon":
            source_code = source_code.replace(
                'BAKED_DIR = Path(r"E:\\Tools-3D\\baked_pbr")',
                f'BAKED_DIR = Path(r"{tmp_baked}")',
            )
            source_code = source_code.replace(
                'OUT_GLB = Path(r"E:\\Selorson-Ecosystem\\Selorson\\frontend-v3\\static\\world\\models\\temple-of-zyberon.glb")',
                f'OUT_GLB = Path(r"{out_glb}")',
            )

        exec_globals = {
            "__name__": "__main__",
            "__file__": str(script_path),
            "AKUNARCH_OUT_GLB": str(out_glb),
            "AKUNARCH_BAKED_DIR": str(tmp_baked),
        }
        saved_argv = sys.argv[:]
        if "--" in sys.argv:
            sys.argv = [*sys.argv[: sys.argv.index("--") + 1], str(out_glb)]
        try:
            exec(compile(source_code, str(script_path), "exec"), exec_globals)
        finally:
            sys.argv = saved_argv

        if not out_glb.is_file() or out_glb.stat().st_size < 1024:
            raise RuntimeError(f"Expected output GLB missing or empty: {out_glb}")

        if out_glb.parent.name.lower() != "_master":
            stale_master = out_glb.parent / "_master" / out_glb.name
            if stale_master.is_file():
                import time

                hist_dir = out_glb.parent / "_master" / "history"
                hist_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(stale_master), str(hist_dir / f"{out_glb.stem}.{int(time.time() * 1000)}.glb"))

        print(f"[AKUNARCH_OK] Canonical monument '{slug}' baked -> {out_glb} ({out_glb.stat().st_size} bytes)")
    finally:
        shutil.rmtree(tmp_baked, ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except BaseException as exc:
        import traceback

        traceback.print_exc()
        sys.stderr.flush()
        sys.stdout.flush()
        raise SystemExit(1) from exc
