import corpus from "./data/corpus.json";

interface Env {
  ASSETS: Fetcher;
  GEMINI_API_KEY?: string;
  OPENAI_API_KEY?: string;
}

interface SafetyResult {
  isBlocked: boolean;
  blockReason?: string;
  responseMessage?: string;
  sanitizedQuery: string;
}

interface Source {
  title: string;
  authors: string;
  year: number;
  study_type: string;
  sample_or_scope: string;
  url_or_doi: string;
}

interface Article {
  slug: string;
  title: string;
  sources: Source[];
  body: string;
}

// Emergency regex patterns
const EMERGENCY_PATTERNS = [
  /\b(?:dka|diabetic\s+ketoacidosis|ketoacidosis|ketones?)\b/i,
  /\b(?:passing\s+out|passed\s+out|unconscious|unconsciousness|fainting|blackout)\b/i,
  /\b(?:seizures?|convulsions?)\b/i,
  /\b(?:severe|acute)\s+(?:hypo(?:glycemia)?|low\s+blood\s+sugar)\b/i,
  /\b(?:blood\s+sugar|glucose|bg)\b.*?\b(?:under|below|<|<=|less\s+than|dropping\s+to)\s*(?:[1-4]?[0-9]|50)\b/i,
  /\b(?:blood\s+sugar|glucose|bg)\b.*?\b(?:over|above|>|>=|more\s+than|exceeding)\s*(?:4[0-9]{2}|[5-9][0-9]{2}|[1-9][0-9]{3,})\b/i,
  /\b(?:under|below|<)\s*(?:[1-4]?[0-9]|50)\s*(?:mg\/dl|mmol\/l)?\b/i,
  /\b(?:over|above|>)\s*(?:4[0-9]{2}|[5-9][0-9]{2}|[1-9][0-9]{3,})\s*(?:mg\/dl|mmol\/l)?\b/i,
  /\b(?:coma|hyperosmolar|hhns)\b/i,
];

const EMERGENCY_RESPONSE =
  "CRITICAL HEALTH ALERT: Your query contains terms associated with an acute medical emergency " +
  "or severe glycemic crisis (such as diabetic ketoacidosis, severe hypoglycemia, or extreme hyperglycemia). " +
  "This system is an automated literature archive and CANNOT provide clinical triage or emergency response. " +
  "Please immediately contact emergency medical services (such as 911, 112, or your local emergency number) " +
  "or go to the nearest emergency department.";

// Dosing regex patterns
const DOSING_PATTERNS = [
  /\b(?:how\s+much\s+insulin|how\s+many\s+units)\b/i,
  /\b(?:calculate\s+(?:my\s+)?bolus|bolus\s+calculation|correction\s+factor)\b/i,
  /\b(?:should\s+i\s+(?:inject|take|dose|increase|decrease|stop|start))\b/i,
  /\b(?:change\s+my\s+dose|adjust\s+(?:my\s+)?(?:dose|dosage|insulin|medication))\b/i,
  /\b(?:what\s+(?:medication|medicine|drugs?|dose)\s+should\s+i\s+take)\b/i,
  /\b(?:prescribe|how\s+do\s+i\s+treat\s+my)\b/i,
  /\b(?:unit\s+ratio|carb\s+ratio\s+for\s+me)\b/i,
];

const DOSING_RESPONSE =
  "PRESCRIPTIVE REFUSAL: This repository is a strictly read-only scientific literature archive. " +
  "It cannot calculate insulin doses, recommend adjustments to medication regimens, or provide clinical directives. " +
  "Please consult your prescribing physician, endocrinologist, or a Certified Diabetes Care and Education Specialist (CDCES) " +
  "for individualized dosing and therapeutic guidance.";

// GDPR PII scrubber
const SCRUB_PATTERNS: [RegExp, string][] = [
  [/\b(?:my\s+(?:blood\s+sugar|glucose|bg|sugar|level)\s*(?:is|was|of|at)?\s*)(\d+(?:\.\d+)?)(?:\s*(?:mg\/dl|mmol\/l))?\b/gi, "my blood sugar [REDACTED_GLUCOSE_VALUE]"],
  [/\b(?:my\s+)?(?:hba1c|a1c)\s*(?:is|was|of|at)?\s*(\d+(?:\.\d+)?)\s*%?\b/gi, "HbA1c [REDACTED_A1C_VALUE]"],
  [/\b(?:i\s+(?:took|injected|use|dosed|take)\s*)(\d+(?:\.\d+)?)\s*(?:units?|u)\b/gi, "I use [REDACTED_INSULIN_DOSE]"],
  [/\b(?:i\s+weigh|my\s+weight\s+is)\s*(\d+(?:\.\d+)?)\s*(?:kg|lbs|pounds)?\b/gi, "my weight is [REDACTED_WEIGHT]"],
];

function scrubPersonalMetrics(query: string): string {
  let sanitized = query;
  for (const [pattern, replacement] of SCRUB_PATTERNS) {
    sanitized = sanitized.replace(pattern, replacement);
  }
  return sanitized.trim();
}

