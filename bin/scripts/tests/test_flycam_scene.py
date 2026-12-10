"""Flycam 1.2: sổ bối cảnh (thế giới mở + dự án lẻ), một nơi sinh duy nhất cho 2 đường AI và app."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "world"))
import flycam_scene as SC  # noqa: E402
import world_heightmap as WH  # noqa: E402
import world_layout as L  # noqa: E402


def write_glb(path: Path, gltf: dict) -> None:
    """GLB tối thiểu: chỉ chunk JSON (bộ đọc sổ bối cảnh chỉ dùng min/max của accessor, không đụng buffer)."""
    js = json.dumps(gltf).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    path.write_bytes(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js)) + struct.pack("<II", len(js), 0x4E4F534A) + js)


def two_node_glb() -> dict:
    """2 node có tên: 'thap' hộp 2x10x2 dời tới glTF (5, 0, -3); 'banh_rang' hộp 1x1x1 quay 90° quanh Y, dời (0, 4, 0).
    Cả 2 con của node gốc 'goc'; có 1 clip 'idle' dài 2,5 s."""
    return {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "goc", "children": [1, 2]},
            {"name": "thap", "mesh": 0, "translation": [5, 0, -3]},
            {"name": "banh_rang", "mesh": 1, "translation": [0, 4, 0], "rotation": [0, 0.7071068, 0, 0.7071068]},
        ],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}, {"primitives": [{"attributes": {"POSITION": 1}}]}],
        "accessors": [
            {"componentType": 5126, "count": 8, "type": "VEC3", "min": [-1, 0, -1], "max": [1, 10, 1]},
            {"componentType": 5126, "count": 8, "type": "VEC3", "min": [-0.5, -0.5, -2], "max": [0.5, 0.5, 2]},
            {"componentType": 5126, "count": 3, "type": "SCALAR", "min": [0], "max": [2.5]},
        ],
        "animations": [{"name": "idle", "samplers": [{"input": 2, "output": 2}], "channels": []}],
    }


class FlycamSceneProjectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="flycam_scene_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_glb_two_named_nodes_give_two_boxes_in_blender_coords(self):
        p = self.tmp / "m.glb"
        write_glb(p, two_node_glb())
        sc = SC.project_scene_from_glb(p, slug="thu")
        by = {it["id"]: it for it in sc["items"]}
        thap = by["node:thap"]
        # glTF (5, 0..10, -3) -> Blender X=5, Y=3, Z=0..10
        self.assertEqual(thap["box"]["c"], [5.0, 3.0])
        self.assertEqual(thap["box"]["half"], [1.0, 1.0])
        self.assertEqual((thap["box"]["z0"], thap["box"]["z1"]), (0.0, 10.0))
        self.assertTrue(thap["obstacle"])
        br = by["node:banh_rang"]
        # quay 90° quanh Y: trục z dài 4 -> nằm dọc trục x glTF = X Blender
        self.assertAlmostEqual(br["box"]["half"][0], 2.0, places=4)
        self.assertAlmostEqual(br["box"]["half"][1], 0.5, places=4)
        self.assertAlmostEqual(br["box"]["z0"], 3.5, places=4)
        self.assertAlmostEqual(br["box"]["z1"], 4.5, places=4)
        # node gốc không có lưới: hộp gộp của 2 con, là chủ thể nhưng không phải chướng ngại (tránh chặn cả khoảng trống)
        goc = by["node:goc"]
        self.assertFalse(goc["obstacle"])
        self.assertAlmostEqual(goc["box"]["z1"], 10.0, places=4)
        self.assertEqual(sc["ground"], {"type": "plane", "z": 0.0})
        self.assertEqual(sc["clips"], [{"name": "idle", "duration_s": 2.5}])
        model = by["model"]
        self.assertTrue(model["subject"])
        self.assertGreater(sc["depth"]["far"], 2 * 10.0)

    def test_brief_is_short_and_named(self):
        p = self.tmp / "m.glb"
        write_glb(p, two_node_glb())
        b = SC.brief(SC.project_scene_from_glb(p, slug="thu"))
        ids = [s["id"] for s in b["subjects"]]
        self.assertIn("model", ids)
        self.assertIn("node:thap", ids)
        self.assertEqual(b["clips"], [{"name": "idle", "duration_s": 2.5}])
        for s in b["subjects"]:
            self.assertEqual(set(s), {"id", "name", "center", "size", "front", "kind"} | ({"aliases"} if "aliases" in s else set()))

    def test_real_project_eryndor_reads_mechanism_clips(self):
        sc = SC.load_scene("project:eryndor-clocktower-concept:mechanism")
        names = {c["name"] for c in sc["clips"]}
        self.assertEqual(names, {"idle", "assemble"})
        self.assertTrue(all(c["duration_s"] > 0 for c in sc["clips"]))
        self.assertGreater(sum(1 for it in sc["items"] if it["obstacle"]), 50)


class FlycamSceneWorldTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="flycam_scene_db_"))
        cls.glb = cls.tmp / "tuong.glb"
        write_glb(cls.glb, two_node_glb())
        live = SC.default_db_path()
        cls.db = cls.tmp / "akunarch_copy.db"
        if live.is_file():
            shutil.copyfile(live, cls.db)
        con = sqlite3.connect(cls.db)
        con.execute("CREATE TABLE IF NOT EXISTS world_chunks (id INTEGER PRIMARY KEY, planet TEXT, chunk_x INTEGER, chunk_z INTEGER, placements_json TEXT)")
        con.execute("CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY, slug TEXT, title TEXT, kind TEXT, folder_path TEXT, created_at TEXT, updated_at TEXT)")
        pl = [
            {"id": "world_e1a", "title": "Tháp (gói thế giới)", "glb_path": str(cls.glb), "x": 0, "y": 0, "z": 0, "rot_y_deg": 0, "scale": 1},
            {"id": "tay_tuong", "title": "Tượng anh đặt", "glb_path": str(cls.glb), "x": 10.0, "y": 0.0, "z": -20.0, "rot_y_deg": 0, "scale": 2.0},
        ]
        # ô (2, 1): tâm thế giới Three (512, 256) -> Blender (512, -256)
        con.execute("INSERT INTO world_chunks (planet, chunk_x, chunk_z, placements_json) VALUES ('akunalia', 2, 1, ?)", (json.dumps(pl),))
        proj = cls.tmp / "akunalia-xp1-zp0"
        proj.mkdir()
        (proj / "project.akun.json").write_text(json.dumps({"kind": "open_world", "chunk_x": 1, "chunk_z": 0, "chunks": {"placements": [
            {"id": "tay_cot", "title": "Cột đá anh dựng", "glb_path": str(cls.glb), "x": -30.0, "y": 0.0, "z": 40.0, "rot_y_deg": 90, "scale": 1.0}]}}), encoding="utf-8")
        con.execute("INSERT INTO projects (slug, title, kind, folder_path, created_at, updated_at) VALUES ('akunalia-xp1-zp0', 'ô', 'open_world', ?, '2026-12-10', '2026-12-10')", (str(proj),))
        con.commit()
        con.close()
        cls.hm = WH.load(L.WORLD_DIR / "data" / "heightmap_2m.npz")
        cls.houses = L.attach_bounds()
        cls.scene = SC.world_scene(cls.hm, cls.houses, db_path=cls.db)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_world_has_houses_bridges_waterfalls_tunnel_villages(self):
        ids = {it["id"] for it in self.scene["items"]}
        for h in L.HOUSES:
            self.assertIn(h.code.lower(), ids)
        self.assertEqual(sum(1 for it in self.scene["items"] if it["kind"] == "bridge"), 4)
        self.assertEqual(sum(1 for it in self.scene["items"] if it["kind"] == "waterfall"), 3)
        self.assertIn("ham_khu9", ids)
        self.assertEqual(sum(1 for it in self.scene["items"] if it["kind"] == "village"), 8)
        self.assertGreater(sum(1 for it in self.scene["items"] if it["kind"] == "village_house"), 40)
        self.assertEqual(self.scene["ground"]["type"], "heightmap")
        self.assertFalse(next(it for it in self.scene["items"] if it["id"] == "e8b")["obstacle"], "phòng ngầm không chặn trên mặt đất")

    def test_user_items_from_db_copy_enter_scene(self):
        by = {it["id"]: it for it in self.scene["items"]}
        self.assertNotIn("world_e1a", by, "món tiền tố world_ đã có sẵn trong thế giới")
        t = by["user:tay_tuong"]
        self.assertTrue(t["obstacle"] and t["subject"])
        # hộp gộp glTF x −2..6, y 0..10, z −4..0,5 -> tâm cục bộ Blender (2; 1,75), nhân tỉ lệ 2 = (4; 3,5);
        # gốc đặt ở Three (512+10, 256−20) = Blender (522, −236)
        cx, cy = t["box"]["c"]
        self.assertAlmostEqual(cx, 526.0, delta=0.01)
        self.assertAlmostEqual(cy, -232.5, delta=0.01)
        self.assertEqual(t["box"]["half"], [8.0, 4.5])
        g = WH.sample(self.hm, 522.0, -236.0)
        self.assertAlmostEqual(t["box"]["z0"], g - 0.12, delta=0.01, msg="y≈0 -> chìm 0,12 m như sân khấu ô")
        self.assertAlmostEqual(t["box"]["z1"] - t["box"]["z0"], 20.0, delta=0.01)
        cot = by["user:tay_cot"]
        # quay 90° quanh trục đứng: hộp 8 x 4,5 (chưa tỉ lệ: 8 x 4,5 ở tỉ lệ 1 là 4 x 2,25 half) đổi trục
        self.assertEqual(cot["box"]["rot_deg"], 90.0)
        self.assertIn("user:tay_cot", by, "đọc cả manifest dự án open_world")

    def test_live_db_opened_read_only(self):
        con = SC.open_db_ro(self.db)
        with self.assertRaises(sqlite3.OperationalError):
            con.execute("INSERT INTO world_chunks (planet, chunk_x, chunk_z, placements_json) VALUES ('akunalia', 9, 9, '[]')")
        con.close()

    def test_brief_world_lists_named_places_compactly(self):
        b = SC.brief(self.scene)
        ids = {s["id"] for s in b["subjects"]}
        self.assertIn("e1a", ids)
        self.assertIn("ham_khu9", ids)
        self.assertNotIn("vh:", "".join(ids), "nhà lẻ trong làng không vào prompt")
        self.assertLess(len(json.dumps(b, ensure_ascii=False)), 20000)

    def test_find_subject_by_vietnamese_name(self):
        self.assertEqual(SC.find_item(self.scene, "Tháp Đồng Hồ Eryndor")["id"], "e1a")
        self.assertEqual(SC.find_item(self.scene, "thap dong ho eryndor")["id"], "e1a")
        self.assertEqual(SC.find_item(self.scene, "E1A")["id"], "e1a")
        self.assertIsNone(SC.find_item(self.scene, "không có chỗ này"))


if __name__ == "__main__":
    unittest.main()
