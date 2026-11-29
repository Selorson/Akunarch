// Đọc Co-Writer — Luật #6: chỉ mở readOnly + PRAGMA query_only, không bao giờ ghi.
import { DatabaseSync } from 'node:sqlite';
import { homedir } from 'node:os';
import { join } from 'node:path';

const COWRITER_DIR =
	process.env.COWRITER_DATA_DIR ||
	join(process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local'), 'Co-Writer');
export const COWRITER_DB = join(COWRITER_DIR, 'co_writer.db');
const COLS = 'id, subject_key, kind, name, summary, visual_anchor, mention_count';

export function toReadOnlySqliteUri(dbPath) {
	const raw = String(dbPath ?? '').trim();
	if (raw.startsWith('file:')) {
		return raw.includes('mode=ro') ? raw : `${raw}${raw.includes('?') ? '&' : '?'}mode=ro`;
	}
	const stripped = raw.replace(/^\\\\\?\\/, '');
	const normalized = stripped
		.replace(/\\/g, '/')
		.replace(/%/g, '%25')
		.replace(/\?/g, '%3F')
		.replace(/#/g, '%23');
	return `file:${normalized}?mode=ro`;
}

export function openCowriterRO(path = COWRITER_DB) {
	const uri = toReadOnlySqliteUri(path);
	const db = new DatabaseSync(uri, { readOnly: true, timeout: 3000 });
	try {
		db.exec('PRAGMA query_only = ON');
		db.function('norm_lc', { deterministic: true }, (val) =>
			String(val ?? '').toLocaleLowerCase('vi')
		);
		return db;
	} catch (err) {
		try {
			db.close();
		} catch {}
		throw err;
	}
}

/** Tìm 1 thực thể theo id (số), subject_key, hoặc tên (không phân biệt hoa/thường tiếng Việt). */
export function cowriterEntity(db, idOrKeyOrName) {
	const v = String(idOrKeyOrName).trim();
	if (/^\d+$/.test(v)) return db.prepare(`SELECT ${COLS} FROM story_entities WHERE id = ?`).get(Number(v)) ?? null;
	return (
		db.prepare(`SELECT ${COLS} FROM story_entities WHERE subject_key = ?`).get(v) ??
		db.prepare(`SELECT ${COLS} FROM story_entities WHERE name = ? ORDER BY mention_count DESC`).get(v) ??
		db.prepare(`SELECT ${COLS} FROM story_entities WHERE norm_lc(name) = norm_lc(?) ORDER BY mention_count DESC`).get(v) ??
		null
	);
}

export function cowriterSearch(db, { kind, query = '', limit = 20 } = {}) {
	const lcQuery = String(query).toLocaleLowerCase('vi');
	const like = `%${lcQuery.replace(/[\\%_]/g, (c) => `\\${c}`)}%`;
	const where = [`(norm_lc(COALESCE(name, '')) LIKE ? ESCAPE '\\' OR norm_lc(COALESCE(summary, '')) LIKE ? ESCAPE '\\')`];
	const params = [like, like];
	if (kind) {
		where.push('kind = ?');
		params.push(kind);
	}
	return db
		.prepare(`SELECT ${COLS} FROM story_entities WHERE ${where.join(' AND ')} ORDER BY mention_count DESC LIMIT ?`)
		.all(...params, Math.min(Math.max(1, limit), 200));
}
