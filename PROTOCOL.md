# Retrieval Run Desk: registered secondary analysis

## Relationship and question

The eight Foundations of Retrieval reproductions are completed onboarding work, with separately verified merged upstream log contributions. This project adds a diagnostic application and a new secondary analysis of existing NFCorpus outputs. It does not rerun that onboarding or start NoMIRACL. The old full-cohort BGE/BM25 aggregate and selected query outcomes have been inspected. A fitting/test partition here is not new unseen data or independent confirmation.

Pyserini already implements RRF, normalization and interpolation and documents BEIR fusion results. Fusion itself is not a proposed invention. The narrower question: does top-ten list agreement support choosing an existing ranking method per query, beyond a single global method fitted with the same calibration judgments?

## Inputs and scope

Frozen original source identities: analysis/existing-input-identities.json. Retain original Waterloo runs unchanged. Include all323 judged test query IDs from test.qrels, including missing BM25 results. The cohort file sorts SHA256("jimmy-fusion-v1:"+qid): first161 calibration, remaining162 held out. This is query-level separation, not topic-family or training-contamination control. No query resampling or exclusion based on outcome. Exact query IDs and source hashes freeze before deriving new metrics.

Parse both saved TREC runs; ignore unjudged query IDs for this analysis. Reorder documents by score descending, breaking ties with descending document ID, and keep at most1000 per query. Reject duplicate query/document pairs, nonfinite scores, inconsistent qrels or absent query text. Empty retrieval contributes zero. Preserve missing/short run counts. An unjudged document has zero gain in these metrics, not a certified irrelevance label.

## Ranked-list methods

BM25 and BGE use their saved scores/order. RRF uses the sum of1/(60+rank) over input lists, one-based rank. Normalized fusion averages each list's per-query min-max normalized score; a constant-score list contributes zero. Weighted RRF uses BM25 alpha in{.1,.2,...,.9} and BGE1-alpha, with absent-list contribution zero. These are named existing-method controls; alpha.5 duplicates the ordering of equally weighted RRF and is disclosed. All candidate unions are ranked by computed score descending then document ID descending. Exclude nonpositive fusion contributions; retain top1000. No score renormalization across query cohorts.

## Calibration and routing

Control pool: BM25, BGE, RRF, normalized fusion and nine weighted-RRF settings. Pick the global method with maximum mean calibration nDCG@10; exact ties use lexical method name. The router observes Jaccard overlap of the two top-ten document sets, with empty union zero. For each threshold in{0,.1,...,1} and each low/high pair from the same control pool, route overlap<threshold to low, otherwise high. Fit mean calibration nDCG@10 only; break ties by fewer distinct methods, then threshold, then low/high lexical names. Both candidate and global control have every saved list available. No query-encoder cost saving is claimed.

Freeze chosen parameters before computing held-out summaries. No retuning after inspection. A query-wise gold best method is an explicitly labelled oracle ceiling, never a deployable comparator.

## Endpoint and uncertainty

Primary: mean held-out nDCG@10(router)-nDCG@10(calibration-selected global control). Success requires at least+.02 absolute nDCG and a95% paired query bootstrap interval excluding zero.10,000 resamples, NumPy default_rng seed20261130. Query dependence and prior cohort inspection limit interpretation. Also report all controls on held-out/all queries, candidate/global per-query gains/losses/ties at1e-12 tolerance, Recall@1000, top-ten judged coverage and paired distributions. TREC nDCG gains are qrels relevance values directly, discounted by log2(rank+1), normalized by ideal top-ten qrels gains. Do not replace them with exponential gains. Compare all original per-query values with retained trec_eval reports at their printed precision.

Preserve first outputs, parameter selection and failures. Independently reconstruct ranks, gains, fusion, parameter choice and bootstrap without importing the producer. Fresh replay must match all deterministic lists/metrics excluding runtime. These are local saved-run executions, not new retrieval/model inference or population-level improvement.

## Application

An interactive query-level ranking/metric audit desk uses actual saved outputs. Select a query/method, inspect ranks, source scores, judgments and nDCG contributions, record an evaluation issue and export an identity-bound audit packet. Runtime formula demonstrations use the same verified semantics. Deep details stay collapsed. No arbitrary-query live retrieval, medical utility, admissions endorsement, personal-learning certification or new correspondence is implied.

Public source projection and redistribution conditions must be checked before publication. No private emails, résumé, absolute local paths, tokens, full upstream repositories or unlicensed document text enter the public runtime. Publication, native browser QA, accessibility/performance checks and owner draft review are separate gates.
