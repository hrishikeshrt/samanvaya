#!/usr/bin/env python3
"""Copy only public assets into a GitHub Pages docs folder; never copy build data."""
import argparse
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
ROOT_ASSETS = {'index.html', 'style.css', 'app.js', '.nojekyll'}
BRIDGE_MARKER = 'samanvaya-tutorial-bridge'


def copy_site(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or source in destination.parents or destination in source.parents:
        raise ValueError('Source and destination must be separate trees')
    for name in ROOT_ASSETS:
        if not (source / name).is_file():
            raise ValueError(f'Missing public asset: {name}; build the website first')
    # Validate everything before creating or modifying the destination.
    paths = []
    for path in source.rglob('*'):
        if path.is_dir():
            continue
        relative = path.relative_to(source)
        if path.is_symlink() or not (str(relative) in ROOT_ASSETS or
                (relative.parts[0] == 'graphs' and path.suffix == '.png') or
                (relative.parts[0] == 'tutorial' and path.suffix.lower() in {'.html', '.css', '.js', '.png', '.jpg', '.svg', '.pdf', '.woff2'})):
            raise ValueError(f'Unexpected file in public output: {relative}')
        paths.append((path, relative))
    count = 0
    for path, relative in paths:
        target = destination / relative
        if relative == Path('tutorial/index.html') and target.exists():
            if BRIDGE_MARKER in path.read_text(encoding='utf-8') and BRIDGE_MARKER not in target.read_text(encoding='utf-8'):
                continue  # A migrated tutorial replaces the bridge; never overwrite it.
        if target.is_symlink():
            raise ValueError(f'Refusing to overwrite a symlink: {target}')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=HERE / 'dist')
    parser.add_argument('--destination', type=Path, default=HERE.parents[1] / 'samanvaya-tagset.github.io' / 'docs')
    args = parser.parse_args()
    count = copy_site(args.source, args.destination)
    print(f'Copied {count} public files to {args.destination.resolve()}')
    print('No Git commit, push, or remote publication was performed.')


if __name__ == '__main__':
    main()
