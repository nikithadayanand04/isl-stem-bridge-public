"""Download the film's CC0 assets from Poly Haven (polyhaven.com, licence CC0) into film/assets/polyhaven.
Data files only (glTF/bin/jpg/exr); nothing downloaded is executed.

  python3 film/tools/fetch_polyhaven.py
"""
import json
import os
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DEST = os.path.join(ROOT, 'film', 'assets', 'polyhaven')
UA = {'User-Agent': 'isl-film-builder'}
HDRIS = {'garden_nook': '4k'}
MODELS = ['pachira_aquatica_01', 'calathea_orbifolia_01', 'anthurium_botany_01', 'shrub_02', 'shrub_04', 'fern_02',
          'grass_medium_01', 'celandine_01', 'root_cluster_01', 'tree_stump_01']
TEXTURES = ['forest_ground_04', 'stony_dirt_path', 'excavated_soil_wall']
TEX_MAPS = {'Diffuse': 'diff', 'nor_gl': 'nor', 'Rough': 'rough', 'Displacement': 'disp', 'AO': 'ao'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def save(url, path):
    if os.path.exists(path):
        return 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url)
    with open(path, 'wb') as fh:
        fh.write(data)
    return len(data)


total = 0
for name, res in HDRIS.items():
    f = json.loads(get(f'https://api.polyhaven.com/files/{name}'))['hdri'][res]['exr']
    total += save(f['url'], os.path.join(DEST, 'hdri', f'{name}_{res}.exr'))
for name in MODELS:
    g = json.loads(get(f'https://api.polyhaven.com/files/{name}'))['gltf']['2k']['gltf']
    d = os.path.join(DEST, 'models', name)
    total += save(g['url'], os.path.join(d, os.path.basename(g['url'])))
    for rel, inc in g.get('include', {}).items():
        total += save(inc['url'], os.path.join(d, rel))
for name in TEXTURES:
    info = json.loads(get(f'https://api.polyhaven.com/files/{name}'))
    for key, short in TEX_MAPS.items():
        if key in info and '2k' in info[key]:
            fmt = 'jpg' if 'jpg' in info[key]['2k'] else next(iter(info[key]['2k']))
            u = info[key]['2k'][fmt]['url']
            total += save(u, os.path.join(DEST, 'textures', name, f'{short}.{fmt}'))
    print('texture', name, 'ok')
print(f'downloaded {total / 1e6:.1f} MB into {DEST}')
json.dump({'source': 'https://polyhaven.com', 'license': 'CC0', 'hdris': HDRIS, 'models': MODELS, 'textures': TEXTURES},
          open(os.path.join(DEST, 'CREDITS.json'), 'w'), indent=1)
