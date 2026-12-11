'use strict';

// Usage: node demo/verify.cjs <playwright-core path> <Chrome executable> <output directory>
// All browser contexts are isolated and offline. Clipboard writes stay inside a test stub.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { pathToFileURL } = require('node:url');

const [playwrightPath, chromePath, outputDirectory] = process.argv.slice(2);
if (!playwrightPath || !chromePath || !outputDirectory) {
  console.error('Usage: node demo/verify.cjs <playwright-core path> <Chrome executable> <output directory>');
  process.exit(2);
}
const { chromium } = require(path.resolve(playwrightPath));
const root = path.resolve(__dirname, '..');
const docs = path.join(root, 'docs');
const technicalCases = JSON.parse(fs.readFileSync(path.join(docs, 'demo-cases.json'), 'utf8'));
const conversationData = JSON.parse(fs.readFileSync(path.join(docs, 'conversation-cases.json'), 'utf8'));
const cases = conversationData.cases;
const rule = fs.readFileSync(path.join(root, 'rules', 'conversation.md'), 'utf8').replace(/\r\n/g, '\n');
const markedRule = '<!-- drop-the-act begin -->\n' + rule + '<!-- drop-the-act end -->';
const ids = cases.map(item => item.id);
const labels = {
  zh: { native: '原生 Codex', 'four-lines': '原四行版', conversation: '新版 Drop the Act' },
  en: { native: 'Default Codex', 'four-lines': 'Original four lines', conversation: 'New Drop the Act' },
};
assert.equal(cases.length, 4);
assert.equal(cases.reduce((count, item) => count + item.answers.length, 0), 12);
const output = path.resolve(outputDirectory);
fs.mkdirSync(output, { recursive: true });

function visibleReply(answer, language) {
  return language === answer.language ? answer.original : answer[language];
}

function visibleQuestion(item, language) {
  return language === item.language ? item.prompt_original : item.prompt[language];
}

function setupPrompt(language) {
  const guide = fs.readFileSync(path.join(docs, language === 'en' ? 'quickstart.md' : 'zh-CN.md'), 'utf8').replace(/\r\n/g, '\n');
  const blocks = [...guide.matchAll(/^```text\n([\s\S]+?)^```$/gm)];
  assert.equal(blocks.length, 1, 'Each guide must have one public conversation prompt');
  return blocks[0][1].replace(/\n+$/, '');
}

async function noOverflow(page, label) {
  const dimensions = await page.evaluate(() => ({
    content: document.documentElement.scrollWidth,
    viewport: document.documentElement.clientWidth,
  }));
  assert(dimensions.content <= dimensions.viewport, `${label}: horizontal overflow ${JSON.stringify(dimensions)}`);
}

async function selectedCase(page, id) {
  await page.waitForFunction(({ id, count }) => {
    const panels = [...document.querySelectorAll('[data-case-panel]')];
    return panels.length === count && panels.some(panel => panel.id === id) &&
      panels.every(panel => panel.hidden === (panel.id !== id));
  }, { id, count: cases.length });
  assert.deepEqual(await page.locator('[data-case-panel]:visible').evaluateAll(nodes => nodes.map(node => node.id)), [id]);
  assert.equal(await page.locator(`#tab-${id}`).getAttribute('aria-selected'), 'true');
  assert.equal(await page.locator(`#tab-${id}`).getAttribute('tabindex'), '0');
}

async function followDocumentLink(page, link) {
  const destination = new URL(await link.getAttribute('href'), page.url()).href;
  await link.click();
  await page.waitForFunction(destination => window.location.href === destination &&
    document.readyState === 'complete', destination);
}

