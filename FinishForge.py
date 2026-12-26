"""Build the approved main commit and promote it only after solo, duel and LAN checks."""
from pathlib import Path
import os
import re
import shutil
import sys
import MainWin64 as build
import InstallForge as install

build.REV = '83c69edc0052fcf924190c5a4248162a17b62551'
build.TREE = 'b14f63dd20021d5ea3bb1f89c62d4f4013ef37b4'
install.BASE = '63e487c9ec11374df595b9338781f7af591d5543'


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
    previous=root/'release-xgtvd4zc'/'build/Windows'
    install.check_tree(previous)
    if len(manifest)!=65 or not files(previous).items() >= manifest.items():
        raise ValueError('Package differs from initial release staging')
    if files(target)!=manifest or (target/'SurvivalStarter/Saved').exists():
        raise ValueError('Package verification failed')
    print('PASS package files',len(manifest),flush=True)
    shutil.copyfile(install.local_file(src,'unreal/SurvivalStarter/Biomy.md'),target/'Biomy.md')
    if build.git(origin,'ls-remote','https://github.com/sliferek2-cmyk/vg2_dzikieziemie.git','refs/heads/main').split()[0]!=build.REV:
        raise ValueError('Stale main')
    run=os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT']
    if qa.name != 'main-siz3dmbu':
        raise ValueError('Expected verified Win64 package from 51964746620')
    # Preserve these exact local edits in Previous, without merging them into the tested package.
    edits={
        "SurvivalArt.cpp": "eb1e645a1be2af28125dae4223f73993862848acef9ef0c39486eaaa18ca9d9e",
        "SurvivalCharacter.cpp": "c35136307b748829d0b7420e6fe0eac347dcc26027a5fe3ce3eb35c2efaa3fcc",
        "SurvivalCharacter.h": "63b28a28eab6cacb9d341b07d997febb6904bf15ac4c60fbc3652969360f6c9c",
        "SurvivalDuel.cpp": "93a8a3f9da6c20eab4b4ee45ea2349ef81cc56a5ecd2dc4588d418cbbef2dc5b"
}
    local={'unreal/SurvivalStarter/Source/SurvivalStarter/'+key:value for key,value in edits.items()}
    install.promote(root,stage,build.REV,run,local)
    print('PASS preserved local sources',len(local),flush=True)
    if (files(live/'Windows').items() >= manifest.items() and
        build.git(live/'src','rev-parse','HEAD^{tree}')==build.TREE and
        install.digest(live/'Windows/Biomy.md')==install.digest(live/'src/unreal/SurvivalStarter/Biomy.md') and
        (live/'Windows/3-Dolina-1km.bat').stat().st_size>0):
        print('PASS installed package',build.REV,flush=True)
    else:
        raise ValueError('Post-install check failed')


if __name__=='__main__':
    os.environ['CHECK_DIR']=str(build.ROOT/'main-siz3dmbu')
    main()
