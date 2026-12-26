# OromoNLP: Developing an Open-Source Natural Language Processing Toolkit and Digital Language Resources for Afaan Oromo

**Tulu Wario Kimo** · December 2026 · https://github.com/tuluwkimo-cmd/oromonlp

## 1. Abstract
Afaan Oromo is written in the Latin-based Qubee script, in which vowel length and consonant doubling distinguish words and mark grammar. We present OromoNLP, a dependency-free toolkit with a traceable corpus of 1,772 Wikipedia articles (601,675 words), a browser demonstration, a practice quiz and a translation checklist. We study how to detect length mistakes. On 5,998 synthetic errors in held-out articles, comparing length variants by their neighbouring words detected 76.9% of errors with a 4.6% false-alarm rate, against 64.4% and 5.6% for a rule based on word counts. For errors that produce another real word, detection rose from 32.6% to 78.2%. The gain held on news text that the model had never seen.

## 2. Introduction
Many languages have fewer public digital resources than major world languages. Writers of Afaan Oromo meet tools built for English, which may treat the apostrophe (hudhaa) as punctuation and know nothing about long and doubled letters. OromoNLP offers small, inspectable tools and measures what they can and cannot do.

## 3. Problem statement
Two words can differ only in length: *lafa* (earth) and *laafaa* (soft). A writer who shortens or lengthens a letter may produce a non-word, or a different real word that a dictionary accepts. How can a light tool point out both without flagging correct words?

## 4. Motivation
Afaan Oromo is the author's home language. While tutoring younger students in Warkim STEAM Squad, the author saw confusion between long and short vowels and between single and doubled consonants. The author has also met translation tools that handle Afaan Oromo badly.

## 5. Related work
This is not the first work on Afaan Oromo language technology.
- **Spelling:** Olani (2013) built a dictionary and morphology based checker. Kumera, Meshesha and Tesema (2020) and Dawit (2022) used n-gram context for real-word errors; Dawit reports 85% accuracy with 1,500 words for learning and testing.
- **Why length matters:** in multilingual speech recognition, Abdullah et al. (2026) found vowel length to be the main source of Oromo errors.
- **Translation:** Nigatu et al. (2026) found Afan Oromo translation training data dominated by political and religious text, while benchmarks focus on news, health and sports. Sewunetie et al. (2024) documented gender bias in translation into Afaan Oromoo.
- **Morphology and grammar:** Tesfaye (2011) described a rule-based grammar checker; HornMorpho (Gasser, 2011) analyses Oromo morphology.
- **Benchmarks and models:** MasakhaNEWS (Adelani et al., 2023), AfriSenti (Muhammad et al., 2023), AfriBERTa (Ogueji et al., 2021), AfroLID (Adebara et al., 2022) and NLLB (NLLB Team, 2022) all include Oromo.
- **Software:** community packages such as `afaanoromo-tokenizer` and `qubee-nlp` are on PyPI.

The contribution here is narrow: a reproducible, openly licensed evaluation of length errors, a light method restricted to them, and tools built on it. We did not run the earlier spell checkers, so we make no claim to beat them.

## 6. Research objectives
1. Build tested normalization and tokenization that respect Qubee orthography.
2. Assemble a traceable, openly licensed corpus.
3. Measure how common length-only word pairs are.
4. Test whether limiting suggestions to length variants reduces false alarms.
5. Test how much the neighbouring words add to word counts.
6. Report baselines for topic classification and language identification.

## 7. System architecture
A Python library (preprocessing, tokenization, analytics, spelling, context, practice, translation checks, language identification, dataset, evaluation), experiment scripts that write JSON results, and a static web application that runs the library in the browser with Pyodide. No server receives the user's text. See `docs/architecture.md`.

## 8. Data collection methodology
Articles were fetched on 2026-12-26 from Afaan Oromo Wikipedia through the official API. Markup was removed, e-mail addresses and mobile numbers were masked, and pages that were very short (519), failed a language filter (116) or duplicated another (22) were excluded.

