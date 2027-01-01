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

GUIDES = (Path('LICENSE'), Path('README.md'), Path('docs/TRAINS.md'), Path('docs/TESTING.md'),
          Path('docs/QUICKSTART.md'), Path('docs/README.nl.md'),
          Path('docs/CODE_SIGNING.md'), Path('docs/DEVELOPMENT.md'))
PICTURES = tuple(Path('docs/assets')/name for name in
                 ('deck-en.png','doors-en.png','preview.png','fleet.png'))
DEPENDENCIES = ('Pillow','psutil','streamdeck','hidapi')
NOTICE_PREFIXES = ('license','copying','notice')


def linked(path):
    return path.is_symlink() or getattr(path,'is_junction',lambda:False)()


def check_payload(payload):
    """Check the onedir layout without loading or running any supplied code.

    These checks catch missing files and empty placeholders. Reuse only a
    trusted build that already passed its self-test for the intended release.
    """
    def nonempty(path):
        return path.is_file() and path.stat().st_size > 0

    if linked(payload) or not payload.is_dir():
        raise RuntimeError('Expected a regular build payload directory.')
    payload = payload.resolve()
    app = payload/'RailDeck.exe'
    internal = payload/'_internal'
    if linked(app) or linked(internal) or not nonempty(app) or not internal.is_dir():
        raise RuntimeError('Expected a nonempty RailDeck.exe and an _internal directory.')
    for key in (signing.TOOL, signing.DLIB, signing.METADATA):
        configured = os.environ.get(key)
        if configured and Path(configured).is_absolute() and Path(configured).resolve().is_relative_to(payload):
            raise RuntimeError(f'Keep {key} outside the build payload.')
    for path in payload.rglob('*'):
        name = path.name.lower()
        if (linked(path)
                or name.endswith(('.local.json','.log','.key','.sav','.pak','.pfx','.p12','.pem',
                                  '.pvk','.cer','.env'))
                or name.startswith('.env.')
                or name in ('commapikey.txt','metadata.json','language.code','signtool.exe',
                            'azure.codesigning.dlib.dll')):
            raise RuntimeError('Unexpected data in payload: '+path.name)

    for name in ('inventory.json','RailDeck.ico',*GUIDES,*PICTURES,'licenses/Python.txt',
                 'base_library.zip','_ctypes.pyd','_socket.pyd','_tkinter.pyd',
                 '_tcl_data/init.tcl','_tk_data/tk.tcl'):
        if not nonempty(internal/name):
            raise RuntimeError(f'Missing or empty payload file: _internal/{name}')
    # Match the runtime bundled by PyInstaller independently of the Python
    # environment used to repackage it. python3.dll alone is only a shim.
    for pattern in ('python3[0-9]*.dll','tcl[0-9]*.dll','tk[0-9]*.dll'):
        if not any(nonempty(path) for path in internal.glob(pattern)):
            raise RuntimeError(f'Missing or empty runtime file: _internal/{pattern}')
    for module in ('hid','psutil/_psutil_windows','PIL/_imaging','PIL/_imagingft','PIL/_imagingtk'):
        if not (nonempty(internal/(module+'.pyd')) or
                any(nonempty(path) for path in internal.glob(module+'.cp*-win_amd64.pyd'))):
            raise RuntimeError(f'Missing or empty Windows extension: _internal/{module}')
    for dependency in DEPENDENCIES:
        notices = (internal/'licenses').glob(dependency+'-[0-9]*/*')
        if not any(path.name.lower().startswith(NOTICE_PREFIXES) and nonempty(path) for path in notices):
            raise RuntimeError(f'Missing or empty notice for {dependency} in _internal/licenses.')
    return payload


