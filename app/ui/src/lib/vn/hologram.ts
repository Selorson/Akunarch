/**
 * Hologram nhân vật VN (Đợt 5). Shader chép NGUYÊN từ `docs/vn-phim/mockups/hologram.html`
 * (bản đục màu sữa kiểu Tripo anh đã duyệt 2026-12-11); test so khớp từng ký tự với bản mẫu.
 * Tệp này chép y nguyên sang Selorson (Task 4.3).
 */
import * as THREE from 'three';

/** Chiều cao nhân vật sau khi chuẩn hóa (m) — vòng quét và hiện hình tính theo số này. */
export const FIG_H = 1.75;

export const HOLO_VERT = /* glsl */`
  uniform float uTime;
  uniform float uGlitch;
  varying vec3 vNormalW;
  varying vec3 vViewDir;
  varying float vY;
  varying vec2 vUv;
  float hash(float n) { return fract(sin(n) * 43758.5453); }
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    float slot = floor(uTime * 6.0);
    float band = step(0.93, hash(slot)) * uGlitch;
    float bandY = hash(slot + 7.0) * 2.0;
    float inBand = 1.0 - smoothstep(0.0, 0.06, abs(world.y - bandY));
    world.x += inBand * band * 0.08 * (hash(slot + 3.0) - 0.5) * 2.0;
    vNormalW = normalize(mat3(modelMatrix) * normal);
    vViewDir = normalize(cameraPosition - world.xyz);
    vY = world.y;
    vUv = uv;
    gl_Position = projectionMatrix * viewMatrix * world;
  }`;
export const HOLO_FRAG = /* glsl */`
  uniform vec3 uColor;
  uniform float uTime;
  uniform float uFresnelPow;
  uniform float uLines;
  uniform float uFlicker;
  uniform float uBody;
  uniform float uOpacity;
  uniform sampler2D uMap;
  uniform float uUseMap;
  uniform float uDetail;
  uniform float uLineArt;
  uniform float uRing;
  uniform float uRevealY;
  uniform float uHeight;
  varying vec3 vNormalW;
  varying vec3 vViewDir;
  varying float vY;
  varying vec2 vUv;
  float hash(float n) { return fract(sin(n) * 43758.5453); }
  float hash2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  void main() {
    // hiện hình từ chân lên, mép lởm chởm theo ô nhỏ
    float jag = (hash2(floor(vUv * 220.0)) - 0.5) * 0.05;
    float edge = vY - (uRevealY + jag);
    if (edge > 0.0) discard;
    float revealGlow = exp(-pow(edge * 30.0, 2.0)) * step(uRevealY, uHeight + 0.2);

    vec3 n = normalize(vNormalW);
    if (!gl_FrontFacing) n = -n;
    float fres = pow(1.0 - clamp(abs(dot(n, vViewDir)), 0.0, 1.0), uFresnelPow);

    // chi tiết từ texture: độ sáng + nét viền ở chỗ đổi sáng gắt
    float lum = 0.5, ink = 0.0;
    if (uUseMap > 0.5) {
      lum = dot(texture2D(uMap, vUv).rgb, vec3(0.299, 0.587, 0.114));
      ink = clamp(length(vec2(dFdx(lum), dFdy(lum))) * 6.0, 0.0, 1.0);
    }
    // thân đục màu sữa: tối ở vùng texture tối, sáng gần trắng ở vùng sáng (giữ rõ mặt mũi)
    vec3 tint = mix(uColor * 0.35, mix(uColor, vec3(1.0), 0.55), smoothstep(0.0, 0.8, lum));
    vec3 base = mix(uColor * 0.55, tint, uDetail);

    float lines = 1.0 - 0.08 * smoothstep(0.3, 0.7, sin(vY * uLines - uTime * 4.0) * 0.5 + 0.5);
    // vòng quét: dải mảnh sáng chạy dọc thân
    float ringY = mod(uTime * 0.55, uHeight + 0.6) - 0.3;
    float ring = exp(-pow((vY - ringY) * 45.0, 2.0)) * uRing;
    float glowBand = exp(-pow((vY - ringY) * 8.0, 2.0)) * 0.2 * uRing;
    float fl = 1.0 - uFlicker * (0.25 * (0.5 + 0.5 * sin(uTime * 23.0)) + 0.5 * step(0.96, hash(floor(uTime * 15.0))));

    vec3 col = base * lines + uColor * (fres * 0.9 + ink * uLineArt * 0.5)
             + vec3(1.0) * pow(fres, 4.0) * 0.25
             + (uColor + vec3(0.6)) * ring + uColor * glowBand + vec3(1.0) * revealGlow * 0.6;
    float a = uBody + fres * 0.45 + ring * 0.6 + glowBand + revealGlow;
    gl_FragColor = vec4(col * fl, clamp(a * fl, 0.0, 1.0) * uOpacity);
  }`;

// Bản mẫu chạy three r128 (lấy mẫu texture sRGB thô); r178 giải mã sRGB bằng phần cứng nên độ sáng tối hơn.
// Đổi ngược đúng chỗ lấy mẫu để thân hologram sáng như bản anh đã duyệt.
const SAMPLE = 'texture2D(uMap, vUv).rgb';
const HOLO_FRAG_R178 =
	`vec3 holoTexelSrgb(vec3 c) { return mix(c * 12.92, pow(c, vec3(1.0 / 2.4)) * 1.055 - 0.055, step(0.0031308, c)); }
` +
	HOLO_FRAG.replace(SAMPLE, `holoTexelSrgb(${SAMPLE})`);

