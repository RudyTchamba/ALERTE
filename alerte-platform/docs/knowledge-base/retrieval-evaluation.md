# Evaluation of document retrieval (measured)

Tools: `backend/scripts/kb_eval.py`; questions `knowledge_bases/evaluation/questions.jsonl` (50 questions: 25 passages x French/English); results `knowledge_bases/evaluation/results_lexical.json` (**result file not versioned**: it is not in the repository, so the figures below cannot be re-checked from it; treat them as the team's recorded measurements, not as reproducible evidence). Date: 2026-11-24.

## Method
* **No hand-entered gold**: a question carries an expected document, possibly an article, and an **evidence sentence** (`evidence_quote`) read in the texts. `kb_eval.py` resolves the "gold" chunks in the **built** corpus (chunks of the document whose text contains the sentence, and the expected article). If the article label was misread by OCR, it evaluates the **passage** (sentence found) and says so (`gold_resolution = quote_only`). A question whose evidence is not found in the extracted text is **`not_evaluable`** (coverage or extraction problem), and is never counted as a success or a failure.
* Measures: **Recall@5** (a gold chunk in the top 5), **MRR**, document recall in the top 5; reported separately for **same language** (question and document in the same language) and **cross-language** (FR→EN, EN→FR).
* The questions cover Cameroon (30 evaluated), the Emirates (8), Global references (10). **No ITU question** (corpus of 2 documents).

## Results: **lexical-only** retrieval (FTS5), neutral authority weighting
Mode: `search_degraded_lexical_only = true`. Embeddings: **0 / 1 342 CM chunks**, 0 for AE, GL, ITU at the time of measurement (computation in progress at the time).

| Subset | n | Recall@5 | MRR | Document recall@5 |
|---|---|---|---|---|
| **All evaluable questions** | 48 | **0.667** | 0.524 | 0.729 |
| Same language | 24 | **1.000** | 0.829 | 1.000 |
| **Cross-language** | 24 | **0.333** | 0.219 | 0.458 |
| Cameroon / Emirates / Global | 30 / 8 / 10 | 0.667 / 0.625 / 0.700 | 0.586 / 0.463 / 0.387 | — |

Not evaluable: **Q019, Q020** (CM-01 art. 32): the OCR of the scan of law 2024/017 lost words of this article; the evidence text does not exist in the extracted corpus (a real extraction defect, to be proofread).

**Reading**: in the same language, lexical retrieval reaches 1.000 (n = 24). **In cross-language it fails (0.333)**: without vectors, an English question does not find a French text and vice versa. **Criterion T1 (Recall@5 ≥ 0.80 on ≥ 40 evaluable questions) is NOT met overall** (0.667); it is met in the same language. The measurement in **hybrid** mode (BGE-M3) **could not be made**: the embeddings were not complete (see below). No improvement due to vectors is claimed.

## What the measurement revealed (and what was fixed)
| Measured finding | Cause | Fix (tested) |
|---|---|---|
| An "unofficial" text (law 86/016 art. 3, first lexical answer) disappeared from the results | the authority weighting (official 1.0 … unofficial 0.7) is **multiplied** into the RRF scores, whose gap between rank 1 and rank 8 is only ~10%: authority outweighs relevance; even a factor of 0.96 was enough | adjustable amplitude `ALERTE_AUTHORITY_SPREAD`, **default 0 (neutral)**. Before (spread = 1): Recall@5 0.708, same language 0.958; after (0): 0.729, same language **1.000** on the same base (measurements of 2026-11-24, before the last addition of "Article (n)" labels from the Emirati decrees) |
| After only a few vectors were computed, all results came from the first vectorised document | the dense signal was used from the first vector on: the only vectorised documents received a semantic rank | **an incomplete vector index is no longer used**: lexical search, labelled "degraded" until the whole scope has its vectors |
| Articles 52 and 53 of law 2024/017 missing from the chunks | (1) OCR reads "53" as "§3"; (2) the splitter **dropped** the text between a section heading and the next recognised article | text kept in a chunk without a number; guard "text not covered by the chunks"; detection of "article sequence interrupted" ⇒ document `needs_review` |
| Only 2 articles out of 218 recognised in the Emirati decrees | format "Article (3)" not recognised | pattern extended; AE Knowledge Records: 2 → 218 |
| Title page of a scan carrying a stamp treated as text | text layer of the stamp > 80 characters | rule "image page + little text ⇒ OCR" |

## Limits
* 48 questions written from passages read by the pipeline's author: a **small, non-independent sample**, which does not replace a set established by lawyers. The confidence intervals are wide (n = 24 per subset).
* The questions test the retrieval of a known passage; they do not measure the **validity of the agents' citations** or the quality of the answers (measures that were planned but **not run** here: *Citation validity*, *Metadata completeness* beyond the rate of filled fields, *Duplicate rate* = 0 exact duplicates and 0 near-duplicates according to the inventory).
* No question in Arabic (no Arabic document in the corpus); Arabic OCR is installed but not exercised.
* **Hybrid not measured.** To measure it: finish embedding the base (`python -m app.cli knowledge embed --country CM`), then `scripts/kb_eval.py --api http://localhost:8000 --label hybrid` (the script's default port, 8020, is outdated); the result would be added as `results_hybrid.json` (also not versioned until someone commits it). See `docs/ALERTE_TESTING_GUIDE.md`, Section 4.13.
