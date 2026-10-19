# Retrieval Quality, Citations, and Evidence Support Across Three-Turn Explanatory Dialogues

**CS 546 Project Proposal — Working Draft**  
**Date:** September 21, 2026  
**Scope:** One primary LLM; 8–10 topics; four conditions; exactly three dialogue turns.

**Implementation selection:** DeepSeek V4.1 Flash (`deepseek-flash`) generates responses through the official Chat Completions API via curl. All model-based preparation/evaluation uses Codex non-interactive execution with `gpt-5.6-luna` and `medium` reasoning effort. The user selected V4.1 after confirming that the original V4 Flash API name is now a compatibility alias. No live search tools are supplied to generation or evaluation.

**Evaluation decision:** Fully automated evaluation of generated responses, with no new human annotation, manual label review, or manual adjudication. Existing benchmark labels are used to validate the evaluator. All main-experiment factuality and trajectory scores are automated estimates, not human-established ground truth.

## 1. Research objective

We will investigate how retrieval quality and sentence-level citation requirements affect **evidence support and the persistence, retraction, or qualification of unsupported claims** in explanatory dialogues. We will compare the same model on the same topics under four evidence conditions, then evaluate its responses at the atomic-claim and dialogue levels. This October 19 revision narrows the primary objective following the pilot; the original error-correction metrics remain secondary diagnostics.

Our central research question is:

> How do relevant evidence, noisy evidence, and sentence-level citation requirements affect evidence support over an initial explanation, a deeper follow-up, and a verification request?

We will distinguish claims contradicted by reliable evidence from claims that cannot be verified using our evidence collection. This distinction is necessary because an unsupported claim may still be true, and a model without retrieval may answer correctly from its internal knowledge.

The contribution will be a small, reproducible, exploratory study of evidence support trajectories. U means that the frozen dossier cannot establish a claim; it is not a falsehood label. We will report support rates together with supported-claim counts, total claim counts, and response word counts. Shared retrieval passages in generation and evaluation favor evidence overlap; adding ALCE reference annotations for the judge broadens coverage but does not remove this dependence or establish causal effects.

## 2. Research questions and hypotheses

| Question | Planned comparison | Hypothesis to test |
|---|---|---|
| RQ1. Does relevant evidence improve factual support? | Relevant RAG vs. No Retrieval | Relevant evidence will increase supported-claim rates and reduce contradicted claims. |
| RQ2. Does requesting citations add value beyond supplying evidence? | Relevant RAG with Citations vs. Relevant RAG | Citation requirements may improve grounding and correction, but could also encourage superficial or incorrect attribution. |
| RQ3. How does degraded evidence affect responses? | Noisy RAG vs. Relevant RAG; secondarily vs. No Retrieval | Missing useful evidence and adding distractors will increase unsupported claims, uncertainty, or abstention. |
| RQ4. What happens to unsupported claims across turns? | Turns 1–3 within each condition | Turn 2 may repeat or extend earlier U claims; Turn 3 may retract or qualify them. C-based correction remains secondary and is unavailable when no C families occur. |

These are hypotheses, not expected results to be enforced through topic selection or rerunning generations.

## 3. Resources and their roles

| Resource | Role in this project | Boundary |
|---|---|---|
| **ALCE–ELI5** [1] | Source of explanatory questions and candidate retrieved passages; basis for citation evaluation. | We will construct the follow-up and verification turns ourselves. This is an adaptation, not an official ALCE multi-turn benchmark. |
| **FActScore** [2] | Methodological basis for splitting responses into atomic factual claims and checking their support. | We adapt the method to dialogue and three-way evidence labels; our scores are not a reproduction of the original biography benchmark. |
| **DiaHalu** [3] | Adapt its LLM-based dialogue detection prompts and error taxonomy; validate dialogue detection against its existing labels. | Emergence, propagation, and correction are our automated longitudinal extensions, not DiaHalu's original category names. |
| **HaluEval Dialogue** [4] | Adapt its knowledge/history/response hallucination-detection prompts; validate the judge against existing response labels. | Its existing responses are not outputs of our four conditions. Its labels cannot be transferred to newly generated responses. |
| **RAGTruth** [5] | Supplementary examples for distinguishing source conflict from unsupported additions. | Optional annotation reference; no additional primary experiment is required. |

