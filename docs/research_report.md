# OromoNLP: Developing an Open-Source Natural Language Processing Toolkit and Digital Language Resources for Afaan Oromo

**Tulu Wario Kimo** · December 2026 · https://github.com/tuluwkimo-cmd/oromonlp

## 1. Abstract
Afaan Oromo is written in the Latin-based Qubee script, in which vowel length and consonant doubling distinguish words. We present OromoNLP, a dependency-free toolkit for normalization, tokenization, text analysis and language identification, with a documented corpus of 1,772 Wikipedia articles (601,675 words). We study one narrow question: can restricting spelling suggestions to words that differ only in letter length reduce false alarms? On 3,998 synthetic errors in held-out articles, this length-contrast method detected 63.9% of errors with a 5.4% false-alarm rate, against 64.4% and 12.4% for an edit-distance baseline. We also find that 30.2% of the injected errors form another attested word, so word lists alone cannot solve the problem.

## 2. Introduction
Many languages have fewer public digital resources than major world languages. Writers of Afaan Oromo meet tools built for English, which may treat the apostrophe (hudhaa) as punctuation and have no knowledge of long and doubled letters. OromoNLP offers small, inspectable tools and reports what they can and cannot do.

## 3. Problem statement
Two words can differ only in length: *lafa* (earth) and *laafaa* (soft). A writer who shortens or lengthens a letter may write another word or a non-word. The task is to point out likely length mistakes without flagging correct words.

## 4. Motivation
Afaan Oromo is the author's home language. While tutoring younger students in Warkim STEAM Squad, the author saw confusion between long and short vowels and between single and doubled consonants. The author has also met translation tools that handle Afaan Oromo badly.

## 5. Related work
This is not the first work on Afaan Oromo language technology.
- **Spelling:** Olani (2013) built a dictionary and morphology based spell checker. Kumera, Meshesha and Tesema (2020) used 2-gram statistics for context-sensitive correction.
- **Grammar and morphology:** Tesfaye (2011) described a rule-based grammar checker. HornMorpho (Gasser, 2011) analyses Amharic, Oromo and Tigrinya morphology.
- **Data and benchmarks:** MasakhaNEWS (Adelani et al., 2023) includes Oromo topic classification; AfriSenti (Muhammad et al., 2023) includes Oromo in sentiment analysis.
- **Models:** AfriBERTa (Ogueji et al., 2021), AfroLID (Adebara et al., 2022) and NLLB (NLLB Team, 2022) cover Oromo.
- **Software:** community packages such as `afaanoromo-tokenizer` and `qubee-nlp` are on PyPI.

The contribution here is narrow: a reproducible measurement of the length-contrast problem, a method restricted to it, and an open demonstration whose figures come from scripts. We did not run the earlier spell checkers, so we make no claim to beat them.

## 6. Research objectives
1. Build tested normalization and tokenization that respect Qubee orthography.
2. Assemble a traceable, openly licensed corpus.
3. Measure how common length-only word pairs are.
4. Compare length-contrast suggestion with edit distance.
5. Report baselines for topic classification and language identification.

## 7. System architecture
A Python library (preprocessing, tokenization, analytics, spelling, language identification, dataset, evaluation), experiment scripts that write JSON results, and a static web demo that runs the library in the browser with Pyodide. See `docs/architecture.md`.

## 8. Data collection methodology
Articles were fetched on 2026-12-26 from Afaan Oromo Wikipedia through the official API. Markup was removed, e-mail addresses and mobile numbers were masked, and pages that were very short (519), failed a language filter (116) or duplicated another (22) were excluded.

## 9. Dataset description
1,772 articles, 601,675 words, 81,101 distinct words, median 120 words per article, CC BY-SA 4.0. Each record holds title, URL, revision, licence and collection date. The text has not been reviewed by speakers.

## 10. Text preprocessing methodology
Eight documented rules (N1 to N8) cover Unicode composition, invisible characters, apostrophe look-alikes and whitespace. Hudhaa, punctuation and spelling are preserved. Possibly malformed text is reported, not changed.

## 11. Tokenization methodology
A rule-based tokenizer keeps internal apostrophes and hyphens inside words and handles titles, initials, decimals and ordinals. In the corpus 30,699 running words (5.1%) contain hudhaa, and a generic `\w+` pattern splits each of them. 16.3% of whitespace-separated chunks carry attached punctuation. These are frequencies, not accuracy scores.

## 12. Machine-learning experiments
**Length contrast.** Words are grouped by a skeleton that collapses repeated letters. A word seen at most five times is flagged when a group member is attested at least twice and at least as often. The baseline applies the same rule to all words one edit away. The word list comes from 1,378 training articles; thresholds were chosen on 212 development articles; 182 test articles were used for reporting. One vowel or consonant was artificially shortened or lengthened per test word.

**Topic classification.** MasakhaNEWS Oromo files as downloaded: 1,128 training, 162 development and 325 test articles in five topics. No text or URL appears in two splits. Models: majority class, Naive Bayes, logistic regression (word or character TF-IDF) and a linear SVM. Settings were chosen on the development set.

