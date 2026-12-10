"""Read the sentence/tag-type tables and annotated sample from consolidated.tex.

This intentionally handles the supplied handout's table conventions, not arbitrary
TeX. Unexpected table structures fail explicitly instead of producing partial tags.
"""
from pathlib import Path
import re
import unicodedata


def text(value):
    value = value.replace(r'\_', '_')
    # Only wrappers used in the selected reference tables are accepted.
    for _ in range(8):
        after = re.sub(r'\\(?:dv|tagname|textbf|textit|large)\s*\{([^{}]*)\}', r'\1', value)
        if after == value:
            break
        value = after
    value = re.sub(r'\\(?:large|small)\b', '', value)
    value = value.replace('{', '').replace('}', '')
    if '\\' in value:
        raise ValueError('Unsupported TeX in consolidated table: ' + value)
    return unicodedata.normalize('NFC', re.sub(r'\s+', ' ', value).strip())


def identity(value):
    return re.sub(r'[\s_-]+', '', text(value))


def read_consolidated(path):
    path = Path(path)
    source = path.read_text(encoding='utf-8')
    # TeX comments cannot add rows, sections or examples to the extracted source.
    stripped = re.sub(r'(?m)(?<!\\)%[^\n]*', '', source)
    tags = []
    for section, kind, category in [('Sentence Meaning','sentence','Sentence Meaning'),
                                     ('Sentence Structure','sentence','Sentence Structure'),
                                     ('Voice','sentence','Voice'),
                                     ('Token Type','token','Token Type')]:
        heading = re.search(r'\\subsection\{' + re.escape(section) + r'\}', stripped)
        if not heading:
            raise ValueError(f'Missing consolidated section: {section}')
        table = re.search(r'\\begin\{longtable\}.*?\\midrule(.*?)\\bottomrule', stripped[heading.end():], re.S)
        if not table:
            raise ValueError(f'Missing consolidated table: {section}')
        rows = table.group(1)
        offset = heading.end() + table.start(1)
        count = 0
        for row in re.finditer(r'(.*?)\\\\', rows, re.S):
            raw = row.group(1).strip()
            if not raw:
                continue
            cells = [text(part) for part in raw.split('&')]
            if len(cells) != 3 or any(not cell for cell in cells):
                raise ValueError(f'Expected three nonempty cells in {section}: {raw}')
            count += 1
            line = stripped.count('\n', 0, offset + row.start()) + 1
            if kind == 'sentence':
                code, tag, english = cells
                description = english
                ident = code
            else:
                tag, english, description = cells
                code = ''
                ident = f'token-type-{count}'
            tags.append(dict(id=ident, code=code, kind=kind, category=category,
                             tag=tag, english_name=english, description=description,
                             source=dict(file=path.name, section=section, line=line)))
        if not count:
            raise ValueError(f'Empty consolidated table: {section}')

    examples = []
    sample = re.search(r'\\textbf\{Hindi Sentence \((\d+)\):\}.*?\\dv\{([^{}]+)\}', stripped)
    if sample:
        number, sentence = sample.group(1), text(sample.group(2))
        sample_source = dict(file=path.name, section='Annotated sample sentence',
                             line=stripped.count('\n', 0, sample.start()) + 1)
        def make_example(tag, highlights=None):
            return dict(id=f'consolidated-{tag["id"]}-hin-{number}', kind=tag['kind'],
                        category=tag['category'], tag=tag['tag'], english_name=tag['english_name'],
                        code=tag['code'], language='hin', sentence=sentence,
                        description=tag['description'], source=sample_source,
                        highlights=highlights or [], level='Sentence' if tag['kind']=='sentence' else 'Token',
                        transliteration='', gloss='', translation='')
        for label, category in [('Semantics','Sentence Meaning'),('Structure','Sentence Structure'),('Voice','Voice')]:
            match = re.search(r'\\textbf\{' + label + r':\}\s*\\dv\{([^{}]+)\}', stripped[sample.end():])
            if not match:
                raise ValueError(f'Annotated sample is missing {label}')
            matches = [tag for tag in tags if tag['category'] == category and identity(tag['tag']) == identity(match.group(1))]
            if len(matches) != 1:
                raise ValueError(f'Unmatched or ambiguous sample {label}: {match.group(1)}')
            examples.append(make_example(matches[0]))
        highlighted = {}
        for row in re.finditer(r'(?m)^' + re.escape(number) + r'\s*&[^\n]+', stripped):
            cells = row.group(0).split('&')
            if len(cells) < 5:
                raise ValueError('Incomplete token sample row: ' + row.group(0))
            token, token_type = text(cells[2]), text(cells[4])
            if token_type == '--':
                continue
            matches = [tag for tag in tags if tag['kind']=='token' and identity(tag['tag'])==identity(token_type)]
            if len(matches) != 1:
                raise ValueError(f'Unknown sample token type: {token_type}')
            highlighted.setdefault(matches[0]['id'], []).append(token)
        for tag in tags:
            if tag['id'] in highlighted:
                examples.append(make_example(tag, list(dict.fromkeys(highlighted[tag['id']]))))
    return tags, examples


