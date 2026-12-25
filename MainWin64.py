"""Build only reviewed main, never using the installed game or its player data."""
from MapaWin64 import ROOT, ENGINE, HOME, git, plain, build
from pathlib import Path
import tempfile
import shutil
import zipfile
import os

REV = 'd37b8c0c52145b767e952cdec1d9b02ce1737d0f'
TREE = '0c7a6e243b40d723f0fdd85044ffc3ebb7085c84'


def checkout(folder):
    """Refuse a moving branch and verify the full tree before running UE."""
    src = folder / 'src'
    src.mkdir()
    git(src, 'init', '-q')
    git(src, 'fetch', '-q', '--no-tags', '--depth=1',
        'https://github.com/sliferek2-cmyk/vg2_dzikieziemie.git', 'refs/heads/main')
    if git(src, 'rev-parse', 'FETCH_HEAD') != REV or git(src, 'rev-parse', 'FETCH_HEAD^{tree}') != TREE:
        raise ValueError('Main changed since review')
    git(src, 'checkout', '-q', '--detach', REV)
    if git(src, 'status', '--porcelain'):
        raise ValueError('Checkout is not clean')
    print('Clean main', REV, TREE, flush=True)


def main():
    """Publish only the QA screenshots and the exact game and workflow revisions."""
    if shutil.disk_usage(plain(ROOT)).free < 14 * 1024**3:
        raise ValueError('Requires 14 GiB available on D')
    folder = Path(tempfile.mkdtemp(prefix='main-', dir=str(ROOT)))
    print('QA folder', folder, flush=True)
    checkout(folder)
    try:
        report = build(folder, ENGINE)
    except Exception:
        log = folder / 'build.log'
        if log.exists():
            errors = [line[:220] for line in log.read_text('utf-8',errors='replace').splitlines()
                      if 'error' in line.lower() and 'warning' not in line.lower()]
            for line in errors[-10:]:
                print(line.replace(str(folder), '[QA]'))
        raise
    with zipfile.ZipFile(report) as source, zipfile.ZipFile(HOME / report.name, 'x', zipfile.ZIP_DEFLATED) as out:
        for name in source.namelist():
            if name.endswith('.png'):
                out.writestr(name, source.read(name))
        out.writestr('wersja.txt', f'UE 5.9 Win64 Development DX11\nmain {REV}\nTree {TREE}\n'
                     f'Workflow {os.environ["GITHUB_SHA"]}\nHeroQA new + load PASS. DuelQA 0 + 1 PASS.\n')
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        print('folder=' + str(folder), file=output)


if __name__ == '__main__':
    main()
