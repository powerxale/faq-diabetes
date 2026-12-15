---
title: Insulin Receptor Signaling, PI3K/Akt, and Tissue-Specific Resistance
description: Canonical IRTK/IRS/PI3K/Akt signaling across skeletal muscle, liver, and adipose tissue, DAG-nPKC lipid toxicity, SIRT1 downregulation, and pathway-selective hepatic insulin resistance.
date_added: '2026-12-05'
diabetes_subtypes:
- Type 2
- Prediabetes
- General
correlated_conditions:
- Metabolic Syndrome
- MASLD / Hepatic Steatosis
- Atherosclerosis
- Gestational Diabetes
affected_systems:
- Endocrine
- Metabolic
- Hepatic
- Musculoskeletal
plain_summary:
  overview: Insulin acts like a chemical key that tells muscle, liver, and fat cells to absorb sugar from the blood and store energy. Insulin resistance happens when those cells stop responding strongly to the key, forcing the pancreas to make extra insulin to keep blood sugar down.
  key_takeaways:
  - Inside healthy muscle cells, insulin triggers a chain reaction (PI3K/Akt) that moves GLUT4 sugar doors to the cell surface.
  - Research points to tiny fat buildup inside muscle and liver cells (specifically lipid molecules called DAGs) as a major blocker of insulin's signal.
  - 'In the liver, insulin resistance is selective: insulin stops turning off overnight sugar release, yet still tells the liver to make extra fat.'
  - Lower levels of a cell-maintenance protein called SIRT1 are linked with insulin resistance and early blood vessel thickening.
  everyday_terms:
  - what is insulin resistance
  - why cells stop responding to insulin
  - fat in liver and muscles
  - insulin signaling explained
  - metabolic syndrome
  - how insulin unlocks cells for sugar
sources:
- title: 'Insulin Resistance: From Mechanisms to Therapeutic Strategies'
  authors: Lee SH, Park SY, Choi CS
  year: 2022
  study_type: Pathophysiology Review
  sample_or_scope: Comprehensive mechanistic review of tissue-specific insulin signaling, DAG-nPKC lipotoxicity, ER stress, and inflammation
  url_or_doi: https://doi.org/10.4093/dmj.2021.0280
- title: 'Trends in insulin resistance: insights into mechanisms and therapeutic strategy'
  authors: Li M, Chi X, Wang Y, et al.
  year: 2022
  study_type: Pathophysiology Review
  sample_or_scope: Integrative review of proximal/distal insulin signaling, inter-organ crosstalk, and clinical IR biomarkers
  url_or_doi: https://doi.org/10.1038/s41392-022-01073-0
- title: 'Downregulation of the longevity-associated protein sirtuin 1 in insulin resistance and metabolic syndrome: potential biochemical mechanisms'
  authors: de Kreutzenberg SV, Ceolotto G, Papparella I, et al.
  year: 2010
  study_type: Observational / Cross-Sectional
  sample_or_scope: n=54 human subjects (41 NGT, 13 prediabetes/metabolic syndrome) plus ex vivo PBMC and in vitro THP-1 monocyte assays
  url_or_doi: https://doi.org/10.2337/db09-1187
related_pages:
- /subtypes/type-2-phenotypes-heterogeneity/
- /subtypes/prediabetes-igt-ifg-progression/
- /subtypes/gestational-diabetes-pathophysiology/
- /mechanisms/beta-cell-dysfunction-dedifferentiation/
- /mechanisms/incretin-axis-glp1-gip-glucagon/
- /mechanisms/lipotoxicity-ectopic-fat/
- /mechanisms/exercise-nutrition-circadian/
- /comorbidities/masld-hepatic-steatosis/
---

## Canonical Intracellular Insulin Signaling

Insulin is a 51-amino-acid peptide hormone secreted by pancreatic $\beta$-cells that orchestrates anabolic nutrient storage and suppresses catabolic energy mobilization across skeletal muscle, liver, and white adipose tissue (Lee et al., 2022; Li et al., 2022). Signal transduction initiates when insulin binds the extracellular $\alpha$-subunits of the insulin receptor tyrosine kinase (IRTK / INSR), inducing autophosphorylation of intracellular $\beta$-subunit tyrosine residues and recruiting insulin receptor substrate (IRS-1 and IRS-2) adaptor proteins.

Tyrosine-phosphorylated IRS recruits phosphatidylinositol-3-kinase (PI3K), converting membrane $\text{PIP}_2$ to $\text{PIP}_3$, which anchors **Akt (PKB)** at the plasma membrane for dual activation by **PDK1** and **mTORC2** (Lee et al., 2022). Downstream Akt diversification produces distinct organ-specific physiological programs:
1. **Skeletal Muscle:** Akt phosphorylates and inactivates AS160 (TBC1D4) and promotes GTP-bound RAC1, triggering cortical actin remodeling and translocation of **GLUT4** storage vesicles to the sarcolemma for glucose uptake, while inhibiting GSK3 and activating PP1 to stimulate glycogen synthase.
2. **Liver:** Akt phosphorylates FOXO1, causing nuclear exclusion and suppression of gluconeogenic genes (*G6PC*, *PCK1*), while concurrently activating glycogen synthesis (GYS2) and upregulating SREBP-1c to drive *de novo* lipogenesis (DNL).
3. **White Adipose Tissue:** Akt activates phosphodiesterase 3B (PDE3B) and phosphatases PP1/PP2A to inhibit adipose triglyceride lipase (ATGL) and hormone-sensitive lipase (HSL), suppressing lipolysis and limiting free fatty acid (FFA) flux to the liver.

