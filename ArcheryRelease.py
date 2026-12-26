"""Build the approved main commit and promote it only after solo, duel and LAN checks."""
from pathlib import Path
import os
import re
import shutil
import sys
import subprocess
import MainWin64 as build
import InstallLevels as install

build.REV = '35208425cb4fa1de21808b275d57e1062c5a5152'
build.TREE = '94a544b02e11ba13d65f4bd8313af69b215b8057'
install.BASE = '39b8ae9a99b28886d4d4c4061fda340ece01bffd'


# One-time allowlist from the runner inventory, never glob new build directories.
OLD_QA = ('film-5a9m16eq','film-inp821q9','film-ntypu4s7','film-yz5b7mn2',
          'film-zifykzno','film-_zq7rliv','main-a37th2eh','main-nnba_z72')
OLD_RELEASES = {'Previous-51982957867-1':'82b7589792550ff0a856a59b2154fc3aef38e0bf',
                'Previous-51998623818-1':'b2bb2ccb5190d9e119ec09754b6e14c36ad0db8c'}


def prune_outputs(root, backups=False):
    """Only compiler output and packaged binary trees. Keep Saved profiles, media and source."""
    install.inactive()
    build.plain(root.parent)
    build.plain(root)
    before=shutil.disk_usage(root).free
    total=0
    project='src/unreal/SurvivalStarter/'
    for name in (OLD_RELEASES if backups else OLD_QA):
        folder=root/name
        if not folder.is_dir():continue
        try:
            install.check_tree(folder)
            if backups:
                revision=OLD_RELEASES[name]
                if (install.local_file(folder,'.dz-managed').read_text('ascii').strip()!=revision or
                    install.local_file(folder,'Windows/revision.txt').read_text('ascii').strip()!=revision or
                    build.git(folder/'src','rev-parse','HEAD')!=revision):
                    raise ValueError('Unrecognized backup')
                if any(p.suffix.lower()=='.sav' for p in folder.rglob('*')):
                    raise ValueError('Saved games present')
            else:
                install.local_file(folder,'build.log')
                install.local_file(folder,project+'SurvivalStarter.uproject')
                if (folder/'.dz-managed').exists():raise ValueError('Managed game')
            prefix='Windows/' if backups else 'build/Windows/'
            targets=[prefix+x for x in ('Engine','SurvivalStarter/Binaries','SurvivalStarter/Content','SurvivalStarter.exe')]
            if not backups:
                targets.extend(project+x for x in ('Intermediate','Binaries','Saved/Cooked','Saved/StagedBuilds'))
                if build.git(folder/'src','ls-files','--',* [x[4:] for x in targets if x.startswith('src/')]):
                    raise ValueError('Tracked files in generated locations')
            batch=[]
            for rel in targets:
                path=folder/rel
                if not path.exists():continue
                for item in (path.rglob('*') if path.is_dir() else [path]):
                    if item.suffix.lower() in ('.sav','.mp4'):
                        raise ValueError('Protected file in output')
                    if item.is_file():batch.append(item)
            amount=sum(f.stat().st_size for f in batch)
            for rel in targets:
                path=folder/rel
                if path.is_dir():shutil.rmtree(path)
                elif path.is_file():path.unlink()
            total+=amount
            print('CLEANED',name,len(batch),'files',amount,'bytes',flush=True)
        except (ValueError,OSError,subprocess.CalledProcessError) as error:
            print('SKIPPED',name,type(error).__name__,flush=True)
    after=shutil.disk_usage(root).free
    print('SPACE verified before/after/delta bytes',before,after,after-before,'outputs',total,flush=True)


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


def bow_test(qa, out):
    """Use a separate duel after the standard two fights and inspect the captured frames."""
    import subprocess
    exe=qa/'build/Windows/SurvivalStarter/Binaries/Win64/SurvivalStarter.exe'
    log=qa/'lesnik.log'
    args=[str(exe),'/Game/Maps/SurvivalMap','-Dolina1000','-DuelArena','-DZOrcs',
          '-DZCheck','-DuelQA','-DuelForm=0','-DuelRagTest','-LesnikQA',
          '-UseFixedTimeStep','-FPS=60','-dx11','-RenderOffscreen','-unattended',
          '-nosound','-windowed','-ResX=1280','-ResY=720',f'-abslog={log}']
    subprocess.run(args,cwd=exe.parent,check=True,timeout=300)
    text=log.read_text('utf-8-sig',errors='replace')
    for line in text.splitlines():
        if any(s in line for s in ('LesnikQA ', 'Projectile SM_', 'DuelQA result=', 'DuelQA frame=')):
            print(line[-150:],flush=True)
    for marker in ('LesnikQA 124 held=SM_HuntingBow_F4 quiver=1 arrow=0 string=0',
                   'held=SM_Stave_F4 quiver=0 arrow=1 string=1',
                   'Projectile SM_Arrow_F4','LesnikQA 261 held=SM_HuntingBow_F4 quiver=0 arrow=0 string=0',
                   'DuelQA result=PASS'):
        if marker not in text: raise ValueError('Missing '+marker)
    if re.search(r'Fatal error|Assertion failed|Shader compilation failures|DuelQA result=FAIL',text):
        raise ValueError('Bow QA failed')
    for frame in (42,124,161,210,244,258,261):
        name=f'Lesnik-{frame}.png'
        shot=exe.parents[2]/'Saved'/name
        if shot.stat().st_size<4096:raise ValueError('Missing render '+name)
        out.write(shot,'Lesnik/'+name)
    print('PASS Lesnik Win64',flush=True)
    zones=qa/'zones.log'
    args[args.index('-DuelForm=0')]='-DuelForm=2'
    args[args.index('-LesnikQA')]='-ZoneQA'
    args[-1]=f'-abslog={zones}'
    subprocess.run(args,cwd=exe.parent,check=True,timeout=300)
    trace=zones.read_text('utf-8-sig',errors='replace')
    print(re.findall(r'ZoneQA mask=[0-9]+',trace),flush=True)
    if 'ZoneQA mask=31' not in trace or re.search(r'Fatal error|Assertion failed|Ensure condition failed',trace):
        raise ValueError('Missing animated damage zone')
    print('PASS head, torso, left leg, right leg and arm on moving demon',flush=True)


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
    if 'ZoneQA mask=31' not in (qa/'zones.log').read_text('utf-8',errors='replace'):
        raise ValueError('Missing zone test')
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
        rollback=root/('Previous-'+run)
        if install.local_file(rollback,'.dz-managed').read_text('ascii').strip()!=install.BASE or not install.local_file(rollback,'Windows/SurvivalStarter.exe').stat().st_size:
            raise ValueError('Rollback not verified')
        print('PASS rollback',install.BASE,flush=True)
        prune_outputs(root,backups=True)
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
        if build.git(live/'src','ls-remote','https://github.com/sliferek2-cmyk/vg2_dzikieziemie.git','refs/heads/main').split()[0]!=build.REV:
            raise ValueError('Stale main')
        prune_outputs(root)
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
            bow_test(qa,out)
    elif sys.argv[1:]==['promote']:main()
    else:raise ValueError('Invalid step')
