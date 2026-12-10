"""Derive the paper inventory from the consolidated reference handout."""
from collections import Counter
import hashlib
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from consolidated import read_consolidated, text


def table_rows(source, heading, command='subsection'):
    match = re.search(r'\\' + command + r'\{' + re.escape(heading) + r'\}', source)
    if not match:
        raise ValueError(f'Missing inventory heading: {heading}')
    match = re.search(r'\\begin\{longtable\}.*?\\midrule(.*?)\\end\{longtable\}', source[match.end():], re.S)
    if not match:
        raise ValueError(f'Missing table for {heading}')
    result = []
    for line in match.group(1).splitlines():
        line = line.strip()
        if '&' not in line or not line.endswith(r'\\'):
            continue
        # Bold group headings are not tag values.
        if r'\textbf' in line:
            continue
        cells = [text(c) for c in line[:-2].split('&')]
        if any(not cell for cell in cells):
            raise ValueError(f'Incomplete inventory row in {heading}: {line}')
        result.append(cells)
    if not result:
        raise ValueError(f'Empty inventory: {heading}')
    return result


def generate_inventory(source_path=HERE / 'consolidated.tex', output_path=HERE / 'inventory.tex'):
    source_path, output_path = Path(source_path), Path(output_path)
    source = re.sub(r'(?m)(?<!\\)%[^\n]*', '', source_path.read_text())
    tags, _ = read_consolidated(source_path)
    sentence = Counter(t['category'] for t in tags if t['kind']=='sentence')
    token_types = [t for t in tags if t['kind']=='token']
    morphology = {}
    for heading, command in [('Tense',r'subsubsection\*'),('Aspect',r'subsubsection\*'),('Mood',r'subsubsection\*'),
                              ('MORPH: Inflectional Features','subsection'),('MORPH: Pragmatic Features','subsection')]:
        rows = table_rows(source, heading, command)
        if any(len(r)!=3 for r in rows):
            raise ValueError('Expected feature/value/description rows in ' + heading)
        name = heading.split(': ')[-1].replace(' Features','')
        morphology[name] = len(rows)
    dependency = table_rows(source, 'DEPENDENCY')
    punctuation = [r for r in dependency if r[1]=='Punctuation Mark']
    if len(punctuation)!=1:
        raise ValueError('Expected a separate punctuation entry')
    counts = dict(dependencyTagCount=len(dependency)-len(punctuation),
                  morphologyTagCount=sum(morphology.values()),
                  sentenceTagCount=sum(sentence.values()), tokenTypeCount=len(token_types),
                  sentenceMeaningCount=sentence['Sentence Meaning'],
                  sentenceStructureCount=sentence['Sentence Structure'], voiceTagCount=sentence['Voice'],
                  tamValueCount=sum(morphology[k] for k in ['Tense','Aspect','Mood']),
                  morphValueCount=morphology['Inflectional']+morphology['Pragmatic'])
    lines = ['% Generated from consolidated.tex; update through make paper.',
             '% Source SHA-256: ' + hashlib.sha256(source_path.read_bytes()).hexdigest()]
    lines += ['\\newcommand{\\' + name + '}{' + str(value) + '}' for name,value in counts.items()]
    lines += [r'\newcommand{\morphologyStatisticsRows}{']
    lines += [name + ' & ' + str(count) + r' \\' for name,count in morphology.items()]
    lines += ['}']
    output_path.write_text('\n'.join(lines)+'\n')
    return counts