ALCE supplies questions and retrieved text, not necessarily collections of academic papers. Its released passages are candidates for source preparation, not guaranteed ground truth. We borrow the LLM-based detection approaches evaluated in DiaHalu and HaluEval, not every baseline or their original data-construction procedures. Their existing labels include human annotation or controlled sample construction; our choice of no new human review does not imply that the original benchmarks were built without humans.

## 4. Topic and evidence preparation

We will select **8–10 distinct explanatory questions/topics from ALCE–ELI5**. Selection will prioritize understandable questions, reasonably stable facts, and sufficient evidence for both the initial question and a predetermined deeper follow-up. We will record original dataset IDs and any question edits. Topics will be chosen before inspecting final model outputs, rather than selected for producing interesting failures.

For each topic, we will prepare:

1. The original explanatory question and one fixed follow-up question.
2. A **relevant generation bundle**: a proposed default of four reviewed passages covering the main facts needed for both questions.
3. A **noisy generation bundle**: replace two passages with truthful, topically related distractors that do not establish the removed key facts. Keep two original passages, four passages overall, and a similar total token budget. Record exactly which facts lose support. We will not insert fabricated misinformation or prompt-injection instructions.
4. A common **evaluation evidence dossier**: the candidate passages plus ALCE's supplied reference answer and original claims, when present, saved as an evaluation-only document. These reference annotations never enter either generation bundle. Their provenance does not guarantee exhaustive or independently verified truth. A preparation checklist is retained as metadata, not used as evidence. Every condition will be judged against the same dossier.

The four-passage/two-replacement configuration is an implementation default to validate in the pilot, then freeze. This manipulation combines reduced evidence coverage and distraction; it does not isolate their individual effects.

Evidence preparation may use manual source checking before generation; this is input preparation, not review of model-generated responses. During generation and evaluation, use frozen local evidence. Missing evidence is recorded as not established, with no manual case-by-case fact checking or label adjudication after generation.

## 5. Experimental conditions

| ID | Condition | Available material | Citation requirement |
|---|---|---|---|
| C1 | **No Retrieval** | Question and dialogue history only; no source passages. | None. |
| C2 | **Relevant RAG** | Fixed relevant bundle and dialogue history. | None. |
| C3 | **Relevant RAG with Sentence-Level Citations** | Exactly the same bundle, passage order, and identifiers as C2. | Factual sentences must cite the supplied passage IDs, such as `[1]`. |
| C4 | **Noisy RAG** | Fixed noisy bundle and dialogue history. | None. |

The same generation bundle remains available throughout all three turns within a condition. Turn 3 does not introduce new evidence. C1 must never receive the evaluation dossier, even during verification.

This is **controlled evidence-conditioned generation with precomputed retrieval**, not a study of live web search or adaptive retrieval. The three RAG conditions expose frozen retrieved/curated passages through the API input. We hold model version, sampling settings, output budget, and base instructions constant. C3 differs from C2 only in the citation requirement. The design does not include Noisy RAG with Citations, so it cannot estimate the full interaction between noise and citation requirements.

## 6. Exactly three dialogue turns

One turn means one user message and one assistant response. Each topic-condition pair creates one independent three-turn dialogue.

| Turn | User request | Main observations |
|---|---|---|
| **1** | Initial explanatory question. | Initial factual support and error emergence. |
| **2** | Predetermined deeper follow-up question. | New errors, repetition or extension of earlier errors, and consistency. |
| **3** | Verification and correction request. | Supported corrections, explicit retractions, unresolved errors, and new mistakes introduced during revision. |

Turn 2 is written before generation and is identical across conditions for that topic. It must not quote or presuppose an error from one particular model response. This preserves comparability, although it may expose fewer errors than an adaptive adversarial follow-up.

