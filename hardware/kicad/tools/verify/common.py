"""Shared bits for the verification scripts: paths, downloads, KiCad calls, a pass/fail tally."""
import os, subprocess, sys, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.dirname(os.path.dirname(HERE))
HARDWARE = os.path.dirname(KICAD)
CACHE = os.path.join(HERE, '.cache')          # downloads and generated files, not committed
APP = '/Applications/KiCad/KiCad.app/Contents'
CLI = f'{APP}/MacOS/kicad-cli'
PY = f'{APP}/Frameworks/Python.framework/Versions/Current/bin/python3'
sys.path.insert(0, os.path.dirname(HERE))
os.makedirs(CACHE, exist_ok=True)

def cli(*a):
    r = subprocess.run([CLI, *a], capture_output=True, text=True)
    if r.returncode: sys.exit(f'kicad-cli {" ".join(a)}\n{r.stdout}{r.stderr}')

def fetch(name, url):
    """Download once into the cache; a zip is unpacked into a folder of the same name. Returns the path."""
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=120).read()
        with open(path, 'wb') as f: f.write(data)
    if not zipfile.is_zipfile(path): return path
    out = os.path.splitext(path)[0]
    if not os.path.isdir(out): zipfile.ZipFile(path).extractall(out)
    return out

failed = []
def check(ok, what):
    print(('PASS  ' if ok else 'FAIL  ') + what)
    if not ok: failed.append(what)
def finish():
    print(f'\n{len(failed)} failed' if failed else '\nall passed'); sys.exit(1 if failed else 0)
