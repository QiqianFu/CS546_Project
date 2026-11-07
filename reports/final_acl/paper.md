# More Evidence-Supported Claims from Qwen? A Small Paired Study on ALCE-ELI5

Yuqing Zhang, Qiqian Fu, Zhe Tan, Chengwei Shen<br>
University of Illinois Urbana-Champaign<br>
Instructor: Dr. Dilek Hakkani-Tür

## Abstract

We compare two generators on the same eight ALCE-ELI5 questions and the same five passages per question. The generators are Qwen `qwen-flash` and GPT `gpt-5.6-sol`; a separate GPT `gpt-6.1-sol` judge splits their 16 answers into atomic claims and labels each claim supported (S), contradicted (C), or unverified (U) against a frozen evidence set. Qwen has 52 supported claims out of 143 (36.4%), while Sol has 36 out of 141 (25.5%). Qwen has the higher S rate on six of eight questions. Four reviewers also checked 65 sampled claims. Of 63 comparable, non-abstained items, 49 match the automatic judge. This is a small study, and our scores measure support in the supplied documents, not whether an answer is true today. In particular, some passages describe technologies or companies at an earlier point in time.

## 1 Introduction

A model can give a plausible explanation and still say more than the provided sources support. We wanted to see whether a model we had designated as stronger before the experiment would actually produce more *grounded* content when both models read the same short set of passages. Our question is deliberately narrower than "Which model is more knowledgeable?" We ask which model produces more claims supported by this particular evidence, and which leaves more claims that the evidence cannot verify.

We use eight explanatory questions from the ALCE-ELI5 collection. Each model answers every question once, without web access or retrieval during generation. We then use one common judge and inspect a sample of its decisions by hand. The result surprised us: the model assigned to the weaker tier, Qwen, receives more supported labels than Sol. We do not take this as a general ranking of the models. The eight questions, their passages, and our judge define the result.

One reason to be careful is time. Evidence-grounded evaluation is about agreement with a fixed document collection. A document can be incomplete or old. An answer that is correct now may be U against that collection; a claim that repeats an old source may be S without describing the present. We return to this issue in Section 6.

## 2 Background

ELI5 is a long-form question answering dataset (Fan et al., 2019). ALCE adds a benchmark for answers with citations and supplies retrieved evidence for ELI5 and other datasets (Gao et al., 2023). Our project borrows its questions and passages, but it does not reproduce ALCE's retrieval system or citation metrics. We give the two generators the same preselected passages and ask them not to write citation markers.

FActScore motivates the idea of breaking a paragraph into smaller factual statements before evaluating support (Min et al., 2023). We adapt that idea to three labels. S means the evidence supports the *full* statement; C requires a direct conflict; U means neither can be established. In particular, U is not a synonym for a hallucination or a false statement. Earlier work on ELI5 also notes that fluent long answers can be poorly grounded in retrieved documents (Krishna et al., 2021).

## 3 Experimental Setup

### 3.1 Questions and evidence

Before generating new answers, we froze eight ALCE-ELI5 questions: 611, 750, 777, 909, 512, 18, 627, and 363. We skipped three pilot questions, used seed 546, and kept the first eight remaining questions for which at least one ALCE reference claim was covered by the top five oracle-ranked passages. This rule used ALCE annotations, not either model's answer. Both generators saw the same question, five passages, and instruction. The judge later saw those passages plus the ALCE reference answer and claims, which were not shown to the generators.

### 3.2 Generation and judging

Qwen was called through the `qwen-flash` service alias with thinking disabled, temperature 0, seed 546, and a 400-token output cap. Sol was called as `gpt-5.6-sol` with low reasoning effort. The Codex interface did not expose a directly comparable output cap, so both models instead received the same request for roughly 100-150 words. We saved requests, answers, returned model IDs, usage, and failures. There was one planned answer per model per question; we did not choose among multiple candidate answers.

We anonymized and shuffled the 16 saved answers. The single `gpt-6.1-sol` judge, at medium reasoning effort, first split each answer into independently checkable claims without seeing evidence. It then assigned S, C, or U with the frozen dossier. For S and C it had to give a document ID and an exact quotation. The program checked the output structure and whether quotations occurred in the supplied documents. That check cannot determine whether the quotation *really supports* the claim, which is why we added human review.

### 3.3 Measures and human review

Our main measures are S, C, and U counts and rates over extracted claims. We also report claims and words per answer so that a high S rate cannot hide a very short answer. We compare models question by question. We planned in advance to make S and U the main analysis if C was rare, while still reporting C separately.

