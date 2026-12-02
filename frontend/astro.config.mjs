// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { unified } from '@astrojs/markdown-remark';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';

// https://astro.build/config
export default defineConfig({
  markdown: {
    processor: unified({
      remarkPlugins: [remarkMath],
      rehypePlugins: [rehypeKatex],
    }),
  },
  security: {
    csp: {
      algorithm: 'SHA-256',
      directives: [
        "default-src 'self'",
        "img-src 'self' data:",
        "font-src 'self' data:",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
      ],
      styleDirective: {
        resources: ["'self'", "'unsafe-inline'"],
      },
    },
  },
  integrations: [
    starlight({
      title: 'Diabetes Research Archive',
      description: 'Curated scientific literature archive on diabetes mechanisms and comorbidities',
      customCss: [
        './src/styles/katex.css',
      ],
      sidebar: [
        {
          label: 'Overview',
          items: [
            { label: 'Master Catalog', slug: 'catalog' },
            { label: 'Curation Log', slug: 'log' },
          ],
        },
        {
          label: 'Diabetes Subtypes',
          items: [{ autogenerate: { directory: 'subtypes' } }],
        },
        {
          label: 'Physiological Mechanisms',
          items: [{ autogenerate: { directory: 'mechanisms' } }],
        },
        {
          label: 'Comorbidities & Cross-Conditions',
          items: [{ autogenerate: { directory: 'comorbidities' } }],
        },
      ],
    }),
  ],
});
