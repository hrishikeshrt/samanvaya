#!/usr/bin/env python3
"""Build and validate the XeLaTeX paper and its source archive."""
from pathlib import Path
import re
import subprocess
import zipfile

from inventory import generate_inventory

HERE = Path(__file__).resolve().parent
STEM = 'samanvaya-tagset'


def main():
    generate_inventory()
    for _ in range(2):
        result = subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',STEM + '.tex'], cwd=HERE, capture_output=True, text=True)
        if result.returncode:
            raise SystemExit(result.stdout[-6000:] + result.stderr[-1000:])
    log = (HERE / (STEM + '.log')).read_text(errors='replace')
    for problem in ['Missing character:', 'Overfull \\hbox', 'Overfull \\vbox', 'undefined references', 'Font Warning']:
        if problem in log:
            raise SystemExit('Paper verification failed: ' + problem)
    info = subprocess.check_output(['pdfinfo',str(HERE / (STEM + '.pdf'))],text=True)
    pages = re.search(r'^Pages:\s+(\d+)$', info, re.M)
    if not pages or int(pages.group(1)) < 1:
        raise SystemExit('Could not verify a nonempty paper PDF.')
    archive = HERE / (STEM + '-source.zip')
    files = [HERE / name for name in [STEM + '.tex','languages.tex','metadata.tex','inventory.tex','example-commands.tex','examples.tex','README.md']]
    files += sorted((HERE / 'fonts').iterdir())
    files += sorted((HERE / 'figures').iterdir())
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as output:
        for path in files:
            output.write(path,path.relative_to(HERE).as_posix())
    print(f'Verified {pages.group(1)} pages, six-language font setup, and no missing-glyph or overfull-box warnings.')
    print(HERE / (STEM + '.pdf'))
    print(archive)


if __name__ == '__main__':
    main()
