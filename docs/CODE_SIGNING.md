# Windows code signing

RailDeck can sign the app, the embedded uninstaller and the final setup executable. A signed release needs a verified publisher identity. Microsoft notes that [SmartScreen reputation can still take time to build](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options).

Follow [Prepare and test](../installer/README.md#prepare-and-test) to create `.venv-build` on a trusted Windows build machine. Use a reviewed checkout. Run all commands from the repository root in one PowerShell session. Keep private keys, passwords, PINs and tokens out of the repository, build arguments and logs. Keep signing tools and metadata outside both the checkout and the app payload.

## Choose one identity

Configure one provider. If you switch providers, start a fresh session without the previous provider's settings.

**Windows certificate store.** Use a publicly trusted code signing certificate in `Cert:\CurrentUser\My`. Its private key can stay on a hardware token or in a provider's secure key store. Install the provider's middleware and use its own prompt for authorization. Copy the selected certificate's public 40-digit hexadecimal thumbprint. Windows uses it to select a single certificate. The file and timestamp digests use SHA-256.

```powershell
$env:RAILDECK_CERT_SHA1 = (Read-Host 'Public certificate thumbprint') -replace '\s',''
```

**Certum SimplySign.** Confirm eligibility with Certum before buying a certificate. A public repository alone does not establish eligibility for the [Open Source certificate](https://support.certum.eu/en/code-signing-required-documents/). For [Open Source Code Signing](https://shop.certum.eu/open-source-code-signing-on-simplysign.html), provide the [public project and maintainer credit](https://github.com/smokkelaar/RailDeck#raildeck), [GPL-3.0-only license](https://github.com/smokkelaar/RailDeck/blob/main/LICENSE) and free release links. Confirm that the applicant name matches the identity document and ask Certum to confirm eligibility given optional Steam gifts and commercial redistribution rights. Sign only qualifying free builds. After issuance, connect the virtual card in SimplySign Desktop, then check the Windows certificate store as described above. Verify the subject, issuer and validity dates before selecting a thumbprint. Use the Windows store configuration only. Keep the phone confirmation and PIN on the signer's own devices. Disconnect the card after signing.

**Azure Artifact Signing.** Check [Microsoft’s current eligibility rules](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) first. Use a public trust profile with a validated publisher and the Certificate Profile Signer role.

Install the [Microsoft signing client and matching x64 tools](https://learn.microsoft.com/en-us/azure/trusted-signing/how-to-signing-integrations). For signing, authenticate through a supported identity such as a signed-in Azure CLI account or a managed identity.

Create a UTF-8 JSON file with public profile information. Copy the regional endpoint and names from your account. This example uses West Europe.

```json
{
  "Endpoint": "https://weu.codesigning.azure.net",
  "CodeSigningAccountName": "your-signing-account",
  "CertificateProfileName": "your-release-profile"
}
```

RailDeck also accepts an optional `CorrelationId` string and an `ExcludeCredentials` array of strings. Use nonempty, printable values. Other fields fail the local check. Point the build at the official DLL and the JSON file.

```powershell
$env:RAILDECK_SIGN_DLIB = (Read-Host 'Full path to Azure.CodeSigning.Dlib.dll').Trim('"')
$env:RAILDECK_SIGN_METADATA = (Read-Host 'Full path to the signing metadata JSON').Trim('"')
```

## Check and build

Set the full path to Microsoft's x64 [SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool) from the Windows SDK or the signing client. Adjust the NSIS path if needed.

```powershell
$ErrorActionPreference = 'Stop'
$env:RAILDECK_SIGNTOOL = (Read-Host 'Full path to signtool.exe').Trim('"')
.\.venv-build\Scripts\python.exe -B installer\build.py --check-signing
if ($LASTEXITCODE -ne 0) { throw 'Signing configuration failed' }
```

**The preflight is local only.** It checks file paths, expected tool names and nonempty files. For Azure it checks the shape of the metadata and the endpoint format without running SignTool, loading the DLL or authenticating. For the Windows store it checks the selected certificate’s validity period, code signing usage and private key association. The signing step tests tool compatibility, authorization and timestamp connectivity.

Use a fresh output directory for each build of the same version. The build stops if either the installer or its checksum already exists.

```powershell
.\.venv-build\Scripts\python.exe -B installer\build.py --sign --out dist\signed --makensis "C:\Program Files (x86)\NSIS\makensis.exe"
if ($LASTEXITCODE -ne 0) { throw 'Do not publish this build' }
```

The build signs a staged copy of `RailDeck.exe`. [NSIS runs its uninstaller hook](https://nsis.sourceforge.io/Docs/Chapter5.html) before packaging `Uninstall.exe`. SignTool then signs the completed setup. Each signature uses an RFC 3161 timestamp from DigiCert or Microsoft and must pass `verify /pa /all /tw`. SignTool warnings stop the build. The SHA-256 file covers the final signed installer.

Before publishing, [test the signed package](../installer/README.md#test-a-package) and inspect all three signatures. Publish only the verified installer and its matching checksum from the successful build.

For local testing use `--unsigned` and a separate output directory. With signing credentials configured, omitting the choice stops the build. Never sign a reused `--payload` unless you have verified its source and contents.
