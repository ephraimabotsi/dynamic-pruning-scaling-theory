# Declarations for Information Processing & Management (Elsevier)

Elsevier asks for the statements below; all are already in `manuscript/manuscript.tex` (end of paper, before the
references). AI use in the research itself is described in the Methodology section, as Elsevier requires.

## CRediT authorship contribution statement
[Author 1]: Conceptualization, Methodology, Formal analysis, Software, Validation, Investigation, Writing - original
draft, Writing - review & editing. [Author 2, if any]: [roles]. List each author with their actual CRediT roles.

## Funding
[Funder and grant number, or: This research did not receive any specific grant from funding agencies in the public,
commercial, or not-for-profit sectors.]

## Declaration of competing interest
The authors declare that they have no known competing financial interests or personal relationships that could have
appeared to influence the work reported in this paper. [Confirm, or declare any interests.]

## Data availability
The engine, theory code, experiment scripts, query sets, raw results and figure scripts are available at
https://github.com/ephraimabotsi/dynamic-pruning-scaling-theory and archived at Zenodo (DOI:
10.5281/zenodo.XXXXXXX, to be added). AG News and DBpedia are public benchmark collections; they are not
redistributed, and the repository's download script retrieves them and records SHA-256 digests. One command
(python3 run_all.py) regenerates every result, table and figure.

## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process
During the preparation of this work the authors used Claude (Anthropic; model Claude Opus 5.5, December 2026) to
draft the text of all sections and to produce all figures and tables from the experimental results. Its use in the
research itself is described in the Methodology section. After using this tool, the authors reviewed and edited the
content as needed and take full responsibility for the content of the published article. [State exactly what you
reviewed and verified.]

## Use of AI tools in the research (Methodology section)
The literature search, problem selection, theorem statements and proofs, C and Python implementation, experiment
execution and statistical analysis were carried out with Claude (Anthropic; model Claude Opus 5.5, December 2026),
directed and checked by the authors. Every proof is accompanied by automated checks, and all code and results are
released so that each step can be re-executed.

## Before you submit: make the links true
The statements above point to GitHub and Zenodo. At the moment the GitHub repository is **private** and no Zenodo DOI
exists, so reviewers could not open either link.
1. Make this repository public: GitHub > Settings > General > Danger Zone > Change visibility.
2. Archive it on Zenodo: sign in at zenodo.org with GitHub, enable this repository under "GitHub" in Zenodo, then
   create a release on GitHub (e.g. tag `v1.0`). Zenodo mints a DOI automatically.
3. Replace `10.5281/zenodo.XXXXXXX` in `manuscript/manuscript.tex` (and below) with the real DOI and recompile.
If you prefer to keep the code private until acceptance, say so in the cover letter and offer reviewers access instead;
then change the statement to "available from the corresponding author on request and publicly upon publication".

## About the AI disclosure
The disclosure states plainly that Claude did the literature search, proofs, code, experiments, figures and drafting.
That is what happened, and both IEEE and Elsevier require AI use of this kind to be disclosed specifically. Two cautions:
* Replace the bracketed text with exactly what you yourself verified. Do not claim checks you have not done.
* Some editors view AI-generated research and text unfavourably even when disclosed. Read the journal's current
  guide for authors before submitting, and be ready to explain your own contribution.

## Placeholders still to fill (search for `[`)
Author names and affiliations; acknowledgments and funding; what you verified; the Zenodo DOI.
