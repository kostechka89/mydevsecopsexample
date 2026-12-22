import argparse
import hashlib
import json
import py_compile
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def smoke(directory):
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp)/'report.html'
        subprocess.run([sys.executable, 'app.py', 'sample.csv', '--output', str(output)], cwd=directory, check=True)
        assert 'Total: 24.70' in output.read_text()
    print('Application smoke: PASS')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['build', 'smoke', 'deploy'])
    p.add_argument('artifact', nargs='?', default='dist/application.zip')
    args = p.parse_args()
    artifact = ROOT / args.artifact
    if args.action == 'build':
        py_compile.compile(str(ROOT/'app.py'), doraise=True)
        artifact.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(artifact, 'w') as z:
            for name in ['app.py', 'requirements.txt', 'sample.csv']:
                file = ROOT/name
                z.write(file, name)
        print('Build: PASS', artifact.name)
    elif args.action == 'smoke':
        with tempfile.TemporaryDirectory() as temp:
            with ZipFile(artifact) as z: z.extractall(temp)
            smoke(temp)
    else:
        dest = ROOT/'deploy'
        if dest.exists(): shutil.rmtree(dest)
        dest.mkdir()
        with ZipFile(artifact) as z: z.extractall(dest)
        smoke(dest)
        manifest = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in dest.iterdir() if f.is_file()}
        (dest/'manifest.json').write_text(json.dumps(manifest, indent=2))
        print('Educational deploy: PASS')
if __name__ == '__main__':
    main()
