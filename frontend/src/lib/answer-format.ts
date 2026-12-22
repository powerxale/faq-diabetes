export type AnswerBlock =
  | { type: "heading"; level: 3 | 4; text: string }
  | { type: "ul"; items: string[] }
  | { type: "ol"; items: string[] }
  | { type: "paragraph"; lines: string[] };

const LATEX_REPLACEMENTS: Array<[RegExp, string]> = [
  [/\\%/g, "%"],
  [/\\geq\b/g, "≥"],
  [/\\ge\b/g, "≥"],
  [/\\leq\b/g, "≤"],
  [/\\le\b/g, "≤"],
  [/\\pm\b/g, "±"],
  [/\\times\b/g, "×"],
  [/\\cdot\b/g, "·"],
  [/\\approx\b/g, "≈"],
  [/\\neq\b/g, "≠"],
  [/\\rightarrow\b/g, "→"],
  [/\\to\b/g, "→"],
  [/\\alpha\b/g, "α"],
  [/\\beta\b/g, "β"],
  [/\\gamma\b/g, "γ"],
  [/\\delta\b/g, "δ"],
  [/\\mu\b/g, "μ"],
  [/\\Delta\b/g, "Δ"],
  [/\\[,; ]/g, " "],
];

const TEXT_WRAPPER_RE = /\\(?:text|mathrm|mathbf|mathit|operatorname)\{([^{}]*)\}/g;
const BRACED_SCRIPT_RE = /[_^]\{([^{}]*)\}/g;
const SINGLE_SCRIPT_RE = /[_^]([A-Za-z0-9])/g;

function normalizeMathFragment(expr: string): string {
  let out = expr;
  for (const [pattern, replacement] of LATEX_REPLACEMENTS) {
    out = out.replace(pattern, replacement);
  }
  for (let i = 0; i < 4; i += 1) {
    const next = out
      .replace(TEXT_WRAPPER_RE, "$1")
      .replace(BRACED_SCRIPT_RE, "$1")
      .replace(SINGLE_SCRIPT_RE, "$1");
    if (next === out) break;
    out = next;
  }
  return out.replace(/[{}]/g, "").replace(/ {2,}/g, " ");
}

/**
 * Convert inline/display LaTeX math ($...$, $$...$$) into readable Unicode prose
 * without altering standalone currency amounts like "$50 to $100".
 */
export function cleanLatexForProse(text: string): string {
  if (!text || !text.includes("$")) return text;

  const withoutDisplay = text.replace(/\$\$([^$]+?)\$\$/g, (_match, expr: string) =>
    normalizeMathFragment(expr).trim()
  );

  return withoutDisplay.replace(
    /(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)\$/g,
    (match, expr: string) => {
      const looksLikeCurrencyPair = /^\d[\d,.]*(?:\s+(?:to|and|or|-|–)\s+\d[\d,.]*)?$/i.test(expr) &&
        /\s+(?:to|and|or)\s+/i.test(expr);
      if (looksLikeCurrencyPair) {
        return match;
      }
      return normalizeMathFragment(expr);
    }
  );
}

/**
 * Parse markdown-like LLM answer text into structured blocks line-by-line,
 * handling single-newline transitions between headings, lists, and paragraphs.
 */
export function parseAnswerBlocks(md: string): AnswerBlock[] {
  const blocks: AnswerBlock[] = [];
  const rawLines = (md || "").split(/\r?\n/);

  let currentPara: string[] | null = null;
  let currentUl: string[] | null = null;
  let currentOl: string[] | null = null;

  const flushPara = () => {
    if (currentPara && currentPara.length > 0) {
      blocks.push({ type: "paragraph", lines: currentPara });
    }
    currentPara = null;
  };

  const flushUl = () => {
    if (currentUl && currentUl.length > 0) {
      blocks.push({ type: "ul", items: currentUl });
    }
    currentUl = null;
  };

  const flushOl = () => {
    if (currentOl && currentOl.length > 0) {
      blocks.push({ type: "ol", items: currentOl });
    }
    currentOl = null;
  };

  const flushAll = () => {
    flushPara();
    flushUl();
    flushOl();
  };

  for (const rawLine of rawLines) {
    const trimmed = rawLine.trim();
    if (!trimmed) {
      flushAll();
      continue;
    }

    const headingMatch = /^\s*(#{1,4})\s+(.+)$/.exec(rawLine);
    if (headingMatch) {
      flushAll();
      blocks.push({
        type: "heading",
        level: headingMatch[1].length >= 3 ? 4 : 3,
        text: cleanLatexForProse(headingMatch[2].trim()),
      });
      continue;
    }

    const ulMatch = /^\s*[-*•]\s+(.+)$/.exec(rawLine);
    if (ulMatch) {
      flushPara();
      flushOl();
      if (!currentUl) currentUl = [];
      currentUl.push(cleanLatexForProse(ulMatch[1].trim()));
      continue;
    }

    const olMatch = /^\s*\d+\.\s+(.+)$/.exec(rawLine);
    if (olMatch) {
      flushPara();
      flushUl();
      if (!currentOl) currentOl = [];
      currentOl.push(cleanLatexForProse(olMatch[1].trim()));
      continue;
    }

    flushUl();
    flushOl();
    if (!currentPara) currentPara = [];
    currentPara.push(cleanLatexForProse(trimmed));
  }

  flushAll();
  return blocks;
}
