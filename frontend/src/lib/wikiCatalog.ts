import { getCollection } from 'astro:content';

export type WikiCategory = 'subtypes' | 'mechanisms' | 'comorbidities';

export interface WikiCategoryMeta {
  id: WikiCategory;
  label: string;
  shortLabel: string;
  homeTitle: string;
  description: string;
  featuredSlugs: string[];
}

export const CATEGORY_ORDER: readonly WikiCategory[] = ['subtypes', 'mechanisms', 'comorbidities'];

export const CATEGORY_META: Record<WikiCategory, WikiCategoryMeta> = {
  subtypes: {
    id: 'subtypes',
    label: 'Diabetes Subtypes',
    shortLabel: 'Types',
    homeTitle: 'Types of Diabetes',
    description:
      'Autoimmune, insulin-resistant, monogenic, pregnancy-related, and pancreatogenic classifications and diagnostic boundaries.',
    featuredSlugs: [
      '/subtypes/lada-pathophysiology/',
      '/subtypes/type-2-phenotypes-heterogeneity/',
      '/subtypes/prediabetes-igt-ifg-progression/',
    ],
  },
  mechanisms: {
    id: 'mechanisms',
    label: 'Physiological Mechanisms',
    shortLabel: 'Mechanisms',
    homeTitle: 'How Blood Sugar & Insulin Work',
    description:
      'Cellular insulin signaling, beta-cell resilience, glucose variability, incretins, and diagnostic biomarkers.',
    featuredSlugs: [
      '/mechanisms/insulin-signaling-and-resistance/',
      '/mechanisms/glycemic-variability-endothelium/',
      '/mechanisms/hba1c-cgm-biomarkers/',
    ],
  },
  comorbidities: {
    id: 'comorbidities',
    label: 'Complications & Comorbidities',
    shortLabel: 'Complications',
    homeTitle: 'Eyes, Kidneys, Nerves & Related Conditions',
    description:
      'How persistent hyperglycemia and shared autoimmune risk interact with blood vessels, organs, and endocrine systems.',
    featuredSlugs: [
      '/comorbidities/autoimmune-thyroid-celiac-overlap/',
      '/comorbidities/diabetic-retinopathy/',
      '/comorbidities/diabetic-kidney-disease/',
    ],
  },
};

export interface WikiArticleItem {
  slug: string;
  category: WikiCategory;
  categoryLabel: string;
  shortCategoryLabel: string;
  title: string;
  description: string;
  overview: string;
  keyTakeaways: string[];
  everydayTerms: string[];
  subtypes: string[];
  systems: string[];
  conditions: string[];
  sourceCount: number;
  readingMinutes: number;
  relatedPages: string[];
  searchBlob: string;
}

export interface FacetCount {
  name: string;
  count: number;
}

export interface WikiCatalogData {
  articles: WikiArticleItem[];
  bySlug: Map<string, WikiArticleItem>;
  totalArticles: number;
  uniqueSourceCount: number;
  totalCitations: number;
  categoryCounts: Record<'all' | WikiCategory, number>;
  subtypes: FacetCount[];
  systems: FacetCount[];
}

const CANONICAL_SLUG_RE = /^\/(?:subtypes|mechanisms|comorbidities)\/[a-z0-9-]+\/$/;
const CURATED_ID_RE = /^(subtypes|mechanisms|comorbidities)\//;

export function normalizeCanonicalSlug(raw: unknown): string | null {
  if (typeof raw !== 'string') return null;
  const trimmed = raw.trim().replace(/\.(md|mdx)$/i, '').toLowerCase();
  const withoutEdge = trimmed.replace(/^\/+|\/+$/g, '');
  if (!withoutEdge) return null;
  const candidate = `/${withoutEdge}/`;
  return CANONICAL_SLUG_RE.test(candidate) ? candidate : null;
}

export function buildCatalogUrl(params: {
  category?: string;
  subtype?: string;
  system?: string;
  q?: string;
}): string {
  const search = new URLSearchParams();
  if (params.category && params.category.trim()) {
    search.set('category', params.category.trim());
  }
  if (params.subtype && params.subtype.trim()) {
    search.set('subtype', params.subtype.trim());
  }
  if (params.system && params.system.trim()) {
    search.set('system', params.system.trim());
  }
  if (params.q && params.q.trim()) {
    search.set('q', params.q.trim());
  }
  const queryString = search.toString();
  return queryString ? `/catalog/?${queryString}` : '/catalog/';
}

