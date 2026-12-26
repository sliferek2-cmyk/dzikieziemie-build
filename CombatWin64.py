"""Replay combat, LAN and the forest checks on an isolated copy of the exact Win64 map build."""
from pathlib import Path
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time

# The source is the QA build only. The installed game and its profiles are never opened.
BUILD = '603fdf2a4531361de80c9c97bd8058ad1402fa9e'
REPORT_HASH = '4fb5c942f13f5bbb2bc6c80f838fd25ac6e56f630ba6f4bb53f11c51387e59db'
PATCH_HASH = '785dbd7bcec97cdbccd91302176cf4a4723410590e6e0d2427915a7b178acbec'
CHECK_HASH = '074a58ae724977f99f4bc5db2b142441704f79979a97436e1d22773730a284c8'
EXE = Path('SurvivalStarter/Binaries/Win64/SurvivalStarter.exe')
MAP = '/Game/Maps/SurvivalMap'
FLAGS = ['-dx11','-windowed','-RenderOffscreen','-unattended','-nop4','-nosplash']
CASES = [(0,False,0),(1,False,0),(2,False,0),(3,False,0),
         (1,True,0),(2,True,0),(3,True,0),(2,True,8),(2,True,120)]


def plain(path):
    """Refuse links or Windows reparse points in the source and collected files."""
    st = path.lstat()
    if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 1024:
        raise ValueError('Linked path in QA build')
    return path


def verify_source(root):
    """Check results, source delta and verifier before selecting the executable."""
    src = plain(plain(root) / 'map-7q8wrn6i')
    checker = src / 'src/unreal/SurvivalStarter/tests/portable/check_valley_battle.py'
    for f, digest in [(src/'Mapa-wyniki.zip',REPORT_HASH),(src/'map.patch',PATCH_HASH),(checker,CHECK_HASH)]:
        path = src
        for part in f.relative_to(src).parts:
            path = plain(path / part)
        if sha256(f.read_bytes()).hexdigest() != digest:
            raise ValueError('Map QA build identity mismatch')
    win = plain(plain(src/'build')/'Windows')
    if not (win/EXE).is_file():
        raise ValueError('Map build is missing')
    return win, checker


def copy_game(src, target):
    """Copy the binaries and packaged assets only, without even entering Saved."""
    def omit(directory, names):
        skip = []
        for n in names:
            if n.lower() in ('saved','logs','crashes') or n.lower().endswith(('.sav','.log')):
                skip.append(n)
            else:
                plain(Path(directory) / n)
        return skip
    shutil.copytree(src, target, ignore=omit)
    if (target/'SurvivalStarter/Saved').exists():
        raise ValueError('Expected a clean game')
    return target / EXE


def log_text(log):
    """Keep local paths and raw logs out of the public job output."""
    text = log.read_text(encoding='utf-8-sig',errors='replace')
    if re.search(r'Fatal error|Assertion failed|Ensure condition failed|Shader compilation failures', text):
        raise ValueError('UE reported an engine error')
    return text


def duel_result(text, number):
    """Require the requested form, a lethal hit, physical contacts and a positive game result."""
    form, bow, mass = CASES[number]
    result = re.findall(r'DuelQA result=(\w+) form=(\d+)',text)
    rag = re.search(r'DuelQA rag form=(\d+) contacts=(\d+) fixture=(\d+)',text)
    lethal = re.search(r'DuelQA lethal frame=(\d+)',text)
    if result != [('PASS', str(form))] or not rag or not lethal:
        raise ValueError('Incomplete duel result')
    body, hits, fixture = map(int,rag.groups())
    if body != form or not hits or (form and not fixture):
        raise ValueError('Expected contact with the scene fixture')
    data = dict(case=number,form=form,bow=bow,kg=mass,kill=int(lethal[1]),contacts=hits,fixture=fixture)
    if mass:
        box = re.search(r'DuelQA box impulses=(\d+) travel_cm=([0-9.]+) moved=(\d+)',text)
        if not box or not int(box[1]) or float(box[2]) <= 1 or box[3]!='1':
            raise ValueError('The physics prop did not receive a verified displacement')
        data.update(impulses=int(box[1]),cm=float(box[2]))
    return data


def write_report(dest, payload):
    """Store only explicitly selected facts and revision information."""
    meta = dict(build=BUILD,workflow=os.environ['GITHUB_SHA'],utc=datetime.now(timezone.utc).isoformat())
    dest.write_text(json.dumps(dict(**meta,**payload),indent=2),encoding='utf-8')


