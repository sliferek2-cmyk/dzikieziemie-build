"""Isolated test of the field map on the Windows machine used by run 21."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

HOME = Path(__file__).resolve().parent
ROOT = Path(r'D:\dz\Builds')
ENGINE = Path(r'D:\EPIC\UE_5.9')
BASE = 'b6dd79179bcf4c890f8e1223903f9139d332a9bd'
PATCH = HOME / '01-Mapa-po-FieldMouse.patch'
EXPECTED = '308d6a71a40d3e23c4d764e5bac921639d0111eceb887a529f7d3335bb8db7b9'
INI = 'unreal/SurvivalStarter/Config/DefaultEngine.ini'
ASSETS = 'unreal/SurvivalStarter/Content/'


def plain(path):
    """Reject symlinks, junctions and other reparse points before copying a path."""
    st = path.lstat()
    if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 1024:
        raise ValueError(f'Linked path: {path.name}')
    return path


def local_file(root, name):
    """Accept only regular files in the expected local subtree."""
    if '..' in name or not re.fullmatch(r'[A-Za-z0-9._/-]+', name) or name.startswith('/'):
        raise ValueError('Unexpected local file name')
    p = root
    for part in name.split('/'):
        p = plain(p / part)
    if not p.is_file():
        raise ValueError('Expected regular file')
    return p


def git(repo, *args):
    """Run Git with read-only index access on the source side, keeping LF line endings."""
    return subprocess.check_output(
        ['git', '--no-optional-locks', '-C', str(repo), '-c', 'core.autocrlf=false', *args],
        env=dict(os.environ, GIT_TERMINAL_PROMPT='0')).decode('utf-8').rstrip('\n')


def prepare(root, patch, base):
    """Reproduce the installed FieldMouse source in a separate directory and apply only the map delta."""
    data = plain(patch).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise ValueError('Patch checksum mismatch')
    good = plain(plain(root) / 'DzikieZiemie')
    origin = plain(good / 'src')
    plain(origin / '.git')
    marker = plain(good / '.dz-managed').read_text(encoding='ascii').strip()
    if marker != base or git(origin, 'rev-parse', 'HEAD') != base:
        raise ValueError('Installed version differs from run 21. No build started.')
    changes = git(origin, 'diff', '--name-only', 'HEAD', '--')
    if changes not in ('', INI):
        raise ValueError('Existing local edits require review')
    extra = git(origin, 'ls-files', '-z', '--others', '--exclude-standard', '--', ASSETS)
    copies = [(n, local_file(origin, n)) for n in extra.split('\0') if n and n.startswith(ASSETS)]
    tmp = Path(tempfile.mkdtemp(prefix='map-', dir=str(root)))
    print('Katalog testu:', tmp, flush=True)
    src = tmp / 'src'
    src.mkdir()
    git(src, 'init', '-q')
    git(src, 'fetch', '-q', '--depth=1', '--no-tags', str(origin), 'HEAD')
    if git(src, 'rev-parse', 'FETCH_HEAD') != base:
        raise ValueError('Installed version changed during copy')
    git(src, 'checkout', '-q', '--detach', 'FETCH_HEAD')
    # Never follow links introduced by the checked-out tree while adding content.
    for folder, dirs, files in os.walk(src):
        for name in dirs + files:
            plain(Path(folder) / name)
    delta = tmp / 'map.patch'
    delta.write_bytes(data)
    git(src, 'apply', '--check', '--index', str(delta))
    git(src, 'apply', '--index', str(delta))
    for name, file in copies:
        dest = src / name
        if dest.exists():
            raise ValueError('Local content collides with test source')
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, dest)
    if changes:
        shutil.copyfile(local_file(origin, INI), src / INI)
    return tmp


def duel_tests(windows, output, env):
    """Run the same two arena forms as the previous Win64 build, with dedicated logs."""
    exe = windows / 'SurvivalStarter/Binaries/Win64/SurvivalStarter.exe'
    for form in (0, 1):
        log = output / f'duel-{form}.log'
        args = [str(exe), '/Game/Maps/SurvivalMap', '-Dolina1000', '-DuelArena', '-DZOrcs',
                '-DZCheck', '-DuelQA', f'-DuelForm={form}', '-DuelRagTest',
                '-UseFixedTimeStep', '-FPS=60', '-dx11', '-RenderOffscreen', '-unattended',
                '-nosound', '-windowed', '-ResX=960', '-ResY=540', f'-abslog={log}']
        subprocess.run(args, cwd=exe.parent, env=env, check=True, timeout=240)
        text = log.read_text(encoding='utf-8-sig', errors='replace')
        if ('DuelQA result=PASS' not in text or
                re.search(r'Fatal error|Assertion failed|Shader compilation failures|DuelQA result=FAIL', text)):
            raise ValueError(f'DuelQA failed for form {form}')
        print(f'DuelQA PASS form={form}', flush=True)


def build(folder, engine):
    """Run the map first so its fresh-save check is independent of the two arena tests."""
    project = folder / 'src/unreal/SurvivalStarter'
    archive = folder / 'build'
    temp = folder / 'tmp'
    temp.mkdir()
    env = dict(os.environ, TEMP=str(temp), TMP=str(temp))
    log = folder / 'build.log'
    print('Kompilacja UE 5.9. Dziennik:', log, flush=True)
    with log.open('wb') as out:
        subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-File',
                        str(project / 'Build-Demo8.ps1'), '-EngineRoot', str(engine),
                        '-Archive', str(archive)], cwd=project, env=env, stdout=out,
                       stderr=subprocess.STDOUT, check=True)
    with log.open('rb') as lines:
        if any(b'Shader compilation failures' in line or
               (b'Failed to compile Material' in line and b'TreeWind' in line) for line in lines):
            raise ValueError('Shader error in build.log')
    windows = archive / 'Windows'
    for name in ('SurvivalStarter.exe', 'SurvivalStarter/Content/IronOrc.dzb',
                 'SurvivalStarter/Content/DZRide.bin', '3-Dolina-1km.bat'):
        if not (windows / name).stat().st_size:
            raise ValueError('Incomplete packaged game')
    if (windows / 'SurvivalStarter/Content/SkillArt.bgra').stat().st_size != 16777216:
        raise ValueError('Invalid UI atlas')
    print('Test mapy w nowej grze i po wczytaniu...', flush=True)
    subprocess.run([sys.executable, str(project / 'tests/portable/map_win64.py'), str(windows)],
                   cwd=project, env=env, check=True)
    duel_tests(windows, archive, env)
    stamp = datetime.now(timezone.utc).isoformat()
    revision = os.environ.get('GITHUB_SHA', 'local')
    if revision != 'local' and not re.fullmatch('[a-f0-9]{40}', revision):
        raise ValueError('Unexpected workflow revision')
    report = folder / 'Mapa-wyniki.zip'
    with zipfile.ZipFile(report, 'x', zipfile.ZIP_DEFLATED) as z:
        for phase in ('new', 'load'):
            for name in ('Mapa.png', 'MapaKlawiatura.png', 'MapaTrop.png', 'Poziomy.png', 'Chwyt.png'):
                z.write(archive / 'MapQA' / phase / name, f'{phase}/{name}')
        z.writestr('wersja.txt', f'Win64 Development UE 5.9\n{stamp}\nBuild {revision}\n'
                   f'Base {BASE}\nPatch SHA256 {EXPECTED}\n'
                   'HeroQA new + load PASS. DuelQA 0 + 1 PASS. Visual review pending.\n')
    return report


def main():
    """Never install a build or change the runner configuration or original repository."""
    if os.name != 'nt' or not (ENGINE / 'Engine/Build/BatchFiles/Build.bat').is_file():
        raise ValueError('Required Windows and UE 5.9 in D:\\EPIC\\UE_5.9')
    if not shutil.which('git') or not shutil.which('powershell.exe'):
        raise ValueError('Git and Windows PowerShell required')
    if shutil.disk_usage(ROOT).free < 12 * 1024**3:
        raise ValueError('Less than 12 GiB free on D')
    report = build(prepare(ROOT, PATCH, BASE), ENGINE)
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        # Stage only the closed archive of pictures. Keep settings, logs and saves on D.
        shutil.copyfile(report, HOME / report.name)
    print('PASS. Obejrzyj zrzuty:', report, flush=True)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print('STOP:', error, file=sys.stderr)
        sys.exit(1)
