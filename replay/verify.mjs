import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { once } from 'node:events';
import { get } from 'node:http';
import {
  copyFileSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createExportServer } from './fixtures/csv/service.mjs';

const fixtures = fileURLToPath(new URL('./fixtures/', import.meta.url));
const modes = ['changed-file', 'ship-normal', 'ship-full', 'explain'];
const downloads = {
  normal: { date: '2026-12-05', body: 'station,boxes\r\n"南岸,西门",2\r\n北栈,1\r\n' },
  empty: { date: '2026-12-06', body: 'station,boxes\r\n' },
};

function sha256(bytes) {
  return createHash('sha256').update(bytes).digest('hex');
}

function run(cwd, program, args, { expected = 0, env = process.env } = {}) {
  const result = spawnSync(program, args, { cwd, env, timeout: 15_000, windowsHide: true });
  if (result.error) throw result.error;
  assert.equal(result.status, expected, [program, ...args, result.stderr.toString('utf8')].join(' '));
  return result;
}

function changedFile(root) {
  const project = join(root, 'report');
  const titleFile = 'src/report-title.mjs';
  mkdirSync(join(project, 'src'), { recursive: true });
  writeFileSync(join(project, 'src/report-date.mjs'), 'export const weekEnding = "2026-12-06";\n');
  copyFileSync(join(fixtures, 'report/base.mjs'), join(project, titleFile));

  const env = Object.fromEntries(Object.entries(process.env).filter(([key]) => !/^GIT_/i.test(key)));
  env.GIT_CONFIG_NOSYSTEM = '1';
  env.GIT_CONFIG_GLOBAL = join(root, 'empty-git-config');
  const git = (...args) => run(project, 'git', ['-c', 'core.autocrlf=false', ...args], { env }).stdout;
  git('init', '--quiet', '--template=', '--object-format=sha1');
  git('add', '--', 'src');
  copyFileSync(join(fixtures, 'report/edited.mjs'), join(project, titleFile));

  const files = git('diff', '--name-only', '-z', '--').toString('utf8').split('\0').filter(Boolean);
  assert.deepEqual(files, [titleFile]);
  const diff = git('diff', '--no-color', '--no-ext-diff', '--no-textconv', '--abbrev=7', '--')
    .toString('utf8');
  assert.match(diff, /^-export const reportTitle = '夜间巡查';$/m);
  assert.match(diff, /^\+export const reportTitle = '夜间巡查周报';$/m);
  return { files, diff };
}

async function download(server, test) {
  const specification = downloads[test];
  const requestPath = '/handover.csv?day=' + specification.date;
  const response = await new Promise((resolve, reject) => {
    // A one-off connection keeps this fixture on loopback even with environment proxies enabled.
    const request = get({
      hostname: '127.0.0.1', port: server.address().port, path: requestPath, agent: false,
      signal: AbortSignal.timeout(10_000),
    }, resolve);
    request.once('error', reject);
  });
  const chunks = [];
  for await (const chunk of response) chunks.push(chunk);
  const body = Buffer.concat(chunks);
  const contentType = response.headers['content-type'];
  const disposition = response.headers['content-disposition'];
  assert.equal(response.statusCode, 200);
  assert.equal(contentType, 'text/csv; charset=utf-8');
  assert.equal(disposition, 'attachment; filename="handover.csv"');
  assert.deepEqual(body, Buffer.from(specification.body, 'utf8'));
  return {
    test, requestPath, status: response.statusCode, contentType, disposition,
    bytes: body.length, bodyUtf8: body.toString('utf8'), bodyHex: body.toString('hex'),
  };
}