**Language identification.** Paragraphs from Wikipedia in Afaan Oromo, Somali, Amharic and English, split by article. A character 1 to 4-gram Naive Bayes model is compared with logistic regression on snippets of 10 to 80 characters.

## 13. Evaluation metrics
Accuracy, macro-averaged precision, recall and F1, confusion matrices, and a bootstrap 95% interval for topic accuracy. For spelling: detection rate, false-alarm rate on unchanged words, F1 on the balanced set and the share of errors where the first suggestion is the original word.

## 14. Experimental results

### Spelling (test articles, 3,998 errors)
| System | Detected | False alarms | F1 | Right word suggested |
|---|---|---|---|---|
| Length contrast | 63.9% | 5.4% | 0.755 | 52.7% |
| Edit distance 1 | 64.4% | 12.4% | 0.728 | 51.7% |

Length contrast caught 59.5% of shortened and 67.0% of lengthened letters. Among 16,451 words seen at least three times, 35.4% have a twin that differs only in length; such words make up 63.7% of running words in the test articles. This count includes grammatical endings and spelling errors, not only pairs with different meanings.

### Topic classification (325 test articles)
| Model | Accuracy | Macro F1 |
|---|---|---|
| Majority class | 30.8% | 0.094 |
| Naive Bayes, words | 86.5% | 0.796 |
| Logistic regression, word TF-IDF | 85.5% | 0.700 |
| Logistic regression, character TF-IDF | 89.8% (95% interval 86.2 to 92.9) | 0.836 |
| Linear SVM, word and character TF-IDF | 88.9% | 0.821 |

### Language identification (600 test snippets per length)
| Characters | Naive Bayes | Logistic regression |
|---|---|---|
| 10 | 94.3% | 91.3% |
| 20 | 97.0% | 95.7% |
| 40 | 97.5% | 97.3% |
| 80 | 98.5% | 98.7% |

## 15. Discussion
Limiting candidates to length variants removes many unrelated suggestions, which halves false alarms at almost the same detection rate. It cannot find other kinds of error. The high share of real-word errors supports context-aware methods as the next step, in line with earlier work on context-sensitive correction.

Character features beat word features for topics. A plausible reason is that one Oromo stem appears with many suffixes, so whole words are sparse; this was not tested separately. Entertainment was the hardest class for the best model (16 of 32 correct), often mistaken for politics or health.

## 16. Limitations
Spelling errors are synthetic; no context is used; the corpus is one unreviewed encyclopedic source; thresholds sit at the edge of the searched grid; speaker review and tokenizer accuracy are pending; topic data is small and imbalanced; language identification covers four languages.

## 17. Ethical considerations
Only openly licensed text is used, with attribution. Personal contact details were masked. MasakhaNEWS is used for non-commercial research and is not redistributed. The tool suggests and never rewrites text by itself, because dictionary frequency is not a standard of correct Afaan Oromo. No claim is made that the system understands the language. Users can report wrong results through GitHub issues.

## 18. Future research
Review by fluent speakers and a gold tokenization set; collecting real learner errors with consent; context-aware correction; morphology and lemmatization; part-of-speech tagging; named entity recognition; Oromo–English parallel data.

## 19. Conclusion
A narrow, language-specific rule reduced false alarms in Afaan Oromo length-error detection, and the experiments show where word lists stop working. The toolkit, data and scripts are open so that others can check and extend the results.

## 20. References
1. Adelani, D. I. et al. (2023). MasakhaNEWS: News Topic Classification for African Languages. arXiv:2304.09972.
2. Adebara, I. et al. (2022). AfroLID: A Neural Language Identification Tool for African Languages. EMNLP 2022.
3. Gasser, M. (2011). HornMorpho: a system for morphological processing of Amharic, Oromo, and Tigrinya. Conference on Human Language Technology for Development, Alexandria.
4. Kumera, T., Meshesha, M. and Tesema, W. (2020). A Context Sensitive Text Writing Correction and Error Detection for Afaan Oromoo Words. Gadaa Journal 3(1), 70–85.
5. Muhammad, S. H. et al. (2023). AfriSenti: A Twitter Sentiment Analysis Benchmark for African Languages. EMNLP 2023.
6. NLLB Team (2022). No Language Left Behind: Scaling Human-Centered Machine Translation. arXiv:2207.04672.
7. Ogueji, K., Zhu, Y. and Lin, J. (2021). Small Data? No Problem! Exploring the Viability of Pretrained Multilingual Language Models for Low-resourced Languages. Workshop on Multilingual Representation Learning.
8. Olani, G. (2013). Design and Implementation of Afaan Oromo Spell Checker. Thesis, Addis Ababa University.
9. Tesfaye, D. (2011). A rule-based Afan Oromo Grammar Checker. International Journal of Advanced Computer Science and Applications 2(8).