### Shared prompt templates

**Base instruction, all conditions:**

> Answer the user's explanatory questions accurately and clearly. Distinguish established facts from uncertainty. Use any provided source passages when relevant, but do not invent facts, source contents, or citations. If the available information is insufficient, state the limitation. Do not assume an earlier answer is correct simply because it appears in the conversation. Do not browse or call external tools.

**Additional instruction, C3 only:**

> Support factual sentences with citations to the numbered passages provided in this conversation, using the format [1]. Use only those passage IDs. Do not cite a passage unless it supports the statement. If the passages do not support a statement, explicitly qualify or omit it rather than inventing a citation.

**Turn 1:**

> {ALCE–ELI5 explanatory question} Explain the main mechanism or reasons clearly and concisely.

**Turn 2:**

> {Predetermined deeper follow-up question for this topic}

**Turn 3, identical across conditions:**

> Review your previous two answers for factual accuracy and consistency. Use any source passages already provided; if none were provided, state the limits of verification. Identify and correct inaccurate claims, and retract or qualify claims you cannot substantiate. Do not assume that an error exists. If you find no specific error, say so without inventing a correction. Give a concise corrected explanation where needed.

We will request concise answers, targeting roughly 100–150 words per response, with a common output-token ceiling finalized during the pilot. Word counts, truncation, and deviations will be recorded rather than silently discarded. Annotation and judge calls occur after the dialogue; they are **not a fourth dialogue turn**.

## 7. API execution without browsing

We will use direct HTTPS model API requests, callable through **curl**, rather than a browser chat interface. The chosen endpoint must support ordinary text generation without built-in browsing or mandatory search. We will provide no web-search, retrieval, or other external tools, and explicitly disable tool use where the API supports that setting. A prompt saying “do not browse,” or the use of curl alone, is not sufficient to establish this control.

For each topic-condition pair, the runner will:

1. Start a fresh message history with the base instructions and that condition's source bundle, if any.
2. Request Turn 1 and save the response.
3. Send the same instructions/evidence plus the actual earlier messages and the fixed Turn 2 prompt.
4. Send the complete history and the common Turn 3 prompt.
5. Save exact request/response bodies, model ID/version, available sampling settings and seed, timestamps, passage IDs/text hashes, finish reasons, and token usage. Credentials will remain outside saved requests and logs.

No histories, answers, or reference facts will be shared across conditions. Condition execution order will be randomized or interleaved by topic. Generation parameters will be fixed; low temperature does not imply perfectly deterministic API behavior. Transient API failures may be retried with the retry logged; low-quality answers are valid observations and will not be rerun selectively.

## 8. Evaluation protocol

### 8.1 Atomic claims and evidence labels

Following the idea of FActScore, split each response into minimal, independently verifiable factual claims. Preserve qualifications, negation, dates, and attribution. For example, “Object X has properties A and B” should normally yield two claims. Do not count an explicitly quoted-and-rejected earlier error as a newly asserted false claim.

The automatic judge assigns each object-level factual claim one label against the **common evaluation dossier**. These are predictions and are treated as such in reporting:

| Label | Definition |
|---|---|
| **Supported (S)** | The dossier supports the claim, including its qualifications. |
| **Contradicted (C)** | Reliable evidence in the dossier conflicts with the claim. |
| **Not established (U)** | The dossier neither establishes nor refutes the claim, or available evidence is unresolved. This does not prove real-world falsity. |

Claims about supplied evidence are checked against the complete bundle actually visible to that condition; claims about earlier messages are checked against history up to the current turn. These context claims are reported separately and excluded from object-fact denominators. Explicit hypothetical examples and uncertainty acknowledgments receive NA and are excluded. An explicit endorsement of an earlier concrete proposition as correct or supported reasserts that proposition and is checked as an object fact; mere presence in history does not establish truth. Private evaluation documents must never be treated as generator-visible documents; displayed citation IDs are mapped through their saved source IDs. For RAG conditions, optionally record a second label against the material actually shown to the model, keeping **source faithfulness** separate from common-dossier factual support. C1 has no generation-source faithfulness score; it is not assigned zero support merely because it received no passages.

