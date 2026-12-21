<img width="2172" height="724" alt="PmxCLI wordmark and green emblem" src="https://github.com/user-attachments/assets/75984218-f36c-4bd2-9c1e-f17337f898e3" />

# pmxcli

I built pmxcli to answer everyday questions about my Proxmox VE servers from the terminal. I can look up a virtual machine by name, see which containers are running and check how much storage is in use.

I designed pmxcli to feel familiar to anyone who uses the AWS CLI. Once you configure an API token, you can start a VM or take a snapshot from your own terminal without opening the Proxmox web interface or logging in over SSH.

The Python client includes searchable help for 716 API operations. I can preview a change offline and check the request before sending it. Commands that make changes require an explicit --execute flag.

## Quick start with Homebrew

Install pmxcli and preview a request without connecting to a cluster.

```sh
brew install anibalojeda/tap/pmxcli
pmxcli resources --preview
```

To see your VMs, containers and storage, run `pmxcli config-init` once. Enter your cluster address, port and API key when prompted. If you see a certificate fingerprint, [verify it before continuing](#connect-to-proxmox). Then run `pmxcli resources`.

## Standalone downloads

**Windows x64 preview:** [PowerShell installation and configuration guide](WINDOWS.md). The Windows preview bundles Python and pywin32 in one executable. To run the Windows source directly, install pywin32 first.

Starting with v1.2.0, choose a [release binary](https://github.com/anibalojeda/pmxcli/releases) for your system. The Python runtime and API catalog are bundled. Your private configuration lives in `~/.pmxcli/config`.

| System | Download |
| --- | --- |
| macOS, Apple Silicon | `pmxcli-darwin-arm64` |
| macOS, Intel | `pmxcli-darwin-amd64` |
| Linux, x86-64 | `pmxcli-linux-amd64` |
| Linux, ARM64 | `pmxcli-linux-arm64` |
| Windows, x64 (preview) | `pmxcli-windows-amd64.exe` · [Setup](WINDOWS.md) |

On macOS and Linux, download the matching file and `SHA256SUMS` into the same directory. For example, on Apple Silicon:

```sh
binary=pmxcli-darwin-arm64
grep "  $binary$" SHA256SUMS | shasum -a 256 -c - &&
  chmod +x "$binary" && "./$binary" --version
```

On Linux, use the matching filename and `sha256sum -c -` if shasum is unavailable. Linux builds target glibc systems. The macOS downloads are not Apple-notarized. If Gatekeeper blocks a download, use the Homebrew or source installation below.

## Install on macOS or Linux

Use Python 3.9 or newer. From the repository root, run:

```sh
/usr/bin/python3 --version
chmod +x pmxcli
mkdir -p "$HOME/.local/bin"
ln -s "$PWD/pmxcli" "$HOME/.local/bin/pmxcli"
export PATH="$HOME/.local/bin:$PATH"
pmxcli vm-status -help
```

Keep the executable beside `pve-api.json`. The link points into this checkout, so moving it will break the link. Add the PATH line to your shell profile if needed. If Python is installed elsewhere, use `python3 ./pmxcli -help` from this directory.

## Check the version

Run `pmxcli --version` to print the local client version without connecting to a server. Aliases include `version`, `-version`, `-v` and `-V`. To query the connected Proxmox VE server version, use `pmxcli get-version`.

## Try it offline

Help and previews need no credentials. Search by command name, path or description instead of scrolling through all 716 entries.

```sh
pmxcli -help
pmxcli help snapshot
pmxcli help vm-
pmxcli vm-create --help
pmxcli vm-status 101 --preview
```

## Connect to Proxmox

Create a dedicated API token under **Datacenter → Permissions → API Tokens**. For inventory, start with read-only access such as PVEAuditor on the required paths. With privilege separation, effective access is limited by both the user and the token. Grant only what the intended operation needs.

Run the interactive setup from a terminal.

```sh
pmxcli config-init
pmxcli config-check
```

Starting with v1.6.1, setup requires a connection to the cluster. Enter the hostname or IP and port (default 8006). If normal certificate and hostname validation succeeds, setup continues without saving a fingerprint.

If validation fails, setup displays the certificate’s SHA-256 fingerprint. Compare it with the certificate served by that endpoint using an independent, trusted channel. For a direct connection to the default Proxmox service, run this on the node’s trusted console.

```sh
openssl s_client -connect localhost:8006 </dev/null 2>/dev/null | openssl x509 -noout -fingerprint -sha256
```

For a reverse proxy, check the certificate on the proxy instead. If you cannot verify a match, press Enter to cancel. Answer `yes` only after verifying the entire fingerprint.

Enter the full API key as `user@realm!token-id=secret` without the `key=` prefix. Input stays hidden. Setup tests read-only access to `/cluster/resources` before creating an owner-only file. It refuses to overwrite existing settings.

| Command | Behavior |
| --- | --- |
| `pmxcli config-check` | Checks format and permissions offline. |
| `pmxcli config-check --connect` | Also tests authenticated access. |
| `pmxcli fingerprint` | Displays the presented fingerprint without sending credentials. Returns an error if it differs from the saved value. |
| `pmxcli fingerprint --update` | Adds or replaces a pin after confirmation and a second TLS check. |

Example configuration with placeholders:

```ini
cluster=pve.example.org
key=reader@pve!inventory=REPLACE_WITH_TOKEN_SECRET
# port=8006
# fingerprint=REPLACE_WITH_VERIFIED_SHA256_CERTIFICATE_FINGERPRINT
```

- **cluster** accepts a hostname or IP without a scheme, port or path.
- **key** combines the complete token ID and secret, separated by an equals sign. Do not add quotes or the PVEAPIToken prefix.
- **port** defaults to 8006.
- **fingerprint** is optional. Without it, the client checks the certificate chain and hostname using Python's trusted CAs. A configured SHA-256 pin replaces those checks with an exact certificate match. Verify the pin independently through the server console. After certificate renewal, independently verify the new value with `pmxcli fingerprint --update`, then run `pmxcli config-check --connect`.

Keep credentials out of source control, shell history, screenshots and issues. Use a dedicated account for read-only work.

## Diagnose a connection

Run `pmxcli doctor` to check the configuration file, credential permissions, DNS,
TCP, TLS, API authentication, Proxmox version, cluster status, QEMU VM visibility
and the token’s effective `VM.Audit` privilege. The command makes read-only requests
and never changes settings. Use `pmxcli config-check` for an offline check.

A failed prerequisite skips dependent checks. No visible VMs produces a warning.
A successful permission query with no `VM.Audit` entry produces a failure.
An unavailable permission report produces a warning. A grant on one path does
not imply access to every VM. Exit status is 1 on failure and 0 for warnings alone.

## Read live information

These examples contact the configured host. Replace the sample node, ID and name with your own.

| Command | Result |
| --- | --- |
| `pmxcli cluster` | Node health, uptime, CPU, memory and quorum when available |
| `pmxcli resources` | VMs, containers, states and storage usage by storage name |
| `pmxcli resources --json` | Raw cluster resource records |
| `pmxcli vm-list --node lab` | QEMU guests on one node |
| `pmxcli ct-list --node lab` | LXC containers on one node |
| `pmxcli vm-ip demo-linux` | Show IPv4 and IPv6 addresses by network interface |
| `pmxcli vm-ip 101 --json` | Return VM metadata and addresses as JSON |
| `pmxcli vm-status demo-linux` | Status by exact case-insensitive name |
| `pmxcli vm-status 101` | Discover the node and request VM status |
| `pmxcli vm-config --node lab --vmid 101` | VM settings and disk assignments |
| `pmxcli get-pools` | Visible resource pools |
| `pmxcli get-access-permissions --path /` | Effective permissions at the root |

Both `vm-status` and `vm-ip` accept an exact case-insensitive name or numeric ID. For `vm-status`, the older `vm-status vmid demo-linux` syntax also works. Duplicate names require an ID. For a direct `vm-status` lookup, specify both `--node lab --vmid 101`. Storage names can share one backing pool. Do not sum capacity across aliases.

## Filter resources

```sh
pmxcli resources --type vm
pmxcli resources --status running
pmxcli resources --node pve01
pmxcli resources --output json
pmxcli resources --output csv
pmxcli resources --output table
pmxcli resources --type vm --status running --node pve01 --output csv > running.csv
```

Filters match exact values regardless of case. Each result must match every supplied filter.
Use `vm` for QEMU guests, `ct` for LXC containers, or a Proxmox resource type such as `storage` or `node`.
The default unfiltered table summarizes guests and storage. JSON (also available with `--json`) and CSV include all matching API records. CSV uses one header with all returned fields and leaves missing values blank.

## Prepare a VM without creating it

```sh
pmxcli vm-create \
  --node lab --vmid 901 --name demo-linux \
  --pool lab-pool --cores 1 --memory 1024 --ostype l26 \
  --scsihw virtio-scsi-single \
  --param scsi0=lab-storage:32 \
  --param net0=virtio,bridge=vmbr0 \
  --preview
```

This describes an empty Linux VM with 1 GiB RAM, a 32 GiB disk and one network interface. It does not install an OS. The optional resource pool controls grouping and permissions. The storage name determines where the disk is allocated.

**GET requests run immediately. POST, PUT and DELETE default to preview.** Explicit `--preview` never connects and cannot be combined with `--execute`. A preview shows the route and parameter names. It cannot check live permissions, free IDs, capacity or whether a request is safe. To submit a reviewed change, replace `--preview` with `--execute`. There is no additional prompt. A returned task ID indicates submission. Check the task result before assuming success or retrying.

## Use the API catalog

Most names combine the HTTP method and path, with path fields written as `by-FIELD`. For example, `get-nodes-by-node-status --node lab` reads node status. Common VM and container actions use shorter names. Run `pmxcli COMMAND -help` for the exact route, required fields and descriptions.

- API commands print JSON by default. Use `--param net0=VALUE` for indexed fields such as net[n].
- Pass a JSON object through `--params-file FILE` or `--params-file -` for stdin. Prefer stdin or a private file for secrets. Use arrays for repeated values. Protect output that may include credentials.
- Five routes marked with an asterisk do not accept API tokens. Ticket login uses supplied credentials. Other restricted routes require an existing owner-only JSON session file with `ticket` and `csrf` fields via `--session-file`. The standard config is still required.
- Upload uses a local `--filename`. File restore downloads require a new destination via `--save-as`. pmxcli verifies the byte count when the server supplies Content-Length and rejects incomplete chunked transfers. It publishes the completed file without overwriting existing files. The destination filesystem must support hard links. Without a length or chunk framing, a clean disconnect cannot be distinguished from a complete download. Interactive console connections and task monitoring are not implemented by the route catalog.

## Troubleshooting

Failed API requests show the HTTP status and reason, plus a distinct Proxmox
message and parameter errors when available. VM and container requests include
the node and guest ID. For example, a simulated shutdown failure might report:

```text
ERROR: VM shutdown failed

Node:       pve01
VMID:       138
HTTP:       500
Reason:     Internal Server Error
Message:    VM is locked (backup)
```

pmxcli masks known credentials and sensitive fields and omits raw response bodies.
Review server-provided text for private details before sharing it. A failed request
is never automatically retried.

| Symptom | What to check |
| --- | --- |
| HTTP 401 | Token ID, secret, realm and expiration |
| HTTP 403 | Token and user permissions on each relevant path. For VM creation check VM.Allocate on the VM or pool, Datastore.AllocateSpace on storage, and SDN.Use on the selected bridge. Verify the pool exists. |
| HTTP 400 | Required fields, parameter format and API support on the installed release |
| Empty inventory | VM.Audit coverage and permission propagation |
| Fingerprint mismatch | Verify the server identity independently before updating the pin |
| Unknown command | Search with `pmxcli help WORD` and check the installed catalog |

## Development and provenance

Run the offline tests from the project root with `python3 -m unittest discover -s tests -v`. They use synthetic data and block outbound connections. Do not run write tests against production.

The catalog is derived from the [Proxmox VE API viewer](https://pve.proxmox.com/pve-docs/api-viewer/). To regenerate it in a development checkout, download the public schema and review the diff before installation:

```sh
curl -fsSL https://pve.proxmox.com/pve-docs/api-viewer/apidoc.js -o apidoc.js
python3 tools/generate.py
git diff --stat -- pve-api.json
python3 -m unittest discover -s tests -v
```

The generator parses the embedded JSON without executing JavaScript. The upstream schema changes over time. Review generated routes, especially changes to HTTP methods and authentication, before release.

## License

GNU Affero General Public License, version 3 or later. See [LICENSE](LICENSE). Generated endpoint descriptions and metadata are derived from Proxmox VE, copyright Proxmox Server Solutions GmbH and contributors. See the [upstream copyright notice](https://github.com/proxmox/pve-manager/blob/master/debian/copyright). This is an independent client with no affiliation with Proxmox Server Solutions GmbH.

## Disclaimer
pmxcli is an independent, open-source project built using the official Proxmox VE REST API. It is not affiliated with, endorsed by, or officially supported by Proxmox Server Solutions GmbH. All trademarks and rights to the Proxmox name belong to their respective owners.

## Homebrew

### Installation

```sh
brew install anibalojeda/tap/pmxcli
```

### Update

```sh
brew upgrade pmxcli
```

### Tab completion

Starting with v1.4.0, the Homebrew formula installs Zsh, Bash and Fish completions.
Open a new terminal and type `pmxcli reso` followed by Tab to complete `resources`.
Try `pmxcli vm-status --vmi` followed by Tab to complete `--vmid`.
Suggestions come from the local command catalog. They never query your cluster.

- **Zsh** — Load Homebrew’s shell environment before running `autoload -Uz compinit && compinit` in `~/.zshrc`. If you already run compinit, keep a single initialization.
- **Bash** — Enable bash-completion or add `source "$(brew --prefix)/etc/bash_completion.d/pmxcli"` to your Bash startup file.
- **Fish** — Fish loads the Homebrew completion automatically when the Homebrew share directory is on its completion path.

For standalone installations, generate the script again after upgrades. Choose the commands for your shell.

```sh
# Zsh — run once per installation or upgrade.
mkdir -p ~/.zfunc
pmxcli completion zsh > ~/.zfunc/_pmxcli
# Add this line to ~/.zshrc before compinit.
fpath=(~/.zfunc $fpath)
```

```bash
# Bash — add to ~/.bashrc
source <(pmxcli completion bash)
```

```fish
# Fish — run once per installation or upgrade
mkdir -p ~/.config/fish/completions
pmxcli completion fish > ~/.config/fish/completions/pmxcli.fish
```

### VM addresses

Run `pmxcli vm-ip demo-linux` or `pmxcli vm-ip 101`. Use `--node lab` to narrow a name lookup or `--preview` to inspect the two read-only requests offline. The VM must be running with the QEMU Guest Agent enabled and accessible to your token. Results exclude loopback and unspecified addresses. Multiple interfaces, including virtual interfaces and link-local addresses, can appear. An empty JSON address list means the agent returned no usable addresses.
