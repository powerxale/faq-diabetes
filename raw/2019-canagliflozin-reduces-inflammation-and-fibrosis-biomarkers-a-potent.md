---
title: 'Canagliflozin reduces inflammation and fibrosis biomarkers: a potential mechanism
  of action for beneficial effects of SGLT2 inhibitors in diabetic kidney disease.'
authors: Heerspink HJL, Perco P, Mulder S, et al.
year: 2019
journal: Diabetologia
study_type: Pathophysiology Review
doi: 10.1007/s00125-019-4859-4
url_or_doi: https://doi.org/10.1007/s00125-019-4859-4
pmid: '31001673'
pmcid: PMC6560022
access_level: full_text_oa
license: cc by
cited_by_count: 493
quality_score: 89.86
topic_ids:
- diabetic-kidney-disease-nephropathy
target_category: comorbidities
diabetes_subtypes:
- Type 1
- Type 2
affected_systems:
- Renal
- Cardiovascular
- Metabolic
fetched_at: '2026-12-02T21:25:35Z'
---

# Canagliflozin reduces inflammation and fibrosis biomarkers: a potential mechanism of action for beneficial effects of SGLT2 inhibitors in diabetic kidney disease.

## Abstract

Abstract

Aims/hypothesis

The sodium–glucose cotransporter 2 (SGLT2) inhibitor canagliflozin slows progression of kidney function decline in type 2 diabetes. The aim of this study was to assess the effect of the SGLT2 inhibitor canagliflozin on biomarkers for progression of diabetic kidney disease (DKD).

Methods

A canagliflozin mechanism of action (MoA) network model was constructed based on an in vitro transcriptomics experiment in human proximal tubular cells and molecular features linked to SGLT2 inhibitors from scientific literature. This model was mapped onto an established DKD network model that describes molecular processes associated with DKD. Overlapping areas in both networks were subsequently used to select candidate biomarkers that change with canagliflozin therapy. These biomarkers were measured in 296 stored plasma samples from a previously reported 2 year clinical trial comparing canagliflozin with glimepiride.

Results

Forty-four proteins present in the canagliflozin MoA molecular model overlapped with proteins in the DKD network model. These proteins were considered candidates for monitoring impact of canagliflozin on DKD pathophysiology. For ten of these proteins, scientific evidence was available suggesting that they are involved in DKD progression. Of these, compared with glimepiride, canagliflozin 300 mg/day decreased plasma levels of TNF receptor 1 (TNFR1; 9.2%; p < 0.001), IL-6 (26.6%; p = 0.010), matrix metalloproteinase 7 (MMP7; 24.9%; p = 0.011) and fibronectin 1 (FN1; 14.9%; p = 0.055) during 2 years of follow-up.

Conclusions/interpretation

The observed reduction in TNFR1, IL-6, MMP7 and FN1 suggests that canagliflozin contributes to reversing molecular processes related to inflammation, extracellular matrix turnover and fibrosis.

Trial registration ClinicalTrials.gov NCT00968812

Electronic supplementary material

The online version of this article (10.1007/s00125-019-4859-4) contains peer-reviewed but unedited supplementary material, which is available to authorised users.

Keywords: Biomarkers, Canagliflozin, Chronic kidney disease, Sodium–glucose cotransporter 2 inhibitors, Type 2 diabetes

## Study Design, Methods & Cohort

### Methods

The overall analysis workflow from in silico modelling to biomarker validation in clinical trial samples is depicted in Fig. . In brief, network-based molecular models were generated using omics data and literature-extracted information for DKD as well as the effects of canagliflozin reflecting disease pathophysiology and drug MoA. Subsequently, network interference analysis of the two molecular models was performed. This analysis formed the basis for the selection of biomarkers which were subsequently measured in samples from the CANTATA-SU clinical trial (ClinicalTrial.gov registration no. NCT00968812) in order to determine the effects of canagliflozin on these biomarkers.

Fig. 1Study analysis overview scheme. Molecular models were generated based on literature-derived data as well as in vitro-derived transcriptomics profiles for DKD and canagliflozin. Network interference analysis led to identification of pathophysiological DKD processes affected by canagliflozin treatment. Biomarkers in areas of network interference were selected and validated in samples from the completed CANTATA-SU clinical trial

