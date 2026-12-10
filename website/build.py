#!/usr/bin/env python3
"""Build the Samanvaya reference, audit, normalized workbooks and LaTeX."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import tomllib
from urllib.parse import urlparse
import unicodedata

import openpyxl

from consolidated import read_consolidated, read_word_inventory, roman_key, identity
from legacy_examples import read_legacy_examples

HERE = Path(__file__).resolve().parent
LANGUAGES = {'san': 'Sanskrit', 'hin': 'Hindi', 'kan': 'Kannada', 'mar': 'Marathi', 'ben': 'Bengali', 'mal': 'Malayalam'}
MORPH_FIELDS = ['language', 'category', 'tag', 'english_name', 'level', 'sentence', 'highlight', 'transliteration', 'gloss']
CAT_FIELDS = ['id', 'level', 'indian_name', 'category', 'tag', 'backup_tag', 'english_name', 'description', 'to_delete', 'comment']


def clean(value):
    if value is None:
        return ''
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return unicodedata.normalize('NFC', str(value)).strip()


def tex(value):
    # Workbook text is data, never executable TeX. Collapse legacy escaped underscores.
    value = re.sub(r'\\+_', '_', unicodedata.normalize('NFC', '' if value is None else str(value)))
    table = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$', '&': r'\&', '#': r'\#', '%': r'\%', '_': r'\_', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    return ''.join(table.get(c, c) for c in value).replace('\n', ' ')


def script_tex(value):
    """Give native script runs explicit fonts, including malformed transliteration data."""
    pattern = r'([\u0900-\u097f]+|[\u0980-\u09ff]+|[\u0c80-\u0cff]+|[\u0d00-\u0d7f]+)'
    result = []
    for part in re.split(pattern, unicodedata.normalize('NFC', str(value))):
        if not part:
            continue
        code = ord(part[0])
        language = 'san' if 0x900 <= code <= 0x97f else 'ben' if 0x980 <= code <= 0x9ff else 'kan' if 0xc80 <= code <= 0xcff else 'mal' if 0xd00 <= code <= 0xd7f else None
        result.append('\\' + language + '{' + tex(part) + '}' if language else tex(part))
    return ''.join(result)


def highlighted_tex(sentence, highlights):
    marks = sorted(highlights, key=len, reverse=True)
    if not marks:
        return script_tex(sentence)
    pattern = '(' + '|'.join(re.escape(m) for m in marks) + ')'
    return ''.join(r'\textbf{' + script_tex(part) + '}' if part in marks else script_tex(part)
                   for part in re.split(pattern, sentence))


def highlight_parts(value):
    # Single underscore denotes an internally joined token and is preserved.
    return list(dict.fromkeys(p.strip(' ।.!?;:') for p in re.split(r'[,，;；\s]+|\.{2,}|…+|_{2,}|\s*[/|]\s*', clean(value)) if p.strip(' ।.!?;:')))


def match_text(value):
    return unicodedata.normalize('NFC', value).replace('\u200b', '').replace('\u200c', '').replace('\u200d', '').replace(r'\_', '_')


def split_values(value):
    return [x.strip() for x in re.split(r'\n+|\s+vs\.?\s+', clean(value)) if x.strip()]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


class Build:
    def __init__(self):
        self.issues = []
        self.corrections = []

    def issue(self, record, code, message):
        entry = dict(source=record['source'], id=record.get('id', ''), code=code, message=message)
        self.issues.append(entry)
        record.setdefault('issues', []).append(code)

    def correction(self, source, field, before, after, reason):
        if before != after:
            self.corrections.append(dict(source=source, field=field, before=before, after=after, reason=reason))

    def morphology(self, workbook):
        sheet = workbook['Tag-Example Sentence']
        result = []
        for rownum, cells in enumerate(sheet.values, 1):
            if rownum == 1 or not any(v is not None for v in cells[:9]):
                continue
            source = dict(file='TAM-Tags_v2.xlsx', sheet=sheet.title, row=rownum)
            row = dict(zip(MORPH_FIELDS, map(clean, cells[:9])))
            if not row['language'] or not row['category']:
                self.issue(dict(source=source), 'incomplete_row', 'Missing language/category; row excluded from examples.')
                continue
            for field, before in zip(MORPH_FIELDS, cells[:9]):
                self.correction(source, field, '' if before is None else str(before), row[field], 'Trim / NFC / canonical numeric text')
            # Row 266 has two sentences run together; the third gloss has its own sentence boundary.
            # This explicit, guarded repair prevents punctuation-based splitting of abbreviations elsewhere.
            if rownum == 266 and 'ഉണ്ടാക്കി.അമ്മ' in row['sentence']:
                for field, old, new in [('sentence', 'ഉണ്ടാക്കി.അമ്മ', 'ഉണ്ടാക്കി.\nഅമ്മ'), ('transliteration', 'uṇṭākki.amma', 'uṇṭākki.\namma'), ('gloss', 'made. mom', 'made.\nmom')]:
                    after = row[field].replace(old, new)
                    self.correction(source, field, row[field], after, 'Separate run-together third example')
                    row[field] = after
            sentences = split_values(row['sentence']) or ['']
            n = len(sentences)
            aligned = {field: split_values(row[field]) for field in ['transliteration', 'gloss']}
            highlights = split_values(row['highlight'])
            if n > 1:
                self.correction(source, 'row', '1 row', f'{n} rows', 'One example per row; shared metadata retained')
            for part, sentence in enumerate(sentences, 1):
                record = deepcopy(row)
                record.update(kind='morphology', source=source, id=f'morph_r{rownum:04d}_{part}', sentence=sentence, example_part=part)
                for field, values in aligned.items():
                    if n == 1 or len(values) == n:
                        record[field] = values[part - 1] if values else ''
                    elif not values:
                        record[field] = ''
                    else:
                        record[field] = ''
                        record['unaligned_' + field] = row[field]
                        self.issue(record, 'unaligned_' + field, f'{len(values)} {field} parts for {n} sentences; original retained separately.')
                if len(highlights) == n:
                    raw_highlight = highlights[part - 1]
                    parts = highlight_parts(raw_highlight)
                else:
                    raw_highlight = row['highlight']
                    all_parts = highlight_parts(raw_highlight)
                    # Comma lists across multiple examples are assigned by exact occurrence.
                    parts = [p for p in all_parts if match_text(p) in match_text(sentence)] if n > 1 else all_parts
                    if n > 1 and all_parts and not parts:
                        self.issue(record, 'unassigned_highlight', 'No listed highlight occurs in this example; original retained.')
                record['original_highlight'] = raw_highlight
                record['highlights'] = parts
                record['highlight'] = ', '.join(parts)
                self.correction({**source, 'part': part}, 'highlight', raw_highlight, record['highlight'], 'Comma-separated highlighted tokens; single underscores preserved')
                if record['language'] not in LANGUAGES:
                    self.issue(record, 'unknown_language', record['language'])
                if not record['level']:
                    self.issue(record, 'missing_level', 'Unspecified annotation level; does not mean absent in language.')
                if not sentence and record['level'] != 'Absent in Language':
                    self.issue(record, 'missing_example', 'No example supplied; applicability is unknown.')
                if sentence:
                    script_ranges = {'san': (0x900, 0x97f), 'hin': (0x900, 0x97f), 'mar': (0x900, 0x97f), 'ben': (0x980, 0x9ff), 'kan': (0xc80, 0xcff), 'mal': (0xd00, 0xd7f)}
                    native = [ord(c) for c in sentence if 0x900 <= ord(c) <= 0xd7f and unicodedata.category(c).startswith('L')]
                    expected = script_ranges.get(record['language'])
                    if native and expected and any(not expected[0] <= c <= expected[1] for c in native):
                        self.issue(record, 'language_script_mismatch', 'Sentence script disagrees with language code; possible misplaced example. Language is preserved pending review.')
                    if any(0x900 <= ord(c) <= 0xd7f for c in record['transliteration']):
                        self.issue(record, 'non_latin_transliteration', 'ISO transliteration contains native-script characters; original preserved.')
                    for field in ['transliteration', 'gloss']:
                        if not record[field]:
                            self.issue(record, 'missing_' + field, 'Example has no ' + field + '.')
                    if not parts:
                        self.issue(record, 'missing_highlight', 'Example has no identified highlighted token.')
                    for token in parts:
                        if match_text(token) not in match_text(sentence):
                            self.issue(record, 'highlight_not_in_sentence', f'Highlighted token {token!r} does not occur literally; possible sandhi/spelling difference.')
                    if record['level'] == 'Absent in Language':
                        self.issue(record, 'absent_with_example', 'Absent-in-language row also has an example.')
                result.append(record)
        return result

    def dependency(self, workbook):
        sheet = workbook['Sheet1']
        rows = list(sheet.values)
        header = [clean(v) for v in rows[1]]
        required = {'id', 'tag', 'language', 'sentence', 'source'}
        if not required <= set(header):
            raise ValueError('Dependency Sheet1 row 2 schema changed')
        result = []
        for rownum, cells in enumerate(rows[2:], 3):
            row = {k: clean(v) for k, v in zip(header, cells) if k}
            if not any(row.values()):
                continue
            row.update(kind='dependency', category='Dependency', source_location=dict(file='examples.xlsx', sheet='Sheet1', row=rownum))
            graph_source = row.pop('source', '')
            row['source'] = row.pop('source_location')
            if row['id'] == 'madhyasthakarta_mar_ex1':
                repaired = graph_source.replace('3 दाईकडून मध्यस्थ-कर्ता 54 दूध कर्म 5', '3 दाईकडून मध्यस्थ-कर्ता 5\n4 दूध कर्म 5')
                self.correction(row['source'], 'graph_source', graph_source, repaired, 'Separate merged nodes 3 and 4; verb node 5 is the head of both')
                graph_source = repaired
            row['graph_source'] = graph_source
            row['nodes'], row['edges'] = [], []
            for line in graph_source.splitlines():
                words = line.split()
                if len(words) not in (2, 3, 4):
                    self.issue(row, 'malformed_graph_line', repr(line))
                    continue
                node = dict(id=words[0], text=words[1])
                row['nodes'].append(node)
                if len(words) == 4:
                    row['edges'].append(dict(dependent=words[0], relation=words[2], head=words[3]))
                elif len(words) == 3 and words[0] != words[2]:
                    self.issue(row, 'missing_relation', repr(line))
            node_ids = [n['id'] for n in row['nodes']]
            if len(set(node_ids)) != len(node_ids):
                self.issue(row, 'duplicate_graph_node', 'Repeated graph node IDs.')
            for edge in row['edges']:
                if edge['head'] not in node_ids:
                    self.issue(row, 'missing_graph_head', f"Head {edge['head']} is undefined.")
            for field in ['id', 'tag', 'language', 'sentence', 'transliteration', 'gloss', 'translation', 'graph_source']:
                if not row.get(field):
                    self.issue(row, 'missing_' + field, 'Missing ' + field)
            result.append(row)
        counts = Counter(r['id'] for r in result)
        for row in result:
            row['original_id'] = row['id']
            if not row['id'] or counts[row['id']] > 1:
                self.issue(row, 'nonunique_id', 'Missing or repeated ID; generated a unique export ID, preserving original_id.')
                row['id'] = f"dep_r{row['source']['row']:04d}_{row['id']}"
        return result

    def catalog(self, workbook):
        result = []
        for num, cells in enumerate(workbook['Tag-List v.2'].values, 1):
            if num < 5 or not any(cells):
                continue
            row = dict(zip(CAT_FIELDS, map(clean, cells)))
            row['source'] = dict(file='TAM-Tags_v2.xlsx', sheet='Tag-List v.2', row=num)
            if row['id'] == 'P16' and row['category'] == 'Evidentiality / Reportative 0' and row['english_name'] == 'Present':
                self.correction(row['source'], 'category', row['category'], 'Evidentiality / Reportative 1', 'Present marker and subtype both specify 1')
                row['category'] = 'Evidentiality / Reportative 1'
            row['deleted'] = row['to_delete'] == '1'
            result.append(row)
        return result


def workbook_export(path, sheets):
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for name, records, fields in sheets:
        sheet = workbook.create_sheet(name)
        sheet.append(fields)
        for record in records:
            values = []
            for field in fields:
                value = record.get(field, '')
                if isinstance(value, (dict, list)):
                    value = json.dumps(value, ensure_ascii=False)
                values.append(value)
            sheet.append(values)
            # Export all source strings literally, including any leading '='.
            for cell in sheet[sheet.max_row]:
                if cell.data_type == 'f':
                    cell.data_type = 's'
        sheet.freeze_panes = 'A2'
        sheet.auto_filter.ref = sheet.dimensions
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = min(65, max(16, len(str(column[0].value)) + 2))
    workbook.save(path)


def latex_export(out, morphology, dependency, render_graphs=False):
    morph_lines = ['% Generated UTF-8 data. Load morphology-support.tex after book preamble.', '% Use \\showexample{morph_rNNNN_N}. IDs refer to original workbook rows.']
    for record in morphology:
        if not record['sentence']:
            continue
        args = [record['category'], record['tag'], record['level'], record['language'], record['sentence'], record['transliteration'], record['gloss'], record['highlight']]
        morph_lines += [f"% {record['source']} part {record['example_part']}", r'\defineexample{' + record['id'] + r'}{\samanvayamorphex' + ''.join('{' + (highlighted_tex(a, record['highlights']) if i == 4 else script_tex(a)) + '}' for i, a in enumerate(args)) + '}']
    (out / 'morphology-examples.tex').write_text('\n'.join(morph_lines) + '\n', encoding='utf-8')
    # Compatible with the existing book's defineexample and depex<language> commands.
    lines = ['% Generated dependency definitions; diagrams are separate source files in graphs/.']
    graphs = out / 'graphs'
    graphs.mkdir(exist_ok=True)
    for r in dependency:
        ident = r['id']
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', ident):
            raise ValueError('Unsafe dependency ID: ' + ident)
        args = [r['tag'], r['sentence'], r['transliteration'], r['gloss'], r['translation'], 'empty.png', r.get('scale') or '0.33', f'graphs/{ident}.png' if render_graphs else 'empty.png']
        if r['language'] not in LANGUAGES:
            continue
        base = r'\depex' + r['language'] + ''.join('{' + tex(a) + '}' for a in args)
        lines.append(r'\defineexample{' + ident + '}{' + base + '}')
        dot = ['digraph G {', 'node [fontname="Noto Serif"];', 'edge [fontname="Noto Serif"];']
        for node in r['nodes']:
            dot.append(json.dumps(node['id']) + ' [label=' + json.dumps(node['text'], ensure_ascii=False) + '];')
        for edge in r['edges']:
            dot.append(json.dumps(edge['head']) + ' -> ' + json.dumps(edge['dependent']) + ' [label=' + json.dumps(edge['relation'], ensure_ascii=False) + ',dir=back];')
        dot.append('}')
        dot_path = graphs / (ident + '.dot')
        dot_text = '\n'.join(dot) + '\n'
        unchanged = dot_path.exists() and dot_path.read_text(encoding='utf-8') == dot_text
        dot_path.write_text(dot_text, encoding='utf-8')
        if render_graphs and (not unchanged or not (graphs / (ident + '.png')).exists()):
            subprocess.run(['dot', '-Tpng', str(graphs / (ident + '.dot')), '-o', str(graphs / (ident + '.png'))], check=True, capture_output=True)
    (out / 'examples.tex').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def html_export(out, data, render_graphs=False):
    e = html.escape
    cards = []
    for r in data['examples']:
        sentence = r['sentence']
        display_category = r['category']
        display_kind = r['kind']
        display_tag = r['tag']
        if r['kind'] == 'dependency':
            display_category = re.sub(r'^Chapter\s+\d+\.\s*', '', r.get('provenance', '').split(' > ')[0]) or 'Dependency'
        candidates = [t for t in data['reference_tags'] if t['kind'] == display_kind and (display_kind == 'dependency' or t['category'] == display_category)]
        label = r['tag'].replace(' विभक्ति', '') if display_category == 'Case' else r['tag']
        matches = [t for t in candidates if roman_key(t['tag']) == roman_key(label)]
        if len(matches) == 1:
            display_category, display_tag = matches[0]['category'], matches[0]['tag']
        # Literal segments only: no workbook HTML or LaTeX is interpreted.
        marks = sorted(r.get('highlights', []), key=len, reverse=True)
        pattern = '(' + '|'.join(re.escape(m) for m in marks) + ')' if marks else None
        marked = ''.join('<mark>' + e(p) + '</mark>' if p in marks else e(p) for p in re.split(pattern, sentence)) if pattern else e(sentence)
        details = ''.join(f'<dt>{label}</dt><dd>{e(r[field])}</dd>' for label, field in [('Transliteration', 'transliteration'), ('Gloss', 'gloss'), ('Translation', 'translation'), ('Annotation level', 'level')] if r.get(field))
        graph = ''
        if r.get('nodes'):
            nodes = {n['id']: n['text'] for n in r['nodes']}
            graph = '<details><summary>Dependency relations</summary><table><thead><tr><th>Dependent</th><th>Relation</th><th>Head</th></tr></thead><tbody>' + ''.join('<tr>' + ''.join('<td>' + e(v) + '</td>' for v in [nodes.get(a['dependent'], a['dependent']), a['relation'], nodes.get(a['head'], a['head'])]) + '</tr>' for a in r['edges']) + '</tbody></table></details>'
            if render_graphs:
                graph = f'<a href="graphs/{e(r["id"])}.png"><img class="graph" loading="lazy" src="graphs/{e(r["id"])}.png" alt="Dependency diagram for {e(r["id"])}; relations also provided as a table below"></a>' + graph
        title = r.get('english_name') or r['tag']
        cards.append(f'<article id="{e(r["id"], quote=True)}" data-kind="{display_kind}" data-language="{e(r["language"], quote=True)}" data-category="{e(display_category, quote=True)}" data-tag="{e(display_tag, quote=True)}" data-has-example="{str(bool(sentence)).lower()}"><div class="eyebrow">{e(r["category"])} · {e(LANGUAGES.get(r["language"], r["language"]))}</div><h2>{e(str(title))}</h2><p class="tag">{e(r["tag"])}</p><p class="sentence" lang="{e(r["language"])}">{marked or "N/A"}</p><dl>{details}</dl>{graph}<footer><a href="#{e(r["id"])}">Link to example</a></footer></article>')
    catalog_records = data['reference_tags']
    catalog = '<details class="catalog"><summary>Tag definitions</summary><table><thead><tr><th>ID</th><th>Category</th><th>Indian name</th><th>English name</th><th>Description</th></tr></thead><tbody>' + ''.join('<tr data-kind="' + e(t['kind'], quote=True) + '" data-code="' + e(t.get('code', ''), quote=True) + '">' + ''.join('<td>' + e(t.get(f, '')) + '</td>' for f in ['id', 'category', 'tag', 'english_name', 'description']) + '</tr>' for t in catalog_records) + '</tbody></table></details>'
    settings = tomllib.loads((HERE / 'site.toml').read_text(encoding='utf-8'))
    for name in ['url', 'tutorial_url']:
        if urlparse(settings[name]).scheme != 'https' or not urlparse(settings[name]).netloc:
            raise ValueError(f'{name} must be an absolute HTTPS URL')
    template = (HERE / 'assets/index.html').read_text(encoding='utf-8').replace('<!--SITE_URL-->', e(settings['url'], quote=True))
    (out / 'index.html').write_text(template.replace('<!--CATALOG-->', catalog).replace('<!--EXAMPLES-->', '\n'.join(cards)), encoding='utf-8')
    (out / '.nojekyll').touch()
    tutorial = out / 'tutorial' / 'index.html'
    if not tutorial.exists() or 'samanvaya-tutorial-bridge' in tutorial.read_text(encoding='utf-8'):
        tutorial.parent.mkdir(exist_ok=True)
        tutorial.write_text((HERE / 'assets/tutorial.html').read_text(encoding='utf-8').replace('<!--TUTORIAL_URL-->', e(settings['tutorial_url'], quote=True)), encoding='utf-8')
    for filename in ['style.css', 'app.js']:
        (out / filename).write_bytes((HERE / 'assets' / filename).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dependency', type=Path, default=HERE / 'examples.xlsx')
    parser.add_argument('--morphology', type=Path, default=HERE / 'TAM-Tags_v2.xlsx')
    parser.add_argument('--consolidated', type=Path, default=HERE / 'paper' / 'consolidated.tex')
    parser.add_argument('--output', type=Path, default=HERE / 'dist')
    parser.add_argument('--artifacts', type=Path, help='Private build artifacts; defaults to a sibling build folder')
    parser.add_argument('--render-graphs', action='store_true', help='Render dependency PNGs with Graphviz and reference them in examples.tex')
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    artifacts = (args.artifacts or out.parent / 'build').resolve()
    if artifacts == out or out in artifacts.parents:
        raise ValueError('Build artifacts must be outside the public output directory')
    artifacts.mkdir(parents=True, exist_ok=True)
    audit = Build()
    dep_workbook = openpyxl.load_workbook(args.dependency, data_only=True)
    morph_workbook = openpyxl.load_workbook(args.morphology, data_only=True)
    morphology = audit.morphology(morph_workbook)
    dependency = audit.dependency(dep_workbook)
    tags = audit.catalog(morph_workbook)
    reference_tags, reference_examples = read_consolidated(args.consolidated)
    reference_tags += read_word_inventory(args.consolidated)
    sentence_kinds = {'Sentence Meaning':'sentence_meaning','Sentence Structure':'sentence_structure','Voice':'voice'}
    for record in reference_tags + reference_examples:
        if record['kind'] == 'sentence':
            record['kind'] = sentence_kinds[record['category']]
    legacy_examples = read_legacy_examples(HERE.parent / 'data', reference_tags)
    # Exact matching only; editorial aliases require a reviewed decision.
    active = [t for t in tags if not t['deleted']]
    for r in morphology:
        matches = [t for t in active if t['category'] == r['category'] and t['tag'] == r['tag']]
        if len(matches) == 1:
            r['tag_id'] = matches[0]['id']
            r['description'] = matches[0]['description']
            if matches[0]['english_name'].casefold() != r['english_name'].casefold():
                audit.issue(r, 'catalog_label_difference', f"Catalogue: {matches[0]['english_name']!r}; example: {r['english_name']!r}.")
        else:
            audit.issue(r, 'unmapped_catalog_tag', 'No unique exact category/subtype match in Tag-List v.2; example terminology preserved.')
    # Keep the differing token-type inventories traceable; do not equate them silently.
    consolidated_types = {tag['tag'] for tag in reference_tags if tag['kind'] == 'token'}
    workbook_types = {tag['tag'] for tag in active if tag['category'] == 'Token Type'}
    if consolidated_types != workbook_types:
        for tag in active:
            if tag['category'] == 'Token Type':
                audit.issue(tag, 'token_type_inventory_difference', 'The consolidated token-type inventory has a different membership/scope; both sources are preserved separately.')
    data = dict(schema_version=2, languages=LANGUAGES, tags=tags, reference_tags=reference_tags, examples=dependency + morphology + reference_examples + legacy_examples,
                inputs=[dict(file=p.name, sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in [args.dependency, args.morphology, args.consolidated]])
    write_json(artifacts / 'data.json', data)
    write_json(artifacts / 'issues.json', audit.issues)
    write_json(artifacts / 'corrections.json', audit.corrections)
    workbook_export(artifacts / 'TAM-Tags_v2.normalized.xlsx', [('Tag-List v.2', tags, CAT_FIELDS + ['source']), ('Tag-Example Sentence', morphology, MORPH_FIELDS + ['id', 'source', 'example_part', 'original_highlight', 'issues', 'unaligned_gloss', 'unaligned_transliteration'])])
    fields = ['id', 'original_id', 'tag', 'language', 'sentence', 'transliteration', 'gloss', 'translation', 'graph_source', 'scale', 'provenance', 'notes', 'source', 'issues']
    workbook_export(artifacts / 'examples.normalized.xlsx', [('Examples', dependency, fields)])
    latex_export(artifacts, morphology, dependency, args.render_graphs)
    if args.render_graphs:
        (out / 'graphs').mkdir(exist_ok=True)
        for image in (artifacts / 'graphs').glob('*.png'):
            shutil.copyfile(image, out / 'graphs' / image.name)
    (artifacts / 'morphology-support.tex').write_bytes((HERE / 'assets/morphology-support.tex').read_bytes())
    html_export(out, data, args.render_graphs)
    counts = Counter(i['code'] for i in audit.issues)
    report = ['# Workbook audit', '', f'{len(dependency)} dependency records; {len(morphology)} morphology records ({sum(bool(r["sentence"]) for r in morphology)} with examples); {len(tags)} catalogue entries.', '', f'{len(audit.corrections)} field/row corrections; {len(audit.issues)} review findings. Repeated findings are per example, not distinct linguistic errors.', '', '## Findings by type', '']
    report += [f'- {code}: {count}' for code, count in sorted(counts.items())]
    report += ['', '## Editorial decisions still needed', '', (HERE / 'REVIEW.md').read_text(encoding='utf-8'), '', '## Row-level findings', '']
    report += [f'- {i["source"]["file"]} / {i["source"]["sheet"]} row {i["source"]["row"]} ({i["id"]}): **{i["code"]}** — {i["message"]}' for i in audit.issues]
    (artifacts / 'audit.md').write_text('\n'.join(report) + '\n', encoding='utf-8')
    print(f'{len(reference_tags)} consolidated definitions; {len(reference_examples)} annotated sample examples.')
    print(report[2])
    print(report[4])
    print('Built ' + str(out))


if __name__ == '__main__':
    main()