def arena(exe, work, export, check):
    """Keep independent results and full-rate fall windows for all nine original test cases."""
    results = []
    failed = []
    for n,(form,bow,mass) in enumerate(CASES):
        log = work/f'duel-{n}.log'
        args = [str(exe),MAP,'-Dolina1000','-DuelArena','-DZOrcs','-DZCheck','-DuelQA',
                f'-DuelForm={form}','-DuelCapture','-DuelRagTest','-UseFixedTimeStep','-FPS=60',
                *FLAGS,'-nosound','-ResX=960','-ResY=540',f'-abslog={log}']
        if bow:
            args.append('-DuelBowFinish')
        if mass:
            args.append(f'-DuelBoxKg={mass}')
        if list(exe.parent.glob('DuelQA-*.png')):
            raise ValueError('Unexpected prior frames')
        print(f'Arena case={n} form={form} bow={bow} kg={mass}',flush=True)
        try:
            subprocess.run(args,cwd=exe.parent,check=True,timeout=240)
            text = log_text(log)
            for marker in re.findall(r'DuelQA (?:rag form|box impulses|lethal frame|result)=[a-zA-Z0-9.= -]+',text):
                print(marker[:130],flush=True)
            data = duel_result(text,n)
            kill = data['kill']
            window = range(kill//3*3-45,kill+151,3)
            for k,t in enumerate(window):
                img = plain(exe.parent/f'DuelQA-{t}.png')
                if img.stat().st_size<4096 or check.frame_size(img)!=(960,540):
                    raise ValueError('Invalid duel image')
                img.rename(export/f'case{n}-{k:03}.png')
            results.append(dict(frames=len(window),**data))
            print(f'PASS arena {n} frames={len(window)}',flush=True)
        except (ValueError, OSError, subprocess.SubprocessError) as err:
            failed.append(n)
            print('FAIL arena',n,str(err) if isinstance(err,ValueError) else type(err).__name__,flush=True)
        finally:
            # Remove only the transient renders in this private, newly copied test binary folder.
            for f in exe.parent.glob('DuelQA-*.png'):
                if re.fullmatch(r'DuelQA-\d+\.png',f.name):
                    plain(f).unlink()
    write_report(export/'arena.json',dict(cases=results,failed=failed))
    if failed:
        raise ValueError(f'Failed duel cases {failed}')


def valley(exe, work, export, check):
    """Run continuous 25 fps combat with the game's own stereo PCM recording."""
    log = work/'valley.log'
    folder = exe.parents[2]/'Saved/ValleyBattle'
    if folder.exists():
        raise ValueError('Unexpected prior valley capture')
    args = [str(exe),MAP,'-Dolina1000','-DZOrcs','-DZValleyBattle','-UseFixedTimeStep','-FPS=25',
            *FLAGS,'-ResX=1280','-ResY=720',f'-abslog={log}']
    subprocess.run(args,cwd=exe.parent,check=True,timeout=960)
    text = log_text(log)
    for marker in re.findall(r'(?:ValleyLive END|OrcKit render|SculptOrc active|Armour finish) [A-Za-z0-9_= .-]+', text)[:30]:
        print(marker[:125],flush=True)
    count, guards, health = check.check(log,folder)
    if check.frame_size(folder/'valley00000.png') != (1280,720):
        raise ValueError('Unexpected valley dimensions')
    voices = re.findall(r'OrcVoice onset=(\d+) rank=(\d+) cue=(\d+) samples=(\d+)',text)
    events = re.findall(r'ValleyLive f=(\d+) hit rank=(\d+) ranged=(\d+) damage=(\d+) hp=(-?\d+) kill=(\d+)',text)
    for n in range(count):
        img = plain(folder/f'valley{n:05}.png')
        img.rename(export/img.name)
    plain(folder/'OrcVoices.pcm').rename(export/'OrcVoices.pcm')
    write_report(export/'valley.json',dict(frames=count,guards=guards,hp=health,voices=voices,hits=events))
    print(f'PASS valley frames={count} guards={guards} hp={health} voice_events={len(voices)}',flush=True)


def wait_player(proc, log, host, reload):
    """Verify one participant's own progression without printing private IDs."""
    xp,level=(10,2) if host else (20,3)
    mark=f'DZLAN PASS host={int(host)} reload={reload} xp={xp} level={level} talent=1 attribute=1'
    for _ in range(100):
        if proc.poll() is not None:
            break
        if log.exists() and mark in log_text(log):
            print(mark,flush=True)
            return
        time.sleep(1)
    raise ValueError(f'LAN checkpoint absent host={host} reload={reload}')


def lan(exe, work, export, check):
    """Check host and guest restart and rejoin on loopback with two clean sets of saves."""
    from contextlib import ExitStack
    guest = copy_game(exe.parents[3],work/'Guest')
    for reload in (0,1):
        port=17880+reload
        common=[*FLAGS,'-DZLanQA','-NoSteam','-nosound','-FORCELOGFLUSH','-ResX=1600','-ResY=900','-ExecCmds=t.MaxFPS 30']
        if reload:
            common.append('-DZLanRead')
        def start(binary,url,tag,host,reading):
            log=work/f'{tag}-{reload}.log'
            args=[str(binary),url,f'-abslog={log}',*common]
            if host:
                args.extend([f'-port={port}','-MULTIHOME=127.0.0.1'])
            if reading and not reload:
                args.append('-DZLanRead')
            p=subprocess.Popen(args,cwd=binary.parent)
            stack.callback(stop,p)
            wait_player(p,log,host,int(reading))
            return p
        def stop(p):
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=25)
        with ExitStack() as stack:
            server=start(exe,MAP+'?listen','host',True,reload)
            client=start(guest,f'127.0.0.1:{port}','peer',False,reload)
            time.sleep(3)
            if not reload:
                stop(client)
                time.sleep(6)
                client=start(guest,f'127.0.0.1:{port}','rejoin',False,1)
                time.sleep(2)
            if server.poll() is not None or client.poll() is not None:
                raise ValueError('LAN process ended early')
            name = 'Cechy.png' if reload else 'Umiejetnosci.png'
            shots=list((exe.parents[2]/'Saved').rglob(name))
            if len(shots)!=1 or check.frame_size(plain(shots[0]))!=(1600,900):
                raise ValueError('Expected one LAN capture')
            shutil.copyfile(shots[0],export/name)
    write_report(export/'lan.json',dict(host_xp=10,guest_xp=20,rejoin=True,restart=True))