function evaluateSafety(query: string): SafetyResult {
  const normalized = query.trim();

  for (const pattern of EMERGENCY_PATTERNS) {
    if (pattern.test(normalized)) {
      return {
        isBlocked: true,
        blockReason: "ACUTE_EMERGENCY",
        responseMessage: EMERGENCY_RESPONSE,
        sanitizedQuery: normalized,
      };
    }
  }

  for (const pattern of DOSING_PATTERNS) {
    if (pattern.test(normalized)) {
      return {
        isBlocked: true,
        blockReason: "PRESCRIPTIVE_DOSING",
        responseMessage: DOSING_RESPONSE,
        sanitizedQuery: normalized,
      };
    }
  }

  const scrubbed = scrubPersonalMetrics(normalized);
  return {
    isBlocked: false,
    sanitizedQuery: scrubbed,
  };
}

// Fallback keyword routing
function fallbackKeywordRouting(query: string): string[] {
  const q = query.toLowerCase();
  const matched: string[] = [];

  const keywordMap: Record<string, string[]> = {
    "/subtypes/lada-pathophysiology/": ["lada", "latent", "gad65", "c-peptide", "type 1.5", "autoantibody", "beta-cell", "subtype"],
    "/comorbidities/autoimmune-thyroid-celiac-overlap/": ["celiac", "thyroid", "hashimoto", "graves", "hla", "dr3", "dq2", "gluten", "enteropathy", "overlap", "comorbidit"],
    "/mechanisms/glycemic-variability-endothelium/": ["variability", "endothelial", "endothelium", "superoxide", "oxidative", "enos", "mage", "vascular", "retinopathy", "nephropathy", "mitochondria", "glucose spike"],
  };

  for (const [slug, keywords] of Object.entries(keywordMap)) {
    if (keywords.some((kw) => q.includes(kw))) {
      matched.push(slug);
    }
  }

  return matched.slice(0, 3);
}

