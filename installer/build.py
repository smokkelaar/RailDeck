"""Build the Windows x64 release from a clean Python venv and an NSIS toolchain."""
import argparse
import hashlib
from importlib.metadata import distribution
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import runpy

if __package__:
    from . import signing
else:
    import signing

ROOT=Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src'
VERSION=runpy.run_path(str(SOURCE/'release_version.py'))['VERSION']
WIN_VERSION=VERSION+'.0'


def check_payload(payload):
    if not (payload/'RailDeck.exe').is_file() or not (payload/'_internal').is_dir():
        raise RuntimeError('Expected RailDeck.exe and _internal in the build payload.')
    for path in payload.rglob('*'):
        if (path.is_symlink() or getattr(path,'is_junction',lambda:False)()
                or path.name.lower().endswith(('.local.json','.log','.key','.sav','.pak','.pfx','.p12','.pem'))
                or path.name.lower() in ('commapikey.txt','metadata.json','language.code','.env')):
            raise RuntimeError('Unexpected data in payload: '+path.name)


def copy_guides(destination):
    """Keep local help usable offline. Point source links at this release."""
    def source_link(match):
        relative = match['path'].rstrip('/')
        kind = 'tree' if match['path'].endswith('/') else 'blob'
        return f'](https://github.com/smokkelaar/RailDeck/{kind}/v{VERSION}/{relative}'

    links = re.compile(r'\]\((?:\.\./)?(?P<path>(?:src|tests|tools|installer)/[^)#\s]*)')
    (destination/'docs'/'assets').mkdir(parents=True,exist_ok=True)
    guides = ('TRAINS.md','TESTING.md','QUICKSTART.md','README.nl.md','CODE_SIGNING.md','DEVELOPMENT.md')
    for path in (Path('README.md'), *(Path('docs')/name for name in guides)):
        text = (ROOT/path).read_text(encoding='utf-8')
        (destination/path).write_text(links.sub(source_link, text), encoding='utf-8', newline='\n')
    for picture in ('deck-en.png','doors-en.png','preview.png','fleet.png'):
        shutil.copyfile(ROOT/'docs'/'assets'/picture,destination/'docs'/'assets'/picture)


def prepare_payload(work):
    cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--onedir','--windowed','--noupx',
         '--name','RailDeck','--icon',str(SOURCE/'RailDeck.ico'),'--log-level','WARN',
         '--distpath',str(work/'dist'),'--workpath',str(work/'work'),'--specpath',str(work),
         '--add-data',str(SOURCE/'inventory.json')+';.',
         '--add-data',str(SOURCE/'RailDeck.ico')+';.',str(SOURCE/'app.py')]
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
    copy_guides(payload/'_internal')
    check_payload(payload)
    subprocess.run([str(payload/'RailDeck.exe'),'--self-test'],check=True,cwd=work,timeout=100)
    return payload


def package(payload, out, makensis, signer):
    """Keep unfinished builds out of the release paths even when signing fails."""
    check_payload(payload)
    if out.is_relative_to(payload):
        raise ValueError('The output directory must be outside the payload.')
    out.mkdir(parents=True,exist_ok=True)
    setup=out/f'RailDeck-{VERSION}-Windows-x64-Setup.exe'
    with tempfile.TemporaryDirectory(dir=out,prefix='.stage-') as scratch:
        stage=Path(scratch)
        candidate=stage/setup.name
        flags=[]
        env=dict(os.environ, RAILDECK_BUILD_PYTHON=sys.executable)
        if signer:
            # Keep the original payload reusable and unsigned.
            payload=Path(shutil.copytree(payload,stage/'payload'))
            signer.sign(payload/'RailDeck.exe')
            receipt=stage/'uninstaller.sha256'
            flags.append('/DSIGN_UNINSTALLER')
            env.update(RAILDECK_SIGN_HELPER=str(Path(signing.__file__).resolve()),
                       RAILDECK_UNINSTALL_RECEIPT=str(receipt))
        subprocess.run([makensis,'/V2',*flags,f'/DVERSION={VERSION}',f'/DWIN_VERSION={WIN_VERSION}',
                        f'/DSOURCE={SOURCE}',f'/DPAYLOAD={payload}',f'/DOUTPUT={candidate}',
                        str(ROOT/'installer'/'RailDeck.nsi')],cwd=ROOT/'installer',env=env,check=True)
        if signer:
            uninstaller=stage/'Uninstall.exe'
            if (not receipt.is_file() or not uninstaller.is_file()
                    or receipt.read_text(encoding='ascii')!=hashlib.sha256(uninstaller.read_bytes()).hexdigest()):
                raise RuntimeError('NSIS did not confirm the signed uninstaller.')
            signer.sign(candidate)
        with candidate.open('rb') as binary:
            checksum=hashlib.file_digest(binary,'sha256').hexdigest()
        digest=candidate.with_suffix('.exe.sha256')
        digest.write_text(f'{checksum}  {setup.name}\n',encoding='ascii')
        candidate.replace(setup)
        digest.replace(setup.with_suffix('.exe.sha256'))
    print(setup,setup.stat().st_size,checksum)


def main(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument('--makensis',default='makensis.exe')
    parser.add_argument('--work',type=Path)
    parser.add_argument('--payload',type=Path,help='Reuse an already tested, built payload')
    parser.add_argument('--out',type=Path,default=ROOT/'dist')
    parser.add_argument('--bundle-only',action='store_true')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--unsigned',action='store_true',help='Build without signing')
    mode.add_argument('--sign',action='store_true',help='Require three verified Authenticode signatures')
    mode.add_argument('--check-signing',action='store_true',help='Check signing settings without building or signing')
    args=parser.parse_args(argv)
    if sys.platform!='win32' or sys.maxsize<2**32:raise SystemExit('Use Windows x64')
    signer=None
    if args.sign or args.check_signing:
        if args.bundle_only:parser.error('Use --unsigned for --bundle-only')
        try:
            signer=signing.Signer.load()
            signer.check()
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            raise SystemExit(f'Signing configuration failed. {exc}') from exc
        if args.check_signing:
            print('Local signing checks passed. No signing or remote authorization attempted.')
            return
    else:
        if signing.configured() and not args.unsigned:
            parser.error('Signing settings detected. Choose --sign or --unsigned.')
        print('UNSIGNED build. No signing or signature verification will run.')
    if args.payload:payload=args.payload.resolve()
    else:
        work=args.work.resolve() if args.work else Path(tempfile.mkdtemp(prefix='raildeck-build-'))
        work.mkdir(parents=True,exist_ok=True)
        payload=prepare_payload(work)
    if args.bundle_only:
        print(payload)
        return
    package(payload,args.out.resolve(),args.makensis,signer)


if __name__=='__main__':main()
