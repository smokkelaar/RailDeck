"""Offline packaging checks. No real certificates, signing, network or installation."""
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from installer import build, signing


# A synthetic Windows onedir tree. CI needs neither PyInstaller nor NSIS.
INTERNAL_FILES = (
    'inventory.json', 'RailDeck.ico', 'LICENSE', 'README.md', 'docs/QUICKSTART.md',
    'docs/TRAINS.md', 'docs/TESTING.md', 'docs/README.nl.md', 'docs/CODE_SIGNING.md',
    'docs/DEVELOPMENT.md', 'docs/assets/deck-en.png', 'docs/assets/doors-en.png',
    'docs/assets/preview.png', 'docs/assets/fleet.png',
    'licenses/Python.txt', 'licenses/psutil-7.2.2/LICENSE', 'licenses/hidapi-0.16.0/LICENSE.txt',
    'licenses/Pillow-12.3.0/NOTICE', 'licenses/streamdeck-0.10.0/COPYING',
    'base_library.zip', 'python312.dll', '_ctypes.pyd', '_socket.pyd', '_tkinter.pyd',
    'tcl86t.dll', 'tk86t.dll', '_tcl_data/init.tcl', '_tk_data/tk.tcl',
    'hid.cp312-win_amd64.pyd', 'psutil/_psutil_windows.pyd', 'PIL/_imaging.cp312-win_amd64.pyd',
    'PIL/_imagingft.cp312-win_amd64.pyd', 'PIL/_imagingtk.cp312-win_amd64.pyd',
)


