"""Build only reviewed biomes, never using the installed game or its player data."""
from MapaWin64 import ROOT, ENGINE, HOME, git, plain, build
from pathlib import Path
import tempfile
import shutil
import subprocess, re
import os

REV = 'b2bb2ccb5190d9e119ec09754b6e14c36ad0db8c'
TREE = '8f6af05c1035c4ee47289cf6a17adcaf28e71787'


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
    hud=code/'SurvivalHUD.cpp'
    view=hud.read_text('utf-8')
    assert view.count('    Super::DrawHUD();')==1
    hud.write_text(view.replace('    Super::DrawHUD();','    Super::DrawHUD();\n    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera")))return;'),encoding='utf-8')
    duel=code/'SurvivalDuel.cpp'
    txt=duel.read_text('utf-8')
    anchor='    const bool Lesnik=FParse::Param'
    if txt.count(anchor)!=1:raise ValueError('Replay entry point changed')
    marker='                    HitMonster(DzWound::impact'
    assert txt.count(marker)==1
    txt=txt.replace(marker,'                    UE_LOG(LogTemp,Display,TEXT("Archer check HIT f=%d zone=%d base=%.1f pre=%.1f hp=%.1f"),DuelFrame,int(Shot.Zone),MissileDamage,DzWound::impact(MissileDamage,Shot.Zone),PriorHP);\n'+marker)
    duel.write_text(txt.replace(anchor,(HOME/'WoundInput.inl').read_text('utf-8')+anchor),encoding='utf-8')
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
    for phase in ('new','load'):
        logdata=(folder/'build/MapQA'/phase/'HeroQA.log').read_text('utf-8',errors='replace')
        if 'LocalLootQA ok=1' not in logdata:raise ValueError('Chart or goods failed to persist')
    exe = folder / 'build/Windows/SurvivalStarter/Binaries/Win64/SurvivalStarter.exe'
    saved=exe.parents[2]/'Saved'
    out=saved/'Biomes'
    common=[str(exe),'/Game/Maps/SurvivalMap','-Dolina1000','-DZCheck','-DZOrcs','-UseFixedTimeStep','-dx11',
        '-windowed','-RenderOffscreen','-unattended','-nop4','-nosplash','-nosound','-NoScreenMessages',
        '-ResX=1280','-ResY=720']
    out.mkdir(exist_ok=True)
    n=0
    for tier in range(4):
        log=folder/f'arena-{tier}.log'
        args=common+['-DuelArena','-DuelQA','-BowCamera',f'-DuelForm={1 if tier==2 else 2}',f'-BowTier={tier}','-FPS=60',f'-abslog={log}']
        subprocess.run(args,cwd=exe.parent,check=True,timeout=900)
        data=log.read_text('utf-8',errors='replace')
        for line in data.splitlines():
            if any(k in line for k in ('Archery ','Archer check','DuelQA lethal','ensure condition failed')):
                print(line[-155:],flush=True)
        for f in range(42,521,2):
            (saved/f'Archery-{tier}-{f:04}.png').rename(out/f'grove{n:04}.png')
            n+=1
    if n!=960 or len(list(out.glob("grove*.png")))!=960:raise ValueError(n)
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        print('folder=' + str(out), file=output)

if __name__ == '__main__':
    fresh()
