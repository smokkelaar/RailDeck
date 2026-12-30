# Windows build

Use Windows x64 with Python 3.12 including Tk, and NSIS 3.13. Put Python on PATH for the installer's generated cleanup list. Use a clean virtual environment.

```powershell
py -3.12 -m venv .venv-build
.\.venv-build\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.22.3
.\.venv-build\Scripts\python.exe -m unittest discover
.\.venv-build\Scripts\python.exe installer\build.py --makensis "C:\Program Files (x86)\NSIS\makensis.exe"
```

The build produces a per-user installer and SHA-256 file in **dist**. The build runs the application's offline self-test before packaging. The app includes the third-party notices under **_internal/licenses**.

To test a package in a new disposable folder, use **/S /TEST /D=C:\path to new folder**. Put the directory last. Test mode skips registration and shortcuts. Run **RailDeck.exe --self-test** in that folder and check for exit code 0. Remove this test copy with its own **Uninstall.exe /S /TEST**.