## Ectopic Lipid Accumulation & Tissue-Specific Resistance

Insulin resistance (IR) represents impaired target-tissue responsiveness to physiological insulin concentrations, preceding overt hyperglycemia in [Prediabetes](/subtypes/prediabetes-igt-ifg-progression/), [Gestational Diabetes](/subtypes/gestational-diabetes-pathophysiology/), and [Type 2 Diabetes](/subtypes/type-2-phenotypes-heterogeneity/). While endoplasmic reticulum (ER) stress, adipokine dysregulation, and macrophage inflammation all contribute, Lee et al. (2022) emphasize that **ectopic lipid accumulation** in non-adipose tissues is the most consistently supported proximal driver:

- **DAG–nPKC Axis:** Excess lipid delivery or impaired mitochondrial fatty acid oxidation elevates plasma-membrane *sn*-1,2-diacylglycerol (DAG). DAG activates novel protein kinase C isoforms (**PKC$\theta$** in skeletal muscle; **PKC$\varepsilon$** in liver), which phosphorylate inhibitory serine/threonine residues on IRS-1/IRTK (such as IRS-1 Ser307), blocking PI3K/Akt recruitment and GLUT4 translocation.
- **Branched-Chain Amino Acids (BCAAs) & Ceramides:** As observed in the SIRD clinical cluster (Slieker et al., 2021), elevated BCAAs stimulate mTOR/p70S6K-mediated negative feedback on IRS-1, whereas ceramides inhibit Akt membrane translocation.

### Pathway-Selective Hepatic Insulin Resistance

A central paradox in hepatic insulin resistance is **pathway selectivity** (Lee et al., 2022; Li et al., 2022):
- **Impaired Gluconeogenic Suppression:** Defective IRS-2/Akt/FOXO1 signaling fails to suppress hepatic glucose production (HGP), driving fasting hyperglycemia.
- **Preserved *De Novo* Lipogenesis:** Compensatory hyperinsulinemia continues to stimulate SREBP-1c and hepatic lipogenesis—either via residual basal Akt/mTORC1 signaling or insulin-independent substrate-driven esterification of adipose-derived FFAs—promoting hepatic steatosis and hypertriglyceridemia alongside hyperglycemia.

## Redox-Metabolic Regulation: Sirtuin 1 (SIRT1) Downregulation

Insulin resistance is tightly coupled to NAD$^+$-dependent metabolic sensors. In a 2010 ex vivo and mechanistic study of $n=54$ Italian adults ($41$ with normal glucose tolerance and $13$ with metabolic syndrome/prediabetes evaluated by mixed-meal minimal-model insulin sensitivity $S_i$ and carotid ultrasound) alongside THP-1 human monocytes (de Kreutzenberg et al., 2010):
- **In Vivo Findings:** Peripheral blood mononuclear cell (PBMC) *SIRT1* mRNA ($0.67 \pm 0.08$ vs. $1.02 \pm 0.06\text{ }\Delta\Delta\text{Ct}$, $p = 0.003$) and protein levels were significantly reduced in metabolic syndrome and insulin-resistant subjects ($p = 0.001$), correlated directly with insulin sensitivity $S_i$ ($r = 0.47$, $p < 0.001$), and correlated negatively with carotid intima-media thickness (IMT), a marker of subclinical atherosclerosis.
- **Mechanistic Pathway:** Exposing monocytes to high glucose or palmitate reduced intracellular $\text{NAD}^+$, NAMPT, and SIRT1 expression via oxidative stress, increasing p53 acetylation and JNK phosphorylation—effects abolished by resveratrol in vitro.
- **Tissue-Specific Nuance:** Notably, de Kreutzenberg et al. (2010) also observe a contrasting finding in animal models: whereas systemic SIRT1 activation enhances peripheral insulin sensitivity, liver-targeted *SIRT1* knockdown reduced basal hepatic glucose output in diabetic rats, highlighting organ-specific divergence in sirtuin biology.

## Inter-Organ Crosstalk & $\beta$-Cell Compensation

Chronic peripheral IR imposes sustained secretory demand on pancreatic islets, precipitating hyperinsulinemia followed by progressive [Beta-Cell Dysfunction and Dedifferentiation](/mechanisms/beta-cell-dysfunction-dedifferentiation/). Both lifestyle energy expenditure (activating non-insulin-dependent AMPK/GLUT4 pathways) and targeted pharmacologic pathways aim to interrupt ectopic lipid flux and inter-organ glucolipotoxicity (Li et al., 2022).