def ride_events(text):
    """Keep only the numerical replay records used by the two packaged forest checks."""
    if re.search(r'Fatal error|Ensure condition failed|Failed to compile Material|Shader compilation failures|Set new viewmode:',text):
        raise ValueError('Ride replay contains an engine or material error')
    return re.findall(
        r'ForestView active=\d+ slots=\d+ masks=\d+|PineMesh SM_GladePine82 slots=\d+|'
        r'PineWeather surface=Soft(?:Rain|Snow|Wind) ready=\d+ count=\d+|'
        r'DZCheck \d+ mount=\d+ mesh=\d+ speed=[\d.]+|'
        r'TreeIK groups=\d+ crowns=\d+ quality=\d+ radius=[\d.]+ gust=[\d.]+',text)


def ride(exe, work, export, check):
    """Exercise mounted and on-foot HUDs, material restoration and weather on the same clean game."""
    log = work/'ride.log'
    args = [str(exe),MAP,'-Dolina1000','-DZCheck',*FLAGS,'-nosound','-NoVSync','-NoScreenMessages',
            '-ResX=1600','-ResY=900','-UseFixedTimeStep','-FPS=30','-benchmark','-benchmarkseconds=23',
            f'-abslog={log}']
    subprocess.run(args,cwd=exe.parent,check=True,timeout=420)
    events=ride_events(log_text(log))
    write_report(export/'ride.json',dict(events=events))
    for frame in [103,201,276,620]:
        name=f'ride{frame}.png'
        files=list((exe.parents[2]/'Saved').rglob(name))
        if len(files)!=1 or check.frame_size(plain(files[0]))!=(1600,900):
            raise ValueError('Missing or invalid '+name)
        shutil.copyfile(files[0],export/name)
    print('Ride replay captured',len(events),'markers and four frames for inspection',flush=True)


def main():
    """Never start an installation or touch the player's copy of Windows."""
    import importlib.util
    mode=sys.argv[1]
    drive=Path(r'D:\dz\Builds')
    win, verifier=verify_source(drive)
    if shutil.disk_usage(drive).free < 9*1024**3:
        raise ValueError('Not enough free space for an isolated test')
    spec=importlib.util.spec_from_file_location('battle_check',verifier)
    check=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    root=plain(Path(sys.argv[2]))
    export=root/mode
    export.mkdir()
    with tempfile.TemporaryDirectory(prefix='qc-',dir=str(drive)) as tmp:
        work=Path(tmp)
        os.environ['TEMP']=os.environ['TMP']=str(work)
        exe=copy_game(win,work/'Windows')
        print('Win64 game SHA256',sha256(exe.read_bytes()).hexdigest(),flush=True)
        {'arena':arena,'valley':valley,'lan':lan,'ride':ride}[mode](exe,work,export,check)


if __name__=='__main__':
    main()
