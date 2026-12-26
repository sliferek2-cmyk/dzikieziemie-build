"""Build the approved main commit and promote it only after solo, duel and LAN checks."""
from pathlib import Path
import os
import re
import shutil
import sys
import MainWin64 as build
import InstallLevels as install

build.REV = '63e487c9ec11374df595b9338781f7af591d5543'
build.TREE = '3b506d5b8fcd8dfd04e441866501134351bbf296'
install.BASE = 'df3f29657cbc45f75a40237f5c928e16dff607ac'


def verify_habitats(log):
    """Require a single generated mesh with nonzero faces for every grove."""
    entries = re.findall(r'BiomeGrove id=(\d+) faces=(\d+)', log.read_text('utf-8', errors='replace'))
    if sorted(i for i, size in entries if int(size)>0) != list('0123456789') or len(entries)!=10:
        raise ValueError('Missing or duplicated biome')
    reload=int(log.parent.name=='load')
    if f'LocalLootQA ok=1 reload={reload} sites=80 goods=60' not in log.read_text('utf-8',errors='replace'):
        raise ValueError('Missing loot or regrowth data')
    print('PASS exploration, 60 goods, 80 sites',log.parent.name,flush=True)
    print('PASS habitats',log.parent.name,entries,flush=True)


import tempfile


def files(path):
    """Match all package files except the dedicated QA profile directory."""
    return {f.relative_to(path):install.digest(f) for f in path.rglob('*')
            if f.is_file() and f.relative_to(path).parts[:2]!=('SurvivalStarter','Saved')}


def main():
    """Only copy the pinned build if the original QA logs and source revision still match."""
    root=build.plain(build.ROOT)
    qa=Path(os.environ['CHECK_DIR'])
    if qa.parent!=root or not re.fullmatch(r'main-[a-zA-Z0-9_-]+',qa.name):
        raise ValueError('Unexpected QA path')
    install.check_tree(qa)
    origin=qa/'src'
    if (build.git(origin,'rev-parse','HEAD')!=build.REV
        or build.git(origin,'rev-parse','HEAD^{tree}')!=build.TREE
        or build.git(origin,'diff','--name-only','HEAD','--') not in ('',install.INI)):
        raise ValueError('Unexpected QA source')
    for phase in ('new','load'):
        verify_habitats(qa/'build/MapQA'/phase/'HeroQA.log')
    for name in ('duel-0','duel-1'):
        if 'DuelQA result=PASS' not in (qa/'build'/(name+'.log')).read_text('utf-8',errors='replace'):
            raise ValueError('Missing duel result')
    for name in ('server-0','guest-0','return','server-1','guest-1'):
        if 'DZLAN PASS' not in (qa/(name+'.log')).read_text('utf-8',errors='replace'):
            raise ValueError('Missing LAN result')
    live=root/install.GAME
    install.check_tree(live)
    install.inactive()
    if build.git(live/'src','rev-parse','HEAD')!=install.BASE:
        raise ValueError('Previous installation changed')
    stage=Path(tempfile.mkdtemp(prefix='release-',dir=root))
    print('Release staging',stage,flush=True)
    src=stage/'src'
    src.mkdir()
    build.git(src,'init','-q')
    build.git(src,'fetch','-q','--no-tags','--depth=1',str(origin),'HEAD')
    build.git(src,'checkout','-q','--detach',build.REV)
    if build.git(src,'rev-parse','HEAD')!=build.REV:
        raise ValueError('Wrong checkout')
    shutil.copyfile(install.local_file(live/'src',install.INI),install.local_file(src,install.INI))
    source=qa/'build/Windows'
    target=stage/'build/Windows'
    shutil.copytree(source,target,ignore=lambda path,names: ['Saved'] if Path(path)==source/'SurvivalStarter' else [])
    manifest=files(source)
    if files(target)!=manifest or (target/'SurvivalStarter/Saved').exists():
        raise ValueError('Package verification failed')
    print('PASS package files',len(manifest),flush=True)
    shutil.copyfile(install.local_file(src,'unreal/SurvivalStarter/Biomy.md'),target/'Biomy.md')
    if build.git(origin,'ls-remote','https://github.com/sliferek2-cmyk/vg2_dzikieziemie.git','refs/heads/main').split()[0]!=build.REV:
        raise ValueError('Stale main')
    run=os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT']
    install.promote(root,stage,build.REV,run)
    if (files(live/'Windows').items() >= manifest.items() and
        build.git(live/'src','rev-parse','HEAD^{tree}')==build.TREE and
        install.digest(live/'Windows/Biomy.md')==install.digest(live/'src/unreal/SurvivalStarter/Biomy.md') and
        (live/'Windows/3-Dolina-1km.bat').stat().st_size>0):
        print('PASS installed package',build.REV,flush=True)
    else:
        raise ValueError('Post-install check failed')


if __name__=='__main__':
    if sys.argv[1:]==['build']:
        import zipfile
        root=build.plain(build.ROOT)
        live=build.plain(root/install.GAME)
        if (build.git(live/'src','rev-parse','HEAD')!=install.BASE or
            (live/'.dz-managed').read_text('ascii').strip()!=install.BASE):
            raise ValueError('Previous game revision mismatch')
        print('Previous game verified',live,install.BASE,flush=True)
        def available():
            return shutil.disk_usage(root).free/1024**3
        print('Available GiB',round(available(),2),flush=True)
        # Reclaim only rebuildable intermediates from the completed satchel QA job if required.
        qa=root/'main-zm72p2pf'
        if available()<14 and qa.is_dir():
            src=build.plain(build.plain(qa)/'src')
            if build.git(src,'rev-parse','HEAD')==install.BASE and (qa/'build.log').is_file():
                project=build.plain(build.plain(src/'unreal')/'SurvivalStarter')
                for rel in ['Intermediate','DerivedDataCache','Saved/Cooked','Saved/StagedBuilds']:
                    if available()>=14:break
                    cache=project/rel
                    if not cache.is_dir():continue
                    build.plain(cache.parent)
                    install.check_tree(cache)
                    if build.git(src,'ls-files','--','unreal/SurvivalStarter/'+rel):continue
                    if any(f.suffix.lower() in ('.sav','.mp4','.avi','.mov','.mkv') for f in cache.rglob('*')):continue
                    shutil.rmtree(cache)
                    print('QA cache reclaimed',rel,round(available(),2),flush=True)
        build.main()
        with zipfile.ZipFile(build.HOME/'Mapa-wyniki.zip','a',zipfile.ZIP_DEFLATED) as out:
            for phase in ('new','load'):
                # Locate the same fresh directory emitted by MainWin64.
                lines=Path(os.environ['GITHUB_OUTPUT']).read_text('utf-8-sig').splitlines()
                qa=Path(next(row[7:] for row in reversed(lines) if row.startswith('folder=')))
                if qa.parent!=build.ROOT or not qa.name.startswith('main-'):
                    raise ValueError('Unexpected QA output')
                image=qa/'build/MapQA'/phase/'Sakwa.png'
                verify_habitats(image.parent/'HeroQA.log')
                out.write(image,phase+'/Sakwa.png')
                print('PASS satchel',phase,image.stat().st_size,flush=True)
    elif sys.argv[1:]==['promote']:main()
    else:raise ValueError('Invalid step')
