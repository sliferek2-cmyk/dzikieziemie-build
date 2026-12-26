"""Build only reviewed biomes, never using the installed game or its player data."""
from MapaWin64 import ROOT, ENGINE, HOME, git, plain, build
from pathlib import Path
import tempfile
import shutil
import subprocess, re
import os

REV = '82b7589792550ff0a856a59b2154fc3aef38e0bf'
TREE = '256eb09ea2479c088d2a5d11c319b9c1e1fd9bb3'


def checkout(folder):
    """Refuse a moving branch and verify the full tree before running UE."""
    src = folder / 'src'
    src.mkdir()
    git(src, 'init', '-q')
    git(src, 'fetch', '-q', '--no-tags', '--depth=1',
        'https://github.com/sliferek2-cmyk/vg2_dzikieziemie.git', 'refs/heads/main')
    if git(src, 'rev-parse', 'FETCH_HEAD') != REV or git(src, 'rev-parse', 'FETCH_HEAD^{tree}') != TREE:
        raise ValueError('Branch changed since review')
    git(src, 'checkout', '-q', '--detach', REV)
    if git(src, 'status', '--porcelain'):
        raise ValueError('Checkout is not clean')
    print('Clean biome branch', REV, TREE, flush=True)


def fresh():
    """Publish only the QA screenshots and the exact game and workflow revisions."""
    if shutil.disk_usage(plain(ROOT)).free < 12 * 1024**3:
        raise ValueError('Requires 12 GiB available on D')
    folder = Path(tempfile.mkdtemp(prefix='film-', dir=str(ROOT)))
    print('QA folder', folder, flush=True)
    checkout(folder)
    code=folder/'src/unreal/SurvivalStarter/Source/SurvivalStarter'
    duel=code/'SurvivalDuel.cpp'
    txt=duel.read_text('utf-8')
    anchor='    const bool Lesnik=FParse::Param'
    if txt.count(anchor)!=1:raise ValueError('Replay entry point changed')
    duel.write_text(txt.replace(anchor,(HOME/'BowCamera.inl').read_text('utf-8')+anchor),encoding='utf-8')
    try:
        report = build(folder, ENGINE)
    except Exception:
        log = folder / 'build.log'
        if log.exists():
            errors = [line[:220] for line in log.read_text('utf-8',errors='replace').splitlines()
                      if 'error' in line.lower() and 'warning' not in line.lower()]
            for line in errors[-25:]:
                print(line.replace(str(folder), '[QA]'))
        for logfile in (folder/'build/MapQA').glob('*/HeroQA.log'):
            for line in logfile.read_text('utf-8',errors='replace').splitlines():
                if 'MapQA ' in line or 'FieldQA ' in line or 'LocalLootQA ' in line:print(line[-144:])
        raise
    return folder


def main():
    from InstallLevels import check_tree
    folder=plain(ROOT)/'film-32yutbt2'
    if (folder/'build/Windows/SurvivalStarter/Binaries/Win64/SurvivalStarter.exe').is_file() and (folder/'src/.git').is_dir():
        check_tree(folder)
        src=folder/'src'
        if git(src,'rev-parse','HEAD')!=REV or git(src,'rev-parse','HEAD^{tree}')!=TREE:
            raise ValueError('Different game revision')
        rel='unreal/SurvivalStarter/Source/SurvivalStarter/SurvivalDuel.cpp'
        source=git(src,'show','HEAD:'+rel).replace('    const bool Lesnik=FParse::Param',(HOME/'BowCamera.inl').read_text('utf-8')+'    const bool Lesnik=FParse::Param')
        if (src/rel).read_text('utf-8').rstrip()!=source.replace('\r\n','\n').rstrip():
            raise ValueError('Unexpected camera script')
        for form in (0,1):
            if 'DuelQA result=PASS' not in (folder/'build'/f'duel-{form}.log').read_text('utf-8',errors='replace'):
                raise ValueError('Missing test')
        print('Reusing checked QA game',flush=True)
    else:
        folder=fresh()
    for phase in ('new','load'):
        logdata=(folder/'build/MapQA'/phase/'HeroQA.log').read_text('utf-8',errors='replace')
        if 'LocalLootQA ok=1' not in logdata:raise ValueError('Chart or goods failed to persist')
    exe = folder / 'build/Windows/SurvivalStarter/Binaries/Win64/SurvivalStarter.exe'
    saved=exe.parents[2]/'Saved'
    out=folder/('terrain-'+os.environ['GITHUB_RUN_ID'])
    out.mkdir()
    n=0
    for form,last in enumerate((712,440,696)):
        log=folder/f'bow-{form}.log'
        args=[str(exe),'/Game/Maps/SurvivalMap','-Dolina1000','-DZCheck','-DuelArena','-DuelQA','-DZOrcs',
              '-BowCamera',f'-DuelForm={form}','-UseFixedTimeStep','-FPS=60','-dx11','-windowed',
              '-RenderOffscreen','-unattended','-nop4','-nosplash','-nosound','-NoScreenMessages',
              '-ResX=1280','-ResY=720',f'-abslog={log}']
        subprocess.run(args,cwd=exe.parent,check=True,timeout=900)
        data=log.read_text(encoding="utf-8",errors="replace")
        for line in data.splitlines():
            if 'Archery form=' in line or 'DuelQA lethal' in line:print(line[-155:],flush=True)
        for f in range((490,218,338)[form],(630,358,478)[form],2):
            (saved/f'Archery-{form}-{f:04}.png').rename(out/f'grove{n:04}.png')
            n+=1
    if n!=210:raise ValueError(n)
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        print('folder=' + str(out), file=output)

if __name__ == '__main__':
    main()
