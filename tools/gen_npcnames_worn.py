"""Names for the NPC clothes catalogue's pieces that have none (1.70.0): ui/wardrobe/npc-names.json holds the game's and
the community's names, and thousands of pieces only other characters wear are in neither, so their tiles showed the model
code ("armortorsoswat_mr1_001") and a search for the character found nothing. engine/npcweardata.py has a plain name for
them, worked out from that model code, with who wears it: "SWAT body armor (worn by Méndez)". This adds those; a name
already there stays, unless it is only the model code spelled out ("Garment Tapepasties Mr1 001 002 001", 245 pieces in
1.70.0): those take the wardrobe's own name for the piece (engine/garmentnames.py), else the plain one above (1.71.0).
Run again after tools/gen_npcwear.py."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import garmentnames                                                                  # noqa: E402
import npcweardata                                                                   # noqa: E402

PATH = os.path.join(ROOT, 'ui', 'wardrobe', 'npc-names.json')

# A name that is only the model code: "Garment S01 Shoesclogs Fr1 001 007", "Head Mr1 Cau 006 O Full".
CODE = re.compile(r'\b(?:Mr1|Fr1|Mo1|Mb1|Fo1|Mi1|Fb1) (?:[A-Z][a-z]{2} )?\d{3}\b')
OWN = {'147c7e03': 'Lucia (head)', '409eed4b': 'Lucia (body)', 'b24237e7': 'Jason (head)', 'f84cd3b3': 'Jason (body)',
       '186b6852': 'Raul’s shirt'}


def plain(h, name):
    """A readable name for a piece whose name is only its model code; any other name as it is."""
    if not CODE.search(name):
        return name
    if h in OWN:
        return OWN[h]
    p = garmentnames.LABELS.get(h)
    if p:                                             # a plain type name says which one it is, a real name needs nothing
        return garmentnames.label(h) if p[4] == 'name' else p[0]
    w = npcweardata.WEAR_PIECES.get(h, {}).get('label', '')
    if w and not w.startswith('garment_'):
        return w
    return 'Head' if ' Head ' in ' ' + name else name


def main():
    with open(PATH, encoding='utf-8') as f:
        names = json.load(f)
    had = len(names)
    for h, p in npcweardata.WEAR_PIECES.items():
        # ... and a name that only said Accessory or Item takes the better one the piece has since (1.71.0)
        if (h not in names or re.match(r'(?:Accessory|Item) \(worn by ', names[h]['name'])) and '(worn by ' in p['label']:
            names[h] = {'cat': p['cat'], 'name': p['label']}
    coded = 0
    for h, v in names.items():
        n = plain(h, v['name'])
        coded += n != v['name']
        v['name'] = n
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(names, f, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    print('%d names, %d added, %d model codes replaced' % (len(names), len(names) - had, coded))


if __name__ == '__main__':
    main()
