// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// https://astro.build/config
export default defineConfig({
  integrations: [
    starlight({
      title: 'Diabetes Research Archive',
      description: 'Curated scientific literature archive on diabetes mechanisms and comorbidities',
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
