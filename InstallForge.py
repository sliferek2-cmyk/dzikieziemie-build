"""Promote a fresh Win64 build after packaged gameplay QA. Keep the previous install."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from MapaWin64 import ROOT, ENGINE, BASE, HOME, PATCH, INI, prepare, build, git, plain, local_file

FIX = HOME / '02-Test-zapisu-v9.patch'
SAVED = Path('Windows/SurvivalStarter/Saved')
GAME = 'DzikieZiemie'


def digest(path):
    """Stream large saves and the packaged executable."""
    h = hashlib.sha256()
    with plain(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.digest()


def check_tree(path):
    """Avoid copying or relocating linked directories on the runner."""
    plain(path)
    for folder, dirs, files in os.walk(path, onerror=raise_error):
        for name in dirs + files:
            plain(Path(folder) / name)


def raise_error(error):
    """Fail closed if a file cannot be enumerated."""
    raise error


def inactive():
    """Never stop a player's game or swap an active installation."""
    subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
                    "$ErrorActionPreference='Stop'; if (Get-Process | Where-Object {$_.ProcessName -like 'SurvivalStarter*'}) {throw 'Close the game before installing'}"], check=True)


def inventory(path):
    """Compare every saved file without printing private filenames."""
    if not path.exists():
        return {}
    check_tree(path)
    return {f.relative_to(path): digest(f) for f in path.rglob('*') if f.is_file()}


def verified_sources(origin, local):
    changes = git(origin, 'diff', '--name-only', 'HEAD', '--').splitlines()
    if not local:
        return not changes or changes == [INI]
    if set(changes) - {INI} != set(local) or git(origin, 'diff', '--cached', '--name-only', 'HEAD', '--'):
        return False
    return all(digest(local_file(origin, name)).hex() == expected for name, expected in local.items())


def promote(root, folder, rev, run, local=None):
    """Prepare a complete sibling directory, swap with rollback and verify the live result."""
    live = root / GAME
    backup = root / ('Previous-' + run)
    if backup.exists():
        raise ValueError('Backup destination exists')
    inactive()
    check_tree(live)
    origin = live / 'src'
    if (git(origin, 'rev-parse', 'HEAD') != BASE or
            (live / '.dz-managed').read_text('ascii').strip() != BASE or
            not verified_sources(origin, local)):
        raise ValueError('Installed sources changed during build')
    src = folder / 'src'
    if digest(origin / INI) != digest(src / INI):
        raise ValueError('Local configuration changed')
    windows = folder / 'Windows'
    (folder / 'build/Windows').rename(windows)
    saved = folder / SAVED
    if saved.exists():
        saved.rename(folder / 'build/QA-Saved')
    for name in ('Windows/LAN-Dolacz.bat', 'Windows/LAN-Host.bat', 'Windows/LAN.txt',
                 'Windows/Bohater.txt', 'WYTYCZNE-INTERFEJSU.md'):
        shutil.copy2(local_file(live, name), folder / name)
    shutil.copyfile(HOME / 'Poziomy.md', windows / 'Poziomy.md')
    for name in ('START-Dzikie-Ziemie.bat', 'SurvivalStarter.exe', 'SurvivalStarter/Binaries/Win64/SurvivalStarter.exe',
                 'LAN-Host.bat', 'LAN-Dolacz.bat', 'LAN.txt'):
        if not local_file(windows, name).stat().st_size:
            raise ValueError('Incomplete release')
    exe = Path('Windows/SurvivalStarter/Binaries/Win64/SurvivalStarter.exe')
    binary = digest(folder / exe)
    for name in ('.dz-managed', 'Windows/revision.txt'):
        (folder / name).write_text(rev + '\n', encoding='ascii')
    before = inventory(live / SAVED)
    if (live / SAVED).exists():
        shutil.copytree(live / SAVED, saved)
    if inventory(saved) != before:
        raise ValueError('Save copy failed')
    check_tree(folder)
    inactive()
    live.rename(backup)
    try:
        if local and not verified_sources(backup / 'src', local):
            raise ValueError('Local source edits changed during transfer')
        if inventory(backup / SAVED) != before:
            raise ValueError('Save changed during transfer')
        folder.rename(live)
        try:
            if (git(live / 'src', 'rev-parse', 'HEAD') != rev or digest(live / exe) != binary
                    or inventory(live / SAVED) != before or (live / 'Windows/revision.txt').read_text().strip() != rev):
                raise ValueError('Installed game verification failed')
        except BaseException:
            live.rename(folder)
            raise
    except BaseException:
        backup.rename(live)
        raise
    print('INSTALLED', live / 'Windows', rev, 'backup', backup, 'verified saves',
          sum(p.suffix.lower() == '.sav' for p in before), flush=True)


def main():
    """Build from the pinned local game and the two tested patches."""
    run = os.environ['GITHUB_RUN_ID'] + '-' + os.environ['GITHUB_RUN_ATTEMPT']
    if os.name != 'nt' or shutil.disk_usage(ROOT).free < 12 * 1024**3:
        raise ValueError('Requires Windows with 12 GiB free')
    folder = prepare(ROOT, PATCH, BASE)
    src = folder / 'src'
    data = FIX.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(data).hexdigest() != '44d83e2f900d38987c87e10a186f5a26ad0dafe777099bf5ed7987c8c7c92109':
        raise ValueError('Wrong test patch')
    fix = folder / FIX.name
    fix.write_bytes(data)
    git(src, 'apply', '--index', str(fix))
    git(src, '-c', 'user.name=Codex', '-c', 'user.email=codex@localhost', 'commit', '-q', '-m',
        'Win64: individual skill levels and persistent practice ' + os.environ['GITHUB_SHA'])
    rev = git(src, 'rev-parse', 'HEAD')
    report = build(folder, ENGINE)
    shutil.copyfile(report, HOME / report.name)
    if git(src, 'diff', '--name-only', 'HEAD', '--') not in ('', INI):
        raise ValueError('Unexpected source changes after packaging')
    promote(ROOT, folder, rev, run)


if __name__ == '__main__':
    main()