## 9. Dataset description
1,772 articles, 601,675 words, 81,101 distinct words, median 120 words per article, CC BY-SA 4.0. Each record holds title, URL, revision, licence and collection date. The text has not been reviewed by speakers.

## 10. Text preprocessing methodology
Eight documented rules (N1 to N8) cover Unicode composition, invisible characters, apostrophe look-alikes and whitespace. Hudhaa, punctuation and spelling are preserved. Possibly malformed text is reported, not changed.

## 11. Tokenization methodology
A rule-based tokenizer keeps internal apostrophes and hyphens inside words and handles titles, initials, decimals and ordinals. In the corpus 30,699 running words (5.1%) contain hudhaa, and a generic `\w+` pattern splits each of them. These are frequencies, not accuracy scores.

## 12. Methods and experiments
**Word-count rule.** Words are grouped by a skeleton that collapses repeated letters (*laafaa* becomes *lafa*). A word seen at most five times is flagged when a group member is attested at least twice and at least as often.

**Context rule.** Each form in the group is scored with a bigram model with Dirichlet smoothing: log P(form | previous word) + log P(next word | form). A different form is suggested when it beats the written one by more than a margin.

**Splits and fairness.** Word counts and bigrams come from 1,378 training articles. The smoothing strength and margin were chosen on 212 development articles, requiring no more false alarms than the word-count rule. 182 test articles were used for reporting. One vowel or consonant per word was artificially shortened or lengthened. Three systems are reported: word counts, context, and both together. After a first run, the settings grid was widened and the main system was defined as the best one adding no development false alarms; all three systems are shown so that this choice can be judged.

**Other experiments.** An edit-distance baseline for the word-count rule; topic classification on MasakhaNEWS Oromo (1,128 training, 162 development, 325 test articles, no text or URL shared); language identification among Afaan Oromo, Somali, Amharic and English from Wikipedia paragraphs, split by article.

## 13. Evaluation metrics
Detection rate, false-alarm rate on unchanged words, F1 on the balanced set, share of errors where the first suggestion is the original word, and a 95% bootstrap interval resampling whole articles. For classification: accuracy, macro precision, recall and F1, and confusion matrices.

## 14. Experimental results

### Length errors (5,998 test cases)
| System | Detected | False alarms | Right word suggested | Real-word errors detected |
|---|---|---|---|---|
| Word counts | 64.4% | 5.6% | 54.4% | 32.6% |
| Context (main system) | 76.9% | 4.6% | 69.7% | 78.2% |
| Both | 77.8% | 6.4% | 69.1% | 70.2% |

Context against word counts: detection +10.9 to +14.1 points and false alarms -1.6 to -0.3 points (95% intervals). 35.9% of the errors formed another attested word.

### By kind of error (share detected)
| Error | Cases | Word counts | Context |
|---|---|---|---|
| Final vowel wrongly lengthened | 645 | 16.6% | 72.9% |
| Final vowel wrongly shortened | 787 | 42.3% | 64.7% |
| Vowel inside word lengthened | 1,249 | 77.0% | 83.0% |
| Vowel inside word shortened | 1,025 | 65.3% | 72.6% |
| Consonant inside word doubled | 1,395 | 80.6% | 80.2% |
| Double consonant made single | 680 | 71.5% | 84.1% |

### Checks on the result
| Check | Word counts | Context |
|---|---|---|
| Without 183 cases from sentences also in training | 64.2%, 5.6% false | 76.4%, 4.6% false |
| News text (MasakhaNEWS), model from Wikipedia | 63.9%, 6.5% false | 71.6%, 4.8% false |
| Compact model used in the browser | | 76.1%, 4.7% false |

With 10% of the training text the context rule detected 59.4% of errors; with all of it, 76.9%.

### Word-count rule against edit distance (3,998 errors)
| System | Detected | False alarms | F1 |
|---|---|---|---|
| Length variants only | 63.9% | 5.4% | 0.755 |
| All words one edit away | 64.4% | 12.4% | 0.728 |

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
Restricting candidates to length variants halves false alarms compared with edit distance. Reading one word on each side then adds most where word counts are blind. A wrongly lengthened final vowel usually gives a real form of the same word, because final length marks grammar, so only the neighbours can show that it is wrong. This matches the word-count rule catching 16.6% of such errors and the context rule 72.9%. The explanation is consistent with the figures but was not checked by a linguist.

