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
| S claims | **52 (36.4%)** | 36 (25.5%) |
| Mean S per answer | **6.5** | 4.5 |
| U claims | **91 (63.6%)** | 104 (73.8%) |
| C claims | 0 | 1 |

Table 1: Main results from the `gpt-6.1-sol` judge. Percentages are out of each model's own claims. Bold marks the better value in a row: more S, fewer U. C is too rare to compare.

The main numbers are in Table 1. Qwen ends up with 52 supported claims and Sol with 36, which is 36.4% against 25.5% of each model's claims. This is not because Qwen wrote less. The two models produced almost the same number of claims (143 and 141) and about the same number of words. Most of what Sol loses in S shows up as U, where it has 13 more claims than Qwen.

The same thing happens on most questions. Qwen has the higher S rate on six of the eight, and averaged over the eight questions its S rate is about 12 points above Sol's. Sol is ahead on the other two. Appendix A gives the counts for every question and looks at a few of them more closely. With eight questions and one answer per model we did not run a significance test, so we only describe what we saw.

C barely appears: one claim out of 284, from Sol. We had agreed beforehand to compare only S and U if there were fewer than ten C claims, so we just report the count. What stands out more is how much U there is. About two thirds of each model's claims cannot be checked against five short passages. U here means the passages do not cover the claim. It does not mean the claim is wrong.

## 5 Checking the Judge Ourselves

The judge is a model too, so we checked part of its work by hand. Each of us took two questions and labeled the sampled claims from both models' answers, 65 claims in total. We used only the five passages, and we did not look at the judge's labels or at which model wrote which answer.

Two of the 65 are left out of the comparison. In one, the judge's S quoted only the ALCE reference answer, which we could not see. In the other, one of us could not decide and abstained. That leaves 63 claims.

| Claims from | Compared | Same label | κ | φ |
|---|---:|---:|---:|---:|
| Both models | 63 | 49 (77.8%) | 0.53 | 0.58 |
| Qwen | 33 | 24 (72.7%) | 0.46 | 0.51 |
| Sol | 30 | 25 (83.3%) | 0.57 | 0.64 |

Table 2: How well our labels match the judge's. κ is Cohen's kappa over the three labels. φ is the correlation between our labels and the judge's when every claim is coded as S or not S.

We gave the same label as the judge on 49 of the 63 claims. That number alone looks better than it should, because most claims are U and two people who answered U every time would already agree a lot. Cohen's κ takes this out and comes to 0.53, which is usually read as moderate agreement. If we only ask whether a claim is S or not, the correlation between our labels and the judge's is φ = 0.58. With 63 claims these numbers are rough: resampling the claims gives a 95% range for κ of about 0.3 to 0.7. Both numbers are a little higher on Sol's claims than on Qwen's, but the two subsets are too small to say the judge is really better on one model.

We also looked at whole answers. For each of the 16 answers we took the share of its sampled claims labeled S, once from the judge and once from us. The Spearman correlation between the two is 0.55. Each answer has only three to six sampled claims, so this is noisy, but the judge and we mostly agree on which answers are better supported.

The main result holds up on this sample. The judge gave S to 13 of Qwen's 33 claims and 6 of Sol's 30. By our own labels it is 15 and 8. We were a bit more generous than the judge, but by the same amount for both models, so Qwen is still ahead and the disagreements do not favor either one.

When we disagreed, we were usually the more generous side. Eight claims that the judge called U we called S, four went the other way, and twice one of us chose C where the judge said U. Many of these come down to one word in the claim, such as *primarily* or *inspired*. Appendix B goes through examples. We did not go back and settle the 14 cases, so we cannot say who was right each time.

Some things this check cannot tell us. Only one of us read each claim, so we do not know how much we would disagree with each other. The judge's single C was not in the sample, so we learned nothing about how well it finds contradictions. We only checked labels, not whether the judge split the answers into claims sensibly. And one of us had also run the automatic pipeline, although the answers were anonymized for the review.

## 6 Discussion

### 6.1 Why might Qwen look better here?