async function checkConversation(page, item, language, javaScriptEnabled) {
  const panel = page.locator('#' + item.id);
  if (javaScriptEnabled) {
    await page.locator('#tab-' + item.id).click();
    await selectedCase(page, item.id);
  } else {
    await panel.scrollIntoViewIfNeeded();
  }
  assert(await panel.isVisible());
  assert.equal(await panel.locator('h3').textContent(), item.title[language]);
  assert.equal(await panel.locator('.case-label').textContent(), item.category[language]);
  assert.equal(await panel.locator('.permalink').getAttribute('href'), '#' + item.id);
  assert.deepEqual(await panel.locator('figure.reply:visible').evaluateAll(nodes => nodes.map(node => node.dataset.condition)), ['four-lines', 'conversation']);
  assert.equal(await panel.locator('figure.reply').count(), 3);

  const prompt = panel.locator('.prompt-context');
  await prompt.locator(':scope > summary').focus();
  await page.keyboard.press('Enter');
  assert(await prompt.locator('.prompt-text').isVisible());
  assert.equal(await prompt.locator('.prompt-text').textContent(), visibleQuestion(item, language));
  if (language !== item.language) {
    const original = prompt.locator('.original');
    await original.locator('summary').click();
    assert.equal(await original.locator('.answer-text').textContent(), item.prompt_original);
    assert(await original.locator('.answer-text').isVisible());
  }

  const native = panel.locator('.legacy-comparison');
  assert.equal(await native.getAttribute('open'), null);
  await native.locator(':scope > summary').focus();
  await page.keyboard.press('Space');
  assert(await native.locator('figure.reply[data-condition="native"]').isVisible());
  for (const answer of item.answers) {
    const reply = panel.locator(`figure.reply[data-condition="${answer.condition}"]`);
    assert.equal(await reply.locator(':scope > figcaption > strong').textContent(), labels[language][answer.condition]);
    assert.equal(await reply.locator(':scope > .answer-text').textContent(), visibleReply(answer, language), `${item.id} ${answer.condition}`);
    assert.equal(await reply.locator('.run-id code').textContent(), answer.run);
    assert.equal(await reply.getAttribute('data-reply-sha256'), answer.sha256);
    assert.equal(createHash('sha256').update(answer.original, 'utf8').digest('hex'), answer.sha256);
    assert(await reply.isVisible());
    const translated = language !== answer.language;
    const kind = translated
      ? (language === 'en' ? 'English translation' : '中文译文')
      : (language === 'en' ? 'Original English reply' : '中文原答');
    assert.equal(await reply.locator('.reply-kind').textContent(), kind);
    if (translated) {
      const original = reply.locator('.original');
      await original.locator('summary').focus();
      await page.keyboard.press('Enter');
      assert(await original.locator('.answer-text').isVisible());
      assert.equal(await original.locator('.answer-text').textContent(), answer.original);
    }
  }
  if (item.notes?.[language]) {
    assert.equal(await panel.locator('.comparison-notes h4').textContent(), language === 'en' ? 'What changed in this reply' : '这次对话里');
    assert.equal(await panel.locator('.comparison-notes p').textContent(), item.notes[language]);
  }
  const method = panel.locator('.method');
  await method.locator('summary').click();
  assert.equal(await method.locator('a').getAttribute('href'), 'conversation-cases.json');
  assert.match(await method.locator('.method-body').textContent(), language === 'en' ? /preset scenarios.*no human preference statistics/ : /预设场景.*没有真人偏好统计/);
  await noOverflow(page, item.id + ' complete replies');
}

async function checkHero(page, language) {
  const item = cases[0];
  const hero = page.locator('.conversation-hero');
  assert.equal(await hero.locator('.prompt-text').textContent(), visibleQuestion(item, language).split(/\n\n/).at(-1));
  assert.equal(await hero.locator('.stage-evidence').getAttribute('href'), '#' + item.id);
  assert.deepEqual(await hero.locator('figure.hero-reply').evaluateAll(nodes => nodes.map(node => node.dataset.condition)), ['four-lines', 'conversation']);
  for (const condition of ['four-lines', 'conversation']) {
    const answer = item.answers.find(answer => answer.condition === condition);
    const reply = hero.locator(`figure[data-condition="${condition}"]`);
    assert.equal(await reply.locator('figcaption strong').textContent(), labels[language][condition]);
    assert.equal(await reply.locator(':scope > .answer-text').textContent(), visibleReply(answer, language));
    assert.equal(await reply.locator('.run-id code').textContent(), answer.run);
    assert.equal(await reply.getAttribute('data-reply-sha256'), answer.sha256);
    const clipping = await reply.locator(':scope > .answer-text').evaluate(node => ({
      client: node.clientHeight, scroll: node.scrollHeight, clamp: getComputedStyle(node).webkitLineClamp,
    }));
    assert(clipping.scroll <= clipping.client + 1, `${condition} hero reply is clipped`);
    assert(!Number(clipping.clamp), `${condition} hero reply is line-clamped`);
  }
}

