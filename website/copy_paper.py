#!/usr/bin/env python3
"""Prepare a self-contained Overleaf paper project, without committing or pushing."""
import argparse
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent


def prepare(destination):
    source=HERE/'paper'
    destination=Path(destination).resolve()
    destination.mkdir(parents=True,exist_ok=True)
    files=['languages.tex','metadata.tex','inventory.tex','example-commands.tex','examples.tex',
           'consolidated.tex','inventory.py','references.bib']
    for name in files:
        shutil.copy2(source/name,destination/name)
    shutil.copy2(source/'samanvaya-tagset.tex',destination/'main.tex')
    shutil.copy2(HERE/'consolidated.py',destination/'consolidated.py')
    builder=(source/'build_paper.py').read_text().replace("STEM = 'samanvaya-tagset'", "STEM = 'main'")
    (destination/'build_paper.py').write_text(builder)
    for directory in ['fonts','figures']:
        shutil.copytree(source/directory,destination/directory,dirs_exist_ok=True)
    (destination/'.gitignore').write_text('*.aux\n*.log\n*.out\n*.bbl\n*.blg\n__pycache__/\n')
    (destination/'Makefile').write_text('.PHONY: paper\npaper:\n\tpython3 build_paper.py\n')
    readme=(source/'README.md').read_text().replace('samanvaya-tagset.tex','main.tex').replace('bibtex samanvaya-tagset','bibtex main')
    readme+='\n## Overleaf project\n\nSelect `main.tex` as the main document and XeLaTeX as the compiler (TeX Live 2025). `make paper` regenerates inventory counts from `consolidated.tex`, compiles the PDF and creates `main-source.zip`. The project is self-contained: its source parser, fonts, figure, and original consolidated reference are included. No website build or workbooks are required.\n'
    (destination/'README.md').write_text(readme)
    print('Prepared paper project at '+str(destination))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination',type=Path,required=True)
    prepare(parser.parse_args().destination)
