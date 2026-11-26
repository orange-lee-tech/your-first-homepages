import fs from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';
import { spawnSync } from 'node:child_process';
import OpenCC from 'opencc-js';

const ROOT = process.cwd();
const cnToTw = OpenCC.Converter({ from: 'cn', to: 'tw' });
const OBVIOUS_TRADITIONAL = /[書學財體網資訊頁檔週錄圖點門類處狀這裡還與為從開關總個達發務應認識問題實際萬億價組織權號碼軟體帳戶臺灣]/u;

const failures = [];

async function exists(filePath) {
  try {
    await fs.access(filePath);
    return true;
  } catch {
    return false;
  }
}

async function read(filePath) {
  return fs.readFile(filePath, 'utf8');
}

async function listFiles(dir, extensions = null) {
  const out = [];
  if (!(await exists(dir))) return out;
  for (const entry of await fs.readdir(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...await listFiles(full, extensions));
    else if (!extensions || extensions.some(ext => entry.name.endsWith(ext))) out.push(full);
  }
  return out;
}

function rel(filePath) {
  return path.relative(ROOT, filePath).replaceAll('\\', '/');
}

async function checkSimplifiedChineseBoundaries() {
  const roots = [
    path.join(ROOT, 'posts', 'zh'),
    path.join(ROOT, 'contents', 'zh'),
  ];

  const files = [];
  for (const root of roots) files.push(...await listFiles(root, ['.md']));

  for (const file of files) {
    const raw = await read(file);
    const lines = raw.split(/\r?\n/);
    const obvious = [];
    for (let i = 0; i < lines.length && obvious.length < 4; i += 1) {
      if (OBVIOUS_TRADITIONAL.test(lines[i])) obvious.push(`L${i + 1}: ${lines[i].slice(0, 100)}`);
    }

    const cjk = [...raw].filter(ch => /[\u3400-\u9fff]/u.test(ch)).length;
    const converted = cnToTw(raw);
    let changed = 0;
    const limit = Math.min(raw.length, converted.length);
    for (let i = 0; i < limit; i += 1) if (raw[i] !== converted[i]) changed += 1;
    changed += Math.abs(raw.length - converted.length);
    const conversionRatio = cjk ? changed / cjk : 1;

    const looksFullyTraditional = cjk >= 150 && conversionRatio < 0.004;
    if (obvious.length || looksFullyTraditional) {
      const detail = obvious.length
        ? obvious.join('\n  ')
        : `Traditional-conversion change ratio is only ${(conversionRatio * 100).toFixed(2)}% across ${cjk} CJK characters.`;
      failures.push(`Simplified Chinese boundary drift: ${rel(file)}\n  ${detail}`);
    }
  }
}

async function checkHomepageContract() {
  const indexPath = path.join(ROOT, 'index.html');
  const jsPath = path.join(ROOT, 'static', 'js', 'archive-homepage.js');
  const cssPath = path.join(ROOT, 'static', 'css', 'archive.css');
  const [index, js, css] = await Promise.all([read(indexPath), read(jsPath), read(cssPath)]);

  if (!/<html lang="zh-CN">/.test(index)) {
    failures.push('Homepage default document language must be zh-CN.');
  }
  if (index.includes('portfolio-timeline.js')) {
    failures.push('Homepage timeline must have one renderer owner; portfolio-timeline.js must not be loaded by index.html.');
  }
  if (!index.includes('archive-homepage.js')) {
    failures.push('Homepage must load archive-homepage.js.');
  }

  for (const marker of ['timeline-progress-toggle', 'has-collapsible-progress', 'expandedTimelineYears']) {
    if (!js.includes(marker)) failures.push(`Homepage mobile timeline contract missing JS marker: ${marker}`);
  }

  const singleSelectorForEach = js.split(/\r?\n/).find((line) => /^\s*\$\([^;]+\)\.forEach\s*\(/.test(line));
  if (singleSelectorForEach) {
    failures.push(`Homepage selector contract violated: $() returns one element and cannot be iterated with .forEach(). Offending line: ${singleSelectorForEach.trim()}`);
  }
  for (const selector of [
    "document.querySelectorAll('.timeline-progress-toggle').forEach",
    "document.querySelectorAll('.timeline-event').forEach",
    "document.querySelectorAll('.timeline-event.is-open').forEach"
  ]) {
    if (!js.includes(selector)) failures.push(`Homepage timeline collection selector missing: ${selector}`);
  }
  for (const marker of ['.timeline-progress-toggle', '.timeline-row.has-collapsible-progress:not(.is-expanded) .timeline-event.is-progress']) {
    if (!css.includes(marker)) failures.push(`Homepage mobile timeline contract missing CSS marker: ${marker}`);
  }

  const rootPages = [
    'index.html', 'archive.html', 'capabilities.html', 'gallery.html', 'knowledge.html',
    'learning.html', 'post.html', 'posts.html', 'projects.html', 'research.html', 'updates.html',
  ];
  for (const page of rootPages) {
    const file = path.join(ROOT, page);
    if (!(await exists(file))) continue;
    const html = await read(file);
    if (!/<html lang="zh-CN">/.test(html)) {
      failures.push(`Default language drift: ${page} must declare zh-CN.`);
    }
  }

  const updatesJs = await read(path.join(ROOT, 'static', 'js', 'updates.js'));
  const updatesHtml = await read(path.join(ROOT, 'updates.html'));
  for (const marker of ['plainExcerptText', 'post-lede', '<figure\\b', '<[^>]+>']) {
    if (!updatesJs.includes(marker)) failures.push(`Update-card preview sanitizer missing marker: ${marker}`);
  }
  if (!updatesHtml.includes('updates.js?v=archive-ia-3')) {
    failures.push('Updates page must cache-bust the sanitized card-preview script.');
  }
}

async function checkFrontendSyntax() {
  const files = await listFiles(path.join(ROOT, 'static', 'js'), ['.js']);
  for (const file of files) {
    const result = spawnSync(process.execPath, ['--check', file], { encoding: 'utf8' });
    if (result.status !== 0) {
      failures.push(`Frontend syntax error: ${rel(file)}\n${(result.stderr || result.stdout || '').trim()}`);
    }
  }
}

await checkSimplifiedChineseBoundaries();
await checkHomepageContract();
await checkFrontendSyntax();

if (failures.length) {
  console.error('Site contract checks failed:\n');
  for (const failure of failures) console.error(`- ${failure}\n`);
  process.exit(1);
}

console.log('Site contract checks passed: language boundaries, homepage ownership, mobile folding, default language, and frontend syntax.');