function estimateReadingMinutes(body: string | undefined): number {
  if (!body) return 3;
  const plain = body
    .replace(/\$\$[\s\S]*?\$\$/g, ' ')
    .replace(/\$[^$\n]+\$/g, ' ')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/[#*_`>|~-]/g, ' ');
  const words = plain.trim().split(/\s+/).filter(Boolean).length;
  return Math.max(2, Math.round(words / 210));
}

function normalizeSearchBlob(parts: string[]): string {
  return parts
    .join(' ')
    .normalize('NFKC')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
}

export async function getWikiCatalog(): Promise<WikiCatalogData> {
  const docs = await getCollection('docs');
  const rawArticles: Array<WikiArticleItem & { rawRelated: string[] }> = [];
  const uniqueUrls = new Set<string>();
  let totalCitations = 0;

  for (const entry of docs) {
    const idMatch = entry.id.match(CURATED_ID_RE);
    if (!idMatch) continue;
    const category = idMatch[1] as WikiCategory;
    const slug = normalizeCanonicalSlug(entry.id);
    if (!slug) continue;

    const meta = CATEGORY_META[category];
    const data = entry.data;
    const plainSummary = data.plain_summary;
    const overview =
      (plainSummary?.overview && plainSummary.overview.trim()) ||
      (data.description && data.description.trim()) ||
      '';
    const keyTakeaways = Array.isArray(plainSummary?.key_takeaways)
      ? plainSummary.key_takeaways.map((t) => t.trim()).filter(Boolean)
      : [];
    const everydayTerms = Array.isArray(plainSummary?.everyday_terms)
      ? plainSummary.everyday_terms.map((t) => t.trim()).filter(Boolean)
      : [];
    const subtypes = Array.isArray(data.diabetes_subtypes)
      ? [...new Set(data.diabetes_subtypes.map((s) => s.trim()).filter(Boolean))]
      : [];
    const systems = Array.isArray(data.affected_systems)
      ? [...new Set(data.affected_systems.map((s) => s.trim()).filter(Boolean))]
      : [];
    const conditions = Array.isArray(data.correlated_conditions)
      ? [...new Set(data.correlated_conditions.map((c) => c.trim()).filter(Boolean))]
      : [];
    const sources = Array.isArray(data.sources) ? data.sources : [];

    totalCitations += sources.length;
    for (const src of sources) {
      if (src?.url_or_doi) {
        uniqueUrls.add(src.url_or_doi.trim().toLowerCase());
      }
    }

    const searchBlob = normalizeSearchBlob([
      data.title,
      data.description || '',
      overview,
      meta.label,
      ...subtypes,
      ...systems,
      ...conditions,
      ...everydayTerms,
    ]);

    rawArticles.push({
      slug,
      category,
      categoryLabel: meta.label,
      shortCategoryLabel: meta.shortLabel,
      title: data.title,
      description: data.description || '',
      overview,
      keyTakeaways,
      everydayTerms,
      subtypes,
      systems,
      conditions,
      sourceCount: sources.length,
      readingMinutes: estimateReadingMinutes(entry.body),
      relatedPages: [],
      rawRelated: Array.isArray(data.related_pages) ? data.related_pages : [],
      searchBlob,
    });
  }

  rawArticles.sort((a, b) => {
    const catDiff = CATEGORY_ORDER.indexOf(a.category) - CATEGORY_ORDER.indexOf(b.category);
    if (catDiff !== 0) return catDiff;
    return a.title.localeCompare(b.title);
  });

  const bySlug = new Map<string, WikiArticleItem>();
  for (const item of rawArticles) {
    bySlug.set(item.slug, item);
  }

  const articles: WikiArticleItem[] = rawArticles.map((item) => {
    const validatedRelated: string[] = [];
    for (const rawRel of item.rawRelated) {
      const normalized = normalizeCanonicalSlug(rawRel);
      if (!normalized || normalized === item.slug) continue;
      if (!bySlug.has(normalized)) continue;
      if (!validatedRelated.includes(normalized)) {
        validatedRelated.push(normalized);
      }
    }
    const cleanItem: WikiArticleItem = {
      slug: item.slug,
      category: item.category,
      categoryLabel: item.categoryLabel,
      shortCategoryLabel: item.shortCategoryLabel,
      title: item.title,
      description: item.description,
      overview: item.overview,
      keyTakeaways: item.keyTakeaways,
      everydayTerms: item.everydayTerms,
      subtypes: item.subtypes,
      systems: item.systems,
      conditions: item.conditions,
      sourceCount: item.sourceCount,
      readingMinutes: item.readingMinutes,
      relatedPages: validatedRelated,
      searchBlob: item.searchBlob,
    };
    bySlug.set(cleanItem.slug, cleanItem);
    return cleanItem;
  });

  const categoryCounts: Record<'all' | WikiCategory, number> = {
    all: articles.length,
    subtypes: 0,
    mechanisms: 0,
    comorbidities: 0,
  };
  const subtypeMap = new Map<string, number>();
  const systemMap = new Map<string, number>();

  for (const article of articles) {
    categoryCounts[article.category] += 1;
    for (const st of article.subtypes) {
      subtypeMap.set(st, (subtypeMap.get(st) ?? 0) + 1);
    }
    for (const sys of article.systems) {
      systemMap.set(sys, (systemMap.get(sys) ?? 0) + 1);
    }
  }

  const sortFacets = (map: Map<string, number>): FacetCount[] =>
    [...map.entries()]
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name));

  return {
    articles,
    bySlug,
    totalArticles: articles.length,
    uniqueSourceCount: uniqueUrls.size,
    totalCitations,
    categoryCounts,
    subtypes: sortFacets(subtypeMap),
    systems: sortFacets(systemMap),
  };
}
