#!/usr/bin/env python3
"""Converts the latest DSi release of TWiLight Menu++ and its add-ons to ZIP files
that the modified Kekatsu in this repository can install, and writes its
database file.

Usage: build_update.py <owner/repo> <output dir> [--force]

Outputs "new=true" to $GITHUB_OUTPUT if there is a new version to publish.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

UPSTREAM = 'DS-Homebrew/TWiLightMenu'
DB_FILE = Path('db.txt')

# For each package:
# - What the official guide says to copy when updating. hiyaCFW users also need
#   "title", Kekatsu only installs it if hiyaCFW is present.
# - Files that must exist. If they don't, the package has changed and needs to be
#   reviewed.
PACKAGES = (
    {
        'title': 'TWiLight Menu++ (DSi)',
        'asset': 'TWiLightMenu-DSi.7z',
        'wanted': ('_nds/', 'BOOT.NDS', 'title/'),
        'required': ('BOOT.NDS', '_nds/TWiLightMenu/main.srldr',
                     '_nds/nds-bootstrap-release.nds'),
    },
    {
        'title': 'Add-on: Virtual Console',
        'asset': 'AddOn-VirtualConsole-DSi-or-Flashcard.7z',
        'wanted': ('_nds/',),
        'required': ('_nds/TWiLightMenu/addons/Virtual Console',),
    },
    {
        'title': 'Add-on: Multimedia',
        'asset': 'AddOn-Multimedia.7z',
        'wanted': ('_nds/',),
        'required': ('_nds/TWiLightMenu/addons/Multimedia',),
    },
)


def request(url):
    headers = {'User-Agent': 'twilight-dsi-updater'}
    token = os.environ.get('GITHUB_TOKEN')
    if token and url.startswith('https://api.github.com/'):
        headers['Authorization'] = f'Bearer {token}'
    return urllib.request.urlopen(
        urllib.request.Request(url, headers=headers), timeout=120)


def latest_release():
    with request(f'https://api.github.com/repos/{UPSTREAM}/releases/latest') as r:
        release = json.load(r)
    tag = release['tag_name']
    if not re.fullmatch(r'v[0-9][0-9A-Za-z.\-]*', tag):
        sys.exit(f'Unexpected version name: {tag!r}')
    urls = {a['name']: a['browser_download_url'] for a in release['assets']}
    missing = [p['asset'] for p in PACKAGES if p['asset'] not in urls]
    if missing:
        # They may still be uploading. The next run will try again.
        print(f'{tag} has no {missing} yet')
        return None, None
    return tag, urls


def is_published(version):
    if not DB_FILE.exists():
        return False
    lines = DB_FILE.read_text().splitlines()
    entries = [line.split(lines[1]) for line in lines[2:]]
    published = {(e[0], e[3]) for e in entries}
    return published == {(p['title'], version) for p in PACKAGES}


def make_zip(package, source, dest):
    files = sorted(p for p in source.rglob('*') if p.is_file())
    names = [p.relative_to(source).as_posix() for p in files]

    missing = [n for n in package['required'] if n not in names]
    if missing:
        sys.exit(f"Files missing from {package['asset']}: {missing}")

    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path, name in zip(files, names):
            if name.startswith(package['wanted']):
                z.write(path, name)

    with zipfile.ZipFile(dest) as z:
        if z.testzip() is not None:
            sys.exit(f'{dest.name} is damaged')
        print(f'{dest.name}: {len(z.namelist())} files, '
              f'{dest.stat().st_size} bytes')


def convert(package, url, dest):
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / package['asset']
        with request(url) as r, open(archive, 'wb') as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        source = Path(tmp) / 'files'
        subprocess.run(['7z', 'x', '-y', f'-o{source}', str(archive)],
                       check=True, stdout=subprocess.DEVNULL)
        make_zip(package, source, dest)


def main():
    repo, out_dir = sys.argv[1], Path(sys.argv[2])

    version, urls = latest_release()
    if version is None:
        return
    if is_published(version) and '--force' not in sys.argv:
        print(f'{version} is already published')
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    tag = f'twilight-{version}'
    lines = ['1', ',']

    for package in PACKAGES:
        name = f"{package['asset'].removesuffix('.7z')}-{version}.zip"
        dest = out_dir / name
        convert(package, urls[package['asset']], dest)
        lines.append(','.join([
            package['title'], 'sdroot', 'ANY', version, 'DS-Homebrew',
            f'https://github.com/{repo}/releases/download/{tag}/{name}',
            name, str(dest.stat().st_size), '']))

    DB_FILE.write_text('\n'.join(lines) + '\n')

    if output := os.environ.get('GITHUB_OUTPUT'):
        with open(output, 'a') as f:
            f.write(f'new=true\nversion={version}\ntag={tag}\n')


if __name__ == '__main__':
    main()
