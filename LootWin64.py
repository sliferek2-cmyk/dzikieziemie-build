"""Build only reviewed biomes, never using the installed game or its player data."""
from MapaWin64 import ROOT, ENGINE, HOME, git, plain, build
from pathlib import Path
import tempfile
import shutil
import subprocess, re
import os

REV = 'a685f38816e1ee9cf5baba77d56cb0950d63959d'
TREE = '38ed42226b442392f5a0c50ebc14327ad590d5e3'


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
    print('Clean biome branch', REV, TREE, flush=True)


def main():
    """Publish only the QA screenshots and the exact game and workflow revisions."""
    if shutil.disk_usage(plain(ROOT)).free < 12 * 1024**3:
        raise ValueError('Requires 12 GiB available on D')
    folder = Path(tempfile.mkdtemp(prefix='film-', dir=str(ROOT)))
    print('QA folder', folder, flush=True)
    checkout(folder)
    code=folder/'src/unreal/SurvivalStarter/Source/SurvivalStarter'
    shutil.copyfile(HOME/'LootTour.cpp',code/'SurvivalBiomeTour.cpp')
    def change(file,a,b):
        p=code/('Survival'+file+'.cpp')
        t=p.read_text('utf-8')
        if t.count(a)!=1: raise ValueError(file)
        p.write_text(t.replace(a,b),encoding='utf-8')
    change('Character','{BiomeTour(DeltaSeconds);return;}','{BiomeTour(DeltaSeconds);} else')
    change('ValleyMap','if(GetOwningPlayerController()->IsInputKeyDown(EKeys::LeftShift))',
        'if(Hero.TourTick>0 || GetOwningPlayerController()->IsInputKeyDown(EKeys::LeftShift))')
    change('HUD','if(Canvas && Hero && FParse::Param(FCommandLine::Get(),TEXT("DZBiomeTour")))',
        'if(Canvas && Hero && FParse::Param(FCommandLine::Get(),TEXT("DZLevelsOnly")))')
    # Only the snow take uses a preset roll, in the normal 5% interval.
    change('Duel','LocalGoods.hunt(Region,FMath::RandRange(0,99))',
        'LocalGoods.hunt(Region,(TourTick>0 && Region==2)?77:FMath::RandRange(0,99))')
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
    # This job no longer needs compiled intermediates after packaging.
    from InstallLevels import check_tree
    scratch=code.parents[1]/'Intermediate'
    check_tree(scratch)
    if scratch.is_dir() and not git(folder/'src','ls-files','--','unreal/SurvivalStarter/Intermediate'):
        shutil.rmtree(scratch)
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
    for line in data.splitlines():
        if 'LootFilm' in line or 'ValleyLive f=' in line:print(line[-180:],flush=True)
    if 'LootFilm complete' not in data: raise ValueError('Missing end marker')
    if {p.name for p in out.glob('*.png')}!={f'grove{n:04}.png' for n in range(1600)}:
        raise ValueError('Incomplete output')
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        print('folder=' + str(out), file=output)


if __name__ == '__main__':
    main()