def copy_guides(destination):
    """Keep local help usable offline. Point source links at this release."""
    def source_link(match):
        relative = match['path'].rstrip('/')
        kind = 'tree' if match['path'].endswith('/') else 'blob'
        return f'](https://github.com/smokkelaar/RailDeck/{kind}/v{VERSION}/{relative}'

    links = re.compile(r'\]\((?:\.\./)?(?P<path>(?:src|tests|tools|installer)/[^)#\s]*)')
    (destination/'docs'/'assets').mkdir(parents=True,exist_ok=True)
    for path in GUIDES:
        text = (ROOT/path).read_text(encoding='utf-8')
        (destination/path).write_text(links.sub(source_link, text), encoding='utf-8', newline='\n')
    for picture in PICTURES:
        shutil.copyfile(ROOT/picture,destination/picture)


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
    for dependency in DEPENDENCIES:
        dist=distribution(dependency)
        target=notices/(dependency+'-'+dist.version)
        target.mkdir(exist_ok=True)
        for file in dist.files:
            if file.name.lower().startswith(NOTICE_PREFIXES):
                shutil.copyfile(dist.locate_file(file),target/file.name)
        if not any(target.iterdir()):raise RuntimeError('No license found for '+dependency)
    shutil.copyfile(Path(sys.base_prefix)/'LICENSE.txt',notices/'Python.txt')
    for license_path in (Path(sys.base_prefix)/'tcl').glob('*/license.terms'):
        shutil.copyfile(license_path,notices/(license_path.parent.name+'.txt'))
    copy_guides(payload/'_internal')
    check_payload(payload)
    subprocess.run([str(payload/'RailDeck.exe'),'--self-test'],check=True,cwd=work,timeout=100)
    return payload


def release_paths(out):
    setup = out/f'RailDeck-{VERSION}-Windows-x64-Setup.exe'
    checksum = setup.with_suffix('.exe.sha256')
    if any(os.path.lexists(path) for path in (setup, checksum)):
        raise FileExistsError('Release file already exists. Choose a fresh --out directory.')
    return setup, checksum


def publish_pair(candidate, digest, out):
    # On Windows rename fails if the destination appeared during the build.
    # Make the executable available last. Roll back only our own checksum.
    setup, checksum = release_paths(out)
    identity = digest.stat()
    digest.rename(checksum)
    try:
        candidate.rename(setup)
    except BaseException:
        if checksum.is_file() and os.path.samestat(identity, checksum.lstat()):
            checksum.unlink()
        raise


def package(payload, out, makensis, signer):
    """Keep unfinished builds out of the release paths even when signing fails."""
    payload = check_payload(payload)
    if out.is_relative_to(payload):
        raise ValueError('The output directory must be outside the payload.')
    out.mkdir(parents=True,exist_ok=True)
    setup,_=release_paths(out)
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
        publish_pair(candidate,digest,out)
    print(setup,setup.stat().st_size,checksum)


def main(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument('--makensis',default='makensis.exe')
    parser.add_argument('--work',type=Path)
    parser.add_argument('--payload',type=Path,help=(
        'Reuse a trusted onedir build that passed its self-test. Check runtime files, '
        'data, guides and notices without running the supplied application.'))
    parser.add_argument('--out',type=Path,default=ROOT/'dist')
    parser.add_argument('--bundle-only',action='store_true')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--unsigned',action='store_true',help='Build without signing')
    mode.add_argument('--sign',action='store_true',help='Require three verified Authenticode signatures')
    mode.add_argument('--check-signing',action='store_true',help='Run local signing preflight only. No build, signing or cloud authentication.')
    args=parser.parse_args(argv)
    if sys.platform!='win32' or sys.maxsize<2**32:raise SystemExit('Use Windows x64')
    if not args.check_signing and not args.bundle_only:
        release_paths(args.out.resolve())
    signer=None
    if args.sign or args.check_signing:
        if args.bundle_only:parser.error('Use --unsigned for --bundle-only')
        try:
            signer=signing.Signer.load()
            signer.check()
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            raise SystemExit(f'Signing configuration failed. {exc}') from exc
        if args.check_signing:
            if signer.provider[0]=='/dlib':
                print('Azure local preflight passed for file paths and metadata. '
                      'No signing tools were run. Cloud access remains untested.')
            else:
                print('Local certificate checks passed. No signing or remote authorization attempted.')
            return
    else:
        if signing.configured() and not args.unsigned:
            parser.error('Signing settings detected. Choose --sign or --unsigned.')
        print('UNSIGNED build. No signing or signature verification will run.')
    if args.payload:
        payload=check_payload(args.payload) if args.bundle_only else args.payload
    else:
        work=args.work.resolve() if args.work else Path(tempfile.mkdtemp(prefix='raildeck-build-'))
        work.mkdir(parents=True,exist_ok=True)
        payload=prepare_payload(work)
    if args.bundle_only:
        print(payload)
        return
    package(payload,args.out.resolve(),args.makensis,signer)


if __name__=='__main__':main()