Cell culture experiments and gene expression analysis

Proximal tubular human kidney cells (HK2) were purchased from American Type Culture Collection (CRL-2190; Wesel, Germany) and cultured in keratinocyte serum-free medium (KSFM) containing 10% FBS, 5 ng/ml recombinant EGF (rEGF), 0.05 mg/ml bovine pituitary extract (BPE), 100 U/ml penicillin and 100 μg/ml streptomycin. Cell culture supplies were purchased from ThermoFisher Scientific, Vienna, Austria. All cells were grown at 37°C in a humidified atmosphere with 5% CO2. After growth to confluency, cells were deprived of serum for 24 h. Thereafter, cells were either treated with 0.5 μmol/l canagliflozin (Biozol, Eching, Germany) or left untreated, and subsequently the canagliflozin-treated or untreated cells were stimulated with high glucose (30 mmol/l; Sigma-Aldrich, Vienna, Austria). The chosen canagliflozin concentration lay between the calculated IC50 (half maximal inhibitory concentration) and Cmax (peak plasma concentration) based on prior work [, ]. The glucose concentration was also selected on the basis of prior studies [, ]. After a total of 24 h, RNA was isolated with RNeasy Mini Kit (Qiagen, Valencia, CA, USA) according to the manufacturer’s protocol. RNA yield and quality were determined using a DS-11 FX+ spectrophotometer (DeNovix, Wilmington, DE, USA).

Agilent Whole Human Genome Microarrays 4.44 v2 (Agilent Technologies, Santa Clara, CA, USA) were used for gene expression profiling with four biological replicates in the treatment as well as in the control arm. Samples were randomized and blinded before analysis. All materials for microarrays were purchased from Agilent Technologies, USA. For each sample, 200 ng total RNA was used. Cyanine 3 (Cy3)-labelled complementary RNA (cRNA) was generated with the Low Input QuickAmp Labeling Kit (5190-2305) for hybridisation to oligonucleotide microarrays (Human GE 4x44K v2, G4845A). Arrays were scanned at 5 μm using an Axon Gene Pix 4000B scanner (Molecular Devices, Sunnyvale, CA, USA) and signal intensity data were extracted using Agilent Feature Extraction software (v.9.5.3.1).

