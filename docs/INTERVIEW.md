# ResolveAI interview playbook
## A 60-second explanation
ResolveAI helps a support analyst identify the right queue and check a troubleshooting guide. A supervised Naive Bayes classifier predicts one of five queues. TF-IDF independently ranks ten guides. The policy compares the two, checks evidence strength and routes uncertain cases to a person. The default draft quotes the guide. With Ollama enabled the model writes a short response using that guide. The server checks the source ID and an analyst verifies the advice. A test about a resolved VPN issue exposed a weakness in keyword matching, so an improvement would be detecting the current symptom before retrieval.

## How to present a shared project
Say which parts you built, which you reviewed and which you reproduced. If you studied this package, describe it as an AI-assisted reference implementation. Reproduce the tests, write your own cases and keep a change log. Describe only work you can demonstrate. The alternative models and SQL exercises below are interview practice. They are separate from the default routing path.

## 90-second screen recording
- 0–15 seconds. State the problem and show a synthetic screenshot.
- 15–35. Extract the code, confirm it and run a single-user case. Show the queue and source.
- 35–50. If Ollama is installed, compare a generated note with the exact guide. Otherwise label the excerpt mode explicitly.
- 50–65. Select Outage and show the skipped search and escalation.
- 65–80. Show feedback, tests and one failed evaluation example.
- 80–90. State what you changed and how you would verify the next improvement.

## 23 · Interview 01 — Python and machine learning

**01   Why use a pipeline?**  
It keeps tokenization, learned vocabulary and the classifier together. Calling fit on training data learns the transforms there. Prediction reuses them consistently, avoiding training and serving differences.

**02   Why logistic regression?**  
Sparse TF-IDF vectors work well with a linear decision boundary when words and phrases are informative. It is fast and interpretable. Compare validation scores before selecting it over another model.

**03   What does class weighting do?**  
It increases the loss contribution of underrepresented classes. It can improve recall while increasing false alarms. Check per-class precision and recall.

**04   What is overfitting?**  
A model learns quirks of its training examples that do not transfer. Near-perfect training performance with weak unseen-family performance is a warning. Try simpler features, stronger regularization and broader examples.

**05   Why preserve error codes?**  
Codes often disambiguate otherwise similar incidents. Removing digits can turn distinct errors into identical text. Normalize case carefully and test the token pattern on hyphenated codes.

**06   How would you process a million rows?**  
Read in chunks, validate schema, deduplicate by stable incident ID and write partitioned data. For incremental training consider a hashing vectorizer and a classifier supporting partial_fit. Use distributed processing only if measurements justify it.

## 24 · Interview 02 — Retrieval and language models

**07   What is RAG?**  
Retrieve relevant evidence for the query, then include it in the model’s context when generating the answer. A guide update can be reflected by refreshing the index without retraining the model.

**08   How does fine-tuning differ?**  
Fine-tuning updates model weights using training examples. It can teach recurring behaviours and styles. Retrieval is useful for changing factual content with inspectable sources.

**09   What is an embedding?**  
A learned vector representing a piece of content. Compare two vectors to find related meanings. Exact error codes may be better served by keyword matching, so test both approaches.

**10   Why retrieve three guides and send one?**  
The top three help diagnose ranking quality. Passing one keeps attribution simple. A ticket requiring multiple procedures may need a reranker and more context. Evaluate whether additional guides introduce conflicting advice.

**11   What happens if hit@3 is good but hit@1 is poor?**  
Relevant documents are available but ranked too low. Inspect ambiguous titles, add exact-code matching and compare reranking the first three results. Retest latency and hit@1.

**12   Does temperature zero prevent hallucinations?**  
No. It makes sampling less variable. The most likely answer can still be wrong. Constrain context, allow review and evaluate support at claim level.

## 25 · Interview 03 — Vision, prompts and orchestration

**13   Is this a vision-language model?**  
The system accepts images and text. OCR converts image regions to text before a text model sees them. Layout, icons and visual states may be lost. A vision-language model could be evaluated separately on those failure cases.

**14   How do you evaluate OCR?**  
Record exact error-code accuracy alongside character error rate. The latter counts insertions, deletions and substitutions divided by reference length. A single wrong digit can invalidate the entire code.

**15   What does LangChain contribute?**  
In advanced generated mode PromptTemplate formats evidence before an Ollama HTTP call. Ranking is custom Python. LangGraph controls branching. The small template could use a plain string, so its benefit is limited here.

**16   Why use LangGraph?**  
It makes the state changes and alternative routes explicit. A P1 incident can bypass the model. A small linear prototype could use ordinary functions, so justify the dependency by showing the branch tests.

**17   What is the difference between a workflow and an agent?**  
This workflow has predefined routes. An agent can choose actions dynamically based on observations. The prototype keeps the allowed actions narrow and does not grant the model system access.

**18   How do you compare prompts?**  
Change one instruction, keep the model and source passages fixed and score both versions on the same cases. Blind the reviewer to prompt version where possible. Record formatting failures and unsupported advice separately.

## 26 · Interview 04 — Production scenarios

**19   A guide contains misleading instructions. What happens?**  
Treat documents as untrusted data. Restrict who can publish, track approval and revision, remove the bad guide and rebuild affected chunks. Inspect decisions generated from the withdrawn version.