For human checking, we sampled `ceil(20%)` of the claims from each anonymous answer using seed 546, without using automatic labels for selection. This gave 65 claims: 33 from Qwen and 32 from Sol. Four group members reviewed their assigned topics. They saw only the five generation passages and could choose S, C, U, or abstain. This differs from the automatic judge's larger dossier, so an automatic S or C supported *only* by the judge-only ALCE reference is reported separately in the comparison.

## 4 Results

| Measure | Qwen `qwen-flash` | Sol `gpt-5.6-sol` |
|---|---:|---:|
| Answers scored | 8 / 8 | 8 / 8 |
| Claims | 143 | 141 |
| Mean words per answer | 127.4 | 131.6 |
| S claims | 52 (36.4%) | 36 (25.5%) |
| Mean S per answer | 6.5 | 4.5 |
| U claims | 91 (63.6%) | 104 (73.8%) |
| C claims | 0 | 1 |

Table 1: Main results from the `gpt-6.1-sol` automatic judge. Rates use each model's extracted-claim count as denominator.

Qwen has 16 more S claims and an S rate 10.83 percentage points higher than Sol. Sol has 13 more U claims. Both models produced similar numbers of claims and words, so the difference is not simply that Qwen said much less. Qwen has the higher S rate on six of the eight paired questions; Sol is higher on questions 18 and 909. The average paired difference in S rate, Sol minus Qwen, is -11.63 percentage points. With eight questions and one generation per condition, we treat this as descriptive evidence, not a population estimate or significance result.

| Question ID | Qwen S / N | Sol S / N |
|---|---:|---:|
| 611 | 8 / 26 | 2 / 18 |
| 750 | 13 / 17 | 8 / 16 |
| 777 | 6 / 13 | 4 / 11 |
| 909 | 8 / 16 | 10 / 18 |
| 512 | 2 / 12 | 0 / 14 |
| 18 | 6 / 26 | 8 / 25 |
| 627 | 4 / 18 | 2 / 21 |
| 363 | 5 / 15 | 2 / 18 |

Table 2: Supported claims by paired question, using the automatic labels. The complete S/C/U breakdown is in the saved evaluation report.

Only one of 284 claims was marked C (0.35%), below our predefined threshold for a quantitative C comparison. We therefore do not compute a model difference in C rate or call U claims errors. The many U labels are the more interesting signal: the short passages leave a large part of both answers unverifiable. On question 512, for example, Qwen's supported statements include definitions of oscillating and rotating lights, while several of Sol's more detailed proposed physical mechanisms are U because the supplied text does not establish them. This case also warns that S is not the same thing as answering the central question well.

## 5 Human Check of the Judge

All 65 assigned reviews were submitted. One sampled automatic S cited only the judge-only ALCE reference, and one reviewer abstained. Among the remaining 63 comparable decisions, 49 matched the automatic label (77.8%) and 14 differed. Agreement was 24/33 (72.7%) on Qwen claims and 25/30 (83.3%) on Sol claims. The human labels in this comparable sample also gave Qwen more S claims, 15/33 versus 8/30 for Sol, although this small sample is not a second full evaluation.

The 14 differences comprise four automatic S / human U, eight automatic U / human S, and two automatic U / human C. Some disagreements turn on a single strong word. For example, on question 611, a human reviewer accepted a claim that subscription delivery was *primarily* how Dollar Shave Club profited; the automatic judge marked it U because the passage describes monthly shipments but not the main source of profit. On question 18, a human reviewer accepted that Napoleon's conquests *inspired* Italian nationalism, while the judge treated the source's *may have precipitated* as weaker than the claim. We also found two human C labels in the 4K question whose cited sentence says a 1080p screen can display 4K video; that sentence does not directly refute claims about downsampling or lost detail. We therefore report raw disagreement rather than declaring every disagreement an automatic error.

No automatic C was sampled, so we learned little about the judge's ability to identify contradictions. The review interface did not collect independent annotations of missing or duplicate claim splits. Human reviewers were not a perfect gold standard either: each item had one reviewer, and one teammate had helped run the automatic experiment. These points matter when interpreting 77.8% agreement.

## 6 Discussion

### 6.1 Why might Qwen look better here?

We had put Sol in the stronger tier before seeing outputs, so the direction of Table 1 was unexpected. Our qualitative reading suggests a possible explanation: Qwen sometimes stays close to the language of the supplied passages, whereas Sol sometimes tries to give a fuller explanation using background knowledge. The light example above fits this story: definitions in the passages can earn S even when they only partly address the question, while a plausible but undocumented mechanism earns U. This is a hypothesis about answer style, not a measured causal result. We did not quantify extractiveness, answer relevance, or how often either model used outside knowledge.

