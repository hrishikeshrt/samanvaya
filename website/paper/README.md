# Samanvaya tagset paper

`samanvaya-tagset.tex` is the main source. Authors, affiliations and URLs are in `metadata.tex`, and references are in `references.bib`.

## Building

```sh
python3 build_paper.py      # or `make paper` from website/
```

This regenerates `inventory.tex` from `consolidated.tex`, runs XeLaTeX, BibTeX and XeLaTeX twice, fails on missing glyphs, overfull boxes or undefined references, and writes `samanvaya-tagset-source.zip`. It needs XeLaTeX and BibTeX (tested with TeX Live 2025) and `pdfinfo` from Poppler.

To compile by hand:

```sh
xelatex samanvaya-tagset.tex
bibtex samanvaya-tagset
xelatex samanvaya-tagset.tex
xelatex samanvaya-tagset.tex
```

The bibliography style is set by `\bibliographystyle{abbrv}` near the end of the main file. For a custom `.bst`, add it to the source ZIP as well.

## Tag counts

All counts in the paper come from macros in `inventory.tex`, which `inventory.py` generates from `consolidated.tex`, the consolidated tag reference. Do not edit `inventory.tex` by hand. The file also records the SHA-256 of the `consolidated.tex` it was generated from.

## Examples

`example-commands.tex` copies `\defineexample` and `\showexample` from the book (`book/preamble/commands.tex`), along with compact versions of `\depexsan` and `\morphexsan` that keep the book's eight arguments. `examples.tex` defines three examples:

- `vartamana_san_ex1`: present tense in Sanskrit (morphology);
- `karta_san_ex1`: *kartā* and *karma* in Sanskrit, with the graph in `figures/`;
- `karta_multilingual`: the same sentence in Hindi, Marathi, Bengali, Kannada and Malayalam (`karta_*_ex1` in the book), shown as a table since all five share the Sanskrit graph.

## Fonts

`languages.tex` loads every font by file name, so the build does not depend on installed system fonts. `fonts/` contains Noto Serif Devanagari, Bengali, Kannada and Malayalam for the six languages, and Noto Serif for ISO 15919 transliteration. Their notices are in `fonts/FONT-NOTICES.txt` and the license in `fonts/OFL.txt` (SIL OFL 1.1). Latin text uses the XeLaTeX default, Latin Modern. Bold Indic text is synthesized by fontspec.

## arXiv

Upload the source ZIP and select XeLaTeX with TeX Live 2025 (see https://info.arxiv.org/help/faq/texlive.html). The ZIP contains the TeX sources, the generated `.bbl`, the figure and the fonts. Choose the article license at submission time.
