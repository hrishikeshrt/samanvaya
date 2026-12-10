# Samanvaya static reference

An independent replacement for the old Flask viewer. Everything new is in this folder. Source workbooks, the Flask application and the book remain untouched. No database, login, comments, CDN, API, or JavaScript package installation is needed.

## Build and view

Run from either `code/` or `code/website/`:

```sh
make serve       # Build everything needed for the site, then serve localhost:8000
make publish     # Build, test, and copy public files into the sibling docs/ folder
make all         # Build/test the site AND compile/check/package the tagset paper
```

`make build` generates the site plus internal JSON, normalized workbooks and LaTeX. `make check` builds and runs tests. `make paper` compiles the tagset paper and creates its source ZIP. `make setup` installs the pinned Python dependency into `.venv`; other site targets run setup automatically when needed. Graphviz's `dot` must be installed for site diagrams. The paper requires XeLaTeX and Poppler's `pdfinfo`.

`make serve PORT=8001` changes the preview port; Ctrl-C stops the server. `make publish PUBLISH_DIR=/absolute/path/to/docs` overrides the copy destination. The default is `samanvaya/samanvaya-tagset.github.io/docs`. It performs a local copy only, with no Git commit, push, or arXiv upload. Server bind address can be changed with `BIND=...`; it defaults to `127.0.0.1`.

Open http://localhost:8000. The interface follows the original tag viewer: choose a sentence-level or word-level tagset, then a category, and select one or more tags. A separate **All tags** view lists all four tagsets together, with independent search and tagset filtering; its “Add to comparison” action preserves the current comparison selection. The comparison view keeps its compact tag selectors. Comparisons stay within one tagset, with separate remembered selections for all four tagsets. Cross-category comparisons are supported within each tagset. Definitions appear above a table with languages as rows and selected tags as columns, so examples can be compared side by side. Search narrows the tag selector; the language selector narrows the table. Dependency categories follow the book chapters, and morphology categories follow the revised catalogue. Sentence tags are grouped into Sentence Meaning, Sentence Structure and Voice. Token types and sentence-tag definitions are read directly from `paper/consolidated.tex`; its annotated Hindi sentence supplies three sentence-tag illustrations and two token-type illustrations. Missing examples are left explicit. Catalogue tags without examples remain selectable.

The page works directly from `dist/index.html` without a server or fetched JSON. Without JavaScript, all examples remain readable. Public `dist/` contains only HTML, CSS, JavaScript and diagram images. JSON, XLSX, audits, DOT and LaTeX are generated into the separate `build/` folder and are not served. Each example has a link that restores its tag/category/language selection. Source-row IDs remain stable while source rows stay in place; inserting/reordering rows changes morphology IDs.

Deploy the contents of `dist/` to any static host. See [PUBLISHING.md](PUBLISHING.md) for copying to `../../samanvaya-tagset.github.io/docs`, the temporary `tutorial/` redirect, and later tutorial migration. `site.toml` supplies the canonical domain and temporary tutorial host. No remote publishing is performed by this project.

```sh
.venv/bin/python build.py --dependency examples.xlsx --morphology TAM-Tags_v2.xlsx --output dist
# Optional: requires Graphviz's dot on PATH; render all dependency PNGs for the book and website.
.venv/bin/python build.py --render-graphs
```

## Outputs

- `dist/index.html`, `style.css`, `app.js`: generated reference with searchable multilingual examples, highlighted tokens, dependency relation tables and the active morphology catalogue.
- `build/data.json`: versioned structured catalogue and examples; original file/sheet/row, example part, input SHA-256 hashes, preserved wording, graph nodes/edges and review codes (private build data).
- `build/TAM-Tags_v2.normalized.xlsx`: normalized authoritative catalogue and example sheets, with one example per row, comma-separated highlighted tokens and provenance. `build/examples.normalized.xlsx`: curated dependency sheet with the repaired graph. These are **curated exports**, not replacements for the original workbooks' auxiliary sheets, formulas, pivot tables or formatting. Exported cell values are literal strings.
- `build/corrections.json`: every mechanical text change and row split, with before/after values and reason.
- `build/issues.json` and `build/audit.md`: row-level findings plus editorial questions. See also [REVIEW.md](REVIEW.md).
- `build/morphology-examples.tex` and `morphology-support.tex`: book-ready definitions and a dedicated rendering macro. Missing English/Sanskrit translations are not invented from glosses.
- `build/examples.tex`: dependency definitions compatible with the book's `defineexample` / `depex<language>` commands. Stored transliterations are preserved (missing ones reported). Default diagram arguments use the book's existing `empty.png`; `--render-graphs` generates and references actual PNGs.
- `build/graphs/*.dot`: dependency diagrams in the source script, without automatic retransliteration. Graphviz PNG output depends on installed fonts; use appropriate Indic fonts.

Builds are deterministic for identical inputs and options (JSON, HTML, LaTeX and DOT). XLSX containers can differ in ZIP timestamps. Use a dedicated output directory: the builder overwrites its named outputs but does not delete stale files from earlier builds.

