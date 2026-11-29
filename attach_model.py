"""Copy the original inference code and frozen weights; never change the source repo."""
import argparse
import shutil
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('repository', type=Path)
args = parser.parse_args()
source = args.repository.expanduser().resolve()
target = Path(__file__).resolve().parent / 'model_a_source'
files = ['live_model_a.py', 'models/model_a_v1/model.pt', 'models/model_a_v1/scaler.json']
for name in files:
    if not (source / name).is_file():
        parser.error(f'Missing {name} in {source}')
if not (source / 'src/model_a').is_dir():
    parser.error('Missing src/model_a')
if target.exists():
    parser.error(f'{target} already exists. Move it aside before attaching another model.')
for name in files:
    dest = target / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source / name, dest)
shutil.copytree(source / 'src/model_a', target / 'src/model_a', ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.env', '.env.*'))
print(f'Model attached at {target}')
