'use strict';

// Usage: node demo/verify.cjs <playwright-core path> <Chrome executable> <output directory>
// All browser contexts are isolated and offline. Clipboard writes stay inside a test stub.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const [playwrightPath, chromePath, outputDirectory] = process.argv.slice(2);
if (!playwrightPath || !chromePath || !outputDirectory) {
  console.error('Usage: node demo/verify.cjs <playwright-core path> <Chrome executable> <output directory>');
  process.exit(2);
}
const { chromium } = require(path.resolve(playwrightPath));
const root = path.resolve(__dirname, '..');
const docs = path.join(root, 'docs');
const cases = JSON.parse(fs.readFileSync(path.join(docs, 'demo-cases.json'), 'utf8'));
const rule = fs.readFileSync(path.join(root, 'rules', 'four-lines.md'), 'utf8').replace(/\r\n/g, '\n');
const markedRule = '<!-- drop-the-act begin -->\n' + rule + '<!-- drop-the-act end -->';
const ids = cases.map(item => item.id);
const output = path.resolve(outputDirectory);
fs.mkdirSync(output, { recursive: true });

async function noOverflow(page, label) {
  const dimensions = await page.evaluate(() => ({
    content: document.documentElement.scrollWidth,
    viewport: document.documentElement.clientWidth,
  }));
  assert(dimensions.content <= dimensions.viewport, `${label}: horizontal overflow ${JSON.stringify(dimensions)}`);
}

async function selectedCase(page, id) {
  await page.waitForFunction(id => {
    const panels = [...document.querySelectorAll('[data-case-panel]')];
    return panels.every(panel => panel.hidden === (panel.id !== id));
  }, id);
  assert.deepEqual(await page.locator('[data-case-panel]:visible').evaluateAll(nodes => nodes.map(node => node.id)), [id]);
  assert.equal(await page.locator(`#tab-${id}`).getAttribute('aria-selected'), 'true');
  assert.equal(await page.locator(`#tab-${id}`).getAttribute('tabindex'), '0');
}

async function checkCase(page, item, language, javaScriptEnabled) {
  const panel = page.locator('#' + item.id);
  if (javaScriptEnabled) {
    await page.locator('#tab-' + item.id).click();
    await selectedCase(page, item.id);
  } else {
    await panel.scrollIntoViewIfNeeded();
  }
  assert(await panel.isVisible());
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
  await page.goto(url);
  await selectedCase(page, 'changed-file');
  await page.locator('#tab-ship-normal').click();
  await selectedCase(page, 'ship-normal');
  await page.goBack();
  await selectedCase(page, 'changed-file');
  await page.goForward();
  await selectedCase(page, 'ship-normal');
  await page.locator('#tab-ship-normal').focus();
  for (const [key, id] of [['ArrowRight', 'ship-full'], ['ArrowDown', 'explain'], ['Home', 'changed-file'], ['End', 'explain'], ['ArrowLeft', 'ship-full'], ['ArrowUp', 'ship-normal']]) {
    await page.keyboard.press(key);
    await selectedCase(page, id);
    assert.equal(await page.locator(':focus').getAttribute('id'), 'tab-' + id);
    assert.equal(new URL(page.url()).hash, '#' + id);
  }
  await page.locator('#tab-explain').focus();
  await page.keyboard.press('Space');
  await selectedCase(page, 'explain');
  await page.locator('#tab-ship-normal').click();
  await page.locator('.setup-link').click();
  assert.equal(new URL(page.url()).hash, '#setup');
  await selectedCase(page, 'ship-normal');
  await page.locator('.stage-evidence').click();
  await selectedCase(page, 'changed-file');
  assert.equal(new URL(page.url()).hash, '#changed-file');
  for (const id of ids) {
    await page.goto(url + '?direct=' + id + '#' + id);
    await selectedCase(page, id);
    await noOverflow(page, 'deep link ' + id);
  }
  await page.goto(url + '?language#ship-full');
  await selectedCase(page, 'ship-full');
  await page.locator('[data-language-link]').click();
  assert.equal(new URL(page.url()).hash, '#ship-full');
  await selectedCase(page, 'ship-full');
  await page.locator('[data-language-link]').click();
  await selectedCase(page, 'ship-full');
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
            Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
              writeText: async text => {
                if (window.__rejectCopy) throw new DOMException('Permission denied', 'NotAllowedError');
                window.__copiedText = text;
              },
            } });
          });
          const page = await context.newPage();
          page.setDefaultTimeout(6000);
          const network = [];
          const errors = [];
          page.on('request', request => { if (/^https?:/.test(request.url())) network.push(request.url()); });
          page.on('pageerror', error => errors.push(error.message));
          try {
            await page.goto(url);
            assert.equal(await page.locator('html').getAttribute('lang'), language === 'en' ? 'en' : 'zh-CN');
            assert.equal(await page.locator('[data-case-panel]').count(), 4);
            assert.equal(await page.locator('.header-links').getByRole('link', { name: 'GitHub', exact: true }).count(), 1, 'Header GitHub link needs an accessible name');
            await noOverflow(page, label + ' initial');
            assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior), 'auto');
            if (!javaScriptEnabled) {
              assert.equal(await page.locator('[data-case-panel]:visible').count(), 4);
              assert.equal(await page.locator('[data-copy]:visible').count(), 0);
            } else {
              await selectedCase(page, 'changed-file');
              assert.equal(await page.locator('[data-case-tabs]').getAttribute('role'), 'tablist');
            }
            if (javaScriptEnabled && [390, 1440].includes(width)) {
              await page.screenshot({ path: path.join(output, `${language}-${width}-hero.png`) });
              await page.screenshot({ path: path.join(output, `${language}-${width}-full.png`), fullPage: true });
            }
            for (const item of cases) await checkCase(page, item, language, javaScriptEnabled);
            assert.equal(await page.locator('#setup-rules').textContent(), markedRule);
            assert.match(await page.locator('#setup-prompt').textContent(), /CSV/);
            for (const details of await page.locator('.setup-steps details').all()) {
              if ((await details.getAttribute('open')) === null) await details.locator('summary').click();
            }
            assert.equal(await page.locator('.setup-steps .step-content:visible').count(), 4);
            await noOverflow(page, label + ' setup');
            if (javaScriptEnabled) {
              await checkCopy(page);
              await checkNavigation(page, url);
            }
            await page.locator('.demo-note a').click();
            assert.equal(new URL(page.url()).pathname.split('/').pop(), 'replay.txt');
            assert.match(await page.locator('body').textContent(), /Recorded replies/);
            assert.deepEqual(network, [], label + ' must work without remote requests');
            assert.deepEqual(errors, [], label + ' JavaScript errors');
            console.log(`PASS ${label}: source replies, evidence, setup, keyboard, links, no overflow, offline`);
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