export function createHologramMaterial(colorHex: string, map?: THREE.Texture | null): THREE.ShaderMaterial {
	return new THREE.ShaderMaterial({
		uniforms: {
			uColor: { value: new THREE.Color(colorHex) },
			uTime: { value: 0 },
			uFresnelPow: { value: 2.5 },
			uLines: { value: 90 },
			uFlicker: { value: 0.12 },
			uGlitch: { value: 0.08 },
			uBody: { value: 0.72 },
			uOpacity: { value: 1 },
			uMap: { value: map || null },
			uUseMap: { value: map ? 1 : 0 },
			uDetail: { value: 0.85 },
			uLineArt: { value: 0 },
			uRing: { value: 0.8 },
			uRevealY: { value: 99 },
			uHeight: { value: FIG_H }
		},
		vertexShader: HOLO_VERT,
		fragmentShader: HOLO_FRAG_R178,
		transparent: true,
		depthWrite: true, // một lớp mặt ngoài, lớp áo bên trong không lộ ra gây rối
		side: THREE.FrontSide,
		blending: THREE.NormalBlending // đục như Tripo, không cộng sáng
	});
}

// Quầng mờ quanh thân: vỏ phồng nhẹ, chỉ mặt sau, sáng ở rìa, cũng hiện dần
export function createHaloMaterial(colorHex: string): THREE.ShaderMaterial {
	return new THREE.ShaderMaterial({
		uniforms: { uColor: { value: new THREE.Color(colorHex) }, uStrength: { value: 0.5 }, uRevealY: { value: 99 } },
		vertexShader: `varying vec3 vN; varying vec3 vV; varying float vY;
      void main(){ vec4 w = modelMatrix * vec4(position + normal * 0.012, 1.0);
        vN = normalize(mat3(modelMatrix) * normal); vV = normalize(cameraPosition - w.xyz); vY = w.y;
        gl_Position = projectionMatrix * viewMatrix * w; }`,
		fragmentShader: `uniform vec3 uColor; uniform float uStrength; uniform float uRevealY; varying vec3 vN; varying vec3 vV; varying float vY;
      void main(){ if (vY > uRevealY) discard; float f = pow(1.0 - abs(dot(normalize(vN), vV)), 2.2);
        gl_FragColor = vec4(uColor, f * uStrength); }`,
		transparent: true,
		depthWrite: false,
		side: THREE.BackSide,
		blending: THREE.AdditiveBlending
	});
}

type HoloMesh = THREE.Mesh & { material: THREE.Material };

function meshesOf(obj: THREE.Object3D): HoloMesh[] {
	const out: HoloMesh[] = [];
	obj.traverse((m) => {
		if ((m as THREE.Mesh).isMesh && !m.userData.isHalo) out.push(m as HoloMesh);
	});
	return out;
}

/** Đổi mọi mesh sang hologram (giữ texture gốc làm nguồn chi tiết) kèm quầng mờ, hoặc trả vật liệu gốc. */
export function applyHologram(obj: THREE.Object3D, on: boolean, colorHex: string): void {
	for (const m of meshesOf(obj)) {
		if (!m.userData.baseMaterial) m.userData.baseMaterial = m.material;
		let halo = m.children.find((c) => c.userData.isHalo) as THREE.Mesh | undefined;
		if (on) {
			const baseMap = (m.userData.baseMaterial as THREE.MeshStandardMaterial).map ?? null;
			if (!m.userData.holoMaterial) m.userData.holoMaterial = createHologramMaterial(colorHex, baseMap);
			(m.userData.holoMaterial as THREE.ShaderMaterial).uniforms.uColor.value.set(colorHex);
			m.material = m.userData.holoMaterial;
			if (!halo) {
				halo = new THREE.Mesh(m.geometry, createHaloMaterial(colorHex));
				halo.userData.isHalo = true;
				m.add(halo);
			}
			(halo.material as THREE.ShaderMaterial).uniforms.uColor.value.set(colorHex);
			halo.visible = true;
		} else {
			m.material = m.userData.baseMaterial;
			if (halo) halo.visible = false;
		}
	}
}

function holoUniforms(obj: THREE.Object3D): Record<string, THREE.IUniform>[] {
	const out: Record<string, THREE.IUniform>[] = [];
	obj.traverse((m) => {
		const mat = m.userData.isHalo ? (m as THREE.Mesh).material : m.userData.holoMaterial;
		if (mat && (mat as THREE.ShaderMaterial).uniforms) out.push((mat as THREE.ShaderMaterial).uniforms);
	});
	return out;
}

export function setHologramTime(obj: THREE.Object3D, t: number): void {
	for (const u of holoUniforms(obj)) if (u.uTime) u.uTime.value = t;
}

/** Hiện hình từ chân lên: phần trên `y` (m, tọa độ thế giới) chưa hiện; 99 = hiện đủ. */
export function setHologramReveal(obj: THREE.Object3D, y: number): void {
	for (const u of holoUniforms(obj)) if (u.uRevealY) u.uRevealY.value = y;
}

/** Thả vật liệu hologram/quầng đã tạo (gọi trước khi dọn mô hình). */
export function disposeHologram(obj: THREE.Object3D): void {
	obj.traverse((m) => {
		(m.userData.holoMaterial as THREE.Material | undefined)?.dispose();
		if (m.userData.isHalo) ((m as THREE.Mesh).material as THREE.Material).dispose();
	});
}
