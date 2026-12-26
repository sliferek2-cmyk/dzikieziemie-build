"""Build the approved main commit and promote it only after solo, duel and LAN checks."""
from pathlib import Path
import os
import re
import shutil
import sys
import MainWin64 as build
import InstallLevels as install

build.REV = '6ac6bc753719b6b37b32d8ea84bce727e526bdd6'
build.TREE = '99fda8430c314cb2531bf247d2bf54856243faab'
install.BASE = '880a3ddd3e30be8cb7b7ec92324e38b84e93570f'


def verify_habitats(log):
    """Require a single generated mesh with nonzero faces for every grove."""
    entries = re.findall(r'BiomeGrove id=(\d+) faces=(\d+)', log.read_text('utf-8', errors='replace'))
    if sorted(i for i, size in entries if int(size)>0) != list('0123456789') or len(entries)!=10:
        raise ValueError('Missing or duplicated biome')
    reload=int(log.parent.name=='load')
    if f'LocalLootQA ok=1 reload={reload} sites=80 goods=60' not in log.read_text('utf-8',errors='replace'):
        raise ValueError('Missing loot or regrowth data')
    print('PASS 60 goods, 80 sites',log.parent.name,flush=True)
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
    if files(live/'Windows').items() >= manifest.items():
        print('PASS installed package',build.REV,flush=True)
    else:
        raise ValueError('Post-install check failed')


if __name__=='__main__':
    if sys.argv[1:]==['build']:build.main()
    elif sys.argv[1:]==['promote']:main()
    else:raise ValueError('Invalid step')
