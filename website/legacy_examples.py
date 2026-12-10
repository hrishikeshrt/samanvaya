"""Reuse earlier viewer examples through explicit tag and language mappings."""
import csv
from pathlib import Path


def read_legacy_examples(directory, definitions):
    directory=Path(directory)
    languages={'Sanskrit':'san','Hindi':'hin','Kannada':'kan','Marathi':'mar','Bangla':'ben','Malayalam':'mal'}
    with (directory/'language.csv').open(newline='') as stream:
        language_ids={r['id']:languages[r['english_name']] for r in csv.DictReader(stream)}
    result=[]
    # A broad legacy V tag and symbols/reduplication are deliberately not reclassified.
    nominal={'N','NN','NNP','NST','PR','PRQ','DMQ','JJ','RB','CC','CCD','CCS','UT','RP','INJ','INTF','NEG','QT','QTF','QTC','QTO'}
    for stem,kind in [('sentence_meaning','sentence_meaning'),('sentence_structure','sentence_structure'),('voice','voice'),('parts_of_speech','token')]:
        with (directory/(stem+'_tag.csv')).open(newline='') as stream:
            old_tags={r['id']:r['tag'].strip() for r in csv.DictReader(stream)}
        with (directory/(stem+'_data.csv')).open(newline='') as stream:
            for index,row in enumerate(csv.DictReader(stream),2):
                sentence=row['example'].strip()
                if not sentence:continue
                old_code=old_tags[row['tag_id']]
                if kind=='token':
                    value='नामवत्' if old_code in nominal else 'क्रियापद' if old_code=='VF' else 'क्रियावत्' if old_code in {'VNF','VINF','VNG'} else None
                    matches=[t for t in definitions if t['kind']=='token' and t['tag']==value]
                else:
                    matches=[t for t in definitions if t['kind']==kind and t['code']==old_code]
                if not matches:continue
                if len(matches)!=1:raise ValueError('Ambiguous legacy tag: '+old_code)
                tag=matches[0]
                result.append(dict(id=f'legacy-{stem}-{index}',kind=kind,category=tag['category'],tag=tag['tag'],
                    english_name=tag['english_name'],description=tag['description'],code=tag['code'],
                    language=language_ids[row['language_id']],sentence=sentence,highlights=[],
                    transliteration=row.get('iso_transliteration','').strip(),gloss='',
                    translation=row.get('english_translation','').strip(),
                    sanskrit_translation=row.get('sanskrit_translation','').strip(),
                    level='Token' if kind=='token' else 'Sentence',legacy_tag=old_code,
                    source=dict(file=stem+'_data.csv',sheet='legacy CSV',row=index)))
    return result
