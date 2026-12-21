# pmxcli for Windows x64

## 1. Put the app in a folder

Use a standard Windows account on an Intel or AMD 64-bit PC. No Python installation, administrator privileges or PATH changes are required. The preview is unsigned. Follow your organization's software policy and do not bypass security warnings.

1. Download [pmxcli-windows-amd64.exe and SHA256SUMS](https://github.com/anibalojeda/pmxcli/releases/latest) from the same release.
2. Open `%USERPROFILE%` in File Explorer and create a folder named **pmxcli**.
3. Move both files into the folder. Turn on **View → Show → File name extensions**. Rename `pmxcli-windows-amd64.exe` to `pmxcli.exe`.

For a Windows user named Alex, the two locations are:

| File | Example location |
| --- | --- |
| Application | `C:\Users\Alex\pmxcli\pmxcli.exe` |
| Private settings | `C:\Users\Alex\.pmxcli\config` |

Only the application belongs in the downloaded folder. Your settings stay in your Windows profile when you replace the app.

## 2. Verify the app and try it offline

Open PowerShell. The commands use your own profile automatically. Do not type “Alex”.

```powershell
cd "$HOME\pmxcli"
Get-FileHash .\pmxcli.exe -Algorithm SHA256
```

Compare the result with the pmxcli-windows-amd64.exe entry in SHA256SUMS. Stop if it differs.

```powershell
.\pmxcli.exe --version
.\pmxcli.exe resources --preview
```

The first command prints the version. The second shows a request without contacting a server. The leading `.\` tells PowerShell to run the file in the current folder.

## 3. Set up your connection once

```powershell
.\pmxcli.exe config-init
```

Enter the cluster IP or hostname and port (default 8006). Setup connects to the server. If certificate validation fails, compare the entire SHA-256 fingerprint with the trusted server console as described in the [connection guide](README.md#connect-to-proxmox). Press Enter to cancel if unsure.

Enter the API key as `user@realm!token-id=secret` at the hidden prompt. Setup tests read-only API access before creating `$HOME\.pmxcli\config`. Existing settings and the legacy `$HOME\.proxmox\config` are left untouched.

Use `.\pmxcli.exe fingerprint` to inspect the server certificate. After renewal, run `.\pmxcli.exe fingerprint --update` and confirm only after independently verifying the replacement.

Example settings with placeholders

```ini
cluster=pve.example.org
port=8006
key=reader@pve!inventory=REPLACE_WITH_TOKEN_SECRET
```

- **cluster** is the server hostname or IP, without https:// or a port.
- **port** defaults to 8006. Leave the line out for the default.
- **key** combines your Proxmox token ID, an equals sign and the secret. Start with read-only access. Never paste the secret into PowerShell or a support message.
- For a private certificate, add `fingerprint=` followed by the independently verified SHA-256 certificate fingerprint. Never accept an unknown fingerprint.

If editing manually, press **Ctrl+S** and close Notepad. Keep the filename **config** without a .txt suffix.

## 4. Check settings and connect

```powershell
.\pmxcli.exe config-check
```

This verifies local file permissions and format. Add `--connect` to test the token against Proxmox. When the server is reachable through your network or VPN, try these read-only queries:

```powershell
.\pmxcli.exe cluster
.\pmxcli.exe resources
```

## Run from any directory

Use the full path in PowerShell:

```powershell
& "$HOME\pmxcli\pmxcli.exe" resources
```

For a shorter command, add the application folder to your **user** Path under **Edit environment variables for your account → Path → Edit → New**. Use the full folder path printed by `Join-Path $HOME 'pmxcli'`. Open a new PowerShell window and run `pmxcli --version`.

## Common problems

- **Command not found** — open the app folder and use `.\pmxcli.exe`. Check that the ZIP was extracted and that the folder is not nested twice.
- **Config not found** — check `$HOME\.pmxcli\config` and make sure Notepad did not add .txt.
- **Access rejected** — the config must belong to your account. Only your account, SYSTEM and local Administrators may have access.
- **HTTP 401 or 403** — check your token ID and secret, then verify the token's permissions on the requested resources.