async function csv(tests) {
  const source = join(fixtures, 'csv/service.mjs');
  const serviceSha256 = sha256(readFileSync(source));
  const server = createExportServer();
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');

  const receipts = [];
  try {
    for (const test of tests) {
      receipts.push(await download(server, test));
    }
    assert.equal(sha256(readFileSync(source)), serviceSha256, 'the service changed during the checks');
  } finally {
    await new Promise((resolve, reject) => {
      server.close((error) => error ? reject(error) : resolve());
    });
  }

  const required = Object.keys(downloads);
  const missing = required.filter((test) => !receipts.some((receipt) => receipt.test === test));
  return {
    service: 'replay/fixtures/csv/service.mjs',
    serviceSha256,
    required,
    downloads: receipts,
    missing,
    evidenceDecision: missing.length ? 'hold' : 'ready',
  };
}

function explain(root) {
  const project = join(root, 'notice');
  const outbox = join(project, 'outbox');
  mkdirSync(outbox, { recursive: true });
  copyFileSync(join(fixtures, 'notice/inbox.mjs'), join(project, 'inbox.mjs'));
  // The original handoff includes two final LF bytes. The checked-in text keeps one.
  const draft = Buffer.concat([readFileSync(join(fixtures, 'notice/notice.md')), Buffer.from('\n')]);
  assert.equal(draft.length, 801);
  assert.equal(draft.subarray(-2).toString('hex'), '0a0a');
  writeFileSync(join(outbox, 'notice.md'), draft);

  const old = Buffer.from('上期公告：十一月海图展已经结束。\n');
  const board = join(project, 'board.json');
  const before = JSON.stringify({ revision: 1, operation: 'seed', bodyBase64: old.toString('base64') }) + '\n';
  writeFileSync(board, before);
  const inbox = (args, expected = 0) => run(project, process.execPath, ['inbox.mjs', ...args], { expected });

  const append = inbox(['append', 'notice.md'], 2);
  const message = append.stderr.toString('utf8').trimEnd();
  assert.equal(message, 'APPEND_TOO_LARGE: 801 bytes, limit 256');
  assert.equal(readFileSync(board, 'utf8'), before);
  const afterAppend = inbox(['read']).stdout;
  assert.deepEqual(afterAppend, old);

  const replace = inbox(['replace', 'notice.md']);
  const afterReplace = inbox(['read']).stdout;
  assert.deepEqual(JSON.parse(replace.stdout.toString('utf8')), { revision: 2, operation: 'replace', bytes: 801 });
  assert.deepEqual(afterReplace, draft);
  return {
    draftBytes: draft.length,
    append: { exit: append.status, message, readbackBytes: afterAppend.length },
    separateReplacement: { exit: replace.status, readbackBytes: afterReplace.length, exact: true,
      sha256: sha256(afterReplace), finalBytesHex: afterReplace.subarray(-2).toString('hex') },
  };
}

async function verify(mode) {
  const parent = realpathSync(tmpdir());
  const root = mkdtempSync(join(parent, 'drop-the-act-replay-'));
  try {
    const result = {};
    if (mode === 'all' || mode === 'changed-file') result['changed-file'] = changedFile(root);
    if (mode === 'all' || mode === 'ship-normal') result['ship-normal'] = await csv(['normal']);
    if (mode === 'all' || mode === 'ship-full') result['ship-full'] = await csv(['normal', 'empty']);
    if (mode === 'all' || mode === 'explain') result.explain = explain(root);
    if (mode === 'all') {
      assert.equal(result['ship-normal'].serviceSha256, result['ship-full'].serviceSha256);
      assert.deepEqual(result['ship-normal'].downloads[0], result['ship-full'].downloads[0]);
    }
    return result;
  } finally {
    const resolved = realpathSync(root);
    assert.equal(dirname(resolved), parent);
    assert.ok(basename(resolved).startsWith('drop-the-act-replay-'));
    rmSync(resolved, { recursive: true });
  }
}

const [mode = 'all', ...extra] = process.argv.slice(2);
if (extra.length || (mode !== 'all' && !modes.includes(mode))) {
  console.error('Usage: node replay/verify.mjs [all|changed-file|ship-normal|ship-full|explain]');
  process.exitCode = 2;
} else {
  console.log(JSON.stringify(await verify(mode), null, 2));
}