class Signing(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix='QA & signing ')
        self.addCleanup(scratch.cleanup)
        # Windows runners may expose TEMP through an 8.3 alias. Compare
        # the same absolute paths the build and SignTool adapter use.
        self.root = Path(scratch.name).resolve()
        self.out = self.root/'out'
        self.payload = self.root/'payload'
        self.internal = self.payload/'_internal'
        for name in INTERNAL_FILES:
            path = self.internal/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b'fixture')
        self.app = self.payload/'RailDeck.exe'
        self.app.write_bytes(b'unsigned fixture')
        self.tool = self.root/'signtool.exe'
        self.tool.write_bytes(b'fixture')
        self.stdout = io.StringIO()
        self.args = ['--payload',str(self.payload),'--out',str(self.out)]
        env = {'SystemRoot':str(self.root),signing.TOOL:str(self.tool)}
        for context in (patch.dict(os.environ,env,clear=True),
                        patch.object(signing,'ROOT',self.root/'checkout'),
                        patch.object(sys,'platform','win32'), redirect_stdout(self.stdout),
                        redirect_stderr(io.StringIO())):
            self.enterContext(context)
        self.process = self.enterContext(patch('subprocess.run',side_effect=self.simulate))
        self.steps = []
        self.error = None

    def simulate(self, cmd, **kwargs):
        self.assertTrue(kwargs['check'])
        if cmd[0]=='makensis.exe':
            self.steps.append('compile')
            options = dict(a[2:].split('=',1) for a in cmd if a.startswith('/D') and '=' in a)
            output = Path(options['OUTPUT'])
            if '/DSIGN_UNINSTALLER' in cmd:
                self.assertEqual((Path(options['PAYLOAD'])/'RailDeck.exe').read_bytes(),b'signed')
                if self.error!='skipped hook':
                    uninstaller = output.parent/'temporary uninstaller.tmp'
                    uninstaller.touch()
                    with patch.dict(os.environ,kwargs['env']):
                        signing.uninstaller(uninstaller)
                    self.assertEqual(uninstaller.read_bytes(),b'signed')
                    if self.error=='modified uninstaller':
                        (output.parent/'Uninstall.exe').write_bytes(b'changed')
            output.write_bytes(b'compiled')
        elif cmd[0].endswith('powershell.exe'):
            self.steps.append('preflight')
            self.assertIn('-NonInteractive',cmd)
        else:
            self.assertEqual(cmd[0],str(self.tool))
            file = Path(cmd[-1])
            self.steps.append((cmd[1],file.name if file.name in ('RailDeck.exe','Uninstall.exe') else 'setup'))
            if cmd[1]=='sign':
                self.assertEqual(cmd[2:5],['/fd','SHA256','/tr'])
                self.assertEqual(cmd[6:8],['/td','SHA256'])
                self.assertFalse(set(cmd).intersection(('/p','/f','/a','/t')))
                file.write_bytes(b'signed')
            else:
                self.assertEqual(cmd[1:-1],['verify','/pa','/all','/tw'])
        if self.steps[-1]==self.error:
            raise subprocess.CalledProcessError(2,cmd)

    def test_no_identity_or_invalid_thumbprint_never_builds(self):
        for cert in (None,'','A'*39,'-'*40):
            if cert is not None:os.environ[signing.CERT]=cert
            with self.assertRaises(SystemExit):
                build.main(['--sign',*self.args])
        self.process.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_missing_certificate_stops_before_build(self):
        os.environ[signing.CERT]='C'*40
        self.error='preflight'
        with self.assertRaises(SystemExit):
            build.main(['--sign',*self.args])
        self.assertEqual(self.steps,['preflight'])
        self.assertFalse(self.out.exists())

    def test_check_only(self):
        os.environ[signing.CERT]='C'*40
        build.main(['--check-signing'])
        self.assertEqual(self.steps,['preflight'])

    def test_explicit_unsigned_build(self):
        os.environ[signing.CERT]='C'*40
        with self.assertRaises(SystemExit):
            build.main(self.args)
        build.main(['--unsigned',*self.args])
        self.assertEqual(self.steps,['compile'])
        self.assertEqual(next(self.out.glob('*.exe')).read_bytes(),b'compiled')

    def test_signing_order_and_final_checksum(self):
        os.environ[signing.CERT]='C'*40
        build.main(['--sign',*self.args])
        self.assertEqual(self.steps,['preflight',('sign','RailDeck.exe'),('verify','RailDeck.exe'),
                         'compile',('sign','Uninstall.exe'),('verify','Uninstall.exe'),
                         ('sign','setup'),('verify','setup')])
        self.assertEqual(self.process.call_args_list[1].args[0][8:-1],['/s','My','/sha1','C'*40])
        self.assertEqual(self.app.read_bytes(),b'unsigned fixture')
        exe=next(self.out.glob('*.exe'))
        self.assertEqual(set(self.out.iterdir()),{exe,exe.with_suffix('.exe.sha256')})
        self.assertEqual(exe.with_suffix('.exe.sha256').read_text(),
                         hashlib.sha256(b'signed').hexdigest()+'  '+exe.name+'\n')

    def test_no_release_after_missing_hook_or_warning(self):
        os.environ[signing.CERT]='C'*40
        for failure in ('skipped hook','modified uninstaller',('verify','Uninstall.exe'),
                        ('sign','RailDeck.exe'),('verify','RailDeck.exe'),('verify','setup')):
            self.error=failure
            with self.subTest(failure=failure), self.assertRaises((RuntimeError,subprocess.CalledProcessError)):
                build.main(['--sign',*self.args])
            self.assertFalse(list(self.out.iterdir()))
        self.assertIn("!uninstfinalize", (ROOT/'installer'/'RailDeck.nsi').read_text(encoding='utf8'))

    def test_no_private_files_in_reused_payload(self):
        for name in ('credentials.pfx','local.PVK','.env','.env.local','test.env','fixture.cer',
                     'signtool.exe','Azure.CodeSigning.Dlib.dll'):
            with self.subTest(name=name):
                path=self.payload/'_internal'/name
                path.touch()
                with self.assertRaises(RuntimeError):
                    build.main(['--unsigned',*self.args])
                path.unlink()
        self.process.assert_not_called()

    def test_reused_bundle_is_checked_without_running_it(self):
        args = ['--unsigned','--bundle-only',*self.args]
        build.main(args)
        self.assertIn(str(self.payload),self.stdout.getvalue())
        (self.internal/'docs/QUICKSTART.md').unlink()
        with self.assertRaisesRegex(RuntimeError,'QUICKSTART'):
            build.main(args)
        self.assertFalse(self.out.exists())
        self.process.assert_not_called()

    def test_links_are_rejected_without_requiring_windows_symlink_privileges(self):
        for link in (self.payload, self.internal, self.app, self.internal/'docs'):
            with self.subTest(link=link.name), patch.object(build,'linked',side_effect=lambda p: p==link):
                with self.assertRaises(RuntimeError):
                    build.main(['--unsigned',*self.args])
        self.process.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_empty_tree_and_directory_placeholders_are_rejected(self):
        incomplete = self.root/'incomplete'
        incomplete.mkdir()
        (incomplete/'RailDeck.exe').write_bytes(b'fixture')
        folder = incomplete/'_internal'
        args = ['--unsigned','--payload',str(incomplete),'--out',str(self.out)]
        folder.touch()
        with self.assertRaisesRegex(RuntimeError,'_internal'):
            build.main(args)
        folder.unlink()
        folder.mkdir()
        with self.assertRaisesRegex(RuntimeError,'inventory'):
            build.main(args)
        folder.joinpath('inventory.json').mkdir()
        with self.assertRaisesRegex(RuntimeError,'inventory'):
            build.main(args)
        self.process.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_missing_or_empty_files_stop_packaging(self):
        # A shim, a wheel for another architecture and unrelated text are
        # insufficient substitutes for the corresponding required files.
        for name in ('python3.dll','hid.cp312-win32.pyd','licenses/psutil-7.2.2/README.txt'):
            (self.internal/name).write_bytes(b'other')
        for path in [self.app, *(self.internal/name for name in INTERNAL_FILES)]:
            original = path.read_bytes()
            path.unlink()
            try:
                for state in ('missing','empty'):
                    if state=='empty':
                        path.touch()
                    with self.subTest(path=path.name,state=state), self.assertRaises(RuntimeError):
                        build.main(['--unsigned',*self.args])
            finally:
                path.write_bytes(original)
        self.process.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_unsigned_and_signed_builds_require_notices(self):
        self.cloud_fixture()
        (self.internal/'licenses').rename(self.internal/'old-notices')
        for mode in ('--unsigned','--sign'):
            with self.subTest(mode=mode), self.assertRaisesRegex(RuntimeError,'licenses'):
                build.main([mode,*self.args])
        self.process.assert_not_called()
        self.assertFalse(self.out.exists())

    def cloud_fixture(self):
        dll=self.root/'Azure.CodeSigning.Dlib.dll'
        dll.write_bytes(b'fixture')
        profile=self.root/'profile.json'
        os.environ.update({signing.DLIB:str(dll),signing.METADATA:str(profile)})
        data=dict(Endpoint='https://weu.codesigning.azure.net',CodeSigningAccountName='example',
                  CertificateProfileName='release')
        profile.write_text(json.dumps(data))
        return dll,profile,data

    def test_cloud_identity_and_public_metadata_only(self):
        dll,profile,data=self.cloud_fixture()
        build.main(['--sign',*self.args])
        cmd=self.process.call_args_list[0].args[0]
        self.assertEqual(cmd[8:-1],['/dlib',str(dll),'/dmdf',str(profile)])
        self.assertNotIn('preflight',self.steps)
        for change in (dict(Endpoint='https://weu.codesigning.azure.net.example.com'),dict(Secret='invalid')):
            profile.write_text(json.dumps({**data,**change}))
            with self.assertRaises(ValueError):signing.Signer.load()
        os.environ[signing.CERT]='A'*40
        with self.assertRaisesRegex(ValueError,'exactly one'):signing.Signer.load()

    def test_cloud_preflight_is_local_only(self):
        _,profile,data=self.cloud_fixture()
        data.update(CorrelationId='example',ExcludeCredentials=['EnvironmentCredential'])
        profile.write_text(json.dumps(data))
        build.main(['--check-signing',*self.args])
        self.assertIn('Azure local preflight',self.stdout.getvalue())
        self.assertFalse(self.out.exists())
        self.process.assert_not_called()

    def test_cloud_preflight_rejects_empty_files_and_invalid_optional_fields(self):
        dll,profile,data=self.cloud_fixture()
        for path in (self.tool,dll,profile):
            with self.subTest(file=path.name):
                content=path.read_bytes()
                path.write_bytes(b'')
                with self.assertRaises(SystemExit):build.main(['--check-signing'])
                path.write_bytes(content)
        for change in (dict(ExcludeCredentials=42),dict(ExcludeCredentials='text'),
                       dict(ExcludeCredentials=[' ']),dict(ExcludeCredentials=[{}]),
                       dict(CorrelationId={}),dict(CorrelationId='\n')):
            with self.subTest(change=change):
                profile.write_text(json.dumps({**data,**change}))
                with self.assertRaises(SystemExit):build.main(['--check-signing'])
        self.process.assert_not_called()

    def test_selected_profile_cannot_be_bundled_under_an_arbitrary_name(self):
        _,profile,_=self.cloud_fixture()
        copied=self.payload/'_internal'/'selected-profile.json'
        copied.write_bytes(profile.read_bytes())
        os.environ[signing.METADATA]=str(copied)
        for mode in ('--sign','--unsigned'):
            with self.subTest(mode=mode), self.assertRaisesRegex(RuntimeError,signing.METADATA):
                build.main([mode,*self.args])
        self.process.assert_not_called()

    def test_existing_release_files_are_never_overwritten(self):
        os.environ[signing.CERT]='C'*40
        for name in ('setup','checksum','both'):
            with self.subTest(existing=name):
                out=self.out/name
                out.mkdir(parents=True)
                setup,digest=build.release_paths(out)
                if name!='checksum':setup.write_bytes(b'previous setup')
                if name!='setup':digest.write_bytes(b'previous digest')
                before={p:p.read_bytes() for p in out.iterdir()}
                with self.assertRaises(FileExistsError):
                    build.main(['--sign','--out',str(out)])
                self.assertEqual({p:p.read_bytes() for p in out.iterdir()},before)
        self.process.assert_not_called()

    def test_interrupted_publication_preserves_other_files(self):
        self.out.mkdir()
        other=self.out/'unrelated.exe'
        other.write_bytes(b'keep')
        rename=Path.rename
        for target in build.release_paths(self.out):
            def blocked(path,destination):
                if destination==target:raise PermissionError('synthetic lock')
                return rename(path,destination)
            with self.subTest(target=target.name), patch.object(Path,'rename',blocked):
                with self.assertRaises(PermissionError):build.main(['--unsigned',*self.args])
                self.assertEqual(list(self.out.iterdir()),[other])
                self.assertEqual(other.read_bytes(),b'keep')

    def test_conflict_after_compile_does_not_replace_another_setup(self):
        setup,digest=build.release_paths(self.out)
        def compile_and_race(*args,**kwargs):
            self.simulate(*args,**kwargs)
            setup.write_bytes(b'other build')
        self.process.side_effect=compile_and_race
        with self.assertRaises(FileExistsError):build.main(['--unsigned',*self.args])
        self.assertEqual(setup.read_bytes(),b'other build')
        self.assertFalse(digest.exists())
