"""Build the approved main commit and promote it only after solo, duel and LAN checks."""
from pathlib import Path
import os
import re
import shutil
import sys
import MainWin64 as build
import InstallLevels as install

build.REV = '880a3ddd3e30be8cb7b7ec92324e38b84e93570f'
build.TREE = '21ebcea80c82b250a374c7a7df6f87d8c7e41b86'
install.BASE = '178946ef459c392f5c372fbef5a0cc5d33f564d8'


def verify_habitats(log):
    """Require a single generated mesh with nonzero faces for every grove."""
    entries = re.findall(r'BiomeGrove id=(\d+) faces=(\d+)', log.read_text('utf-8', errors='replace'))
    if sorted(i for i, size in entries if int(size)>0) != list('0123') or len(entries)!=4:
        raise ValueError('Missing or duplicated biome')
    print('PASS habitats',log.parent.name,entries,flush=True)


def promote(folder):
    """Verify the exact staged revision, then use the existing save-preserving swap."""
    root = build.ROOT
    if folder.parent != root or not re.fullmatch(r'main-[a-zA-Z0-9_-]+',folder.name):
        raise ValueError('Expected independent main checkout')
    install.check_tree(folder)
    src = folder/'src'
    if (build.git(src,'rev-parse','HEAD') != build.REV or build.git(src,'rev-parse','HEAD^{tree}') != build.TREE
            or build.git(src,'diff','--name-only','HEAD','--') not in ('',install.INI)):
        raise ValueError('Unexpected staged source changes')
    for phase in ('new','load'):
        verify_habitats(folder/'build/MapQA'/phase/'HeroQA.log')
    live = root/install.GAME
    install.check_tree(live)
    origin = live/'src'
    if build.git(origin,'rev-parse','HEAD') != install.BASE:
        raise ValueError('Previous installation changed')
    # Preserve the local editor INI after packaging. The binaries are built from clean main.
    shutil.copyfile(install.local_file(origin,install.INI),install.local_file(src,install.INI))
    shutil.copyfile(install.local_file(src,'unreal/SurvivalStarter/Biomy.md'),folder/'build/Windows/Biomy.md')
    run = os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT']
    # Keep the second QA instance outside the game installation.
    (folder/'Guest').rename(root/('QA-Guest-'+run))
    install.promote(root,folder,build.REV,run)


if __name__ == '__main__':
    if sys.argv[1:] == ['build']:
        build.main()
    elif sys.argv[1:] == ['promote']:
        promote(Path(os.environ['CHECK_DIR']))
    else:
        raise ValueError('Expected build or promote')
