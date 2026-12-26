#!/usr/bin/env python3
"""Converts the latest DSi release of TWiLight Menu++ and its add-ons to ZIP files
that the modified Kekatsu in this repository can install, and writes its
database file.

Usage: build_update.py <owner/repo> <output dir> [--force]

Outputs "new=true" to $GITHUB_OUTPUT if there is a new version to publish, and
"mod=true" if the live music mod has to be published. The mod replaces programs of
one exact version of TWiLight Menu++, so it is only listed next to that version.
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

MOD_DIR = Path('mods/live-music')
MOD_TITLE = 'Mod: Live DSi Music'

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


def published_lines():
    """Returns the lines of the current list by title"""
    if not DB_FILE.exists():
        return {}
    lines = DB_FILE.read_text().splitlines()
    return {line.split(lines[1])[0]: line for line in lines[2:]}


def is_published(version, current):
    return all(p['title'] in current
               and current[p['title']].split(',')[3] == version for p in PACKAGES)


def mod_version(version):
    """Returns the version of the mod, or None if it was not built for this
    version of TWiLight Menu++"""
    if (MOD_DIR / 'twilight-version.txt').read_text().strip() != version:
        return None
    return f"{version}-m{(MOD_DIR / 'revision.txt').read_text().strip()}"


def make_mod_zip(dest):
    source = MOD_DIR / 'files'
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(p for p in source.rglob('*') if p.is_file()):
            # Sounds belong to Nintendo and must never be published
            if path.suffix != '.srldr':
                sys.exit(f'Unexpected file in the mod: {path}')
            z.write(path, path.relative_to(source).as_posix())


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
    force = '--force' in sys.argv
    current = published_lines()
    new = force or not is_published(version, current)
    mod = mod_version(version)
    new_mod = mod is not None and (
        force or MOD_TITLE not in current
        or current[MOD_TITLE].split(',')[3] != mod)
    if mod is None:
        print(f'The live music mod has not been built for {version} yet')
    if not new and not new_mod:
        print(f'{version} is already published')
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    tag = f'twilight-{version}'
    lines = ['1', ',']

    def add(title, entry_version, author, entry_tag, dest):
        lines.append(','.join([
            title, 'sdroot', 'ANY', entry_version, author,
            f'https://github.com/{repo}/releases/download/{entry_tag}/{dest.name}',
            dest.name, str(dest.stat().st_size), '']))

    for package in PACKAGES:
        if new:
            dest = out_dir / f"{package['asset'].removesuffix('.7z')}-{version}.zip"
            convert(package, urls[package['asset']], dest)
            add(package['title'], version, 'DS-Homebrew', tag, dest)
        else:
            lines.append(current[package['title']])

    mod_tag = f'live-music-{mod}'
    if new_mod:
        mod_out = out_dir / 'mod'
        mod_out.mkdir(exist_ok=True)
        dest = mod_out / f'LiveDSiMusic-{mod}.zip'
        make_mod_zip(dest)
        add(MOD_TITLE, mod, 'FensBK', mod_tag, dest)
    elif mod is not None:
        lines.append(current[MOD_TITLE])

    DB_FILE.write_text('\n'.join(lines) + '\n')

    if output := os.environ.get('GITHUB_OUTPUT'):
        with open(output, 'a') as f:
            f.write(f'version={version}\ntag={tag}\n'
                    f'new={str(new).lower()}\nmod={str(new_mod).lower()}\n'
                    f'mod_version={mod}\nmod_tag={mod_tag}\n')


if __name__ == '__main__':
    main()
