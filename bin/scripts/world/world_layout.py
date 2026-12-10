"""Xưởng Thế Giới Mở — bố cục đại lục Akunalia (dữ liệu thuần, không cần Blender).

Hệ toạ độ gốc = Blender: X đông, Y bắc, Z lên, đơn vị mét, tâm đại lục ở (0, 0).
Three.js / Selorson (Y-up): x = X, y = Z, z = -Y. Ô chunk 256 m: chunk_x = round(X/256),
chunk_z = round(-Y/256), toạ độ cục bộ trong ô = -128..+128 (khớp OpenWorldChunkWorkbench).
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, field
from pathlib import Path

AKUNARCH = Path(r"E:\Akunarch")
PROJECTS = AKUNARCH / "projects"
WORLD_DIR = AKUNARCH / "world"
DOCS_DIR = AKUNARCH / "docs" / "the-gioi-mo"

CHUNK = 256.0
# B0 (ledger R38): 9x9 -> 11x11 ô để dãy tuyết có chỗ cao lại mà mặt bắc vẫn thoải; giữ lưới vuông đối xứng
# (mọi chỉ số lưới tính từ HALF) — phần mới ngoài bờ là biển, xuất ô bỏ qua ô toàn biển.
CHUNK_MIN, CHUNK_MAX = -5, 5  # 11 x 11 ô
HALF = CHUNK * (CHUNK_MAX - CHUNK_MIN + 1) / 2.0  # 1408 m
GRID_M = 2.0  # lưới cao độ 2 m -> 129 điểm mỗi cạnh ô
SEA_LEVEL = 0.0


@dataclass
class House:
    code: str
    slug: str
    name: str
    region: str
    x: float
    y: float
    base_z: float  # cao độ mặt đế sa bàn (gốc glTF y=0) — chọn theo trung vị thế đất tự nhiên quanh nhà
    rot_deg: float = 0.0  # quay quanh Z; 0 = mặt chính (glTF +z) nhìn về nam
    kind: str = "ground"  # ground | coastal | floating | underground
    pad_falloff: float = 55.0
    # đo từ .glb (glTF: x, y-up, z) — điền bởi attach_bounds()
    gmin: tuple = field(default=(0.0, 0.0, 0.0))
    gmax: tuple = field(default=(0.0, 0.0, 0.0))
    tris: int = 0
    glb: str = ""
    rim_z: float = 0.0  # cao độ viền đế so với gốc (đo từ lưới, world/data/house_rims.json)
    bury_h: float = 0.0  # >0: chôn bệ trong gò đá tuyết cao tới mép trên của bệ (mét trên mặt đế)
    socket_margin: float = 2.0  # biên phẳng quanh đế (R13); bệ chôn dùng 0 để gò ôm sát vách

    # --- hình học trong toạ độ Blender ---
    @property
    def size_xy(self) -> tuple[float, float]:
        return (self.gmax[0] - self.gmin[0], self.gmax[2] - self.gmin[2])

    @property
    def local_center(self) -> tuple[float, float]:
        """Tâm hộp bao mặt bằng của .glb trong toạ độ Blender cục bộ (X=x, Y=-z)."""
        return ((self.gmin[0] + self.gmax[0]) / 2.0, -(self.gmin[2] + self.gmax[2]) / 2.0)

    @property
    def half_xy(self) -> tuple[float, float]:
        sx, sy = self.size_xy
        return (sx / 2.0, sy / 2.0)

    @property
    def z_bottom(self) -> float:
        return self.base_z + self.gmin[1]

    @property
    def z_top(self) -> float:
        return self.base_z + self.gmax[1]

    def corners(self) -> list[tuple[float, float]]:
        hx, hy = self.half_xy
        c, s = math.cos(math.radians(self.rot_deg)), math.sin(math.radians(self.rot_deg))
        return [(self.x + px * c - py * s, self.y + px * s + py * c) for px, py in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]

    def to_local(self, X, Y):
        """Điểm thế giới -> toạ độ khung sa bàn đã quay (dùng được với numpy)."""
        c, s = math.cos(math.radians(self.rot_deg)), math.sin(math.radians(self.rot_deg))
        dx, dy = X - self.x, Y - self.y
        return dx * c + dy * s, -dx * s + dy * c

    @property
    def front(self) -> tuple[float, float]:
        a = math.radians(self.rot_deg)
        return (math.sin(a), -math.cos(a))  # (0,-1) quay theo rot

    def chunk(self) -> tuple[int, int]:
        return (round(self.x / CHUNK), round(-self.y / CHUNK))

    def three_placement(self) -> dict:
        """Placement khớp ChunkPlacementItem (Akunarch) / placements (Selorson)."""
        cx, cz = self.chunk()
        lx, ly = self.local_center
        a = math.radians(self.rot_deg)
        # dời gốc glb để tâm mặt bằng rơi đúng (x, y)
        ox = -(lx * math.cos(a) - ly * math.sin(a))
        oy = -(lx * math.sin(a) + ly * math.cos(a))
        return {
            "id": f"world_{self.code.lower()}",
            "slug": self.slug,
            "title": self.name,
            "glb_path": self.glb,
            "chunk_x": cx,
            "chunk_z": cz,
            "x": round(self.x + ox - cx * CHUNK, 3),
            "z": round(-(self.y + oy) - cz * CHUNK, 3),
            "y_abs": round(self.base_z, 3),
            "rot_y_deg": self.rot_deg,
            "scale": 1.0,
        }


# Bố cục đề xuất (trình anh duyệt ở Cổng Duyệt). Xem docs/the-gioi-mo/world_design.md.
HOUSES: list[House] = [
    # Dãy tuyết phương Bắc
    # Q6 hạ dãy tuyết để mặt bắc thoải ra biển -> đế đặt lại theo R4 (trung vị thế đất mới quanh nhà), ledger R18
    # B0 nới bản đồ -> dãy tuyết cao lại (đỉnh ~470 m) -> đế nâng theo R4 (vành đất quanh đế lệch < 25 m), ledger R38
    House("E4B", "singularity-mount-meru", "Quần Phong Tuyết Sơn Meru", "Dãy Tuyết Bắc", -330, 700, 245.0),
    House("A1", "temple-of-zyberon", "Đền Ngũ Giác Zyberon & Tabaoki", "Dãy Tuyết Bắc", 250, 650, 275.0),
    # Cổng Duyệt Q3: mặt đế 200 m (đáy đảo ~173 m), dưới là hồ núi + thác + biển mây
    House("A5", "sky-sanctum-spire", "Quần Đảo Bay Thiên Không", "Cao Nguyên Mây", 600, 470, 200.0, kind="floating"),
    # Đồi xanh Tây Bắc & vịnh bão
    House("E7", "singularity-stonehenge-avalon", "Sồi Avalon & Stonehenge", "Đồi Xanh Tây Bắc", -700, 420, 20.0),
    House("E6", "singularity-dun-scaith", "Pháo Đài Dún Scáith", "Vịnh Bão Tây", -925, 200, 3.0, rot_deg=-90.0, kind="coastal"),
    # Trung tâm: cao nguyên ánh sáng, đại giang, nội hải
    House("A2", "eldarin-sanctuary-village", "Thánh Thôn Eldarin", "Cao Nguyên Ánh Sáng", -200, 330, 97.0),
    House("A3", "behadona-nilanda", "Bến Đò Behadona & Rừng Phong Nilanda", "Đại Giang Behadona", 40, 60, 8.0),
    House("A4", "crescent-ward-altar", "Đài Phong Ấn Hồ Bán Nguyệt", "Nội Hải Bán Nguyệt", -520, -20, 6.0),
    House("E3", "singularity-kyoto-sanctuary", "Đền Thần Đạo Kyoto", "Đồi Phong Đông", 470, 180, 62.0),
    # Hạ lưu & duyên hải Nam
    House("E4A", "singularity-ganges-kalyan", "Xưởng Rèn Kalyan", "Hạ Lưu Đại Giang", 170, -300, 6.0),
    House("E1A", "eryndor-clocktower-concept", "Tháp Đồng Hồ Eryndor", "Cao Nguyên Eryndor", 420, -260, 30.0, pad_falloff=40.0),
    # Cổng Duyệt Q4: chôn bệ vòm cuốn trong gò đá phủ tuyết tới thềm trên 12,17 m (đo từ lưới cache)
    House("E1B", "eryndor-spiral-city", "Đô Thị Xoáy Ốc Eryndor", "Cao Nguyên Eryndor", 620, -120, 64.0, bury_h=12.0, socket_margin=0.0),
    House("E2", "singularity-nam-bo-forest", "Đại Thụ Dầu Rái Nam Bộ", "Rừng Mưa Phương Nam", -160, -600, 41.0),
    House("E5", "singularity-samos-olympus", "Học Viện Samos & Olympus", "Bán Đảo Tây Nam", -600, -560, 3.0, kind="coastal"),
    # Hoang mạc Khu 9 (Đông Nam)
    House("E8A", "singularity-grey-ash-buffer", "Phế Tích Khu 9", "Hoang Mạc Khu 9", 800, -640, 4.0, kind="coastal"),
    # Cổng Duyệt Q5: hạ sàn 2 phòng xuống −8 m để có dốc xuống thật từ cửa hầm; buồng laser dời sang
    # phía đông phòng thí nghiệm (phòng mở 2 cạnh nam/đông, vách tây chắn lối cũ) — ledger R16
    House("E8B", "khu9-underground-lab", "Phòng Thí Nghiệm Ngầm Khu 9", "Hoang Mạc Khu 9", 740, -480, -8.0, kind="underground"),
    House("E8C", "khu9-futuristic-laser-lab", "Buồng Lõi Laser Khu 9", "Hoang Mạc Khu 9", 758, -481, -8.0, kind="underground"),
]


@dataclass
class Waterfall:
    """Thác có nguồn: hồ đầu nguồn trên mỏm (mực top_z) tràn qua mép `lip` rơi xuống hồ dưới (mực bottom_z)."""

    code: str
    name: str
    lip: tuple  # (X, Y) mép thác
    flow: tuple  # hướng nước chảy (mặt bằng)
    top_z: float  # mực hồ đầu nguồn
    bottom_z: float  # mực hồ dưới
    width: float  # bề rộng màn nước
    pool_r: float = 12.0  # bán kính hồ đầu nguồn
    ledge_r: float = 34.0  # bán kính mỏm đá nâng sau mép thác
    lower: tuple | None = None  # (X, Y, R) hồ dưới riêng; None = rơi vào mặt nước sẵn có

    def unit(self):
        fx, fy = self.flow
        n = math.hypot(fx, fy)
        return fx / n, fy / n

    @property
    def source(self) -> tuple[float, float]:
        fx, fy = self.unit()
        d = self.pool_r + 4.0
        return (self.lip[0] - fx * d, self.lip[1] - fy * d)


# Hồ núi dưới Quần Đảo Bay (Q3): lòng chảo hạ tới ≤ A5_BASIN_Z dưới đảo, mặt hồ A5_TARN_LEVEL.
A5_BASIN_Z = 48.0
A5_TARN = (597.0, 479.0, 36.0)
A5_TARN_LEVEL = 40.0

WATERFALLS: list[Waterfall] = [
    Waterfall("F1", "Thác Hồ Nguồn", (-40.0, 703.0), (0.0, -1.0), 34.0, 0.0, 16.0),
    Waterfall("F2", "Thác Cao Nguyên Ánh Sáng", (-134.0, 370.0), (0.83, 0.56), 86.0, 32.0, 11.0, lower=(-113.0, 384.0, 15.0)),
    Waterfall("F3", "Thác Dưới Đảo Bay", (590.0, 518.0), (0.0, -1.0), 86.0, A5_TARN_LEVEL, 9.0, pool_r=10.0),
]

# Hầm Khu 9 (Q5): cửa hầm cạnh phế tích -> dốc hở (tường chắn) -> cổng hầm -> hành lang ngầm -> phòng E8B -> buồng E8C.
TUNNEL = {
    "path": [(752.0, -592.0), (749.0, -560.0), (744.0, -520.0), (740.0, -486.0)],  # tim đường cửa hầm -> mép nam phòng E8B
    "half_w": 3.0,  # lòng hành lang rộng 6 m
    "wall": 0.6,
    "height": 4.5,  # sàn -> trần
    "slab": 0.6,  # bề dày trần bê tông
    "cover_min": 2.0,  # đất phủ tối thiểu trên trần đoạn ngầm
    "max_grade": 0.15,
    "link": [(745.5, -480.0), (753.5, -481.0)],  # phòng thí nghiệm (mở cạnh đông) -> buồng laser
    "chamber": {"center": (758.0, -481.0), "half": (4.5, 3.5), "height": 4.5},
    "room_pad": 1.2,  # vỏ bê tông bao phòng E8B (phòng chỉ có 2 vách)
    "room_height": 5.6,
}

# Mặt bắc dãy tuyết (Q6): thoải thành sườn băng xuống biển.
NORTH_COAST_RY = 1330.0  # bán trục bắc của elip lục địa (v1 950, v2 1075) — B0 nới bản đồ cho đỉnh cao lại (R38)
NORTH_MAX_GRADE = 1.3  # dốc tối đa (tan) trên đoạn 10 m của cả mặt bắc (52°; v1 là 78–80°)
NORTH_APRON_MAX_GRADE = 0.8  # phần bờ băng dưới 150 m: tối đa 39°

# Biển mây dưới đảo bay
CLOUD_SEA = {"center": (600.0, 470.0), "radius": 230.0, "z0": 118.0, "z1": 150.0}

# Đại giang Behadona: nguồn ở hồ chân núi phía bắc, đổ ra biển phía nam (đáy = mực nước biển - 3 m).
RIVER = [(-40, 640), (-20, 500), (55, 340), (110, 200), (150, 60), (195, -110), (250, -250), (320, -370), (305, -560), (265, -760), (245, -1010)]
RIVER_WIDTH = (34.0, 90.0)  # rộng ở nguồn -> cửa sông

# Nội hải Bán Nguyệt: đĩa lớn trừ đĩa lệch -> hình lưỡi liềm ôm Đài Phong Ấn.
CRESCENT = {"outer": (-575, -60, 215.0), "inner": (-445, 35, 165.0)}

# Mạng đường đất nối các nhà (cầu tự sinh ở đoạn băng sông).
ROADS = [
    ("E6", "E7"), ("E7", "E4B"), ("E7", "A2"), ("E4B", "A2"), ("A2", "A3"), ("A2", "A4"),
    ("A4", "E5"), ("E5", "E2"), ("E2", "E4A"), ("E4A", "A3"), ("A3", "E3"), ("E3", "A1"),
    ("E3", "E1B"), ("E4A", "E1A"), ("E1A", "E1B"), ("E1B", "E8A"), ("A1", "E4B"),
]


def house(code: str) -> House:
    return next(h for h in HOUSES if h.code == code)


def resolve_glb(slug: str) -> Path:
    """Bản thật <slug>.glb; nếu bản runtime đã nén KTX2 (Blender không đọc) thì dùng _master."""
    main = PROJECTS / slug / "clockwork" / f"{slug}.glb"
    if "KHR_texture_basisu" in read_glb_json(main).get("extensionsUsed", []):
        master = main.parent / "_master" / main.name
        if master.is_file():
            return master
    return main


def read_glb_json(path: Path) -> dict:
    with open(path, "rb") as f:
        magic, _ver, _len = struct.unpack("<III", f.read(12))
        if magic != 0x46546C67:
            raise ValueError(f"không phải GLB: {path}")
        ln, kind = struct.unpack("<II", f.read(8))
        if kind != 0x4E4F534A:
            raise ValueError(f"chunk đầu không phải JSON: {path}")
        return json.loads(f.read(ln))


def _node_matrix(n: dict):
    if "matrix" in n:
        m = n["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    x, y, z, w = n.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = n.get("scale", [1, 1, 1])
    tx, ty, tz = n.get("translation", [0, 0, 0])
    r = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]
    return [[r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx], [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty], [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz], [0, 0, 0, 1]]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def glb_bounds(path: Path) -> tuple[tuple, tuple, int]:
    """Hộp bao thế giới (glTF) từ min/max của accessor POSITION + số tam giác. Đọc được cả Draco."""
    g = read_glb_json(path)
    lo, hi = [1e18] * 3, [-1e18] * 3
    tris = 0
    eye = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    stack = [(i, eye) for i in g["scenes"][g.get("scene", 0)]["nodes"]]
    while stack:
        idx, parent = stack.pop()
        n = g["nodes"][idx]
        m = _mul(parent, _node_matrix(n))
        if "mesh" in n:
            for pr in g["meshes"][n["mesh"]]["primitives"]:
                a = g["accessors"][pr["attributes"]["POSITION"]]
                mn, mx = a["min"], a["max"]
                for c in range(8):
                    v = [mx[0] if c & 1 else mn[0], mx[1] if c & 2 else mn[1], mx[2] if c & 4 else mn[2]]
                    w = [sum(m[r][k] * v[k] for k in range(3)) + m[r][3] for r in range(3)]
                    lo = [min(lo[i], w[i]) for i in range(3)]
                    hi = [max(hi[i], w[i]) for i in range(3)]
                if "indices" in pr:
                    tris += g["accessors"][pr["indices"]]["count"] // 3
        stack.extend((c, m) for c in n.get("children", []))
    return tuple(lo), tuple(hi), tris


def attach_bounds(cache: Path | None = None) -> list[House]:
    """Điền gmin/gmax/tris/glb cho HOUSES (có cache json theo mtime để khỏi đọc lại)."""
    cache = cache or (WORLD_DIR / "data" / "house_bounds.json")
    old = json.loads(cache.read_text(encoding="utf-8")) if cache.is_file() else {}
    new = {}
    for h in HOUSES:
        p = resolve_glb(h.slug)
        key = f"{p}|{p.stat().st_mtime_ns}|{p.stat().st_size}"
        rec = old.get(h.slug)
        if not rec or rec.get("key") != key:
            lo, hi, tris = glb_bounds(p)
            rec = {"key": key, "glb": str(p), "min": lo, "max": hi, "tris": tris, "mb": round(p.stat().st_size / 1e6, 1)}
        new[h.slug] = rec
        h.gmin, h.gmax, h.tris, h.glb = tuple(rec["min"]), tuple(rec["max"]), rec["tris"], rec["glb"]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8")
    rims_p = cache.parent / "house_rims.json"
    rims = json.loads(rims_p.read_text(encoding="utf-8")) if rims_p.is_file() else {}
    for h in HOUSES:
        h.rim_z = float(rims.get(h.slug, {}).get("rim_z", 0.0))
    return HOUSES


def footprint_gap(a: House, b: House) -> float:
    """Khoảng hở mặt bằng xấp xỉ giữa 2 đế (trừ bán kính hình tròn ngoại tiếp)."""
    ra = math.hypot(*a.half_xy)
    rb = math.hypot(*b.half_xy)
    return math.hypot(a.x - b.x, a.y - b.y) - ra - rb
