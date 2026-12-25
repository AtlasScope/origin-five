#!/usr/bin/env python3
"""Build src/data/molecules.json: heavy-atom shapes for the engraved molecules.

Structures come from ChEBI (EMBL-EBI, CC BY 4.0) by accession. Each shape is one
computed low-energy conformer (RDKit ETKDGv3, then MMFF94 or UFF), turned so its
broadest face looks at the reader. A real molecule bends and turns: the app says so.
Miraculin and RuBisCO are proteins, so they are drawn as backbones: one bead per amino acid
from AlphaFold models (CC BY 4.0). Miraculin is shown without its signal peptide. RuBisCO is
built from eight large and eight small chains; one large chain of common duckweed is shown.
Starch is a polymer. What is drawn is one measured coil, 13 glucose units long, from the X-ray
structure of a 26-unit ring (PDB 1C58, 0.99 Å; doi 10.1073/pnas.96.8.4246).

Usage: molecules.py [--fresh]    needs rdkit, numpy. Shapes already built are kept unless --fresh.
"""
import json, os, re, sys, urllib.parse, urllib.request
from concurrent.futures import ProcessPoolExecutor
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
#        key                 ChEBI     label
LIST = [('ternatin-a1',       80436, 'Ternatin A1'), ('delphinidin-3-glucoside', 31463, 'Delphinidin 3-glucoside'), ('cyanidin-3-glucoside', 28426, 'Cyanidin 3-glucoside'),
        ('cyanidin-3-rutinoside', 28064, 'Cyanidin 3-rutinoside'), ('peonidin-3-coumaroylglucoside', 75707, 'Peonidin 3-coumaroylglucoside'),
        ('vitamin-c', 29073, 'Vitamin C'), ('citric-acid', 30769, 'Citric acid'), ('hydroxycitric-acid', 176344, 'Hydroxycitric acid'), ('oxalic-acid', 16995, 'Oxalic acid'),
        ('citronellal', 47856, 'Citronellal'), ('isomenthone', 36492, '(+)-Isomenthone'), ('linalool', 17580, 'Linalool'), ('alpha-pinene', 36740, 'Alpha-pinene'),
        ('palmitoleic-acid', 28716, 'Palmitoleic acid'), ('isorhamnetin', 6052, 'Isorhamnetin'), ('quercetin-3-glucoside', 68352, 'Quercetin 3-glucoside'),
        ('genipin', 5298, 'Genipin'), ('6-paradol', 10137, '6-Paradol'), ('6-shogaol', 10138, '6-Shogaol'),
        ('homoeriodictyol', 74960, 'Homoeriodictyol'), ('eriodictyol', 28412, 'Eriodictyol'), ('garcinol', 5276, 'Garcinol'), ('lycopene', 15948, 'Lycopene'), ('beta-carotene', 17579, 'Beta-carotene'),
        ('loganic-acid', 30632, 'Loganic acid'), ('ellagic-acid', 4775, 'Ellagic acid'), ('hydroxy-alpha-sanshool', 172306, 'Hydroxy-alpha-sanshool'), ('violaxanthin', 35288, 'Violaxanthin'),
        ('theobromine', 28946, 'Theobromine'), ('melatonin', 16796, 'Melatonin'),
        ('cyanidin-3-glucosylrutinoside', 169588, 'Cyanidin 3-glucosylrutinoside'), ('peonidin-caffeoyl-hydroxybenzoyl', 178047, 'Peonidin 3-caffeoyl-p-hydroxybenzoyl sophoroside-5-glucoside'),
        ('corilagin', 3884, 'Corilagin'), ('procyanidin-b2', 75632, 'Procyanidin B2'), ('malic-acid', 30797, 'Malic acid'), ('globulol', 167415, 'Globulol'), ('2-phenylethanol', 49000, '2-Phenylethanol'), ('chlorogenic-acid', 16112, 'Chlorogenic acid'),
        ('tryptophan', 16828, 'Tryptophan'), ('lutein', 28838, 'Lutein'), ('linoleic-acid', 17351, 'Linoleic acid'), ('phytic-acid', 17401, 'Phytic acid'), ('cyanidin-3-sambubioside', 74811, 'Cyanidin 3-sambubioside'),
        ('oleic-acid', 16196, 'Oleic acid'),
        ('6-gingerol', 10136, '6-Gingerol'), ('quercitrin', 17558, 'Quercitrin'), ('furfural', 34768, 'Furfural'), ('cyanidin-3-rhamnoside', 176110, 'Cyanidin 3-rhamnoside'), ('sweroside', 80907, 'Sweroside'), ('loganin', 15771, 'Loganin'),
        ('phylloquinone', 18067, 'Vitamin K1'), ('rosmarinic-acid', 50371, 'Rosmarinic acid'), ('geniposide', 5299, 'Geniposide'), ('beta-caryophyllene', 10357, 'Beta-caryophyllene'),
        # ChEBI has the black carrot pigment without its acid. Ferulic acid joins the free CH2OH of the glucose, which gives the published ion at m/z 919.
        ('cyanidin-3-feruloyl', 27898, 'Cyanidin 3-xylosyl(feruloylglucosyl)galactoside')]
