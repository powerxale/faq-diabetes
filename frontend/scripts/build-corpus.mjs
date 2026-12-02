import fs from 'fs';
import path from 'path';
import YAML from 'yaml';

const docsDir = path.resolve('src/content/docs');
const catalogPath = path.join(docsDir, 'catalog.md');
const catalog = fs.readFileSync(catalogPath, 'utf8');

const categories = ['subtypes', 'mechanisms', 'comorbidities'];
const articles = {};

for (const cat of categories) {
  const catDir = path.join(docsDir, cat);
  if (!fs.existsSync(catDir)) continue;
  for (const file of fs.readdirSync(catDir)) {
    if (!file.endsWith('.md') && !file.endsWith('.mdx')) continue;
    const fullPath = path.join(catDir, file);
    const content = fs.readFileSync(fullPath, 'utf8');
    const fmMatch = content.match(/^---\s*\n([\s\S]*?)\n---\s*\n([\s\S]*)$/);
    if (!fmMatch) continue;
    const frontmatter = YAML.parse(fmMatch[1]) || {};
    let body = fmMatch[2];
    body = body.replace(/import\s+.*?;\s*\n?/g, '');
    body = body.replace(/<[A-Z][A-Za-z0-9_]*[^>]*\/>/g, '');
    body = body.replace(/<[A-Z][A-Za-z0-9_]*[^>]*>[\s\S]*?<\/[A-Z][A-Za-z0-9_]*>/g, '');
    const slug = '/' + cat + '/' + file.replace(/\.(md|mdx)$/, '') + '/';
    articles[slug] = {
      slug,
      title: frontmatter.title || slug,
      sources: frontmatter.sources || [],
      body: body.trim()
    };
  }
}

const corpus = {
  catalog,
  articles,
  generated_at: new Date().toISOString()
};

const outDir = path.resolve('src/data');
if (!fs.existsSync(outDir)) {
  fs.mkdirSync(outDir, { recursive: true });
}

fs.writeFileSync(path.join(outDir, 'corpus.json'), JSON.stringify(corpus, null, 2), 'utf8');
console.log(`[build-corpus] Successfully compiled ${Object.keys(articles).length} articles into src/data/corpus.json`);
