/**
 * Hologram VN (Task 2.5): shader chép nguyên từ docs/vn-phim/mockups/hologram.html (bản đục kiểu Tripo anh đã ưng).
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';
import {
	HOLO_FRAG,
	HOLO_VERT,
	applyHologram,
	createHologramMaterial,
	setHologramReveal,
	setHologramTime
} from '../src/lib/vn/hologram.ts';

// Bỏ ký tự CR: git đổi xuống dòng tệp mẫu thành CRLF trên máy Windows.
const mockup = readFileSync(new URL('../../../docs/vn-phim/mockups/hologram.html', import.meta.url), 'utf8').split(String.fromCharCode(13)).join('');
const glsl = (name) => {
	const m = mockup.match(new RegExp(`const ${name} = /\\* glsl \\*/\`([\\s\\S]*?)\`;`));
	assert.ok(m, `không thấy ${name} trong bản mẫu`);
	return m[1];
};

test('shader khớp nguyên văn bản mẫu', () => {
	assert.equal(HOLO_VERT, glsl('HOLO_VERT'));
	assert.equal(HOLO_FRAG, glsl('HOLO_FRAG'));
});

test('createHologramMaterial: màu nhân vật, đục kiểu Tripo, thông số mặc định bản mẫu', () => {
	const m = createHologramMaterial('#3fd9b0');
	assert.ok(m instanceof THREE.ShaderMaterial);
	assert.equal(m.uniforms.uColor.value.getHexString(), '3fd9b0');
	assert.equal(m.transparent, true);
	assert.equal(m.blending, THREE.NormalBlending, 'ledger GĐ0: đục màu sữa, không cộng sáng');
	assert.equal(m.depthWrite, true);
	assert.equal(m.side, THREE.FrontSide);
	assert.ok('uMap' in m.uniforms);
	assert.equal(m.uniforms.uUseMap.value, 0);
	const want = { uFresnelPow: 2.5, uLines: 90, uFlicker: 0.12, uGlitch: 0.08, uBody: 0.72, uDetail: 0.85, uLineArt: 0, uRing: 0.8 };
	for (const [k, v] of Object.entries(want)) assert.equal(m.uniforms[k].value, v, k);
	// three r178 giải mã texture sRGB bằng phần cứng; đổi ngược đúng 1 chỗ lấy mẫu để độ sáng giống bản mẫu r128.
	assert.equal(m.fragmentShader.split('holoTexelSrgb(texture2D(uMap, vUv).rgb)').length, 2);
	assert.equal(m.fragmentShader.replace(/holoTexelSrgb\(texture2D\(uMap, vUv\)\.rgb\)/, 'texture2D(uMap, vUv).rgb').endsWith(HOLO_FRAG), true);

	const map = new THREE.Texture();
	const withMap = createHologramMaterial('#b36bff', map);
	assert.equal(withMap.uniforms.uMap.value, map);
	assert.equal(withMap.uniforms.uUseMap.value, 1);
});

test('applyHologram bật/tắt giữ vật liệu gốc, thêm quầng mờ, đổi màu', () => {
	const map = new THREE.Texture();
	const base = new THREE.MeshStandardMaterial({ map });
	const mesh = new THREE.Mesh(new THREE.BoxGeometry(), base);
	const root = new THREE.Group();
	root.add(mesh);

	applyHologram(root, true, '#3fd9b0');
	assert.ok(mesh.material instanceof THREE.ShaderMaterial);
	assert.equal(mesh.material.uniforms.uMap.value, map, 'lấy texture gốc làm nguồn chi tiết');
	const halo = mesh.children.find((c) => c.userData.isHalo);
	assert.ok(halo && halo.visible, 'có quầng mờ');

	applyHologram(root, true, '#ff4d5e');
	assert.equal(mesh.material.uniforms.uColor.value.getHexString(), 'ff4d5e');
	assert.equal(halo.material.uniforms.uColor.value.getHexString(), 'ff4d5e');
	assert.equal(mesh.children.filter((c) => c.userData.isHalo).length, 1, 'không nhân đôi quầng');

	setHologramTime(root, 3.5);
	setHologramReveal(root, 0.4);
	assert.equal(mesh.material.uniforms.uTime.value, 3.5);
	assert.equal(mesh.material.uniforms.uRevealY.value, 0.4);
	assert.equal(halo.material.uniforms.uRevealY.value, 0.4);

	applyHologram(root, false, '#ff4d5e');
	assert.equal(mesh.material, base);
	assert.equal(halo.visible, false);
});