async function checkTechnicalCase(page, item, language) {
  const archive = page.locator('#technical');
  if ((await archive.getAttribute('open')) === null) await archive.locator(':scope > summary').click();
  const panel = archive.locator('#' + item.id);
  await panel.scrollIntoViewIfNeeded();
  assert(await panel.isVisible());
  assert.equal(await panel.getAttribute('data-case-panel'), null, 'Technical archive must not participate in the main tabs');
  assert.equal(await panel.locator('h3').textContent(), item.question[language]);
  assert.equal(await panel.locator('.context').textContent(), item.context[language]);
  assert.equal(await panel.locator('.permalink').getAttribute('href'), '#' + item.id);
  const replies = panel.locator('figure.reply');
  assert.equal(await replies.count(), 2);
  for (let index = 0; index < item.answers.length; index++) {
    const answer = item.answers[index];
    const reply = replies.nth(index);
    assert.equal(await reply.locator(':scope > .answer-text').textContent(), answer[language], `${item.id} reply ${index}`);
    assert.equal(await reply.locator('.run-id code').textContent(), answer.run);
    if (language === 'en') {
      const original = reply.locator('.original');
      await original.locator('summary').focus();
      await page.keyboard.press('Enter');
      assert(await original.locator('.answer-text').isVisible());
      assert.equal(await original.locator('.answer-text').textContent(), answer.original);
    }
  }
  const proof = panel.locator('.proof');
  assert.equal(await proof.getAttribute('open'), null);
  assert(!(await proof.locator('.comparison').isVisible()), 'Conclusion should follow the evidence reveal');
  await proof.locator('summary').focus();
  await page.keyboard.press('Space');
  assert(await proof.locator('.comparison').isVisible());
  assert.equal(await proof.locator('.comparison').textContent(), item.comparison[language]);
  assert.equal(await proof.locator('.evidence-text').textContent(), item.evidence.text);
  const evidenceHref = await proof.locator('.evidence-links a').first().getAttribute('href');
  assert.equal(evidenceHref, item.evidence.href);
  assert(fs.existsSync(path.join(docs, evidenceHref)), evidenceHref);
  if (item.evidence.conditions_href) {
    assert.equal(await proof.locator(`a[href="${item.evidence.conditions_href}"]`).count(), 1);
    assert(fs.existsSync(path.join(docs, item.evidence.conditions_href)));
  }
  const method = panel.locator('.method');
  await method.locator('summary').click();
  assert.equal(await method.locator('pre').textContent(), item.replay);
  assert.equal(await method.locator('.hash').textContent(), item.method.four_lines_sha256);
  assert((await panel.locator('.host').textContent()).includes(item.host));
  await noOverflow(page, item.id);
}

async function checkNavigation(page, url) {
  const [first, second, third, last] = ids;
  await page.goto(url);
  await selectedCase(page, first);
  await page.locator('#tab-' + second).click();
  await selectedCase(page, second);
  await page.goBack();
  await selectedCase(page, first);
  await page.goForward();
  await selectedCase(page, second);
  await page.locator('#tab-' + second).focus();
  for (const [key, id] of [['ArrowRight', third], ['ArrowDown', last], ['Home', first], ['End', last], ['ArrowLeft', third], ['ArrowUp', second]]) {
    await page.keyboard.press(key);
    await selectedCase(page, id);
    assert.equal(await page.locator(':focus').getAttribute('id'), 'tab-' + id);
    assert.equal(new URL(page.url()).hash, '#' + id);
  }
  await page.locator('#tab-' + last).focus();
  await page.keyboard.press('Space');
  await selectedCase(page, last);
  await page.locator('#tab-' + second).click();
  await page.locator('.setup-link').click();
  assert.equal(new URL(page.url()).hash, '#setup');
  await selectedCase(page, second);
  await page.locator('.stage-evidence').click();
  await selectedCase(page, first);
  assert.equal(new URL(page.url()).hash, '#' + first);
  for (const id of ids) {
    await page.goto(url + '?direct=' + id + '#' + id);
    await selectedCase(page, id);
    await noOverflow(page, 'deep link ' + id);
  }
  await page.goto(url + '?language#' + third);
  await selectedCase(page, third);
  await followDocumentLink(page, page.locator('[data-language-link]'));
  assert.equal(new URL(page.url()).hash, '#' + third);
  await selectedCase(page, third);
  await followDocumentLink(page, page.locator('[data-language-link]'));
  await selectedCase(page, third);

  for (const item of technicalCases) {
    await page.goto(url + '?legacy=' + item.id + '#' + item.id);
    assert.equal(await page.locator('#technical').getAttribute('open'), '');
    assert(await page.locator('#' + item.id).isVisible());
    await selectedCase(page, first);
  }
  await followDocumentLink(page, page.locator('[data-language-link]'));
  assert.equal(new URL(page.url()).hash, '#' + technicalCases.at(-1).id);
  assert(await page.locator('#technical').evaluate(node => node.open));
  await selectedCase(page, first);
  await followDocumentLink(page, page.locator('[data-language-link]'));

  await page.goto(url);
  await page.locator('#tab-' + last).click();
  await page.evaluate(id => { window.location.hash = id; }, technicalCases[0].id);
  await page.waitForFunction(() => document.getElementById('technical').open);
  await selectedCase(page, last);
  // A normal link to an archived case must open its disclosure without changing tabs.
  await page.locator('#technical > summary').click();
  await page.evaluate(id => {
    const link = document.createElement('a');
    link.id = 'anchor-probe'; link.href = '#' + id; link.textContent = 'Open linked evidence';
    document.body.prepend(link);
  }, technicalCases[1].id);
  await page.locator('#anchor-probe').click();
  assert(await page.locator('#technical').evaluate(node => node.open));
  await selectedCase(page, last);
  // Give the actual native reply an anchor to exercise nested closed disclosures.
  await page.evaluate(id => {
    const target = document.querySelector(`#${id} .legacy-comparison .answer-text`);
    target.id = 'nested-reply-probe';
    document.getElementById('anchor-probe').href = '#nested-reply-probe';
  }, second);
  await page.locator('#anchor-probe').click();
  await selectedCase(page, second);
  assert(await page.locator('#nested-reply-probe').isVisible());
  assert(await page.locator('#' + second + ' .legacy-comparison').evaluate(node => node.open));
  await page.locator('#anchor-probe').evaluate(node => node.remove());
}

