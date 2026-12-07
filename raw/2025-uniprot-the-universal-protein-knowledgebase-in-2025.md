---
title: 'UniProt: the Universal Protein Knowledgebase in 2025.'
authors: UniProt Consortium
year: 2025
journal: Nucleic acids research
study_type: Pathophysiology Review
doi: 10.1093/nar/gkae1010
url_or_doi: https://doi.org/10.1093/nar/gkae1010
pmid: '39552041'
pmcid: PMC11701636
access_level: full_text_oa
license: cc by
cited_by_count: 3684
quality_score: 87.97
topic_ids:
- type-3c-pancreatogenic-diabetes
target_category: subtypes
diabetes_subtypes:
- Type 3c
affected_systems:
- Endocrine
- Gastrointestinal
- Metabolic
fetched_at: '2026-12-07T05:21:53Z'
---

# UniProt: the Universal Protein Knowledgebase in 2025.

## Abstract

Abstract

The aim of the UniProt Knowledgebase (UniProtKB; https://www.uniprot.org/) is to provide users with a comprehensive, high-quality and freely accessible set of protein sequences annotated with functional information. In this publication, we describe ongoing changes to our production pipeline to limit the sequences available in UniProtKB to high-quality, non-redundant reference proteomes. We continue to manually curate the scientific literature to add the latest functional data and use machine learning techniques. We also encourage community curation to ensure key publications are not missed. We provide an update on the automatic annotation methods used by UniProtKB to predict information for unreviewed entries describing unstudied proteins. Finally, updates to the UniProt website are described, including a new tab linking protein to genomic information. In recognition of its value to the scientific community, the UniProt database has been awarded Global Core Biodata Resource status.

Graphical Abstract

Graphical Abstract

## Discussion, Limitations & Conflicting Evidence

### Conclusion

The UniProt database will undergo some fundamental changes over the next 1–2 years, as we adapt our data processing pipelines to address the increase in the amount of whole genome sequencing data which is now being produced on an almost industrial scale. At the same time, we wish to ensure our users enjoy the same quality of service we have offered them over the previous decades. We aim to present a reference proteome for each taxonomic grouping to the research community. Whilst we will continue to evaluate the scientific literature and summarize key information on proteins and their functions, new ML tools and language models mean we are approaching how we do so in a very different way. However, we will ensure that we maintain the high-quality, expert curation for which UniProtKB is known. We additionally encourage community contributions and now make those visible directly on the webpage of the relevant entries. We will continue to develop our methods for the computational annotation of unreviewed proteins and will increasingly work with the ML community through collaborations and challenges to enable this.

UniProtKB acts as a central hub of information integrating data from many external resources. We supply a number of APIs enabling users to access UniProt data or incorporate this into their own resources (www.uniprot.org/help/programmatic_access). We proactively collaborate with other data producers and data (re)users and are always looking for opportunities to extend such interactions. We greatly value the feedback and annotation updates from our user community. Please send your comments and suggestions via the contact link on the UniProt website (https://www.uniprot.org/contact).

## Detailed Review & Mechanistic Sections

### Introduction

The UniProt suite of databases (https://www.uniprot.org/) serves as a leading global data resource for protein sequence and functional information (). The long-standing critical role of the data resource in underpinning molecular biology was recognized when UniProt became one of the first databases awarded Global Core Biodata Resource status (https://globalbiodata.org) in December 2022. The central UniProt Knowledgebase (UniProtKB) is a curated resource. It is comprised of both a reviewed set of protein entries (UniProtKB/Swiss-Prot), where each record contains a summary of the experimentally verified, or computationally predicted, functional information, added and evaluated by an expert biocurator, and the unreviewed set (UniProtKB/TrEMBL). In the latter, entries are computationally annotated by automated systems. The UniRef databases cluster sequence sets at various levels of sequence identity and the UniProt Archive (UniParc) delivers a complete set of known unique sequences, including historical obsolete sequences. If a UniParc entry sequence is not included in UniProtKB, the reason for the exclusion of that sequence is provided (e.g. pseudo-gene). In addition, each UniParc record contains a reference to its source database(s) with accession and version numbers, tagged with its status in that database, indicating if the sequence still exists or has been deleted in the source database.

Historically, UniProtKB contained all protein sequences deposited by the research community in any International Nucleotide Sequence Database Collaboration (INSDC) member resource () in addition to proteomes derived from selected genomes annotated by either Ensembl () or RefSeq (). In the future, as the rate of whole genome sequencing increases and global projects aim to sequence across the whole biodiversity of species and, in some cases, multiple strains, sexes or variants of a single species, this will become increasingly difficult to maintain and for our users to navigate and comprehend. We describe here our response to managing the increased number of genomes now available in the public domain, and their effect on our production pipelines. In addition, we outline our work to improve the efficiency of information retrieval and summarization from the scientific literature and also from collaborating repositories, and the enhanced representation of these data in UniProtKB records.

### Progress and new developments

Managing the sequence space

In May 2024, the INSDC contained 2.4 billion nucleotide sequences, many with associated translations to protein sequences made by the submitter, which form the basis of gene calls by groups such as Ensembl or RefSeq. Most of these sequences are highly redundant, i.e. identical or near identical in sequence content derived from a single organism which has been sequenced many times or from the sequencing of very closely related species. UniProtKB would not supply an optimal service to our users if we included all of the sequences available from INSDC or downstream annotation sources. Redundant sequences do not add significantly to information content, and their presence both slows down and compromises the output of services such as BLAST () and are costly to process and perform repetitive computation upon. UniProt release 2024_04 contains approximately 246 million sequence records in UniProtKB. This represents a relatively conservative increase in sequence number over the last 2 years (), reflecting measures already put in place to limit the volume of data entering the Knowledgebase. As data are automatically imported from the INSDC, we filter to exclude redundant copies of proteomes from the same organism (identified by taxonomic identifier) and increasingly remove clinical isolates where, again, multiple copies of the same genome are sequenced, such as happened during the recent pandemic. Imports from Ensembl, RefSeq and other genome annotation platforms such as WormBase ParaSite () are still largely manually screened as import candidates. We continue to assess the quality of the remaining proteomes, using BUSCO () and the complete proteome detector (). We then implement additional quality checks based on criteria developed by RefSeq, supplemented by further internally created checks. Only the highest quality, nonredundant proteomes remain to be submitted to our process for automatically selecting reference proteomes, i.e. a representative of each group of a cluster of proteomes grouped by overall sequence similarity. We additionally manually select and maintain a number of key reference proteomes, thus ensuring that those derived from model organisms or selected by the community as important for a particular area of study are tagged and remain the reference for their cluster group. To ensure stability in proteome selection, the pipeline is weighted to ensure that once selected a proteome remains representative for its group unless a related proteome which is significantly improved in quality (in terms of genome standard, coverage and annotation) becomes part of the cluster. This is then evaluated as a replacement for the existing representative proteome.

It is our intention in 2025 to limit the unreviewed sequences in UniProtKB/TrEMBL to only those derived from reference proteomes, unless there is significant additional functional information associated with an entry, for example a 3D structure, or there is a request from the community that a set of entries be included. This will initially result in a drop in the number of unreviewed entries in UniProtKB, which will then increase as biodiverse sequencing projects lead to the creation of novel proteome clusters. Redundant proteomes will continue to be available for search and download in UniProt through UniParc and we will work to improve user access to this resource. It should be noted that the selection of viral reference proteomes is a separate process. The small size of their proteome means that our redundancy pipeline is ineffective so viral reference proteomes are selected manually, in collaboration with the International Committee on Taxonomy of Viruses ().

Expert curation

[...truncated to curator context budget...]

## Curator Notes

- **Target Wiki Slugs:** /subtypes/type-3c-pancreatogenic-diabetes/
- **Contrasting Evidence Reminder:** Contrast post-pancreatitis diabetes, cystic fibrosis-related diabetes, and pancreatic cancer-associated hyperglycemia.
- **MeSH Descriptors:** animals, databases, protein, humans, internet, knowledge bases, machine learning, molecular sequence annotation, proteins, proteome, proteomics, software