def read_word_inventory(path):
    """Read every TAM/MORPH value and dependency label, including empty-example entries."""
    path = Path(path)
    source = re.sub(r'(?m)(?<!\\)%[^\n]*', '', path.read_text(encoding='utf-8'))
    result = []
    sections = [('Tense','morphology',True),('Aspect','morphology',True),('Mood','morphology',True),
                ('MORPH: Inflectional Features','morphology',False),
                ('MORPH: Pragmatic Features','morphology',False),('DEPENDENCY','dependency',False)]
    for section,kind,starred in sections:
        command = r'\\subsubsection\*' if starred else r'\\subsection'
        heading = re.search(command+r'\{'+re.escape(section)+r'\}',source)
        if not heading:
            raise ValueError('Missing consolidated section: '+section)
        table = re.search(r'\\begin\{longtable\}.*?\\midrule(.*?)\\end\{longtable\}',source[heading.end():],re.S)
        if not table:
            raise ValueError('Missing consolidated table: '+section)
        start = heading.end()+table.start(1)
        category = section
        count = 0
        for row in re.finditer(r'(?m)^([^\n]*&[^\n]*?)\\\\\s*$',table.group(1)):
            raw = row.group(1).strip()
            if r'\textbf' in raw:
                category = text(raw.split('&')[0])
                continue
            cells = [text(cell) for cell in raw.split('&')]
            if len(cells)!=(2 if kind=='dependency' else 3) or any(not c for c in cells):
                raise ValueError('Malformed consolidated inventory row: '+raw)
            count += 1
            unspecified = False
            if kind=='dependency':
                tag,english = cells
            else:
                category,tag,english = cells
                unspecified = tag=='Value not specified in source'
                if unspecified:
                    tag = english
            result.append(dict(id=f'consolidated-{kind}-{re.sub('[^a-z]+','-',section.lower()).strip('-')}-{count}',
                               code='',kind=kind,category=category,tag=tag,english_name=english,
                               description=english + ('; Indian value name unspecified.' if unspecified else ''),
                               value_name_unspecified=unspecified,
                               source=dict(file=path.name,section=section,
                                           line=source.count('\n',0,start+row.start())+1)))
        if not count:
            raise ValueError('Empty consolidated inventory: '+section)
    return result


def roman_key(value):
    """Conservative label comparison, retaining the original strings for display."""
    consonants = dict(zip('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ',
                         ['k','kh','g','gh','n','c','ch','j','jh','n','t','th','d','dh','n','t','th','d','dh','n','p','ph','b','bh','m','y','r','l','v','s','s','s','h','l']))
    vowels = dict(zip('अआइईउऊऋॠऌएऐओऔ', ['a','a','i','i','u','u','r','r','l','e','ai','o','au']))
    marks = dict(zip('ािीुूृॄॢेैोौ',['a','i','i','u','u','r','r','l','e','ai','o','au']))
    parts=[]
    for char in value:
        if char in consonants:
            parts.append(consonants[char]+'a')
        elif char in marks:
            if parts and parts[-1].endswith('a'):
                parts[-1]=parts[-1][:-1]+marks[char]
            else:
                parts.append(marks[char])
        elif char=='्':
            if parts and parts[-1].endswith('a'):
                parts[-1]=parts[-1][:-1]
        elif char in vowels:
            parts.append(vowels[char])
        elif char in 'ंँ':
            parts.append('m')
        else:
            parts.append(char)
    return re.sub('[^a-z0-9]','', ''.join(c for c in unicodedata.normalize('NFKD',''.join(parts).lower()) if not unicodedata.combining(c)))