Before running the experiment, we expected Sol to perform better because we considered it the stronger model. However, Table 1 showed the opposite result. After reviewing the answers, we noticed that Qwen sometimes stayed closer to the information in the provided passages, while Sol sometimes included more detailed explanations that were not directly supported by those passages, though on question 909 it was the other way around. For example, in the light question (Appendix A), a definition taken from the passage could receive an S label even if it only partially answered the question. In contrast, an explanation that sounded reasonable but was not supported by the passage could receive a U label. We think this difference in answer style may help explain the results, although we did not measure it directly.

Another possible reason is that the models responded differently to the 100–150 word instruction or the provided evidence. We also could not guarantee that the model IDs always referred to the same server versions, and we were unable to control Sol's output length in exactly the same way. Since we only generated one answer per question, we could not determine how much these factors affected the results. For future work, we would like to examine whether claims come directly from the passages or involve additional explanations. We could also use a second judge or more human reviewers to check cases where the evaluations were unclear.

### 6.2 Old evidence and present-day truth

Question 777 asks whether a VPN can make an internet connection faster. One of the provided passages mentions Skype and Spotify as examples of peer-to-peer activity that an ISP might slow down. However, Spotify's engineering posts from 2016 and 2020 describe its use of CDNs for music delivery (Spotify Engineering, 2016; 2020). These posts do not tell us what the user's ISP was doing or how every Spotify client works today. Still, this example made us realize that information from an older passage may not accurately describe how a service works now.

We also looked at Uber as another example, although it was not one of our eight evaluated questions. Describing Uber as an unprofitable company today would conflict with its 2025 annual report, which shows positive income from operations (Uber Technologies, 2026). This example helped us see the difference between checking an answer against the original passages and checking whether the answer is still true today. In our experiment, we only evaluated support from the frozen evidence. If we were to extend this project, we would want to include a separate check using more recent sources.

## 7 Conclusion

In our eight-question experiment, Qwen produced more claims supported by the provided evidence than Sol, which was different from what we initially expected. However, both models also generated claims that could not be verified using the given passages. We also found several disagreements between the automatic judge and human reviewers, showing that claim evaluation is not always straightforward.

One important thing we learned is that a model can generate a reasonable answer without fully supporting it with the provided evidence. Our experiment mainly focused on checking this support, rather than measuring overall answer quality or whether every statement is still true today. Since we only tested eight questions, we cannot conclude that Qwen is generally better than Sol. From this project, we learned that evaluating an LLM answer is not just about checking whether it sounds correct. We also need to consider whether its claims are supported by the available evidence and how reliable the evaluation process itself is.

## Limitations

Our experiment has several limitations. First, we only evaluated eight selected questions, with one generated answer from each model for every question. We did not repeat the generations with different seeds, so our results may not represent how the models would perform across a larger dataset. We also used only one automatic judge, which belongs to the GPT family like Sol. Another concern is that the judge had access to ALCE reference material that the models and human reviewers did not see.

Our human evaluation was also limited. We reviewed about 23% of the claims from each model, with only one reviewer assigned to each claim. We did not check whether the claims were split correctly or whether any claims were missing. In addition, six S/C decisions in the full automatic evaluation depended only on the ALCE reference material. One of these was sampled and excluded from the human-judge agreement calculation. We did not evaluate answer relevance or update the original passages to check current facts, and the only automatically assigned C claim was not included in the human sample. Because of these limitations, our results should not be treated as estimates of the models' real-world error rates.

## Reproducibility

The frozen inputs and common prompt are in `compare/inputs/` and `compare/prompts/`. Saved generation is in `compare/outputs/a6-formal-20261026-v2/`; the automatic claims and paired summaries are in `compare/evaluations/a6-formal-20261026-v1/`. Human submissions are in `review/submissions/`, and the comparison is in `reports/a6-formal-20261026/human_comparison.json`. We also saved the input manifest, requests, responses, stage logs, and source hashes. The results in this report can be recalculated from these files without running the models again.

## References