Another possibility is that the two models react differently to the same 100-150 word instruction or to the available evidence. The service alias `qwen-flash` and the Codex model IDs do not identify immutable server snapshots, and Sol's output length could not be capped in the same way. We cannot separate these factors with one run per question. A follow-up could code each claim as a close paraphrase, a synthesis across passages, or a new mechanism, and ask a second judge or human adjudicators to check the disputed cases.

### 6.2 Old evidence and present-day truth

Question 777 is about a VPN making an internet connection faster. One frozen passage names Skype and Spotify as examples of peer-networking activity slowed by an ISP. Spotify's engineering accounts from 2016 and 2020 describe music delivery through CDNs (Spotify Engineering, 2016; 2020). Those later accounts do not disprove the user's older ISP experience, and they do not give us a full audit of every present-day Spotify client. They do show why we should not repeat a time-sensitive passage as an unqualified description of current technology.

Uber is a separate illustration, not one of our eight scored questions. A present-day statement that Uber is an unprofitable company would conflict with its 2025 annual filing, which reports positive income from operations (Uber Technologies, 2026). The point is not to rescore our answers using web pages after the fact. It is that a frozen benchmark and a current-fact question answer different things. In future work we would attach source dates, distinguish claims about the past from claims about now, and perform a separate current-source audit. Without that step, S means "supported by this dossier," not "true in 2026."

## 7 Conclusion

In this fixed eight-question comparison, Qwen produced more claims supported by the frozen evidence than Sol, despite our prior model-tier assignment. Both models also produced many claims that the evidence could not verify, and the human review found a meaningful number of judge disagreements. The practical lesson for us is to keep three questions separate: Is an answer useful, is it supported by the supplied sources, and is it true at the time of use? Our experiment measured the second question most directly. The other two need more current evidence and more human analysis than this project could provide.

## Limitations

This is a course-scale exploratory study, not a benchmark of general model quality. Eight selected questions, one answer per model, no repeated seeds, and one automatic judge limit generalization. The judge belongs to the GPT family, like Sol, and sees ALCE reference material the generators and human reviewers did not see. Six S/C decisions in the full automatic set rely only on that reference; one was sampled and excluded from human-judge agreement. The S/C quote check verifies string occurrence, not semantic entailment. Human labels cover only about 23% of claims per model, have one reviewer per item, and do not assess missed or redundant splits. We did not measure answer relevance or update the frozen evidence for current facts. The sole automatic C was not in the human sample. For these reasons, neither U nor the human-judge disagreement rate is an estimate of real-world error.

## Reproducibility

The frozen inputs and common prompt are in `compare/inputs/` and `compare/prompts/`. Saved generation is in `compare/outputs/a6-formal-20261026-v2/`; the automatic claims and paired summaries are in `compare/evaluations/a6-formal-20261026-v1/`. Human submissions are in `review/submissions/`, and the comparison is in `reports/a6-formal-20261026/human_comparison.json`. The input manifest, requests, response files, stage logs, and source hashes are retained. No new model calls are needed to recompute the tables in this report.

## References

- Fan, Angela, Yacine Jernite, Ethan Perez, David Grangier, Jason Weston, and Michael Auli. 2019. ELI5: Long Form Question Answering. *Proceedings of ACL*. https://aclanthology.org/P19-1346/
- Gao, Tianyu, Howard Yen, Jiatong Yu, and Danqi Chen. 2023. Enabling Large Language Models to Generate Text with Citations. *Proceedings of EMNLP*. https://aclanthology.org/2023.emnlp-main.398/
- Krishna, Kalpesh, Aurko Roy, and Mohit Iyyer. 2021. Hurdles to Progress in Long-form Question Answering. *Proceedings of NAACL*. https://aclanthology.org/2021.naacl-main.393/
- Min, Sewon, Kalpesh Krishna, Xinxi Lyu, Mike Lewis, Wen-tau Yih, Pang Wei Koh, Mohit Iyyer, Luke Zettlemoyer, and Hannaneh Hajishirzi. 2023. FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation. *Proceedings of EMNLP*. https://aclanthology.org/2023.emnlp-main.741/
- Spotify Engineering. 2016. SDN Internet Router - Part 1. https://engineering.atspotify.com/2016/01/sdn-internet-router-part-1
- Spotify Engineering. 2020. How Spotify Aligned CDN Services for a Lightning Fast Streaming Experience. https://engineering.atspotify.com/2020/02/how-spotify-aligned-cdn-services-for-a-lightning-fast-streaming-experience
- Uber Technologies, Inc. 2026. Annual Report on Form 10-K for the year ended December 31, 2025. https://www.sec.gov/Archives/edgar/data/1543151/000154315126000015/uber-20251231.htm
