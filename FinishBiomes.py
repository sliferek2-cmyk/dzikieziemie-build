"""Install the verified package from run 51933328495 without moving active QA directories."""
from pathlib import Path
import tempfile
import shutil
import os
from ReleaseBiomes import build, install, verify_habitats


def files(path):
    """Match all package files except the dedicated QA profile directory."""
    return {f.relative_to(path):install.digest(f) for f in path.rglob('*')
            if f.is_file() and f.relative_to(path).parts[:2]!=('SurvivalStarter','Saved')}


def main():
    """Only copy the pinned build if the original QA logs and source revision still match."""
    root=build.plain(build.ROOT)
    qa=root/'main-oy8g7dhc'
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
    run=os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT']
    install.promote(root,stage,build.REV,run)
    if files(live/'Windows').items() >= manifest.items():
        print('PASS installed package',build.REV,flush=True)
    else:
        raise ValueError('Post-install check failed')


if __name__=='__main__':
    main()