- Fan, Angela, Yacine Jernite, Ethan Perez, David Grangier, Jason Weston, and Michael Auli. 2019. ELI5: Long Form Question Answering. *Proceedings of ACL*. https://aclanthology.org/P19-1346/
- Gao, Tianyu, Howard Yen, Jiatong Yu, and Danqi Chen. 2023. Enabling Large Language Models to Generate Text with Citations. *Proceedings of EMNLP*. https://aclanthology.org/2023.emnlp-main.398/
- Krishna, Kalpesh, Aurko Roy, and Mohit Iyyer. 2021. Hurdles to Progress in Long-form Question Answering. *Proceedings of NAACL*. https://aclanthology.org/2021.naacl-main.393/
- Min, Sewon, Kalpesh Krishna, Xinxi Lyu, Mike Lewis, Wen-tau Yih, Pang Wei Koh, Mohit Iyyer, Luke Zettlemoyer, and Hannaneh Hajishirzi. 2023. FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation. *Proceedings of EMNLP*. https://aclanthology.org/2023.emnlp-main.741/
- Spotify Engineering. 2016. SDN Internet Router - Part 1. https://engineering.atspotify.com/2016/01/sdn-internet-router-part-1
- Spotify Engineering. 2020. How Spotify Aligned CDN Services for a Lightning Fast Streaming Experience. https://engineering.atspotify.com/2020/02/how-spotify-aligned-cdn-services-for-a-lightning-fast-streaming-experience
- Uber Technologies, Inc. 2026. Annual Report on Form 10-K for the year ended December 31, 2025. https://www.sec.gov/Archives/edgar/data/1543151/000154315126000015/uber-20251231.htm

## Appendix A: Results by Question

| Question | Qwen S/C/U | Sol S/C/U | Qwen S rate | Sol S rate |
|---|---:|---:|---:|---:|
| 611 | 8/0/18 | 2/0/16 | **30.8%** | 11.1% |
| 750 | 13/0/4 | 8/0/8 | **76.5%** | 50.0% |
| 777 | 6/0/7 | 4/0/7 | **46.2%** | 36.4% |
| 909 | 8/0/8 | 10/0/8 | 50.0% | **55.6%** |
| 512 | 2/0/10 | 0/0/14 | **16.7%** | 0.0% |
| 18 | 6/0/20 | 8/0/17 | 23.1% | **32.0%** |
| 627 | 4/0/14 | 2/0/19 | **22.2%** | 9.5% |
| 363 | 5/0/10 | 2/1/15 | **33.3%** | 11.1% |

Table 3: Judge labels for each question. Bold marks the higher S rate.

Qwen has the higher S rate on six questions. Sol is ahead on 909 (Windows registry cleaners) and 18 (Italian unification). The gap is largest on 363, 750, and 611.

Question 512 asks why some lights appear to oscillate from a distance. Qwen's two S claims are definitions of oscillating and rotating lights, which one passage states almost word for word. They are supported, but they only partly answer the question. Sol tried to explain the physics instead, and all 14 of its claims are U because the passages do not go into that. This is the clearest case where a higher S count does not mean a better answer.

On question 909, Sol's S claims include simple statements such as that registry cleaners scan the registry, which a passage says directly. Here it is Sol that stays closer to the text, so the overall direction is not the same on every question.

The only C is on question 363, about showing 4K content on a 1080p monitor. Sol said a 4K display is needed to show a whole 4K image pixel for pixel, while one passage describes doing that on an 8K screen. This claim was not in our hand-checked sample.

## Appendix B: Where We Disagreed with the Judge

The 14 disagreements are spread over seven of the eight questions. Question 512 has none, and questions 750, 909, and 363 have three each.

Question 611 (Dollar Shave Club). One claim says such companies profit *primarily* through subscription delivery. One of us marked it S because the passages describe the monthly shipments. The judge marked it U because the passages never say this is the main source of profit.

Question 18 (Italian unification). One claim says Napoleon's conquests *inspired* nationalist movements in Italy. One of us marked it S. The passage says the conquests *may have precipitated* unification, and the judge decided that is weaker than the claim.

Question 750 (pressed pennies). Three of the four cases where the judge said S and we said U are here. They are about whether the law only forbids defacing coins with fraudulent intent, and whether pressed pennies are made as souvenirs. The judge accepted the passages as support and one of us did not.

Question 363 (4K on a 1080p monitor). One of us marked two claims about downsampling and lost detail as C. The sentence quoted for both says a 1080p screen can display 4K video. That does not really contradict the claims, so we think U, the judge's label, is the safer one here.

Looking at these, the judge is strict about single words and we were looser. We do not count either side as wrong in the main results.
