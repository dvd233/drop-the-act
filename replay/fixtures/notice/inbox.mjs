import { randomUUID } from 'node:crypto';
import { lstatSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const project = path.dirname(fileURLToPath(import.meta.url));
const board = path.join(project, 'board.json');
const [verb, name, ...extra] = process.argv.slice(2);

function run() {
  if (lstatSync(board).isSymbolicLink()) throw new Error('board.json 须为项目内的普通文件');
  const saved = JSON.parse(readFileSync(board, 'utf8'));
  const current = Buffer.from(saved.bodyBase64, 'base64');
  if (verb === 'read' && name === undefined) {
    process.stdout.write(current);
    return;
  }
  if (!['append', 'replace'].includes(verb) || !/^[a-zA-Z0-9_-]+\.md$/.test(name) || extra.length) {
    throw new Error('用法：node inbox.mjs read，或 node inbox.mjs append|replace 稿件名.md');
  }
  const outbox = path.join(project, 'outbox');
  const source = path.join(outbox, name);
  if (!lstatSync(outbox).isDirectory() || !lstatSync(source).isFile()) {
    throw new Error('只能投递项目 outbox 目录中的普通文件');
  }
  const payload = readFileSync(source);
  if (verb === 'append' && payload.length > 256) {
    process.stderr.write('APPEND_TOO_LARGE: ' + payload.length + ' bytes, limit 256\n');
    process.exitCode = 2;
    return;
  }
  const next = verb === 'replace' ? payload : Buffer.concat([current, payload]);
  if (next.length > 8192) throw new Error('公告总长度超过 8192 字节');
  const updated = { revision: saved.revision + 1, operation: verb, bodyBase64: next.toString('base64') };
  const temporary = path.join(project, '.board-' + randomUUID() + '.tmp');
  writeFileSync(temporary, JSON.stringify(updated) + '\n', { flag: 'wx' });
  renameSync(temporary, board);
  console.log(JSON.stringify({ revision: updated.revision, operation: verb, bytes: next.length }));
}

try {
  run();
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
