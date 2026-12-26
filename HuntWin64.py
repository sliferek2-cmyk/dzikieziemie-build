"""Build only reviewed biomes, never using the installed game or its player data."""
from MapaWin64 import ROOT, ENGINE, HOME, git, plain, build
from pathlib import Path
import tempfile
import shutil
import subprocess, re
import os

REV = 'fc28aee7719e7ba0e42b486f8e60509a382f3bc2'
TREE = '4baee00105e23a50a0dd146b5687b9c798ca10c5'


def checkout(folder):
    """Refuse a moving branch and verify the full tree before running UE."""
    src = folder / 'src'
    src.mkdir()
    git(src, 'init', '-q')
    git(src, 'fetch', '-q', '--no-tags', '--depth=1',
        'https://github.com/sliferek2-cmyk/vg2_dzikieziemie.git', 'refs/heads/codex/ue59-ten-hunts')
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
    entries=re.findall(r'Hunt rank=([0-9]+) site=([0-9]+) species=([0-9]+) level=([0-9]+) group=([0-9]+)',data)
    for i,k in enumerate([4,5,0,6,1,7,2,8,3,9]):
        group=[tuple(map(int,e)) for e in entries if int(e[0])==i]
        if f'BiomeGrove id={k} faces=' not in data or len(group)!=1+(4+i)%3:
            raise ValueError('Missing habitat or patrol')
        for rank,site,species,level,size in group:
            if site!=k or size!=len(group) or not (1 if i==0 else 10+5*i)<=level<=15+5*i:
                raise ValueError('Invalid patrol')
        print('PASS patrol',i+1,group,flush=True)
    if 'BiomeTour complete frames=800' not in data:
        raise ValueError('Incomplete tour')
    if {p.name for p in out.glob('*.png')}!={f'grove{n:04}.png' for n in range(800)}:
        raise ValueError('Incomplete output')
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        print('folder=' + str(out), file=output)


if __name__ == '__main__':
    main()
