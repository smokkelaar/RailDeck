"""Build the Windows x64 release from a clean Python venv and an NSIS toolchain."""
import argparse
import hashlib
from importlib.metadata import distribution
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import runpy

ROOT=Path(__file__).resolve().parents[1]
VERSION=runpy.run_path(str(ROOT/'release_version.py'))['VERSION']
WIN_VERSION=VERSION+'.0'


def prepare_payload(work):
    cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--onedir','--windowed','--noupx',
         '--name','RailDeck','--icon',str(ROOT/'RailDeck.ico'),'--log-level','WARN',
         '--distpath',str(work/'dist'),'--workpath',str(work/'work'),'--specpath',str(work),
         '--add-data',str(ROOT/'inventory.json')+';.',
         '--add-data',str(ROOT/'RailDeck.ico')+';.',str(ROOT/'app.py')]
    subprocess.run(cmd,check=True,cwd=ROOT)
    payload=work/'dist'/'RailDeck'
    notices=payload/'_internal'/'licenses'
    notices.mkdir(parents=True,exist_ok=True)
    for dependency in ('Pillow','psutil','streamdeck','hidapi'):
        dist=distribution(dependency)
        target=notices/(dependency+'-'+dist.version)
        target.mkdir(exist_ok=True)
        for file in dist.files:
            if file.name.lower().startswith(('license','copying','notice')):
                shutil.copyfile(dist.locate_file(file),target/file.name)
        if not any(target.iterdir()):raise RuntimeError('No license found for '+dependency)
    shutil.copyfile(Path(sys.base_prefix)/'LICENSE.txt',notices/'Python.txt')
    for license_path in (Path(sys.base_prefix)/'tcl').glob('*/license.terms'):
        shutil.copyfile(license_path,notices/(license_path.parent.name+'.txt'))
    shutil.copyfile(ROOT/'README.md',payload/'_internal'/'README.md')
    shutil.copyfile(ROOT/'TRAINS.md',payload/'_internal'/'TRAINS.md')
    # Avoid including any local settings, game files, logs or credentials.
    for path in payload.rglob('*'):
        if path.name.lower().endswith(('.local.json','.log','.key','.sav','.pak')) or path.name in (
                'CommAPIKey.txt','metadata.json','language.code'):
            raise RuntimeError('Unexpected data in payload: '+path.name)
    subprocess.run([str(payload/'RailDeck.exe'),'--self-test'],check=True,cwd=work,timeout=100)
    return payload


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--makensis',default='makensis.exe')
    parser.add_argument('--work',type=Path)
    parser.add_argument('--payload',type=Path,help='Reuse an already tested, built payload')
    parser.add_argument('--out',type=Path,default=ROOT/'dist')
    parser.add_argument('--bundle-only',action='store_true')
    args=parser.parse_args()
    if sys.platform!='win32' or sys.maxsize<2**32:raise SystemExit('Use Windows x64')
    if args.payload:payload=args.payload.resolve()
    else:
        work=args.work.resolve() if args.work else Path(tempfile.mkdtemp(prefix='raildeck-build-'))
        work.mkdir(parents=True,exist_ok=True)
        payload=prepare_payload(work)
    if args.bundle_only:
        print(payload)
        return
    args.out.mkdir(parents=True,exist_ok=True)
    setup=args.out.resolve()/f'RailDeck-{VERSION}-Windows-x64-Setup.exe'
    subprocess.run([args.makensis,'/V2',f'/DVERSION={VERSION}',f'/DWIN_VERSION={WIN_VERSION}',
                    f'/DPAYLOAD={payload}',f'/DOUTPUT={setup}',
                    str(ROOT/'installer'/'RailDeck.nsi')],cwd=ROOT/'installer',check=True)
    checksum=hashlib.sha256(setup.read_bytes()).hexdigest()
    setup.with_suffix('.exe.sha256').write_text(f'{checksum}  {setup.name}\n',encoding='ascii')
    print(setup,setup.stat().st_size,checksum)


if __name__=='__main__':main()
