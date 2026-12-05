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
        "connect-src 'self' https://challenges.cloudflare.com",
        "frame-src https://challenges.cloudflare.com",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
      ],
      scriptDirective: {
        resources: ["'self'", "'wasm-unsafe-eval'", "https://challenges.cloudflare.com"],
        hashes: [
          "sha256-CucRf0bf0xYD/oKdMuRRn1yhi9AJeUlkP4LSbkp47Ls=",
          "sha256-f/zAUE74ucc3JYp4r4QQvkJofoQdkOIhHYK+jeZ6eko=",
          "sha256-yiTapURQAzVYqJIJXL03Gepg/022hHZUVvS4f8isCN8=",
          "sha256-wX2yOADeV+NMngflD5uYi3vl50SHC4sfM1EmylVjlX4=",
          "sha256-7eCV4jtsr4t4knb3c4FCRPeu7GGZeOUGE3XvWix0XOQ=",
        ],
      },
      styleDirective: {
        resources: ["'self'", "'unsafe-inline'"],
      },
    },
  },
  integrations: [
    starlight({
      title: 'Diabetes Research Archive',
      description: 'Curated scientific literature archive on diabetes mechanisms and comorbidities',
      components: {
        MarkdownContent: './src/components/WikiMarkdownContent.astro',
      },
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