## Book integration

After the existing language/font definitions, load:

```tex
\input{path/to/build/morphology-support.tex}
\input{path/to/build/morphology-examples.tex}
% For example, original worksheet row 37, first split example:
\showexample{morph_r0037_1}
```

The support macro uses the book's `\san`, `\hin`, `\kan`, `\mar`, `\ben`, `\mal` language commands and works alongside its existing morphology macros. Compile with the book's Unicode TeX engine and fonts. The definitions preserve underscores as literal joined-token notation; highlighted words are wrapped in `\textbf{}` within the example sentence. No placeholder illustration is introduced. For dependency diagrams, build with `--render-graphs`, copy the generated `graphs/` alongside the consuming TeX project (or configure `\graphicspath`), and load `examples.tex` as before. The original processor's rotated/fit variants are not regenerated here. Native-script runs receive explicit font commands, including questionable native-script text found in the transliteration column; its data error remains flagged.

## Data policy and maintenance

`examples.xlsx / Sheet1` (header row 2) and `TAM-Tags_v2.xlsx / Tag-Example Sentence` (header row 1) supply examples. `Tag-List v.2` (header row 4) supplies the current catalogue; `To Delete` records remain explicitly marked in data but are omitted from the catalogue display. Old CSV data is not mixed in with the revised morphology definitions.

Normalization trims and NFC-normalizes text, preserves single underscores inside joined tokens, splits separate highlighted tokens on whitespace, commas, ellipses, double underscores, semicolons, slash and pipe, and separates aligned multiline examples and the explicit `vs` contrast. Highlights for split rows are either line-aligned or assigned by literal occurrence. Missing/unaligned values are reported, with source values retained. A guarded repair separates the run-together Malayalam example at original row 266. A guarded repair restores merged dependency nodes at row 54. Catalogue P16's repeated 0 suffix is corrected to 1 based on its explicit presence value. Other uncertain linguistic content is retained for review.

Exact catalogue matches receive `tag_id`; spelling/category/value differences remain unlinked with a finding. The script does not infer absence from blanks, fill Marathi examples, rewrite glosses, resolve sandhi, or silently equate renamed tags. Findings are per record, so repeated terminology differences are counted more than once. Edit the original workbook or add a reviewed, guarded normalization to `build.py` and rebuild. The normalized XLSX exports use an explicit interchange schema; they are not accepted as the original multi-sheet input schema.

`openpyxl` warns about invalid pivot-cache relationships in the supplied workbook. The build reads selected cell values without saving either input. All original auxiliary sheets remain in the original files.

## Short paper

[paper/samanvaya-tagset.tex](paper/samanvaya-tagset.tex) is the XeLaTeX tagset paper. Its self-contained source package includes the four licensed Indic font files needed for all six languages. See [paper/README.md](paper/README.md) for compilation, PDF validation, provisional authorship, and arXiv source packaging. The paper is kept outside the public website.

## Consolidated sentence tags and token types

`consolidated.py` extracts the selected tables from `paper/consolidated.tex` (override with `build.py --consolidated PATH`): eight sentence-meaning tags, three sentence-structure tags, three sentence-level voice tags, and five token types. The code handles the handout's specific table conventions and fails explicitly if an expected section or row structure changes. It does not execute TeX or interpret markup as HTML. `build/data.json` contains these definitions in `reference_tags` and their sample illustrations alongside the original examples. The public site still contains no source-file downloads.

The consolidated token types differ from the workbook's morphology catalogue, especially whether indeclinables form a separate type. They remain traceable as separate inventories until this distinction is resolved. The All tags view identifies which tagset an entry belongs to. See `REVIEW.md` and `build/issues.json` for the recorded discrepancy. The consolidated document itself is never modified by the builder.

## Full website inventory and older examples

The public catalogue now reads **all** consolidated tables: sentence meaning (8), sentence structure (3), voice (3), token types (5), morphology (72, including 26 TAM and 46 other inflectional/pragmatic values), and dependency (65 including punctuation). All 156 definitions are shown even without examples. The selectors expose six tagsets grouped into sentence and word levels; each maintains its own comparison selection.

Current workbook examples are retained. The earlier viewer's CSV data adds 23 sentence-meaning, 6 structure, 6 voice, and 38 token-type illustrations. Sentence tags match by their original codes. Explicit nominal/indeclinable POS classes map to नामवत्, VF to क्रियापद, and VNF/VINF/VNG to क्रियावत्; a generic V, symbols, punctuation and reduplication categories are not guessed into new types. Original CSV tags and source locations remain in the private data. Public definition labels follow the consolidated source; exact normalized matches connect existing examples to those entries, while unresolved labels remain distinct.

TAM is a subgroup of morphology, not a separate tagset. Tense, Aspect and Mood remain selectable morphology categories and can be compared with its other categories. The source handout's older section headings do not imply a separate TAM layer in the website or paper.
