"""Skachivayu Kingfisher 2.19.1, proveryayu SHA256 i sobirayu obraz."""
import hashlib
from pathlib import Path
import subprocess
import tarfile
import tempfile
import urllib.request

VERSION = '2.19.1'
SHA256 = '3449ba41007df91e6774a816dd64cc9385900a304ef3cbb58ab61e0a83448e1c'
folder = Path(__file__).resolve().parent / 'image'
with tempfile.TemporaryDirectory() as tmp:
    archive = Path(tmp) / 'kingfisher.tgz'
    urllib.request.urlretrieve(f'https://github.com/mongodb/kingfisher/releases/download/v{VERSION}/kingfisher-linux-x64.tgz', archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError('SHA256 ne sovpal')
    with tarfile.open(archive) as tar:
        tar.extractall(folder, filter='data')
subprocess.run(['docker', 'build', '-t', f'practice5-kingfisher:{VERSION}', str(folder)], check=True)
