---
title: 'Estimation of the global prevalence of dementia in 2019 and forecasted prevalence
  in 2050: an analysis for the Global Burden of Disease Study 2019.'
authors: GBD 2019 Dementia Forecasting Collaborators
year: 2022
journal: The Lancet. Public health
study_type: Pathophysiology Review
doi: 10.1016/s2468-2667(21)00249-8
url_or_doi: https://doi.org/10.1016/s2468-2667(21)00249-8
pmid: '34998485'
pmcid: PMC8810394
access_level: full_text_oa
license: cc by
cited_by_count: 7662
quality_score: 88.0
topic_ids:
- sleep-apnea-neurocognitive-depression
target_category: comorbidities
diabetes_subtypes:
- Type 2
- Type 1
- General
affected_systems:
- Nervous
- Metabolic
- Cardiovascular
fetched_at: '2026-12-28T16:46:57Z'
---

# Estimation of the global prevalence of dementia in 2019 and forecasted prevalence in 2050: an analysis for the Global Burden of Disease Study 2019.

## Abstract

Summary

Background

Given the projected trends in population ageing and population growth, the number of people with dementia is expected to increase. In addition, strong evidence has emerged supporting the importance of potentially modifiable risk factors for dementia. Characterising the distribution and magnitude of anticipated growth is crucial for public health planning and resource prioritisation. This study aimed to improve on previous forecasts of dementia prevalence by producing country-level estimates and incorporating information on selected risk factors.

Methods

We forecasted the prevalence of dementia attributable to the three dementia risk factors included in the Global Burden of Diseases, Injuries, and Risk Factors Study (GBD) 2019 (high body-mass index, high fasting plasma glucose, and smoking) from 2019 to 2050, using relative risks and forecasted risk factor prevalence to predict GBD risk-attributable prevalence in 2050 globally and by world region and country. Using linear regression models with education included as an additional predictor, we then forecasted the prevalence of dementia not attributable to GBD risks. To assess the relative contribution of future trends in GBD risk factors, education, population growth, and population ageing, we did a decomposition analysis.

Findings

We estimated that the number of people with dementia would increase from 57·4 (95% uncertainty interval 50·4–65·1) million cases globally in 2019 to 152·8 (130·8–175·9) million cases in 2050. Despite large increases in the projected number of people living with dementia, age-standardised both-sex prevalence remained stable between 2019 and 2050 (global percentage change of 0·1% [–7·5 to 10·8]). We estimated that there were more women with dementia than men with dementia globally in 2019 (female-to-male ratio of 1·69 [1·64–1·73]), and we expect this pattern to continue to 2050 (female-to-male ratio of 1·67 [1·52–1·85]). There was geographical heterogeneity in the projected increases across countries and regions, with the smallest percentage changes in the number of projected dementia cases in high-income Asia Pacific (53% [41–67]) and western Europe (74% [58–90]), and the largest in north Africa and the Middle East (367% [329–403]) and eastern sub-Saharan Africa (357% [323–395]). Projected increases in cases could largely be attributed to population growth and population ageing, although their relative importance varied by world region, with population growth contributing most to the increases in sub-Saharan Africa and population ageing contributing most to the increases in east Asia.

Interpretation

Growth in the number of individuals living with dementia underscores the need for public health planning efforts and policy to address the needs of this group. Country-level estimates can be used to inform national planning efforts and decisions. Multifaceted approaches, including scaling up interventions to address modifiable risk factors and investing in research on biological mechanisms, will be key in addressing the expected increases in the number of individuals affected by dementia.

Funding

Bill & Melinda Gates Foundation and Gates Ventures.

## Study Design, Methods & Cohort

### Methods

Overview and definitions

The category of dementia, as described in this Article, is referred to under the name Alzheimer's disease and other dementias in GBD 2019. General GBD methods can be found in the GBD 2019 summary papers and in the )., , The overall GBD protocol and data visualisation tools can be found online. This study complies with the Guidelines for Accurate and Transparent Health Estimates Reporting (GATHER), and a completed GATHER checklist is available in the ). Flow charts summarising the methodology for the estimation of dementia prevalence from 1990 to 2019 and the projection of dementia prevalence to 2050 are available in the ).

