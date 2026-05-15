# Tor-router

> 🧅 Transparent Tor Proxy Controller for Linux  
> Route all system traffic through the Tor network with a single command.

---

## Features

- Transparent Tor routing
- Automatic `iptables` / `nftables` detection
- Auto-detects Tor service (`tor@default` or `tor`)
- Automatic `torrc` configuration
- New Tor identity / circuit rotation
- DNS leak protection
- Clean terminal UI with status panel
- Works on Debian, Kali, Arch, and most Linux distributions

---

## Preview

```bash
 _                        _
| |                      | |
| |_ ___  _ __ ___  _   _| |_ ___ _ __
| __/ _ \| '__/ _ \| | | | __/ _ \ '__|
| || (_) | | | (_) | |_| | ||  __/ |
 \__\___/|_|  \___/ \__,_|\__\___|_|

  🧅  #####  Tool By Faust  #####  🧅
```

---

## Requirements

- Linux
- Python 3.10+
- Tor
- sudo privileges
- systemd

### Python Dependencies

```bash
pip install requests
```

### Install Tor

#### Debian / Kali

```bash
sudo apt install tor
```

#### Arch Linux

```bash
sudo pacman -S tor
```

---

## Installation

Clone the repository:

```bash
git clone https://github.com/yourusername/Tor-router.git
cd Tor-router
```

Make the script executable:

```bash
chmod +x tor_router.py
```

---

## Usage

Run the tool:

```bash
python3 tor_router.py
```

Or:

```bash
./tor_router.py
```

---

## What It Does

When enabled, the tool:

- Starts the Tor service
- Configures transparent proxy ports
- Redirects all TCP traffic through Tor
- Redirects DNS requests through Tor
- Prevents DNS leaks
- Excludes local/private network ranges

---

## Supported Firewalls

The tool automatically detects and uses:

- `nftables` (preferred)
- `iptables`

---

## Menu Options

### When Tor is OFF

```text
[1] Turn ON
[2] Refresh Status
[3] Exit
```

### When Tor is ON

```text
[1] Turn OFF
[2] New Identity
[3] Refresh Status
[4] Exit
```

---

## Tor Configuration

The script automatically appends the following configuration to `/etc/tor/torrc`:

```conf
VirtualAddrNetwork 10.192.0.0/10
AutomapHostsOnResolve 1
TransPort 9040
DNSPort 5353
```

A backup is created automatically:

```bash
/etc/tor/torrc.backup
```

---

## Security Notes

- Requires `sudo` privileges to manage firewall rules
- Only TCP traffic is routed through Tor
- Local/private network traffic is excluded
- Existing firewall rules may be flushed

---

## Tested On

- Kali Linux
- Debian
- Arch Linux

---

## Disclaimer

This tool is intended for educational and privacy purposes only.  
The author is not responsible for misuse or illegal activity.

---

## Author

Tool By **Faust**

---

## License

MIT License
