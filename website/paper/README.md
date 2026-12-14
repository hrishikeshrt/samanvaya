# Samanvaya tagset paper

`samanvaya-tagset.tex` is the main source. `metadata.tex` contains the canonical website URL, the current eight-author list, and numbered affiliations. Hrishikesh Terdalkar is third; Shubhangi Agarwal and Srinidhi Balasubramanian are included at IIT Kanpur. The PDF author metadata uses the same names and order. This draft describes the tagset and its reference artifact without inventing evaluation results.

Compile from this directory:

```sh
xelatex -interaction=nonstopmode -halt-on-error samanvaya-tagset.tex
bibtex samanvaya-tagset
xelatex -interaction=nonstopmode -halt-on-error samanvaya-tagset.tex
xelatex -interaction=nonstopmode -halt-on-error samanvaya-tagset.tex
```

Or build, check the PDF and warnings, and package the submission sources:

```sh
python3 build_paper.py
```

Requires BibTeX, XeLaTeX (tested with TeX Live 2025) and Poppler's `pdfinfo`. The paper has no fixed page limit and contains a Sanskrit dependency example and a Sanskrit morphology example; its font setup supports Sanskrit, Hindi, Marathi, Bengali, Kannada and Malayalam. It links to https://samanvaya-tagset.github.io/ and its stable `/tutorial/` entry.

## Fonts and portability

The book's `preamble/languages.tex` uses Vesper Libre / Sanskrit 2003 / Noto Serif Devanagari for the Devanagari languages, Kalpurush (with Noto Serif Bengali as an explicit alternative), Noto Serif Kannada, and Noto Serif Malayalam. This paper uses the Noto Serif alternatives consistently across four scripts, covering all six languages.

Five original, unmodified font files (four Indic faces and an ISO transliteration face) are included under `fonts/`, together with embedded copyright/license notices and SIL OFL 1.1 text available from the installed TeX Live Noto package. All font loading uses filenames and relative paths; it does not depend on macOS font-name discovery or the original book checkout. Latin text uses TeX Gyre Pagella files shipped by TeX Live. Bold Indic spans use fontspec's synthetic emboldening of the bundled regular faces.

arXiv currently supports XeLaTeX and recommends filename-based font loading. Select the **xelatex** processor and **TeX Live 2025**. Its policy and filename guidance are documented at https://info.arxiv.org/help/faq/texlive.html#notes-concerning-the-use-of-xelatex . The source ZIP includes the TeX sources, the example diagram, and the licensed font assets; no workbooks, editorial audit files, cache files or local paths are needed. References are in `references.bib`. Change `\bibliographystyle{abbrv}` in the main TeX file to choose another standard BibTeX style, such as `plain` or `unsrt`, then rebuild. The builder runs XeLaTeX, BibTeX, and two further XeLaTeX passes. The source ZIP includes the `.bib` and generated `.bbl` files; include the `.bst` file too if choosing a custom style. The archive is prepared for review, not submitted automatically.

The original font notices are preserved in `fonts/FONT-NOTICES.txt`, and the redistribution terms in `fonts/OFL.txt` apply to the font assets. Select an appropriate article license when submitting; the article's license has not been assigned by this build.

## Scope

The paper is about the grammatical tagset: annotation units, dependency relations, morphology and pragmatics, and cross-language interpretation. The website appears only as an availability link. Workbook processing, website implementation, and editorial audit details belong in the project documentation, not the paper.

## Book text, examples, and counts

The attributed quotation comes verbatim from `book/frontmatter/preface.tex`; the discussion also draws on `book/chapters/introduction.tex`. `example-commands.tex` copies the book's `defineexample` and `showexample` lookup commands and provides compact renderers with the book's eight-argument `depexsan` and `morphexsan` interfaces. `examples.tex` defines exactly two examples. The dependency definition and diagram come from the book; the present-tense morphology example is consistent with the book's morphology macro illustration and the current tagset materials.

`make paper` now reads `consolidated.tex` through `inventory.py` before compiling. It generates `inventory.tex`, which the manuscript loads with `\input{inventory}`. The generated file records the handout's SHA-256 and counts sentence meaning (8), sentence structure (3), voice (3), token types (5), dependency relations (64, plus punctuation separately), TAM values (26) and other morphology/pragmatics values (46). TAM is part of morphology, giving 72 morphological values in total; stems and token types are excluded from that total.

The paper explains the sentence-level/word-level organization and names all five token types. Earlier workbook-derived counts (69 illustrated relation labels and 79 morphology-catalogue entries including lexical entries) use a different inventory and counting basis; they are no longer used as consolidated inventory statistics. The paper's source ZIP contains the generated `inventory.tex`; it does not require compiling or including the complete, separately typeset handout. The two grammatical examples remain defined in `examples.tex` and displayed with `\showexample`.

## Editorial review before submission

The paper is a description of the tagging scheme and its consolidated inventory. It does not establish tagging reliability, cross-language transfer, parser performance, or equivalence to another framework.

Outstanding decisions:

- Specify whether sentence-meaning labels such as declarative, negative, and conditional may co-occur or require precedence.
- Specify how foreign items and compound predicates interact with nominal, non-finite, and finite token types. Origin, composition, and grammatical function are different axes.
- Adjudicate differences between the consolidated inventory and the broader examples, including सामान्य / Simple Perfective and the examples labelled Simple. Do not treat an automated match as linguistic adjudication.
- Add a compact aligned analysis across languages if the paper is to substantiate its cross-language design independently of the book; the two worked examples currently included are Sanskrit, as requested.
- Finalize affiliations, release/version identification, the public resource licence, and the live website URL before submission.

The related-work section cites the Pāṇinian computational tradition, LTRC AnnCorra, the Hindi/Urdu treebank, and Universal Dependencies. These references provide context; no formal conversion or comparative evaluation is claimed.

TAM is a subgroup of morphology, not a separate tagset. Tense, Aspect and Mood remain selectable morphology categories and can be compared with its other categories. The source handout's older section headings do not imply a separate TAM layer in the website or paper.
