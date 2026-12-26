"""Build only reviewed biomes, never using the installed game or its player data."""
from MapaWin64 import ROOT, ENGINE, HOME, git, plain, build
from pathlib import Path
import tempfile
import shutil
import subprocess, re
import os

REV = '248d307a4f457dc27eae767cb31206c4debd142a'
TREE = '21ebcea80c82b250a374c7a7df6f87d8c7e41b86'


def checkout(folder):
    """Refuse a moving branch and verify the full tree before running UE."""
    src = folder / 'src'
    src.mkdir()
    git(src, 'init', '-q')
    git(src, 'fetch', '-q', '--no-tags', '--depth=1',
        'https://github.com/sliferek2-cmyk/vg2_dzikieziemie.git', 'refs/heads/codex/ue59-biomy')
    if git(src, 'rev-parse', 'FETCH_HEAD') != REV or git(src, 'rev-parse', 'FETCH_HEAD^{tree}') != TREE:
        raise ValueError('Main changed since review')
    git(src, 'checkout', '-q', '--detach', REV)
    if git(src, 'status', '--porcelain'):
        raise ValueError('Checkout is not clean')
    print('Clean biome branch', REV, TREE, flush=True)


def main():
    """Publish only the QA screenshots and the exact game and workflow revisions."""
    if shutil.disk_usage(plain(ROOT)).free < 14 * 1024**3:
        raise ValueError('Requires 14 GiB available on D')
    folder = Path(tempfile.mkdtemp(prefix='bio-', dir=str(ROOT)))
    print('QA folder', folder, flush=True)
    checkout(folder)
    try:
        report = build(folder, ENGINE)
    except Exception:
        log = folder / 'build.log'
        if log.exists():
            errors = [line[:220] for line in log.read_text('utf-8',errors='replace').splitlines()
                      if 'error' in line.lower() and 'warning' not in line.lower()]
            for line in errors[-25:]:
                print(line.replace(str(folder), '[QA]'))
        raise
    exe = folder / 'build/Windows/SurvivalStarter/Binaries/Win64/SurvivalStarter.exe'
    out = exe.parents[2]/'Saved/Biomes'
    log = folder/'tour.log'
    if out.exists():
        raise ValueError('Previous capture')
    args = [str(exe),'/Game/Maps/SurvivalMap','-Dolina1000','-DZCheck','-DZBiomeTour','-DZOrcs',
            '-UseFixedTimeStep','-FPS=25','-dx11','-windowed','-RenderOffscreen','-unattended',
            '-nop4','-nosplash','-nosound','-NoScreenMessages','-ResX=1280','-ResY=720',f'-abslog={log}']
    subprocess.run(args,cwd=exe.parent,check=True,timeout=960)
    data=log.read_text(encoding="utf-8",errors="replace")
    print(re.findall(r"Biome(?:Tour|Grove) [a-z0-9= ]+",data))
    if re.search('Fatal error|Assertion failed|Ensure condition failed|Shader compilation failures',data):
        raise ValueError('Engine error in camera pass')
    for i in range(4):
        if f'BiomeTour site={i} species={64+i}' not in data or f'BiomeGrove id={i} faces=' not in data:
            raise ValueError('Missing habitat or species')
    if 'BiomeTour complete frames=576' not in data:
        raise ValueError('Incomplete tour')
    if {p.name for p in out.glob('*.png')}!={f'grove{n:04}.png' for n in range(576)}:
        raise ValueError('Incomplete output')
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        print('folder=' + str(out), file=output)


if __name__ == '__main__':
    main()