JOIN = {'cyanidin-3-feruloyl': ('[CH2:1][OX2H:2]', 'OC(=O)/C=C/c1ccc(O)c(OC)c1', 'C42H47O23', 'CHEBI:27898 with ferulic acid joined to its glucose')}


def get(url):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'literature-tool'}), timeout=30).read()
        except Exception as e: err = e
    raise SystemExit(f'{url}: {err}')


def face(P):
    """Turn the cloud so its longest axis runs across and its thinnest points at the reader."""
    P = P - P.mean(0); _, _, V = np.linalg.svd(P, full_matrices=False)
    if np.linalg.det(V) < 0: V[2] *= -1
    return P @ V.T


def pack(key, label, src, formula, mass, el, P, bonds, kind='molecule'):
    return key, {'label': label, 'kind': kind, 'source': src, 'formula': formula, 'mass': mass, 'el': ''.join(e.ljust(2) for e in el), 'xyz': [int(round(x * 100)) for x in P.flatten()], 'bonds': [int(x) for b in bonds for x in b]}


def small(row):
    key, chebi, label = row
    from rdkit import Chem
    from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors
    r = json.loads(get(f'https://www.ebi.ac.uk/chebi/backend/api/public/es_search/?size=5&term=CHEBI:{chebi}'))['results']
    s = next(h['_source'] for h in r if h['_source']['chebi_accession'] == f'CHEBI:{chebi}')
    # The search index drops the hydrogen on some ring nitrogens, so the InChI is the fallback.
    m = Chem.MolFromSmiles(s['smiles']) or Chem.MolFromInchi(s['inchi'])
    assert rdMolDescriptors.CalcMolFormula(m).split('+')[0] == s['formula'], (key, rdMolDescriptors.CalcMolFormula(m), s['formula'])
    where = f'CHEBI:{chebi}'
    if key in JOIN:
        site, acid, formula, where = JOIN[key]; hits = m.GetSubstructMatches(Chem.MolFromSmarts(site)); assert len(hits) == 1, (key, 'expected one free CH2OH', hits)
        a = Chem.MolFromSmiles(acid); both = Chem.RWMol(Chem.CombineMols(m, a)); at = m.GetNumAtoms(); c = next(x.GetIdx() for x in a.GetAtomWithIdx(0).GetNeighbors())
        both.AddBond(hits[0][1], at + c, Chem.BondType.SINGLE); both.RemoveAtom(at); m = both.GetMol(); Chem.SanitizeMol(m); m = Chem.MolFromSmiles(Chem.MolToSmiles(m)); assert rdMolDescriptors.CalcMolFormula(m).split('+')[0] == formula, rdMolDescriptors.CalcMolFormula(m)
    h = Chem.AddHs(m); p = AllChem.ETKDGv3(); p.randomSeed = 7; p.useRandomCoords = m.GetNumAtoms() > 60
    ids = list(AllChem.EmbedMultipleConfs(h, 1 if m.GetNumAtoms() > 60 else 12, p)); assert ids, key
    if AllChem.MMFFHasAllMoleculeParams(h): res = AllChem.MMFFOptimizeMoleculeConfs(h, maxIters=1500)
    else: res = AllChem.UFFOptimizeMoleculeConfs(h, maxIters=1500)
    best = ids[int(np.argmin([e for _, e in res]))]; k = Chem.RemoveHs(h); Chem.Kekulize(k)
    P = face(k.GetConformer(best).GetPositions())
    return pack(key, label, where, rdMolDescriptors.CalcMolFormula(m), round(Descriptors.MolWt(m), 1), [a.GetSymbol() for a in k.GetAtoms()], P,
                [(b.GetBeginAtomIdx(), b.GetEndAtomIdx(), int(b.GetBondTypeAsDouble())) for b in k.GetBonds()])


PROTEINS = [('miraculin', 'Miraculin', 'P13087', 30, ''), ('rubisco', 'RuBisCO, one large chain', 'A9L9A4', 1, ', one of its sixteen chains')]