async function checkCopy(page) {
  const rulesButton = page.locator('[data-copy="setup-rules"]');
  await rulesButton.click();
  assert.equal(await page.evaluate(() => window.__copiedText), markedRule);
  assert.equal(await rulesButton.textContent(), await rulesButton.getAttribute('data-success'));
  const promptButton = page.locator('[data-copy="setup-prompt"]');
  await promptButton.click();
  assert.equal(await page.evaluate(() => window.__copiedText), await page.locator('#setup-prompt').textContent());
  await page.evaluate(() => { window.__rejectCopy = true; });
  await rulesButton.click();
  assert.equal(await rulesButton.textContent(), await rulesButton.getAttribute('data-idle'));
  assert.equal(await page.locator('#copy-status').textContent(), await page.locator('#copy-status').getAttribute('data-copy-failure'));
  assert.equal(await page.evaluate(() => window.getSelection().toString()), markedRule);

  // The destination can close while clipboard permission is pending.
  await page.evaluate(() => { window.__rejectCopy = false; window.__deferNextCopy = true; });
  await promptButton.click();
  await page.evaluate(() => {
    document.getElementById('setup-prompt').closest('details').open = false;
    window.__pendingCopy.reject(new DOMException('Permission denied', 'NotAllowedError'));
  });
  await page.waitForFunction(() => document.getElementById('setup-prompt').closest('details').open);
  assert.equal(await page.evaluate(() => window.getSelection().toString()), await page.locator('#setup-prompt').textContent());

  // A late failure from an earlier click must not replace a newer success message.
  await page.evaluate(() => { window.__deferNextCopy = true; });
  await rulesButton.click();
  await promptButton.click();
  await page.evaluate(() => { window.__pendingCopy.reject(new DOMException('Permission denied', 'NotAllowedError')); });
  assert.equal(await page.locator('#copy-status').textContent(), await promptButton.getAttribute('data-success'));
}

