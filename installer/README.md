# Windows build

Use Windows x64 with Python 3.12 including Tk, NSIS 3.13 and a clean virtual environment. Run the following in PowerShell from the repository root for an **unsigned** test build. For a signed release, follow [Windows code signing](../docs/CODE_SIGNING.md) after the tests.

```powershell
py -3.12 -m venv .venv-build
.\.venv-build\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.22.3
.\.venv-build\Scripts\Activate.ps1
python -B -m unittest discover -v
python -B installer\build.py --unsigned --makensis "C:\Program Files (x86)\NSIS\makensis.exe"
```

The build produces a per-user installer and SHA-256 file in **dist**. The build runs the application's offline self-test before packaging. The app includes the third-party notices under **_internal/licenses**.

To test a package in a new disposable folder, use **/S /TEST /D=C:\path to new folder**. Put the directory last. Test mode skips registration and shortcuts. Run **RailDeck.exe --self-test** in that folder and check for exit code 0. Remove this test copy with its own **Uninstall.exe /S /TEST**.