**20   Two employees have different document permissions. What changes?**  
Authenticate the caller and apply authorization filters during retrieval before passing any text to the model. Scope caches by access level and verify an unauthorized query cannot return a restricted excerpt.

**21   The language model times out during an outage. What do you do?**  
Confirmed outages bypass generation. For a normal request use bounded timeouts, present a review message and record the failure. Monitor service health and avoid endless retries.

**22   How do you avoid duplicates during retries?**  
Reuse a client-generated request ID, enforce uniqueness and return the stored outcome for repeated requests. This would be an extension. The demo currently creates a row per submission. Avoiding duplicate computation also requires reservation or job tracking.

**23   Why is user feedback insufficient for monitoring?**  
People who respond may differ from those who do not. Review a random sample of drafts and escalations, track response rates and compare with a stable labelled regression set.

**24   How would you roll back a regression?**  
Version the application, prompt, model and index together. Restore the last compatible set and rerun smoke tests. Compare incident samples to identify which component caused the change.

## 27 · Interview 05 — Live coding and practical exercises

**25   How would you find duplicate incidents in SQL?**  
Group by a normalized description and count rows. Similar wording alone cannot prove that two incidents are the same. Investigate timestamp, product and incident ID before merging.

```
SELECT lower(trim(description)) AS msg, COUNT(*) AS n
FROM staged_tickets
GROUP BY lower(trim(description))
HAVING COUNT(*) > 1 ORDER BY n DESC;
```

**26   As an extension, write a strict check for a citation list.**  
Require a nonempty list of strings, then ensure every ID was retrieved. This checks provenance only.

```
def valid(ids, allowed):
    return (isinstance(ids, list) and bool(ids)
            and all(isinstance(x, str) and x in allowed for x in ids))
```

**27   Calculate review rate without losing categories.**  
Start with a category dimension and left join decisions. Count non-null decision IDs, since COUNT(*) also counts unmatched category rows. A zero denominator produces NULL.

```
SELECT c.name, COUNT(d.id) AS n,
  COUNT(d.id) FILTER (WHERE d.action='review')::numeric
  / NULLIF(COUNT(d.id), 0) AS review_rate
FROM categories c LEFT JOIN decisions d ON d.category=c.name
GROUP BY c.name;
```

**28   How would you test the LLM without running it?**  
Mock engine.generate to return one correct JSON object, one invented ID and one exception. Supply a fixed document. Assert that only the first returns draft. Use separate integration tests for live model quality.

**29   How would you measure incremental value?**  
Compare retrieval-only help with a generated draft using the same evidence. Have reviewers rate correctness, clarity and time to decide. Keep generation only if the benefit is worth the latency and risk.

**30   What would you improve first?**  
Use actual failure counts. If OCR misreads codes, improve capture and confirmation. If relevant guides rank second, improve retrieval. If sources are right but advice is wrong, tighten generation or show the source directly.

## Project-specific follow-ups
**31   How is the classifier actually trained?**  
On import, each labelled sentence increments token counts for its queue. Add-one smoothing gives unseen terms within a class nonzero likelihood. The five queues have equal priors. The classifier picks the highest sum of log likelihoods. There is no neural model training.

**32   Why does a classifier need a separate search stage?**  
A network label cannot distinguish Wi-Fi drops from a VPN tunnel timeout. Search selects a specific procedure. A contradictory queue triggers review.

**33   Is 0.65 a 65 percent probability?**  
No. The displayed value is a cosine similarity between two normalized term-weight vectors. It is useful for ranking and should be calibrated on validation examples before choosing a threshold.

**34   What is the cost of searching?**  
This implementation scans every guide. Search work grows roughly with the total number of indexed terms plus sorting. Precompute normalized vectors and use a top-k heap or inverted index at scale. At ten guides the simpler implementation is easy to audit.

**35   What was the hardest failure?**  
The baseline matched an old resolved VPN error in a new payroll request. The algorithm ignores time and meaning. Label mixed and historical reports, isolate the current issue and measure whether erroneous drafts decrease without excessive review.

**36   How would you introduce embeddings?**  
Encode the same guides and queries with one model, save model and guide revisions, then compare top-k hits with lexical retrieval. Fuse rankings and retain exact error-code evidence. Avoid claiming vector database experience until that experiment is implemented.

**37   Can feedback automatically improve predictions?**  
The rating is a single bit about the whole decision. It cannot tell whether routing, search or wording failed. Have reviewers label the failed stage and correct guide before retraining.

**38   How would you choose a cutoff?**  
Select candidates on validation data and plot draft coverage against incorrect drafts. Set the maximum acceptable error rate with the support owner. Freeze the choice before the final test. The supplied thresholds are heuristics.

**39   How is this different from the full training plan?**  
This distribution prioritises a small offline install. It uses SQLite, browser JavaScript and optional Tesseract. PostgreSQL, Streamlit, Chroma, semantic embeddings and the separate Pydantic training module are outside this build.

**40   How would you harden the service?**  
Authenticate users, filter evidence by permission before retrieval, validate input and images in isolated workers, limit requests and encrypt stored records. Keep human approval and audited version history. Add retention, incident response and recovery procedures before rollout.