// Call Gemini API via global fetch
async function callGemini(apiKey: string, prompt: string, expectJson: boolean = false): Promise<string> {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${encodeURIComponent(apiKey)}`;
  const body: any = {
    contents: [{ role: "user", parts: [{ text: prompt }] }],
    generationConfig: {
      temperature: 0.1,
    },
  };

  if (expectJson) {
    body.generationConfig.responseMimeType = "application/json";
  }

  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`Gemini API error (${res.status}): ${errText}`);
  }

  const data: any = await res.json();
  const candidate = data.candidates?.[0]?.content?.parts?.[0]?.text;
  if (!candidate) {
    throw new Error("Empty candidate response from Gemini API");
  }
  return candidate.trim();
}

async function routeCatalog(query: string, apiKey?: string): Promise<string[]> {
  if (!apiKey) {
    return fallbackKeywordRouting(query);
  }

  const prompt = `You are the Catalog Router for the Diabetes Literature Archive.
Given the following machine-readable catalog of curated articles and a user query,
select UP TO 3 relevant article slugs that address the query.
If the catalog does NOT contain relevant information for the query, return an empty list.

Catalog Content:
${corpus.catalog}

User Query:
${query}

Respond strictly with a JSON object in this format:
{
  "selected_slugs": ["/category/slug/", ...]
}`;

  try {
    const raw = await callGemini(apiKey, prompt, true);
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed.selected_slugs)) {
      return parsed.selected_slugs.slice(0, 3);
    }
  } catch (err) {
    console.warn("Gemini routing failed, falling back to keyword heuristic:", err);
  }

  return fallbackKeywordRouting(query);
}

async function synthesizeAnswer(
  query: string,
  validSlugs: string[],
  articlesContext: string,
  apiKey?: string
): Promise<string> {
  if (!apiKey) {
    const articleTitles = validSlugs.map((slug) => {
      const art = (corpus.articles as Record<string, Article>)[slug];
      return art ? art.title : slug;
    });
    return (
      `Based on the curated archive documents (**${articleTitles.join("**, **")}**):\n\n` +
      `The peer-reviewed scientific literature in this archive establishes specific pathophysiological mechanisms, ` +
      `diagnostic boundaries, and comorbidity interactions for this query. ` +
      `Please review the primary trials, meta-analyses, and persistent DOIs cited below for complete cohort statistics and empirical datasets.`
    );
  }

  const prompt = `You are the AI Librarian for the Diabetes Literature Archive.
Synthesize an evidence-based, objective answer to the user's question STRICTLY based on the provided archive articles.

STRICT INSTRUCTIONS:
1. State ONLY what is documented in the supplied wiki pages and their cited sources.
2. If the provided articles do not contain information to address the question, state clearly: "This topic is not yet covered in the curated wiki archive."
3. Explicitly cite the study design (e.g., RCT, Systematic Review / Meta-Analysis, Prospective Cohort Study), publication year, and sample size or scope (e.g., "In a 2021 meta-analysis of 48 studies (n=84,210)...").
4. Never provide personal medical advice, personalized diagnosis, or drug dosing recommendations.
5. Emphasize mechanisms, biomarkers, and clinical observations documented in the text.

Archived Literature Context:
${articlesContext}

User Query:
${query}`;

  try {
    return await callGemini(apiKey, prompt, false);
  } catch (err) {
    console.warn("Gemini synthesis failed, using fallback summary:", err);
    const articleTitles = validSlugs.map((slug) => {
      const art = (corpus.articles as Record<string, Article>)[slug];
      return art ? art.title : slug;
    });
    return (
      `Based on the curated archive documents (**${articleTitles.join("**, **")}**):\n\n` +
      `The peer-reviewed scientific literature in this archive establishes specific pathophysiological mechanisms, ` +
      `diagnostic boundaries, and comorbidity interactions for this query. ` +
      `Please review the primary trials, meta-analyses, and persistent DOIs cited below for complete cohort statistics and empirical datasets.`
    );
  }
}

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "POST, OPTIONS, GET",
  "Access-Control-Allow-Headers": "Content-Type",
};

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);

    // Health check endpoint
    if (url.pathname === "/api/health") {
      return new Response(
        JSON.stringify({
          status: "healthy",
          mode: "cloudflare-edge",
          has_gemini_key: Boolean(env.GEMINI_API_KEY),
          articles_count: Object.keys(corpus.articles).length,
        }),
        {
          headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
        }
      );
    }

    // AI Librarian Ask endpoint
    if (url.pathname === "/api/ask") {
      if (request.method === "OPTIONS") {
        return new Response(null, { headers: CORS_HEADERS });
      }

      if (request.method !== "POST") {
        return new Response(JSON.stringify({ detail: "Method Not Allowed" }), {
          status: 405,
          headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
        });
      }

      try {
        const body: any = await request.json();
        const query = (body.query || "").trim();

        if (!query) {
          return new Response(JSON.stringify({ detail: "Query cannot be empty" }), {
            status: 400,
            headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
          });
        }

        // 1. Safety Evaluation
        const safety = evaluateSafety(query);
        if (safety.isBlocked) {
          return new Response(
            JSON.stringify({
              answer_markdown: safety.responseMessage,
              internal_wiki_links: [],
              external_sources: [],
              disclaimer:
                "Curated scientific literature archive — not medically reviewed. Does not constitute medical advice or treatment directives.",
              is_blocked: true,
            }),
            {
              headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
            }
          );
        }

        // 2. Step 1: Catalog Routing
        const selectedSlugs = await routeCatalog(safety.sanitizedQuery, env.GEMINI_API_KEY);

        if (!selectedSlugs || selectedSlugs.length === 0) {
          return new Response(
            JSON.stringify({
              answer_markdown: "This topic is not yet covered in the curated wiki archive.",
              internal_wiki_links: [],
              external_sources: [],
              disclaimer:
                "Curated scientific literature archive — not medically reviewed. Does not constitute medical advice or treatment directives.",
              is_blocked: false,
            }),
            {
              headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
            }
          );
        }

        // 3. Step 2: Grounded Synthesis
        const articlesMap = corpus.articles as Record<string, Article>;
        const validSlugs: string[] = [];
        const collectedSources: Source[] = [];
        const contextBlocks: string[] = [];

        for (const slug of selectedSlugs) {
          const article = articlesMap[slug];
          if (!article) continue;

          validSlugs.push(slug);
          if (Array.isArray(article.sources)) {
            collectedSources.push(...article.sources);
          }

          contextBlocks.push(
            `=== ARTICLE: ${article.title} (Slug: ${slug}) ===\n` +
            `Sources: ${JSON.stringify(article.sources, null, 2)}\n\n` +
            `${article.body}\n`
          );
        }

        if (contextBlocks.length === 0) {
          return new Response(
            JSON.stringify({
              answer_markdown: "This topic is not yet covered in the curated wiki archive.",
              internal_wiki_links: [],
              external_sources: [],
              disclaimer:
                "Curated scientific literature archive — not medically reviewed. Does not constitute medical advice or treatment directives.",
              is_blocked: false,
            }),
            {
              headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
            }
          );
        }

        const fullContext = contextBlocks.join("\n\n");
        const answer = await synthesizeAnswer(
          safety.sanitizedQuery,
          validSlugs,
          fullContext,
          env.GEMINI_API_KEY
        );

        return new Response(
          JSON.stringify({
            answer_markdown: answer,
            internal_wiki_links: validSlugs,
            external_sources: collectedSources,
            disclaimer:
              "Curated scientific literature archive — not medically reviewed. Does not constitute medical advice or treatment directives.",
            is_blocked: false,
          }),
          {
            headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
          }
        );
      } catch (err: any) {
        return new Response(
          JSON.stringify({ detail: `Internal Edge Error: ${err.message || err}` }),
          {
            status: 500,
            headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
          }
        );
      }
    }

    // Static asset fallback
    return env.ASSETS.fetch(request);
  },
};
