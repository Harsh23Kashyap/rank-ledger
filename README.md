# Rank Ledger

A ranking-review application and secondary saved-run study. The router scored 0.378136 nDCG@10 against fixed fusion's 0.382694 on 162 held-out queries. Difference −0.004558; paired 95% interval [−0.015696,+0.006607]. The registered criterion was not met.

Build with `python3 website/build.py`, check with `npm test` and `python3 website/audit.py`, then serve `dist` with Python's HTTP server. Validate personal exports with `python3 review_packet.py rank-ledger-review.json`. The application performs no live retrieval.

`evidence/projection.json` includes all 323 recorded query IDs and numeric ranking evidence, without query/document text. Original first and fresh output identities are retained in `evidence/private-source-identities.json`. The public projection is not a new experiment.

`reproduction/` is the unchanged execution archive, not a standalone download pipeline. Original BM25/BGE runs and query/qrels files must be obtained locally and match source-identities.json. The archived preparation script expects the original Waterloo layout and private identity receipt; these dependencies are not bundled. Missing inputs do not establish a failed scientific result or a successful reproduction. The website needs none of those private inputs.

This secondary split uses previously inspected benchmark data, separates query IDs rather than topic families, and demonstrates no inference-cost saving. Automatic benchmark judgments are not new medical expert labels. Unjudged does not mean irrelevant. Fusion is established work, not an invention claimed here.

Professor Lin's completed onboarding and historical correspondence remain separate. No new email was sent. See PROTOCOL.md and FINDINGS.md for complete scientific limits.

For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

