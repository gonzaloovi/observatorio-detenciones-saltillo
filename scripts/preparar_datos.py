"""Prepara data/colonias.json para el mapa de detenciones en Saltillo.
import warnings; warnings.filterwarnings("ignore")

Entradas: data/base.csv (base unificada anonimizada) y data/2023.xlsx (hoja 'Hoja 14',
polígonos de colonias en UTM 14N con población y marginación CONAPO 2020).
"""
import json, re, sys, unicodedata
import numpy as np, pandas as pd
from shapely import wkt
from shapely.ops import unary_union
from shapely import transform as stransform
from pyproj import Transformer

OUT = sys.argv[1] if len(sys.argv) > 1 else 'site/data'

def norm(s):
    if not isinstance(s, str): return ''
    s = unicodedata.normalize('NFKD', s); s = ''.join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r'[^A-Z0-9 ]', ' ', s.upper())
    s = re.sub(r'\b(COL|COLONIA|FRACC|FRACCIONAMIENTO|FRAC|EJIDO|EJ|AMPLIACION|AMPL|AMP|INFONAVIT|INF|LA|LAS|LOS|EL|DE|DEL)\b', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    if s in ('ZONA CENTRO', 'CENTRO', 'ZONA CENTRO SALTILLO') or s.startswith('ZONA CENTRO'): s = 'ZONA CENTRO'
    if s == 'PUEBLO INSURGENTE': s = 'PUEBLO INSURGENTES'
    return ALIAS.get(s, s)

# Equivalencias revisadas a mano entre como se captura la colonia y el catálogo.
# Revisar con conocimiento local antes de publicar.
ALIAS = {
    'MIRASIERRA': 'CIUDAD MIRASIERRA', 'MIRASEIRRA': 'CIUDAD MIRASIERRA',
    'NUEVA MIRASIERRA': 'NUEVO MIRASIERRA',
    'ZARAGOZA 2O SECTOR': 'ZARAGOZA', 'ZARAGOZA 4O SECTOR': 'ZARAGOZA', 'ZARAGOZA TERCER SECTOR': 'ZARAGOZA',
    'RODRIGUEZ GUAYULERA': 'GUAYULERA', 'TOPOCHICO': 'TOPO CHICO',
    'NAZARIO ORTIZ GARZA': 'NAZARIO S ORTIZ GARZA', 'NAZARIO SAN ORTIZ GARZA': 'NAZARIO S ORTIZ GARZA',
    'ESPINOZA MIRELES': 'GUSTAVO ESPINOZA MIRELES', 'ISABEL AMALIA': 'ISABEL AMALIA DAVILA',
    'ISABELES': 'HACIENDA ISABELES', 'CIUDAD SATELITE NORTE': 'SATELITE NORTE',
}

# --- grupos de motivo para el mapa (10) ---
GRUPOS = {
 'Alteración del orden público (AOP)': 'aop',
 'Petición familiar': 'pf',
 'Alcohol / tóxicos en vía pública': 'alc',
 'Riña': 'rina',
 'Otras faltas de convivencia': 'aop',
 'Posesión / narcomenudeo': 'drog',
 'Tránsito (art. 67, conducción, hechos viales)': 'tran',
 'Lesiones y amenazas': 'les',
 'Robo y delitos patrimoniales': 'pat',
 'Daños': 'pat',
 'Violencia familiar': 'vf',
}
GKEYS = ['aop', 'pf', 'alc', 'rina', 'drog', 'tran', 'les', 'pat', 'vf', 'otro']
PERIODOS = ['2020', '2021', '2022', '2023']  # 2023 = solo enero

b = pd.read_csv('data/base.csv', dtype={'id_persona': str})
VECES = b.id_persona.value_counts()  # detenciones por persona en toda la base
b['veces'] = b.id_persona.map(VECES)
b = b[b.colonia.notna()]
b['col'] = b.colonia.map(norm)
b = b[b.col.str.len() > 1]
b['g'] = b.categoria.map(GRUPOS).fillna('otro')

# --- catálogo y geometría ---
g = pd.read_excel('data/2023.xlsx', sheet_name='Hoja 14')
g = g[g.NOM_MUN == 'Saltillo'].copy()
g['col'] = g.COLONIA.map(norm)
tr = Transformer.from_crs(32614, 4326, always_xy=True)
feats = []
for col, x in g.groupby('col'):
    geom = unary_union([wkt.loads(w) for w in x.wkt_geom]).buffer(0)
    geom = stransform(geom, lambda c: np.column_stack(tr.transform(c[:,0], c[:,1]))).simplify(0.00012, preserve_topology=True)
    pob = float(x.POBTOT.sum())
    gm = x.loc[x.POBTOT.idxmax(), 'GM_2020']
    nombres = sorted(set(x.COLONIA.astype(str)))
    feats.append(dict(col=col, geom=geom, pob=pob, gm=gm if isinstance(gm, str) else None, nombre=' / '.join(nombres[:3])))
cat = pd.DataFrame(feats)
match = b.col.isin(set(cat.col))
print('registros con colonia', len(b), 'empatados', round(match.mean(), 3))

bm = b[match]
counts = bm.groupby(['col', 'anio', 'g']).size()
out = []
for f in feats:
    c = f['col']; sub = bm[bm.col == c]
    m = {p: [int(counts.get((c, int(p), k), 0)) for k in GKEYS] for p in PERIODOS}
    n = len(sub)
    pers = sub.id_persona.dropna()
    vc = pers.value_counts()
    edad = sub.edad.dropna()
    props = {
        'id': c, 'nombre': f['nombre'], 'pob': round(f['pob']), 'gm': f['gm'],
        'm': m, 'n': n,
        'muj': int((sub.sexo == 'F').sum()),
        'men': int((edad < 18).sum()),
        'ed': float(edad.median()) if len(edad) else None,
        'jc': int((sub.disposicion == 'JC').sum()),
        'per': int(len(vc)), 'idn': int(sub.id_persona.notna().sum()), 'rep': int((sub.veces >= 2).sum()),
        'noc': int(sub.hora.isin([20, 21, 22, 23, 0, 1, 2, 3, 4, 5]).sum()), 'hn': int(sub.hora.notna().sum()),
    }
    out.append({'type': 'Feature', 'properties': props, 'geometry': json.loads(json.dumps(f['geom'].__geo_interface__))})

def rnd(o):
    if isinstance(o, float): return round(o, 5)
    if isinstance(o, (list, tuple)): return [rnd(i) for i in o]
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
    return o
fc = {'type': 'FeatureCollection', 'features': [rnd(f) for f in out]}
import os; os.makedirs(OUT, exist_ok=True)
json.dump(fc, open(f'{OUT}/colonias.geojson', 'w'), ensure_ascii=False, separators=(',', ':'))

# resumen municipal (incluye registros sin colonia empatada) y lista de no empatadas
tot = b.groupby(['anio', 'g']).size()
resumen = {
    'grupos': GKEYS, 'periodos': PERIODOS,
    'total_con_colonia': int(len(b)), 'empatados': int(match.sum()),
    'municipio': {p: [int(tot.get((int(p), k), 0)) for k in GKEYS] for p in PERIODOS},
}
json.dump(resumen, open(f'{OUT}/resumen.json', 'w'), ensure_ascii=False)
ne = b[~match].col.value_counts()
ne.rename('registros').to_csv(f'{OUT}/colonias_sin_empatar.csv', index_label='colonia_normalizada')
print('poligonos', len(out), 'con detenciones', sum(1 for f in out if f['properties']['n'] > 0))
print('sin empatar top:', ne.head(15).to_dict())
