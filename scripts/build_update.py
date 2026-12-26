#!/usr/bin/env python3
"""Converts the latest DSi release of TWiLight Menu++ to a ZIP file that the
modified Kekatsu in this repository can install, and writes its database file.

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
ASSET = 'TWiLightMenu-DSi.7z'
DB_FILE = Path('db.txt')

# What the official guide says to copy when updating (hiyaCFW users also need
# "title", Kekatsu only installs it if hiyaCFW is present).
WANTED = ('_nds/', 'BOOT.NDS', 'title/')
# If any of these is missing the package has changed and needs to be reviewed.
REQUIRED = ('BOOT.NDS', '_nds/TWiLightMenu/main.srldr',
            '_nds/nds-bootstrap-release.nds')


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
    for asset in release['assets']:
        if asset['name'] == ASSET:
            return tag, asset['browser_download_url']
    # The files may still be uploading. The next run will try again.
    print(f'{tag} has no {ASSET} yet')
    return None, None


def published_version():
    if not DB_FILE.exists():
        return None
    lines = DB_FILE.read_text().splitlines()
    return lines[2].split(lines[1])[3] if len(lines) > 2 else None


def make_zip(source, dest):
    files = sorted(p for p in source.rglob('*') if p.is_file())
    names = [p.relative_to(source).as_posix() for p in files]

    missing = [n for n in REQUIRED if n not in names]
    if missing:
        sys.exit(f'Files missing from {ASSET}: {missing}')

    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path, name in zip(files, names):
            if name.startswith(WANTED):
                z.write(path, name)

    with zipfile.ZipFile(dest) as z:
        if z.testzip() is not None:
            sys.exit('The new ZIP file is damaged')
        print(f'{len(z.namelist())} files, {dest.stat().st_size} bytes')


def main():
    repo, out_dir = sys.argv[1], Path(sys.argv[2])

    version, url = latest_release()
    if version is None:
        return
    if version == published_version() and '--force' not in sys.argv:
        print(f'{version} is already published')
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f'TWiLightMenu-DSi-{version}.zip'

    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / ASSET
        with request(url) as r, open(archive, 'wb') as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        source = Path(tmp) / 'files'
        subprocess.run(['7z', 'x', '-y', f'-o{source}', str(archive)],
                       check=True, stdout=subprocess.DEVNULL)
        make_zip(source, zip_path)

    tag = f'twilight-{version}'
    fields = ['TWiLight Menu++ (DSi)', 'sdroot', 'ANY', version, 'DS-Homebrew',
              f'https://github.com/{repo}/releases/download/{tag}/{zip_path.name}',
              zip_path.name, str(zip_path.stat().st_size), '']
    DB_FILE.write_text('1\n,\n' + ','.join(fields) + '\n')

    if output := os.environ.get('GITHUB_OUTPUT'):
        with open(output, 'a') as f:
            f.write(f'new=true\nversion={version}\ntag={tag}\nzip={zip_path}\n')


if __name__ == '__main__':
    main()