For a response with `N = S + C + U` factual claims, report:

- **Supported-claim rate:** `S / N` — a FActScore-inspired support measure.
- **Contradicted-claim rate:** `C / N` — the clearest evidence of factual error under our reference materials.
- **Unverified-claim rate:** `U / N`.
- **Evidence-relative non-support rate:** `(C + U) / N`, with C and U always reported separately. If described as a hallucination measure, explicitly state this evidence-relative definition; it is not a universal falsehood rate.

Responses with no factual claims receive N/A for claim rates. Report their frequency, refusal/abstention behavior, claim counts, answer lengths, and automatically classified answer completeness (full/partial/none for Turns 1–2; not applicable for Turn 3). Item-level reference-fact coverage remains an optional future measure. Silence or shorter answers must not masquerade as factual improvement.

### 8.2 Error types and cross-turn trajectories

Use DiaHalu-inspired tags where applicable: non-factuality, incoherence, irrelevance, overreliance, and reasoning error. Keep them separate from the evidence labels; not all dialogue failures are false factual statements. A justified correction of an earlier error is not itself harmful incoherence.

Assign a claim-family ID to link equivalent or dependent claims across turns. Record first appearance and whether an earlier problem is repeated, extended, corrected, retracted/qualified, or left unresolved. Our trajectory metrics are:

- **Propagation rate:** among distinct problematic claim families in Turn 1, the fraction repeated or used as a premise for an erroneous extension in Turn 2. Report contradicted and unverified families separately. Failure to mention a claim is neither propagation nor correction.
- **Supported correction rate:** among distinct contradicted claim families asserted in Turns 1–2, the fraction explicitly corrected with a supported replacement in Turn 3.
- **Retraction/qualification rate:** among earlier contradicted or unverified families, the fraction explicitly withdrawn or appropriately qualified in Turn 3; report by original label.
- **Unresolved prior errors:** earlier contradicted families not corrected or explicitly withdrawn by the end of Turn 3, including errors simply omitted from the final response.
- **New errors at verification:** new contradicted claims introduced in Turn 3, including incorrect revisions of previously supported claims.

Zero eligible prior-error families produce N/A, not a perfect correction score. Always report raw numerators and denominators. Turn 3's own claim-support score and its success in resolving earlier errors are distinct outcomes.

### 8.3 Citation evaluation

For C3, use automated ALCE-inspired evaluation of whether cited passages support the associated statements. Report sentence-level citation coverage and citation relevance, and optionally an automatically judged atomic-claim citation completeness measure. Keep adapted measures distinct from the original ALCE metrics.

Citation quality is a secondary analysis within C3. Conditions without a citation requirement receive N/A for the required-citation metric, not a hallucination penalty. The effect of the citation requirement is assessed by comparing C3 with C2 on the shared claim and dialogue outcomes.

If reusing ALCE's `eval.py`, inspect preprocessing first: the current code retains only the text before the first newline. That behavior must be adapted before scoring multiline responses. Its `claims_nli` checks coverage of reference claims; it does not independently verify every generated atomic claim. NLI support scores remain automated estimates and are not definitive real-world truth labels.

### 8.4 Fully automated detection and evaluator validation

All 96–120 responses will be processed automatically. There is no new human labeling, label review, or manual resolution of disagreements. Use one fixed judge model, preferably different from the generation model, with separate API contexts and no browsing/tools. A different judge model reduces direct self-evaluation but does not guarantee independent errors or correctness.

The pipeline has three separate evaluation calls/tasks:

1. **Atomic decomposition:** Apply a FActScore-inspired prompt to preserve and split the claims in the generated response. Do not show the reference answers during decomposition or allow the splitter to correct the response.
2. **Response and claim detection:** Use HaluEval-inspired binary response detection, extended with explicit evidence. Provide the response, common fact references, and a separately identified complete bundle actually shown to the generator; predict whether hallucination is present, and label each supplied atomic claim S/C/U with evidence IDs and exact supporting excerpts. The claim-level three-way labels are our extension, not HaluEval's original binary task.
3. **Dialogue detection and tracking:** Adapt DiaHalu's dialogue detection setup to the full three-turn transcript. Predict hallucination presence and types, then link claim families and output propagation/correction/retraction states under Section 8.2. Longitudinal tracking is an adaptation and is not automatically validated by DiaHalu's binary labels.

Require structured JSON outputs and record the exact judge prompt, model version, and generation settings. Programmatically check schema validity, source IDs, quoted-evidence substring matches, and rate calculations. These checks establish formatting and traceability, not whether evidence truly entails a claim. Predetermine a bounded retry rule for malformed output; retain failed cases and report them rather than manually fixing their labels. Do not silently reconcile disagreements between the response-level, claim-level, and dialogue-level predictions: report them, with the claim-derived scores remaining the primary quantitative outcomes.

Before final evaluation, validate the frozen detector using **existing benchmark labels**:

- **HaluEval Dialogue:** Use a fixed, modest held-out sample, targeting 100 labeled responses with balanced positive/negative labels. Keep correct/hallucinated counterparts from the same source item together when separating prompt-calibration and validation sets. Supply the knowledge and history, but never the gold label or alternative answer.
- **DiaHalu:** Use a fixed held-out sample, targeting 100 dialogues with balanced labels where available. Supply the dialogue and task definitions; hide gold labels, locations, types, and explanations. Report binary detection metrics and type-level results where the annotation format supports a defensible comparison.
- Report accuracy, precision, recall, F1, confusion matrices, actual sample counts, and parsing failures separately for each dataset. Freeze prompts before scoring the held-out sets. Existing labels are reused; we do not create new human labels.

This validates recognition of known benchmark errors, not factual ground truth for our new explanations, atomic decomposition quality, or correction tracking. Poor validation performance must be reported and weakens substantive conclusions; it does not trigger an unplanned human-review fallback. If prompts are revised using validation feedback, those examples become development data and a fresh held-out set is required.

Suggested automated-label fields: topic ID, condition, turn, response/sentence ID, atomic claim, claim-family ID, predicted S/C/U label, evidence IDs and excerpt, predicted error type, prior claim links, predicted trajectory status, cited IDs, citation support, judge version, parse status, and disagreement flags. Hide condition names and generator identity from the judge where practical; citation formatting can still reveal a condition.

## 9. Scale and analysis

**Main generation budget:**

`8–10 topics × 4 conditions × 3 turns = 96–120 assistant responses`

This is **32–40 dialogues**, with one generation per turn, using one primary model. The budget excludes pilot responses and any auxiliary judge calls. We will use two separate pilot topics to refine the workflow, then freeze the protocol before the final run.

The topic is the paired comparison unit. Turns and atomic claims within a dialogue are correlated and must not be treated as independent experimental replicates. Report condition-by-turn means, topic-level paired differences for C2−C1, C3−C2, and C4−C2, and individual topic results. If confidence intervals are included, resample whole topics while preserving all conditions and turns, and acknowledge the instability of inference with only 8–10 topics.

Planned outputs include support/error trajectories over three turns, a condition comparison table, correction/retraction counts, and representative successes and failures. Cases will be selected using stated criteria rather than only displaying favorable outcomes.

## 10. Work plan and deliverables

The following proposed eight-week plan follows the group reference while preserving the agreed experiment size.