def protein(key, label, acc, first, note):
    meta = json.loads(get(f'https://alphafold.ebi.ac.uk/api/prediction/{acc}'))[0]; pdb = get(meta['pdbUrl']).decode()
    ca, sg = {}, {}
    for l in pdb.splitlines():
        if l.startswith('ATOM') and l[12:16].strip() in ('CA', 'SG'): (ca if l[12:16].strip() == 'CA' else sg)[int(l[22:26])] = (np.array([float(l[30:38]), float(l[38:46]), float(l[46:54])]), l[17:20], float(l[60:66]))
    keep = [i for i in sorted(ca) if i >= first]; at = {i: k for k, i in enumerate(keep)}; P = face(np.array([ca[i][0] for i in keep]))
    bonds = [(k, k + 1, 1) for k in range(len(keep) - 1)] + [(at[i], at[j], 1) for i in sg for j in sg if i < j and i in at and j in at and np.linalg.norm(sg[i][0] - sg[j][0]) < 2.6]
    print(key, len(keep), 'residues,', len(bonds) - len(keep) + 1, 'disulfide bridges, mean pLDDT', round(float(np.mean([ca[i][2] for i in keep])), 1))
    return pack(key, label, f'UniProt {acc}, AlphaFold DB', f'{len(keep)} amino acids{note}', None, ['S' if ca[i][1] == 'CYS' else 'N' if ca[i][1] in ('HIS',) else 'C' for i in keep], P, bonds, 'protein')


CRYSTALS = [('starch-coil', 'Starch, one coil of its chain', '1C58', 'A', range(1, 14), '13 glucose units')]


def crystal(key, label, entry, chain, units, formula):
    """A stretch of a sugar chain as measured. Its channel opens toward the reader."""
    import shlex
    cif = get(f'https://files.rcsb.org/download/{entry}.cif').decode().splitlines(); cols = [l.strip().split('.')[1] for l in cif if l.startswith('_atom_site.')]
    rows = [dict(zip(cols, shlex.split(l))) for l in cif if l.startswith('HETATM')]
    last = max(int(a['auth_seq_id']) for a in rows if a['label_asym_id'] == chain and a['label_comp_id'] == 'GLC')
    # Unit i hands its O4 to unit i + 1, so the oxygen that closes the first unit belongs to the one before it.
    keep = [a for a in rows if a['label_asym_id'] == chain and a['label_comp_id'] == 'GLC' and a['type_symbol'] != 'H' and a['label_alt_id'] in '.1'
            and (int(a['auth_seq_id']) in units or (a['label_atom_id'] == 'O4' and int(a['auth_seq_id']) == (units[0] - 2) % last + 1))]
    P = np.array([[float(a[f'Cartn_{c}']) for c in 'xyz'] for a in keep]); el = [a['type_symbol'] for a in keep]
    D = np.linalg.norm(P[:, None] - P[None], axis=2); bonds = [(i, j, 1) for i in range(len(P)) for j in range(i + 1, len(P)) if D[i, j] < 1.68 and not el[i] == el[j] == 'O']
    assert len(el) == 11 * len(units) + 1 and len(bonds) == 12 * len(units), (key, len(el), len(bonds))
    link = np.array([p for p, a in zip(P, keep) if a['label_atom_id'] == 'O4']); step = link[6:] - link[:-6]; z = step.mean(0) / np.linalg.norm(step.mean(0))
    x = np.cross([0.3, 1, 0.2], z); x /= np.linalg.norm(x); y = np.cross(z, x); Q = (P - P.mean(0)) @ np.array([z, x, y]).T
    t = np.radians(72); Q = Q @ np.array([[np.cos(t), 0, -np.sin(t)], [0, 1, 0], [np.sin(t), 0, np.cos(t)]]).T
    Q -= (Q.max(0) + Q.min(0)) / 2
    # Molecule.tsx comes to rest turned by these two angles. Undo them, so the coil rests with its channel open to the reader.
    a, b = -0.32, 0.735; M = np.array([[np.cos(b), 0, np.sin(b)], [np.sin(a) * np.sin(b), np.cos(a), -np.sin(a) * np.cos(b)], [-np.cos(a) * np.sin(b), np.sin(a), np.cos(a) * np.cos(b)]]); Q = Q @ M
    return pack(key, label, f'Measured by X-ray in a ring-shaped relative of starch, PDB {entry}', formula, None, el, Q, bonds, 'crystal')

if __name__ == '__main__':
    dst = os.path.join(ROOT, 'src/data/molecules.json'); have = {} if '--fresh' in sys.argv or not os.path.exists(dst) else json.load(open(dst))
    with ProcessPoolExecutor(3) as ex: new = dict(ex.map(small, [r for r in LIST if r[0] not in have]))
    for row in PROTEINS:
        if row[0] not in have: k, v = protein(*row); new[k] = v
    for row in CRYSTALS:
        if row[0] not in have: k, v = crystal(*row); new[k] = v
    out = {k: new.get(k) or have[k] for k in [r[0] for r in LIST + PROTEINS + CRYSTALS]}
    json.dump(out, open(dst, 'w'), separators=(',', ':'))
    print(len(out), 'molecules', os.path.getsize(dst), 'bytes'); print({k: v['formula'] for k, v in out.items()})
