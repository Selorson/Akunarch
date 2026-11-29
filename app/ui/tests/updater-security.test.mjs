import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { sanitizeReleaseNotes, sanitizeUpdaterError } from '../src/lib/updater-sanitize.ts';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const UI_ROOT = path.resolve(__dirname, '..');
const REPO_ROOT = path.resolve(UI_ROOT, '..', '..');

test('UpdaterPanel ẩn sạch thông tin Git/GitHub/repo/URL máy chủ thô khỏi giao diện người dùng', () => {
	const panelSrc = fs.readFileSync(
		path.join(UI_ROOT, 'src', 'lib', 'components', 'UpdaterPanel.svelte'),
		'utf8'
	);
	for (const forbidden of [
		'github.com',
		'githubusercontent.com',
		'Akunarch-Release',
		'Selorson/Akunarch',
		'latest.json',
		'git tag',
		'git commit'
	]) {
		assert.ok(
			!panelSrc.toLowerCase().includes(forbidden.toLowerCase()),
			`UpdaterPanel.svelte không được lộ chuỗi '${forbidden}'`
		);
	}
	assert.ok(
		panelSrc.includes('cancelDownload'),
		'UpdaterPanel.svelte phải có nút Hủy tải gói cập nhật giữa chừng'
	);
});

test('sanitizeUpdaterError & sanitizeReleaseNotes che sạch URL GitHub và tên repo phát hành trong câu báo lỗi mạng', () => {
	const netErr = sanitizeUpdaterError(
		new Error(
			'error sending request for url (https://github.com/Selorson/Akunarch-Release/releases/latest/download/latest.json): dns error'
		),
		'2.3.3'
	);
	assert.equal(netErr.err, true);
	assert.doesNotMatch(netErr.text, /github|Akunarch-Release|https?:\/\//i);

	const genericErr = sanitizeUpdaterError(
		'checksum mismatch from https://objects.githubusercontent.com/Selorson/Akunarch-Release/pkg.exe on git host',
		'2.3.3'
	);
	assert.equal(genericErr.err, true);
	assert.doesNotMatch(genericErr.text, /github|Akunarch-Release|https?:\/\/|\bgit\b/i);

	const notFound = sanitizeUpdaterError('Could not fetch a valid release JSON from the remote', '2.3.3');
	assert.equal(notFound.err, false);
	assert.match(notFound.text, /v2\.3\.3/);

	const notes = sanitizeReleaseNotes(
		'Nâng cấp sân khấu 3D\nChi tiết: https://github.com/Selorson/Akunarch-Release/releases/tag/v2.3.4'
	);
	assert.ok(notes && !/github|Akunarch-Release|https?:\/\//i.test(notes));
});

test('ACL Tauri tối giản quyền và RELEASE_NOTES.md không lộ mã lỗi nội bộ hay đường dẫn/cổng thô', () => {
	const acl = JSON.parse(
		fs.readFileSync(path.join(REPO_ROOT, 'app', 'src-tauri', 'capabilities', 'default.json'), 'utf8')
	);
	for (const p of acl.permissions) {
		assert.ok(!String(p).startsWith('opener:'), `quyền dư thừa cần gỡ khỏi ACL: ${p}`);
	}

	const notes = fs.readFileSync(path.join(REPO_ROOT, 'RELEASE_NOTES.md'), 'utf8');
	for (const leak of ['REM-21', 'REM-74', 'BUG-01', 'KINH_NGHIEM.md', '8187', '_raw.mp4']) {
		assert.ok(!notes.includes(leak), `RELEASE_NOTES.md còn lộ chi tiết nội bộ '${leak}'`);
	}
});