Pre-processing of transcriptomics data, including background correction, normalisation, filtering and summarisation of identical sequence probes, was done using the R package Agi4x44preprocess. The 17,985 probes remaining in the analysis set were annotated with the most up-to-date annotation file (026652_D_AA_20150612.txt) downloaded from Agilent’s array webpage (www.chem.agilent.com/cag/bsp/gene_lists.asp) on 25 August 2015. Isolated statistical significance testing provides a large set of features with minor effective fold changes, a frequent finding in in vitro settings. As this hampers the interpretation of biological relevance, we used in addition a fold change criterion (>|1.2|) to identify transcripts of eventual relevance, which were successively mapped to their respective protein-coding gene in the Ensembl Gene IDs namespace. Microarray data were deposited at the Gene Expression Omnibus (https://www.ncbi.nlm.nih.gov/geo) and are available under reference number GSE106156.

Molecular model generation and network interference analysis

The construction of the DKD molecular model was based on a set of molecular features extracted from scientific articles with a focus on diabetic nephropathy. Publications annotated with the major MeSH term ‘diabetic nephropathies’ were extracted in January 2016 and genes/markers were derived from these research articles using the National Center for Biotechnology Information (NCBI)’s gene2pubmed mapping file downloaded on 7 April 2015 from ftp://ftp.ncbi.nlm.nih.gov/gene/DATA/. Extracted molecular features were mapped to their corresponding Ensembl Gene ID and further mapped onto a hybrid protein interaction network that consists of protein-coding genes (nodes) and protein–protein interaction data from IntAct, BioGRID and Reactome combined with computationally inferred relations and interactions between members (edges) []. Subsequently, the DKD gene set and the respective interactions were extracted if the molecular features (nodes) shared at least one interaction with one other member. This DKD interaction model was used for subsequent interference analysis with an in silico-generated canagliflozin MoA molecular model.

[...truncated to curator context budget...]

## Key Quantitative Results

### Results

Selection of biomarker candidates for monitoring and predicting canagliflozin response

Figure shows the overall workflow. The DKD pathophysiology process model included 593 molecular features associated with DKD based on scientific literature that were interlinked at the protein–protein interaction level and thus considered for further analyses. The constructed canagliflozin MoA molecular model, on the other hand, consisted of 105 unique molecular features. The literature-based canagliflozin MoA core model consisted of 74 molecular features. Eleven of these were deregulated at the gene expression level in the in vitro gene expression study. The canagliflozin core MoA model was extended by an additional set of 31 differentially expressed genes that were linked to the deregulated genes in the core model (Fig. ).

Fig. 2Canagliflozin MoA model construction. The literature-based MoA core model was constructed based on molecular features extracted from publications on SGLT2 inhibitors as well as from a manuscript on the impact of hyperglycaemia on tubulus cells []. The MoA core model (consisting of 74 connected protein-coding genes out of the set of 78) was expanded by deregulated transcripts from the in vitro cell culture experiment in HK2 cells, thus leading to the final canagliflozin MoA molecular model holding 105 protein-coding genes. Up- and downregulated protein-coding genes after canagliflozin treatment in HK2 cells are highlighted in red and green, respectively, in the final canagliflozin MoA molecular model. The intensity of colour indicates the level of up- and downregulation, with darker colours representing the greatest change. Cana, canagliflozin; CTRL, control; HG, high glucose; TX, transcriptomics. MGEA5 is also known as OGA

Network alignment analysis identified 44 proteins in the DKD molecular model that were also part of the canagliflozin MoA molecular model, thus forming the network interference signature as shown in Fig. . These proteins were considered candidates serving as proxy for monitoring the impact of canagliflozin on pathophysiological mechanisms of DKD. For ten of the 44 proteins, literature evidence was available discussing the respective molecular feature in the context of DKD progression. The following markers were measurable with a multiplexed Luminex assay: IL-6, C-C motif chemokine ligand (CCL) 5 (also known as regulated on activation, normal T cell expressed and secreted [RANTES]), CCL2 (also known as monocyte chemoattractant protein 1 [MCP-1]), fatty acid binding protein 1 (FABP1), vascular endothelial growth factor A (VEGFA) and hepatocyte growth factor (HGF). This set was complemented by prognostic DKD markers being in close network proximity to areas of interference in the DKD and canagliflozin MoA molecular model and also measurable with Luminex technology, namely TNF receptor superfamily member 1A (TNFRSF1A), better known as TNF receptor 1 (TNFR1), as well as matrix metalloproteinase (MMP)7 and MMP8. FN1 completed the panel of selected measurable markers that were part of both generated molecular models together with evidence of them being a mechanistic marker for DKD and having prognostic potential regarding cardiovascular events.

Fig. 3DKD–drug interference signature and selected biomarkers. The 44 protein-coding genes of the DKD–drug interference signature are shown along with genes encoding the three prognostic factors, MMP7, MMP8 and TNFR1, tightly connected to the interference signature. Protein-coding genes are grouped based on mechanistic involvement and molecular function. The ten biomarkers selected for measurements with Luminex technology in the CANTATA-SU study are highlighted in red. CTGF is also known as CCN2; TNFR1 is also known as TNFRSF1A

Biomarker changes during canagliflozin treatment

A total of 296 out of the 1452 participants in the CANTATA-SU trial with UACR ≥1.7 mg/mmol and stored plasma samples were selected for analysis (Fig. ). The baseline characteristics of the population are shown in Table . Mean (±SD) eGFR in the overall population was 89.9 ± 18 ml min−1 [1.73 m]−2 and median (25th–75th percentile) UACR was 3.7 [2.3–7.0] mg/mmol. HbA1c levels were similar at baseline and throughout follow-up among the three treatment groups. As previously presented, reductions in HbA1c during follow-up among treatment groups were similar. The characteristics of the included population in comparison with the overall clinical trial population are shown in electronic supplementary materials (ESM) Table .

Fig. 4Trial profile and patient disposition of the randomized controlled trial CANTATU-SU

Table 1Baseline characteristics of the clinical trial population

CharacteristicGlimepiriden = 89Canagliflozin 100 mgn = 106Canagliflozin 300 mgn = 101Age, years56.4 ± 856.8 ± 1055.6 ± 9Female sex34 (38.2)47 (44.3)46 (45.5)Systolic BP, mmHg135.3 ± 12134.9 ± 13130.8 ± 14Diastolic BP, mmHg81.4 ± 980.9 ± 880.6 ± 7BMI, kg/m231.7 ± 529.9 ± 530.6 ± 5HbA1c, mmol/mol63.5 ± 963.6 ± 962.1 ± 8HbA1c, %8.0 ± 0.88.0 ± 0.87.8 ± 0.8eGFR, ml min−1 [1.73 m]−287.4 ± 1589.7 ± 2092.2 ± 18UACRa, mg/mmol4.1 (2.6–8.3)3.8 (2.2–6.9)3.0 (2.3–6.4)Data are mean ± SD or n (%), unless otherwise indicated

aMedian (25th–75th percentile)

During 104 weeks of follow-up, TNFR1, IL-6, MMP7, FN1 and HGF levels increased in the glimepiride-treated group (Fig. ). Compared with glimepiride, treatment with canagliflozin attenuated these increases or even significantly decreased the levels of these biomarkers (Fig. and Table ).

Fig. 5Change in biomarkers during glimepiride and canagliflozin treatment. Red squares/lines, glimepiride; light blue circles/lines, canagliflozin 100 mg/day; dark blue triangles/lines, canagliflozin 300 mg/day. Least square mean (LSM) changes are provided on each graph. Data are presented as mean ± 95% CI. n = 296 for all markers. *p ≤ 0.05, canagliflozin vs glimepiride

Table 2Least squares mean percentage difference between canagliflozin 100 mg and 300 mg vs glimepiride

MarkerCanagliflozin 100 mg vs glimepiridep valueCanagliflozin 300 mg vs glimepiridep valueTNFR1−5.9 (−10.3, 1.3)0.013−9.2 (−13.5, −4.7)<0.001IL-6−26.3 (−41.7, −6.9)0.011−26.6 (−42.0, −7.2)0.010MMP7−16.3 (−32.7, 4.2)0.11−24.9 (−39.8, −6.4)0.011MMP87.4 (−7.8, 25.1)0.3615.5 (−1.0, 34.8)0.07FN1−15.8 (−30.9, −0.7)0.040−14.9 (−30.1, 0.4)0.055CCL20.8 (−7.7, 10.2)0.85−0.3 (−8.9, 9.1)0.95CCL513.8 (−7.3, 39.6)0.229.6 (−10.9, 34.8)0.38HGF−7.3 (−16.2, 2.6)0.14−6.4 (−15.6, 3.7)0.20VEGFA0.0 (−12.7, 14.8)0.99−7.1 (−19.1, 6.7)0.30FABP1−2.4 (−20.0, 19.1)0.97−2.0 (−30.8, 38.6)0.81Data are presented as mean (95% CI)

Compared with glimepiride, canagliflozin 100 mg and 300 mg decreased albuminuria over 104 weeks by 12.7% (95% CI −8.3, 29.7%; p = 0.214) and 35.7% (95% CI 20.1, 48.3; p < 0.001), respectively. Biomarker changes or achieved biomarker levels in the overall population and during canagliflozin 300 mg treatment at 52 and 104 weeks did not correlate, or only modestly correlated, with albuminuria changes or achieved albuminuria levels at both time points (Fig. and ESM Fig. ). Additionally, generally weak positive correlations were noted among biomarkers both at week 52 and week 104 (Fig. and ESM Fig. ).

[...truncated to curator context budget...]

## Discussion, Limitations & Conflicting Evidence

### Discussion

In this study we used a systems biology approach to select biomarkers for how the SGLT2 inhibitor canagliflozin may slow progression of DKD. Biomarkers at the interference of DKD pathophysiology and canagliflozin MoA included proteins associated with inflammatory processes, extracellular matrix deregulation and fibrosis. In a clinical trial setting, canagliflozin treatment indeed decreased TNFR1, IL-6, MMP7 and FN1 levels compared with glimepiride treatment, suggesting that canagliflozin treatment contributes to the reversal of molecular processes related to inflammation, extracellular matrix and fibrosis.

SGLT2 inhibitors appear to exert profound protective effects on kidney function in individuals with type 2 diabetes. The underlying mechanisms responsible for this beneficial effect are thought to be related to improvements in renal oxygenation and reducing intraglomerular hypertension and hyperfiltration. The present study suggests that, in addition to these effects, SGLT2 inhibition with canagliflozin exerts anti-inflammatory and antifibrotic effects and protects against extracellular matrix deregulation. These findings are in line with experimental studies demonstrating that in kidney tissues of animals treated with SGLT2 inhibitors markers of inflammation and fibrosis, including NF-κB, CCL2 and IL-6 decreased [, ].

The biomarkers, selected through the systems biology approach and changed during canagliflozin treatment, have been associated with progressive kidney function loss in other studies. Inflammation involving TNF-α has emerged as a key determinant of DKD progression. Binding of TNF to its receptor TNFR1 at the podocyte in the kidney stimulates cytokine production and inflammation. Bound TNFR1 can be shed by cleaving enzymes and is released in the extracellular space including the blood circulation. Various studies have consistently shown that circulating TNFR1 predicts risk of end-stage kidney disease in individuals with type 1 and type 2 diabetes [–]. These studies focused on a single TNFR1 measurement as predictor of risk for adverse kidney outcomes. Prior studies did not, however, evaluate whether interventions decrease high TNFR1 levels or whether the reduction in TNFR1 associates with reduced risk of adverse kidney outcomes. To our knowledge only one other drug apart from canagliflozin, namely the Janus kinase 1 (JAK1)–signal transducer and activator of transcription 2 (STAT2) inhibitor baricitinib, has been shown to decrease TNFR1 levels in individuals with type 2 diabetes []. However, whether reductions in TNFR1 after baricitinib treatment were associated with reduced eGFR decline could not be determined due to the short follow-up of the respective study. This study reveals for the first time that reductions in TNFR1 levels are independently associated with a lesser degree of kidney function decline. This suggests that TNFR1 is not only a strong risk marker but may even be a target for treatment.

IL-6 is another important inflammatory mediator that is targeted by canagliflozin. Triggered by hyperglycaemia, the release of IL-6 in podocytes, mesangial cells and tubule cells contributes to and sustains local and systemic subclinical inflammation []. Genetic studies have linked IL6 gene polymorphisms with progression of kidney function decline, highlighting the important role of IL-6 in kidney disease [].

MMPs are involved in collagen metabolism and are associated with fibrotic processes in the kidney. Previous studies showed that circulating levels of MMPs, including MMP7, are elevated in individuals with DKD and correlate with renal function [, ]. Interestingly, our in vitro tubular cell experiment showed that hypoxia-inducible factor 1α (HIF1A) was an essential feature of the DKD pathophysiology model and the canagliflozin MoA model. Intrarenal hypoxia is typically observed in diabetic kidneys and improvements in intrarenal oxygen tension during SGLT2 inhibition may in part account for the protective effects of SGLT2 inhibitors, as reviewed elsewhere []. Future studies using urine samples are needed to validate HIF1A as a candidate marker for monitoring response to canagliflozin treatment.

We previously developed a network-based molecular interaction model of DKD to identify biomarkers associated with kidney disease progression []. The model accounts for the complex interplay between the different molecular processes involved and reflects the complex pathophysiology of DKD. Model-derived biomarker panels significantly added to prediction of kidney function decline in individuals at early and advanced stages of DKD []. In the current study, an updated DKD molecular model was used and a network-based MoA molecular model for canagliflozin was developed using a similar bioinformatics analysis approach. Subsequent network interference analysis identified deregulated pathophysiological DKD processes potentially affected by canagliflozin treatment. This interference signature enabled an MoA-based biomarker identification for validation in a clinical trial setting. Our approach has the advantage of increasing the probability of success by incorporating pathway and process information in the selection procedure.

[...truncated to curator context budget...]

## Detailed Review & Mechanistic Sections

### Introduction

Chronic kidney disease (CKD) is present in 35–40% of individuals with type 2 diabetes. These individuals are at markedly increased risk of end-stage kidney disease, cardiovascular disease and premature mortality compared with individuals without CKD despite optimal recommended treatment []. Novel treatments are therefore highly desired to mitigate the high residual risk [].

Sodium–glucose cotransporter 2 (SGLT2) inhibitors are a relatively new class of oral glucose-lowering drugs. They inhibit the SGLT2 transporter in the S1 segment of the proximal tubule in the kidney and cause glycosuria and natriuresis. Previous studies have shown that SGLT2 inhibitors improve several cardiovascular and renal risk factors including HbA1c, BP, body weight and albuminuria [, ]. Results from large cardiovascular outcome trials demonstrated that these beneficial effects translate into cardiovascular protection and delay of kidney function decline [, ]. The exact mechanisms by which SGLT2 inhibitors reduce the risk of cardiovascular and kidney disease are not completely understood but are thought to involve natriuresis, restoration of tubuloglomerular feedback and amelioration of intrarenal hypoxia []. In addition, experimental studies have suggested possible anti-inflammatory and antifibrotic effects for SGLT2 inhibitors [, ].

Advancements in omics technologies coupled with high-dimensional data integration via systems medicine approaches can provide new insights into the molecular mechanism of action (MoA) of drugs and pathways of disease progression []. In a recent study, we used publicly available and experimental data to develop a molecular process model of diabetic kidney disease (DKD) []. The model was subsequently used to derive and validate novel biomarkers predicting progression of DKD. The current study expands this work and uses a similar bioinformatics approach to construct a molecular MoA network model describing the impact of the SGLT2 inhibitor canagliflozin at a molecular level. Biomarker candidates for monitoring the efficacy of canagliflozin in slowing the progression of CKD in individuals with type 2 diabetes were selected based on network interference of the canagliflozin MoA and DKD pathophysiological process model. The candidate biomarkers were then validated in plasma samples from the Canagliflozin Treatment and Trial Analysis-Sulfonylurea (CANTATA-SU) trial, a phase 3 clinical trial comparing canagliflozin with glimepiride [].

### Acknowledgements

HJLH is supported by a VIDI grant from the Netherlands Organisation for Scientific Research (917.15.306) and by Janssen Research & Development, LLC. This project was conducted in the framework of the Innovative Medicines Initiative 2 Joint Undertaking under grant agreement No. 115974. This Joint Undertaking receives support from the European Union’s Horizon 2020 research and innovation programme and EFPIA. The funding sources did not have a role in the design, conduct, and analysis of the present study.

### Abbreviations

CANTATA-SUCanagliflozin Treatment and Trial Analysis-Sulfonylurea

CCLC-C motif chemokine ligand

CKDChronic kidney disease

DKDDiabetic kidney disease

FABPFatty acid binding protein

FN1Fibronectin 1

HGFHepatocyte growth factor

HIF1AHypoxia-inducible factor 1α

MCP-1Monocyte chemoattractant protein 1

[...truncated to curator context budget...]

## Key Table & Figure Captions

- **Table 1:** Baseline characteristics of the clinical trial population
- **Table 2:** Least squares mean percentage difference between canagliflozin 100 mg and 300 mg vs glimepiride

## Curator Notes

- **Target Wiki Slugs:** /comorbidities/diabetic-kidney-disease/
- **Contrasting Evidence Reminder:** Capture albuminuric vs. non-albuminuric DKD trajectories and histopathologic differences between T1D and T2D glomerulopathy.
- **MeSH Descriptors:** biomarkers, canagliflozin, cell line, diabetes mellitus, type 2, fibronectins, fibrosis, humans, inflammation, interleukin-6, kidney diseases, matrix metalloproteinase 7, receptors, tumor necrosis factor, type i, renal insufficiency, chronic, sodium-glucose transporter 2 inhibitors
