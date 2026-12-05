import { defineCollection, z } from 'astro:content';
import { docsLoader } from '@astrojs/starlight/loaders';
import { docsSchema } from '@astrojs/starlight/schema';

export const collections = {
  docs: defineCollection({
    loader: docsLoader(),
    schema: docsSchema({
      extend: z.object({
        date_added: z.string().optional(),
        diabetes_subtypes: z.array(
          z.enum([
            'Type 1',
            'Type 2',
            'LADA',
            'MODY',
            'Gestational',
            'Type 3c',
            'Neonatal',
            'Secondary',
            'Prediabetes',
            'General',
          ])
        ).default(['General']),
        correlated_conditions: z.array(z.string()).default([]),
        affected_systems: z.array(
          z.enum([
            'Endocrine',
            'Cardiovascular',
            'Renal',
            'Nervous',
            'Immune',
            'Ocular',
            'Metabolic',
            'Hepatic',
            'Gastrointestinal',
            'Integumentary',
            'Musculoskeletal',
            'Reproductive',
            'Oral',
          ])
        ).default([]),
        sources: z.array(
          z.object({
            title: z.string(),
            authors: z.string(),
            year: z.number(),
            study_type: z.enum([
              'Systematic Review / Meta-Analysis',
              'Randomized Controlled Trial (RCT)',
              'Prospective Cohort Study',
              'Observational / Cross-Sectional',
              'Pathophysiology Review',
              'Clinical Consensus Statement'
            ]),
            sample_or_scope: z.string(),
            url_or_doi: z.string().url().startsWith('https://'),
          })
        ).default([]),
        related_pages: z.array(
          z.string().regex(/^\/(subtypes|mechanisms|comorbidities)\/[a-z0-9-]+\/?$/)
        ).default([]),
        plain_summary: z.object({
          overview: z.string(),
          key_takeaways: z.array(z.string()).min(1).max(6),
          everyday_terms: z.array(z.string()).default([]),
        }).optional(),
      }),
    }),
  }),
};