Prevalence data

The reference case definitions for the estimation of dementia prevalence in the GBD studies were from the Diagnostic and Statistical Manual of Mental Disorders (DSM)-III, DSM-III-R, DSM-IV, or DSM-5, or the International Classification of Diseases (ICD)-8, ICD-9, or ICD-10, assigned by study clinicians in representative surveys., Additional data collected using different definitions or ascertainment methods were included and were adjusted to account for bias due to differences in study characteristics. In GBD 2019, the prevalence of dementia was adjusted downwards to account for dementia that is caused by other clinical diseases (eg, clinical stroke, Parkinson's disease, Down syndrome, and traumatic brain injury). This correction ensures that the GBD cause list is mutually exclusive. However, dementia as described in this Article does not include this correction, because the future total burden of all dementias is of policy relevance and has been the focus of previous forecasting efforts. Therefore, estimates presented in this Article will not align with those presented in the online tools. The data sources used in this study were identified through systematic review () and can be downloaded from the Global Health Data Exchange.

We used a Bayesian meta-regression model, MR-BRT (Meta-Regression–Bayesian Regularised Trimmed), to estimate the sex ratio from sex-specific data and applied this ratio to split data only reported for both sexes combined (34 studies). Additionally, we age-split data with an age range greater than 20 years using the global age pattern, estimated from all data available in narrow age bins (61 studies). To adjust for bias by study definition or characteristics, we used MR-BRT to estimate a network meta-regression model of the bias between the reference case definition and alternative criteria. This modelling framework allows for the inclusion of evidence on the association between different alternative methods rather than limiting the analysis to data on direct comparisons between the reference criteria and each alternative criterion. We modelled the bias associated with studies that used clinical records for diagnosis, studies that used algorithms to classify dementia cases, studies that applied the National Institute on Aging–Alzheimer's Association diagnostic criteria, studies that used general practice records (eg, electronic medical records for diagnosis), and studies that used the 10/66 diagnostic algorithm., We also adjusted for bias in US medical claims data but, because there was evidence of differential bias by age, we used a separate model with a spline on age to appropriately make this adjustment ().

Estimation of prevalence from 1990 to 2019

We used Disease Modelling Meta-Regression (DisMod-MR) 2.1, a Bayesian compartmental model widely used in GBD non-fatal modelling, to generate initial estimates of dementia prevalence. This model ensures consistency between the different parameters (ie, prevalence, incidence, remission, mortality) by enforcing associations in a set of differential equations. We assumed zero remission and no incidence before 40 years of age given that dementia is a progressive, chronic disease and is extremely rare before this age., The Bayesian modelling framework allows for the estimation of prevalence in locations with little or no data by leveraging information from covariates as well as priors based on the model fit from the previous higher level of the location hierarchy (ie, the prior for a specific country would be based on the model fit for the region). In locations with high-quality data for both prevalence and incidence, we found that the data on incidence combined with mortality estimates implied a higher prevalence than that observed in the data. Given that dementia incidence is probably measured with less precision because of the gradual onset of disease, we chose to retain prevalence data in our models and exclude data on incidence to improve the estimation of prevalence in this model. Although the measurement of prevalent dementia is not without error, because of the higher average disease severity among prevalent cases than among incident cases, measurement error is probably lower among prevalent cases. In this model, we used covariates of smoking prevalence and average years of education in the population aged 15 years and older to help to guide the model estimation in locations with poor-quality data or no data. We set priors on the value of the education parameter on the basis of the results of a literature meta-analysis on the relative risk of dementia for each additional year of education (). This prevalence model used literature data on mortality to guide initial estimates of dementia mortality, and estimates from this model served as inputs to the mortality modelling process ().

After estimating mortality due to dementia, we ran a second DisMod-MR 2.1 model to calculate final prevalence estimates. This model included the same settings as the first model but excluded literature data on mortality and included our GBD dementia mortality estimates.

Risk factor forecasts

[...truncated to curator context budget...]

## Key Quantitative Results

### Results

We estimated a global percentage change in age-standardised both-sex dementia prevalence between 2019 and 2050 of 0·1% (95% UI −7·5 to 10·8), indicating that the global age-sex-specific prevalence of dementia is expected to remain stable. Dementia prevalence was higher in women than in men and increased with age, doubling about every 5 years until 85 years of age in both 2019 and 2050 (). In 2050, the prevalence of dementia in men globally was forecasted to be 0·5% (95% UI 0·4 to 0·7) among those aged 40–69 years, 6·5% (5·3 to 8·0) among those aged 70–84 years, and 23·5% (19·1 to 29·2) among those aged 85 years and older. In women, the global forecast was projected to be 0·6% (0·5 to 0·8) among those aged 40–69 years, 8·5% (7·0 to 10·4) among those aged 70–84 years, and 30·5% (25·0 to 36·8) among those aged 85 years and older ().

Figure 1Global prevalence of dementia (with 95% uncertainty intervals) by age group and sex in 2019 and 2050

In comparison, we estimated a much larger percentage change in all-age dementia prevalence between 2019 and 2050 (117% [95% UI 100–133]) due to population ageing, and an even larger percentage change in the all-age numbers of prevalent cases (166% [148–185]), due to a combination of population ageing and population growth (). In 2019, there were an estimated 57·4 (95% UI 50·4–65·1) million individuals living with dementia globally. We estimated that this number would increase to 83·2 (73·0–94·6) million individuals in 2030, 116·0 (100·7–132·1) million individuals in 2040, and 152·8 (130·8–175·9) million individuals living with dementia in 2050 (). We estimated that there were more women with dementia than men with dementia globally in 2019 (female-to-male ratio of 1·69 [1·64–1·73]), and we expect this pattern to continue to 2050 (female-to-male ratio of 1·67 [1·52–1·85]).

Figure 2Estimated trends in the global age-standardised dementia prevalence (A) and all-age number of cases (B), with 95% uncertainty intervals, 2019–50

GBD=Global Burden of Diseases, Injuries, and Risk Factors Study.

TableNumber of dementia cases in 2019 and 2050 and percentage change in counts and age-standardised rates by country, region, and SDI quintile (95% uncertainty interval)

Number of casesPercentage change20192050CountsAge-standardised ratesGlobal57 394 906 (50 380 728 to 65 059 424)152 811 943 (130 760 492 to 175 873 110)166% (148 to 185)0·1% (−7·5 to 10·8)Low SDI1 216 893 (1 060 042 to 1 393 547)5 227 425 (4 488 746 to 6 092 498)330% (295 to 362)8·2% (0·5 to 19·8)Low-middle SDI4 452 767 (3 889 055 to 5 074 679)15 086 525 (12 932 740 to 17 576 030)239% (210 to 268)1·3% (−6·9 to 12·4)Middle SDI10 091 960 (8 801 589 to 11 532 222)34 514 380 (29 282 762 to 40 178 089)242% (215 to 271)7·1% (−1·6 to 19·0)High-middle SDI9 259 873 (8 039 014 to 10 636 963)19 700 344 (16 583 929 to 23 011 962)113% (93 to 134)1·5% (−5·1 to 9·9)High SDI32 373 413 (28 631 545 to 36 610 092)77 559 727 (65 787 984 to 90 463 680)140% (117 to 160)2·8% (−5·7 to 14·0)Central Asia436 494 (378 705 to 502 096)1 501 050 (1 254 725 to 1 773 782)244% (206 to 280)10·3% (0·9 to 23·0)Armenia31 890 (27 501 to 36 767)69 994 (55 443 to 87 569)119% (84 to 161)11·6% (1·5 to 24·0)Azerbaijan52 070 (45 063 to 59 823)195 210 (152 079 to 242 269)275% (208 to 344)12·6% (1·8 to 27·0)Georgia46 291 (39 650 to 53 463)78 458 (53 756 to 107 641)70% (22 to 126)10·7% (1·3 to 22·8)Kazakhstan107 698 (93 064 to 123 939)356 674 (285 733 to 435 149)231% (181 to 287)9·8% (−0·1 to 22·2)Kyrgyzstan28 171 (24 481 to 32 273)105 987 (85 565 to 130 209)276% (220 to 338)1·8% (−5·3 to 10·2)Mongolia10 986 (9548 to 12 630)53 692 (41 881 to 66 919)389% (300 to 487)5·4% (−2·0 to 14·9)Tajikistan29 261 (25 457 to 33 337)135 868 (109 121 to 167 616)364% (293 to 436)5·2% (−5·3 to 19·4)Turkmenistan22 117 (19 151 to 25 329)96 861 (77 795 to 117 753)338% (268 to 409)10·0% (−1·6 to 24·9)Uzbekistan108 010 (94 263 to 123 838)408 306 (307 806 to 515 406)278% (196 to 357)14·3% (2·5 to 30·5)Central Europe1 969 960 (1 700 079 to 2 274 491)3 586 187 (2 939 018 to 4 280 177)82% (60 to 107)1·4% (−5·1 to 9·6)Albania36 079 (31 092 to 41 597)86 733 (66 420 to 110 254)141% (89 to 200)8·5% (−0·4 to 19·3)Bosnia and Herzegovina48 081 (41 437 to 56 056)92 167 (72 773 to 116 388)92% (59 to 130)7·7% (−2·7 to 20·9)Bulgaria135 285 (116 074 to 156 914)185 719 (145 989 to 230 430)37% (14 to 63)−0·1% (−7·2 to 7·7)Croatia83 429 (71 139 to 97 166)129 479 (101 243 to 158 966)55% (32 to 82)0·8% (−7·7 to 11·2)Czech Republic192 748 (164 883 to 223 173)379 742 (313 505 to 453 786)97% (72 to 126)3·4% (−4·4 to 12·8)Hungary183 870 (157 845 to 213 183)295 379 (238 639 to 361 018)61% (38 to 85)−1·5% (−8·1 to 6·0)Montenegro8247 (7088 to 9583)14 870 (11 535 to 18 690)80% (50 to 115)5·3% (−2·9 to 15·2)North Macedonia28 279 (24 324 to 32 878)75 147 (62 224 to 89 882)166% (133 to 205)7·0% (−1·7 to 18·2)Poland663 408 (573 431 to 766 171)1 323 739 (1 052 220 to 1 608 391)100% (70 to 132)−1·6% (−8·6 to 6·8)Romania341 195 (291 477 to 395 164)577 177 (466 820 to 696 706)69% (47 to 93)3·3% (−5·1 to 12·8)Serbia129 117 (110 961 to 149 416)178 262 (142 370 to 222 173)38% (18 to 60)3·2% (−5·0 to 13·1)Slovakia77 185 (66 652 to 89 480)163 037 (132 519 to 195 206)111% (84 to 142)1·2% (−5·5 to 9·0)Slovenia43 038 (36 793 to 50 186)84 735 (69 330 to 101 544)97% (73 to 122)2·9% (−4·1 to 11·3)Eastern Europe2 907 654 (2 509 228 to 3 349 800)5 591 863 (4 403 039 to 6 883 544)92% (58 to 127)3·1% (−2·5 to 9·8)Belarus137 286 (117 896 to 158 209)245 114 (193 199 to 303 605)79% (47 to 111)2·8% (−4·1 to 10·9)Estonia26 710 (22 672 to 31 012)48 807 (37 612 to 61 074)83% (50 to 122)7·7% (−0·5 to 18·1)Latvia38 907 (33 450 to 45 208)57 136 (42 067 to 74 344)47% (13 to 85)3·7% (−3·6 to 12·7)Lithuania56 244 (47 804 to 65 483)81 237 (63 019 to 101 071)44% (19 to 70)0·2% (−6·1 to 7·3)Moldova46 924 (40 603 to 54 020)119 453 (94 246 to 149 879)155% (107 to 207)8·8% (−0·2 to 20·3)Russia1 949 811 (1 679 013 to 2 243 097)4 032 617 (3 036 325 to 5 108 853)107% (62 to 155)4·0% (−2·3 to 11·2)Ukraine651 773 (559 460 to 754 347)1 007 499 (775 208 to 1 304 708)55% (24 to 91)−1·4% (−6·6 to 4·1)Australasia414 288 (361 823 to 472 380)945 658 (780 004 to 1 117 118)128% (105 to 153)0·3% (−8·0 to 10·5)Australia348 673 (304 883 to 398 147)796 702 (656 789 to 944 398)128% (104 to 153)−0·2% (−8·5 to 9·9)New Zealand65 616 (56 674 to 75 685)148 956 (121 688 to 177 915)127% (103 to 155)1·0% (−7·2 to 11·3)High-income Asia Pacific4 839 076 (4 175 048 to 5 562 598)7 421 319 (6 290 211 to 8 711 763)53% (41 to 67)−10·9% (−16·4 to −4·3)Brunei1574 (1374 to 1795)7317 (6133 to 8717)365% (314 to 420)−7·3% (−15·6 to 2·3)Japan4 117 308 (3 528 130 to 4 752 471)5 237 201 (4 376 503 to 6 191 162)27% (16 to 39)−8·3% (−14·7 to −1·7)South Korea671 288 (593 383 to 759 915)1 954 016 (1 649 586 to 2 318 128)191% (157 to 229)−12·2% (−19·5 to −4·1)Singapore48 906 (43 164 to 55 374)222 784 (187 231 to 264 640)356% (303 to 413)−5·1% (−13·5 to 5·5)High-income North America5 856 696 (5 417 356 to 6 362 004)11 830 056 (10 436 624 to 13 286 322)102% (83 to 122)0·5% (−8·5 to 12·1)Canada587 364 (513 628 to 665 177)1 308 143 (1 092 204 to 1 555 797)123% (98 to 151)−2·4% (−11·8 to 10·5)Greenland439 (382 to 508)1447 (1174 to 1740

[...truncated to curator context budget...]

## Discussion, Limitations & Conflicting Evidence

### Discussion

Most of the projected increase in the numbers of people living with dementia can be attributed to population ageing and population growth, although the relative contribution of these two factors varied across GBD world regions. By contrast, we found that country-level projected changes in age-specific or age-standardised dementia prevalence attributable to changes over time in risk factor prevalence were fairly small. In most regions, increases in age-standardised dementia prevalence due to increases in the prevalence of GBD risk factors, including BMI, fasting plasma glucose, and smoking, were counterbalanced with decreases in age-standardised prevalence due to increases in average educational attainment.

Our estimate for the global number of dementia cases in 2050 is similar to previous estimates from the World Alzheimer Report 2019 (152 million cases), but much higher than previous estimates of the forecasted global prevalence from work done by Brookmeyer and colleagues (106·8 million cases [95% UI 47·2–221·2]). The estimates from Brookmeyer and colleagues were only for Alzheimer's disease, which constitutes a subset of the total prevalence of dementia, and therefore it is expected that these estimates would be lower than the ones presented here. Due to the high prevalence of mixed pathologies among dementia cases and potential unknown differences in the distribution of underlying causes of dementia across geographical locations, the larger total dementia category is more relevant for the global study of dementia.

Consistent with previous reports,, we estimated that there were more women with dementia than men with dementia in 2019, and our analysis indicated that this pattern would continue in 2050. These patterns exist despite the larger prevalence of vascular risks in men than in women, suggesting potentially strong counteracting mechanisms driving these inequities. Although the sex difference can be explained in part by higher life expectancy in women than in men, previous evidence also suggests potential sex differences in the biological mechanisms that underlie Alzheimer's disease.,

We predicted that population ageing and population growth will drive enormous increases in the number of individuals affected by dementia both regionally and globally. The consequences of these increases are compounded by the high societal and monetary costs of the disease., Given the current absence of available effective disease-modifying treatments for dementia, immediate efforts to reduce these projected increases will need to target disease prevention through interventions for modifiable risk factors., Our analysis suggested that there would not be large changes in age-specific dementia prevalence due to changes in risk factor prevalence, based on the continuation of previous trends in the population-level exposure to educational attainment, BMI, fasting plasma glucose, and smoking. However, interventions that alter the expected trends in risk factor prevalence might reduce the expected future prevalence of dementia. Results from the 2020 update to the Lancet Commission on dementia prevention, intervention, and care suggest that up to 40% of dementia prevalence might be preventable through interventions targeting modifiable risk factors. This conclusion suggests that large changes in the exposure distributions of modifiable risk factors (ie, decreases in harmful risk factors and increases in protective factors) have the potential to considerably change our forecasted estimates and reduce the future burden of disease.

The 2019 guidelines on dementia risk reduction from WHO further highlight potential interventions that might help to reduce the projected increases in dementia prevalence. However, these guidelines focus primarily on individual-level interventions. Our results indicate that there are differences in the estimated change in age-standardised prevalence rates across SDI quintiles, and suggest that structural inequalities must also be addressed to tackle the observed disparities.

[...truncated to curator context budget...]

## Detailed Review & Mechanistic Sections

### Introduction

A growing body of evidence from North America and Europe suggests a decreasing trend in dementia incidence, potentially due to increases in educational attainment and improvements in the management of cardiovascular disease and its risk factors., , It remains unclear whether these trends will continue into the future or whether they extend to other geographical areas, with previous work in Japan and China suggesting increases in age-specific prevalence, which is a function of disease incidence and duration., However, all estimates agree that the absolute number of people affected by dementia will show large increases over time., , , Globally, the number of people affected by dementia was estimated to have increased by 117% (95% uncertainty interval [UI] 114–121) between 1990 and 2016, largely due to population ageing.

Demographic analyses suggest that these patterns are driven by decreases in fertility coupled with increases in life expectancy, which together lead to large changes in the age structure of the population (larger numbers of people at the oldest ages than was the case historically)., These changes, along with largely stable age-specific prevalence estimates and population growth, lead to large increases in the number of people affected by dementia. Given that these demographic trends are expected to continue into the future, the number of people with dementia will continue to rise.

Research in context

Evidence before this study

Global efforts to summarise the prevalence and burden of dementia, including the World Dementia Report and the Global Burden of Diseases, Injuries, and Risk Factors Study (GBD), can serve to guide resource allocation and health policy decision making. Additionally, projections of future dementia burden are essential to guide health system planning and inform research funding decisions. We searched PubMed on Oct 23, 2020, using the search terms [“dementia” OR “alzheim*”] AND [“forecast” OR “project*”] AND “prevalence.” Of 635 articles published in English, three reported on global estimates of projected prevalence for dementia or Alzheimer's disease and 30 reported on country-specific estimates. The three studies that calculated global estimates either assumed a constant prevalence and applied population estimates to calculate the effect of changing demographics, or used macrosimulation techniques to estimate prevalence on the basis of transition probabilities for incidence, progression of disease, and mortality. However, none of the available global studies included comprehensive country-level estimates, nor did they consider the potential effects of trends in exposure to known dementia risk factors.

Added value of this study

[...truncated to curator context budget...]

## Key Table & Figure Captions

- **Table:** Number of dementia cases in 2019 and 2050 and percentage change in counts and age-standardised rates by country, region, and SDI quintile (95% uncertainty interval)

## Curator Notes

- **Target Wiki Slugs:** /comorbidities/sleep-apnea-neurocognitive-depression/
- **Contrasting Evidence Reminder:** Examine intermittent hypoxia sympathetic activation in OSA and shared HPA-axis/neurovascular mechanisms in depression and cognitive decline.
- **MeSH Descriptors:** blood glucose, body mass index, dementia, educational status, global burden of disease, global health, humans, population dynamics, risk factors, smoking, sociodemographic factors
