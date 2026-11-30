# A simple agreement router did not improve the stronger global control

On 162 held-out NFCorpus queries, the calibration-fitted router achieved nDCG@10 **0.378136**, versus **0.382694** for the calibration-selected global weighted-RRF method. The paired difference is **−0.004558**, with 95% paired-query bootstrap interval **[−0.015696,+0.006607]**. The registered +0.02 target and positive-interval criterion were not met. There are 31 per-query gains, 44 losses and 87 ties within 1e-12.

The router uses equally weighted RRF when top-ten Jaccard overlap is below 0.1 and BGE otherwise. The stronger global control gives BM25 weight 0.1 and BGE weight 0.9 in weighted RRF. Both choices are fitted on the same 161 calibration queries. The held-out results did not trigger tuning or another split.

## What was actually done

The completed Waterloo onboarding supplied existing BM25 and BGE runs. This new execution parses their frozen subset of 323 judged queries subset, computes 13 existing-method settings, fits 1,859 simple routing options on calibration judgments only, and evaluates the selected rule. Full rank lists are represented by source-bound hashes; top-ten records expose document IDs, scores, judgments and individual DCG contributions. No fresh retrieval, encoder call, index build, target generation or NoMIRACL experiment occurred.

The first protocol/cohort commit is 31714c5. The runner and final prepared-input freeze are 4cf0b11, before first execution. First outputs are preserved at c45b1dd. An independent validator reconstructs 4,199 base rankings, all metrics, the global choice, all 1,859 routing candidates, selected routes and the paired bootstrap without importing the producer. It also agrees with all 631 retained per-query trec_eval values at their printed precision: 308 BM25 and 323 BGE. Fifteen judged queries absent from BM25 have zero retrieval contribution rather than being excluded.

A fresh execution reproduces the selection, per-query record and summary files byte for byte: 4,845 records including router/global projections. Runtime is recorded separately and excluded from byte equality. Original source runs are retained outside this project.

## Full-cohort descriptive context

Across all 323 queries, BM25 nDCG@10 is 0.321784, BGE 0.380760, equally weighted RRF 0.371927, and normalized fusion 0.379287. This cohort includes calibration queries, and aggregate/illustrative original outcomes were inspected before this secondary study. These numbers are descriptive context, not a new unseen-data success claim. The score normalizations and ranks come from these specific saved outputs, not the differently configured BEIR table in upstream documentation.

## Contribution and limits

RRF, weighted fusion, normalization and overlap-based routing are existing ideas. The contribution here is a bounded, reproducible integration test and a useful metric/ranking inspection application. A failed simple router can help explain why a plausible ranking heuristic is insufficient; it does not establish that adaptive fusion cannot work.

The split separates query IDs, not topic families. Repeated topics, dataset training exposure and prior cohort inspection limit generalization. Both rankers have already run, so routing does not demonstrate encoder-cost savings. The query bootstrap treats queries as units and does not correct topical dependence. Judgments are benchmark annotations derived from the dataset construction, not new expert medical labels; an unjudged document is not necessarily irrelevant. Retrieval metrics do not establish factual accuracy or clinical usefulness.

The interactive application, public projection, native QA, GitHub publication and hosted verification are not complete yet. Source redistribution boundaries are checked separately; private correspondence and source document text do not belong in the runtime. Professor Lin's completed onboarding and prior sent email remain separate, and no new message has been sent.