(async () => {
  const browser = await chromium.launch({ executablePath: chromePath });
  let count = 0;
  try {
    for (const language of ['en', 'zh']) {
      const file = language === 'en' ? 'index.html' : 'zh.html';
      const url = pathToFileURL(path.join(docs, file)).href;
      for (const width of [320, 390, 768, 1440]) {
        for (const javaScriptEnabled of [true, false]) {
          const label = `${language} ${width}px ${javaScriptEnabled ? 'JS' : 'no JS'}`;
          const context = await browser.newContext({ viewport: { width, height: width === 1440 ? 1000 : 844 }, javaScriptEnabled, offline: true, reducedMotion: 'reduce' });
          await context.addInitScript(() => {
            window.__copiedText = null;
            window.__rejectCopy = false;
            window.__deferNextCopy = false;
            window.__pendingCopy = null;
            Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
              writeText: async text => {
                if (window.__deferNextCopy) {
                  window.__deferNextCopy = false;
                  return new Promise((resolve, reject) => {
                    window.__pendingCopy = { reject, resolve: () => { window.__copiedText = text; resolve(); } };
                  });
                }
                if (window.__rejectCopy) throw new DOMException('Permission denied', 'NotAllowedError');
                window.__copiedText = text;
              },
            } });
          });
          const page = await context.newPage();
          page.setDefaultTimeout(6000);
          const network = [];
          const errors = [];
          const failedRequests = [];
          page.on('request', request => { if (/^https?:/.test(request.url())) network.push(request.url()); });
          page.on('requestfailed', request => failedRequests.push({ url: request.url(), error: request.failure()?.errorText }));
          page.on('pageerror', error => errors.push(error.message));
          try {
            await page.goto(url);
            assert.equal(await page.locator('html').getAttribute('lang'), language === 'en' ? 'en' : 'zh-CN');
            assert.equal(await page.locator('[data-case-tabs]').count(), 1);
            assert.deepEqual(await page.locator('[data-case-panel]').evaluateAll(nodes => nodes.map(node => node.id)), ids);
            assert.deepEqual(await page.locator('[data-case-tab]').evaluateAll(nodes => nodes.map(node => node.getAttribute('href'))), ids.map(id => '#' + id));
            for (const kind of ['css', 'js']) {
              const expected = 'demo.' + kind + '?v=' + createHash('sha256').update(fs.readFileSync(path.join(docs, 'demo.' + kind))).digest('hex').slice(0, 12);
              const asset = kind === 'css' ? page.locator('link[rel="stylesheet"]') : page.locator('script[src]');
              assert.equal(await asset.getAttribute(kind === 'css' ? 'href' : 'src'), expected, 'Asset URL must track the current contents');
            }
            assert(await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--ink').trim()), 'Versioned local stylesheet must load offline');
            assert.equal(await page.locator('.header-links').getByRole('link', { name: 'GitHub', exact: true }).count(), 1, 'Header GitHub link needs an accessible name');
            assert.equal(await page.locator('#technical').getAttribute('open'), null);
            await checkHero(page, language);
            await noOverflow(page, label + ' initial');
            assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior), 'auto');
            if (!javaScriptEnabled) {
              assert.equal(await page.locator('[data-case-panel]:visible').count(), cases.length);
              assert.equal(await page.locator('[data-copy]:visible').count(), 0);
            } else {
              await selectedCase(page, ids[0]);
              assert.equal(await page.locator('[data-case-tabs]').getAttribute('role'), 'tablist');
            }
            if (javaScriptEnabled && [390, 1440].includes(width)) {
              await page.screenshot({ path: path.join(output, `${language}-${width}-hero.png`) });
              await page.screenshot({ path: path.join(output, `${language}-${width}-full.png`), fullPage: true });
            }
            for (const item of cases) await checkConversation(page, item, language, javaScriptEnabled);
            for (const item of technicalCases) await checkTechnicalCase(page, item, language);
            assert.equal(await page.locator('#setup-rules').textContent(), markedRule);
            assert.equal(await page.locator('#setup-prompt').textContent(), setupPrompt(language));
            for (const details of await page.locator('.setup-steps details').all()) {
              if ((await details.getAttribute('open')) === null) await details.locator('summary').click();
            }
            assert.equal(await page.locator('.setup-steps .step-content:visible').count(), 4);
            await noOverflow(page, label + ' setup');
            if (javaScriptEnabled) {
              await checkCopy(page);
              await checkNavigation(page, url);
            }
            await followDocumentLink(page, page.locator('.demo-note a'));
            assert.equal(new URL(page.url()).pathname.split('/').pop(), 'conversation-cases.json');
            assert((await page.locator('body').textContent()).includes(conversationData.batch));
            await page.goBack();
            if (!(await page.locator('#technical').evaluate(node => node.open))) {
              await page.locator('#technical > summary').click();
            }
            await followDocumentLink(page, page.locator('#technical > a[href="replay.txt"]'));
            assert.equal(new URL(page.url()).pathname.split('/').pop(), 'replay.txt');
            assert.match(await page.locator('body').textContent(), /Recorded replies/);
            assert.deepEqual(network, [], label + ' must work without remote requests');
            assert.deepEqual(failedRequests, [], label + ' asset and document loads');
            assert.deepEqual(errors, [], label + ' JavaScript errors');
            console.log(`PASS ${label}: 12 source replies, translations, hero, archived evidence, setup, keyboard, links, no overflow, offline`);
            count++;
          } catch (error) {
            await page.screenshot({ path: path.join(output, `failure-${language}-${width}-${javaScriptEnabled ? 'js' : 'nojs'}.png`), fullPage: true });
            throw new Error(label + ': ' + error.message, { cause: error });
          } finally {
            await context.close();
          }
        }
      }
    }
  } finally {
    await browser.close();
  }
  console.log(`Verified ${count} language/viewport/script configurations. Clipboard was stubbed; the system clipboard was not changed.`);
})().catch(error => { console.error(error); process.exitCode = 1; });