For topics, character features beat word features, plausibly because one Oromo stem takes many suffixes; this was not tested separately.

## 16. Tools built on the method
- **Spelling helper:** highlights suggestions with the other forms and their counts, and never rewrites text.
- **Practice quiz:** real sentences with one length-contrast word removed. Sentences containing doubtful words are excluded, and pairs a reviewer marks wrong are dropped.
- **Translation checklist:** reports missing or added numbers, untranslated English words, repeated wording, unusual length, a wrong language and length mistakes. It cannot judge meaning and has not been evaluated on real translations.

## 17. Limitations
Spelling errors are synthetic, not collected from writers. The context model sees one word on each side. The corpus is one unreviewed encyclopedic source and contains mistakes, which also enter the word lists. Speaker review, tokenizer accuracy and the usefulness of the quiz for students have not been measured. Topic data is small and imbalanced. Language identification covers four languages.

## 18. Ethical considerations
Only openly licensed text is used, with attribution. Personal contact details were masked. MasakhaNEWS is used for non-commercial research and is not redistributed. The tools suggest and never rewrite, because frequency is not a standard of correct Afaan Oromo. No claim is made that the system understands the language. Users can report wrong results through GitHub issues.

## 19. Future research
Review by fluent speakers and a gold tokenization set; collecting real learner errors and bad translations with consent; a classroom trial of the quiz; longer-range context models; morphology and lemmatization; part-of-speech tagging; named entity recognition.

## 20. Conclusion
For Afaan Oromo length errors, comparing only length variants in their context found more mistakes with fewer false alarms than counting words. The code, data and scripts are open so that others can check and extend the result.

## 21. References
1. Abdullah, B. M. et al. (2026). Ethio-ASR: Joint Multilingual Speech Recognition and Language Identification for Ethiopian Languages. arXiv:2603.23654.
2. Adelani, D. I. et al. (2023). MasakhaNEWS: News Topic Classification for African Languages. arXiv:2304.09972.
3. Adebara, I. et al. (2022). AfroLID: A Neural Language Identification Tool for African Languages. EMNLP 2022.
4. Dawit, H. (2022). Context Based Afaan Oromo Language Spell Checker for Handheld Device. MSc thesis, St. Mary's University.
5. Gasser, M. (2011). HornMorpho: a system for morphological processing of Amharic, Oromo, and Tigrinya. Conference on Human Language Technology for Development, Alexandria.
6. Kumera, T., Meshesha, M. and Tesema, W. (2020). A Context Sensitive Text Writing Correction and Error Detection for Afaan Oromoo Words. Gadaa Journal 3(1), 70–85.
7. Muhammad, S. H. et al. (2023). AfriSenti: A Twitter Sentiment Analysis Benchmark for African Languages. EMNLP 2023.
8. Nigatu, H. H. et al. (2026). Evaluating Machine Translation Datasets for Low-Web Data Languages: A Gendered Lens. Findings of ACL 2026, 6632–6655.
9. NLLB Team (2022). No Language Left Behind: Scaling Human-Centered Machine Translation. arXiv:2207.04672.
10. Ogueji, K., Zhu, Y. and Lin, J. (2021). Small Data? No Problem! Exploring the Viability of Pretrained Multilingual Language Models for Low-resourced Languages. Workshop on Multilingual Representation Learning.
11. Olani, G. (2013). Design and Implementation of Afaan Oromo Spell Checker. Thesis, Addis Ababa University.
12. Sewunetie, W. T. et al. (2024). Gender Bias Evaluation in Machine Translation for Amharic, Tigrinya, and Afaan Oromoo. Workshop on Gender-Inclusive Translation Technologies, 1–11.
13. Tesfaye, D. (2011). A rule-based Afan Oromo Grammar Checker. International Journal of Advanced Computer Science and Applications 2(8).