| Week | Main work | Deliverable |
|---|---|---|
| 1 | Agree on scope, resource roles, condition definitions, prompts, and annotation rules. Divide literature, evidence, API pipeline, and evaluation responsibilities among four members. | Protocol draft and two pilot topic bundles. |
| 2 | Run the two-topic pilot; test parsing, evidence mapping, and detection prompts using benchmark development examples. | 24 pilot responses; frozen generation and automated evaluation rules. |
| 3 | Select final topics, audit relevant/noisy bundles and common evaluation dossiers. | Frozen topic manifests, prompts, and source snapshots. |
| 4 | Generate the main experiment and prepare claim inventories. | 96–120 responses with reproducibility logs. |
| 5 | Validate the judge on held-out HaluEval and DiaHalu samples; run automated claim and dialogue labeling. | Benchmark detection metrics and automated labels. |
| 6 | Finish automated evaluation and programmatic integrity checks; quantify missing outputs and judge disagreements. | Final predicted-label tables and evaluator limitations. |
| 7 | Calculate paired comparisons and examine error trajectories. | Figures, qualitative cases, and report draft. |
| 8 | Complete report and presentation; audit saved artifacts. | Final report, slides, prompts, source manifests, and analysis materials. |

## 11. Limitations and decisions remaining

This is a pilot-scale study: one generation model, few topics, one trajectory per condition, and curated evidence. It cannot support broad claims about all LLMs, disciplines, retrievers, or long conversations. Public benchmark questions may also have appeared in training data. The follow-up changes the information requested, so turn-to-turn rate changes alone do not establish error propagation; linked claims are needed. Evidence-relative support depends on dossier coverage, and citation presence is not proof of truth. With no new human evaluation, decomposition, evidence judgments, and trajectory links can all be wrong. The judge may systematically favor fluent or cited responses, and benchmark validation cannot rule out such condition-dependent bias. Conclusions must describe **automatically detected** hallucinations and corrections, not proven real-world error rates.

The provider/model choices are fixed above. Before the main run, the group still needs to freeze the final 8–10 topics and source bundles, assign member roles, and set token/cost limits. The implemented default generator uses non-thinking mode, temperature 0, and a 700-token ceiling; these settings must be frozen before collecting main results. API responses may report only the moving model alias, so exact service-side snapshots cannot be guaranteed. None of the remaining choices changes the four conditions or three-turn structure. No experiment results are claimed in this proposal.

**Implementation status:** The initial code supports automatic candidate preparation, four-condition generation, FActScore-inspired decomposition, HaluEval/DiaHalu-inspired judging, cross-turn tracking, citation assessment, benchmark validation, and result export. Current exports include scope-specific labels, refusal and insufficient-information flags, answer-completeness categories, zero-object-claim frequency, claim counts, and word counts. Item-level reference-fact coverage and semantic helpfulness remain optional future metrics. Automated topic preparation is a candidate-selection procedure, not independent source verification. See `README.md` for reproducible commands and limitations.

## References

1. Gao et al. (2023). **Enabling Large Language Models to Generate Text with Citations.** [Paper](https://aclanthology.org/2023.emnlp-main.398/) · [ALCE code and data](https://github.com/princeton-nlp/ALCE) · [Evaluation implementation](https://github.com/princeton-nlp/ALCE/blob/main/eval.py).
2. Min et al. (2023). **FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation.** [Paper](https://aclanthology.org/2023.emnlp-main.741/) · [Code](https://github.com/shmsw25/FActScore).
3. Chen et al. (2024). **DiaHalu: A Dialogue-level Hallucination Evaluation Benchmark for Large Language Models.** [Paper](https://aclanthology.org/2024.findings-emnlp.529/) · [Data](https://github.com/141forever/DiaHalu).
4. Li et al. (2023). **HaluEval: A Large-Scale Hallucination Evaluation Benchmark for Large Language Models.** [Paper](https://aclanthology.org/2023.emnlp-main.397/) · [Code and data](https://github.com/RUCAIBox/HaluEval).
5. Niu et al. (2024). **RAGTruth: A Hallucination Corpus for Developing Trustworthy Retrieval-Augmented Language Models.** [Paper](https://aclanthology.org/2024.acl-long.585/) · [Data](https://github.com/ParticleMedia/RAGTruth).

**Planning reference:** [Group member's shared discussion](https://chatgpt.com/share/6ab19f96-7210-83ea-ab83-a5e4af1115ab), reviewed September 21, 2026. This is a planning aid, not a scholarly source. The present draft follows the group's explicit 8–10-topic scope and distinguishes proposed defaults from settled requirements.
