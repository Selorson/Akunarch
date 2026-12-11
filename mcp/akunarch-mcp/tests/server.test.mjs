import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import { fileURLToPath } from 'node:url';

const SERVER = fileURLToPath(new URL('../src/server.mjs', import.meta.url));
const EXPECTED = [
	'app_status',
	'project_list', 'project_get', 'project_patch', 'project_create', 'project_import_file',
	'gpu_enqueue', 'gpu_jobs', 'gpu_wait', 'gpu_cancel',
	'comfy_cloud_config', 'comfy_cloud_shutdown', 'comfy_cloud_status', 'comfy_cloud_push_selected',
	'ui_open_project', 'ui_screenshot',
	'cowriter_entity', 'cowriter_search',
	'selorson_audit', 'selorson_push_draft',
	'flycam_scene', 'flycam_recipes', 'flycam_solve', 'flycam_list', 'ui_open_flycam',
	'scene_list', 'scene_import', 'scene_update', 'scene_import_inbox',
	'vn_series_get', 'vn_series_save', 'vn_episode_get', 'vn_episode_save', 'vn_node_upsert', 'vn_node_delete',
	'vn_lint', 'vn_pack', 'vn_chapter_source', 'vn_push_draft',
	'voice_profiles_get', 'voice_enqueue_lines'
];

test('server liệt kê đúng 41 tool (kèm Trạm Mây Colab Đợt 2 + Flycam Đợt 4 + Kho cảnh Đợt 5 + VN v2 + Phòng giọng) và kiểm tham số bằng zod', async () => {
	const client = new Client({ name: 'test', version: '0' });
	await client.connect(new StdioClientTransport({ command: process.execPath, args: ['--disable-warning=ExperimentalWarning', SERVER] }));
	try {
		const { tools } = await client.listTools();
		assert.deepEqual(tools.map((t) => t.name).sort(), [...EXPECTED].sort());
		assert.match(tools.find((t) => t.name === 'selorson_push_draft').description, /anh đồng ý/);
		assert.match(tools.find((t) => t.name === 'vn_push_draft').description, /anh đồng ý/);
		const r = await client.callTool({ name: 'project_patch', arguments: { patch: {} } });
		assert.equal(r.isError, true);
		assert.match(JSON.stringify(r.content), /slug/);

		const badTarget = await client.callTool({
			name: 'comfy_cloud_config',
			arguments: { target: 'invalid_lane' }
		});
		assert.equal(badTarget.isError, true);

		const badScope = await client.callTool({ name: 'flycam_scene', arguments: { scope: 'C:\Windows' } });
		assert.equal(badScope.isError, true);
		assert.match(tools.find((t) => t.name === 'flycam_solve').description, /giải lại ĐÚNG 1 lần/);
		assert.equal(tools.find((t) => t.name === 'flycam_solve').inputSchema.properties.saveDir, undefined, 'saveDir chỉ dành cho test');
		assert.equal(tools.find((t) => t.name === 'scene_update').inputSchema.properties.status, undefined, 'AI không có tham số trạng thái');
		assert.match(tools.find((t) => t.name === 'vn_node_upsert').description, /khoa/);
		assert.match(tools.find((t) => t.name === 'vn_node_upsert').description, /glossary/);
		const badKind = await client.callTool({ name: 'scene_import', arguments: { src_path: 'E:/a.exe', kind: 'exe' } });
		assert.equal(badKind.isError, true);
	} finally {
		await client.close();
	}
});
