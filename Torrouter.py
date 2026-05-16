#!/usr/bin/env python3
"""
Torrouter.py — Tor Transparent Proxy Controller
Tool By Faust
"""

import sys
import os
import time
import subprocess
import requests

# ─── ANSI Colors ──────────────────────────────────────────────────────────────

R   = "\033[1;31m"
G   = "\033[1;32m"
Y   = "\033[1;33m"
M   = "\033[1;35m"
C   = "\033[1;36m"
W   = "\033[1;37m"
DIM = "\033[2m"
RST = "\033[0m"

def red(s):     return f"{R}{s}{RST}"
def green(s):   return f"{G}{s}{RST}"
def yellow(s):  return f"{Y}{s}{RST}"
def magenta(s): return f"{M}{s}{RST}"
def cyan(s):    return f"{C}{s}{RST}"
def white(s):   return f"{W}{s}{RST}"
def dim(s):     return f"{DIM}{s}{RST}"

# ─── Constants ────────────────────────────────────────────────────────────────

TOR_CHECK_URL = "https://check.torproject.org/api/ip"
TIMEOUT       = 10
TRANS_PORT    = "9040"
DNS_PORT      = "5353"

# Clean non-overlapping private ranges
NON_TOR = [
    "192.168.0.0/16",
    "10.0.0.0/8",
    "172.16.0.0/12",
    "127.0.0.0/8",
]

TORRC_PATH   = "/etc/tor/torrc"
TORRC_BACKUP = "/etc/tor/torrc.backup"
TORRC_MARKER = "# tor-router transparent proxy config"
TORRC_BLOCK  = f"""
{TORRC_MARKER}
VirtualAddrNetwork 10.192.0.0/10
AutomapHostsOnResolve 1
TransPort {TRANS_PORT}
DNSPort {DNS_PORT}
"""

# Kali/Debian uses tor@default, fallback to tor
TOR_SERVICES = ["tor@default", "tor"]

BANNER = r"""
 _                        _            
| |                      | |           
| |_ ___  _ __ ___  _   _| |_ ___ _ __ 
| __/ _ \| '__/ _ \| | | | __/ _ \ '__|
| || (_) | | | (_) | |_| | ||  __/ |   
 \__\___/|_|  \___/ \__,_|\__\___|_|   
"""

# ─── Print helpers ────────────────────────────────────────────────────────────

def clear():    os.system("clear")
def println():  print()
def info(m):    print(f"  {cyan('[*]')} {m}")
def step(m):    print(f"  {cyan('[→]')} {m} ...")
def ok(m):      print(f"  {green('[+]')} {m}")
def err(m):     print(f"  {red('[!]')} {m}")
def warn(m):    print(f"  {yellow('[~]')} {m}")

def anim():
    frames = [
        "[■□□□□□□□□□]","[■■□□□□□□□□]","[■■■□□□□□□□]",
        "[■■■■□□□□□□]","[■■■■■□□□□□]","[■■■■■■□□□□]",
        "[■■■■■■■□□□]","[■■■■■■■■□□]","[■■■■■■■■■□]",
        "[■■■■■■■■■■]",
    ]
    for f in frames:
        time.sleep(0.08)
        sys.stdout.write(f"\r  {cyan(f)}")
        sys.stdout.flush()
    sys.stdout.write("\n")

def print_banner():
    print(green(BANNER))
    print(green("  🧅  #####  Tool By Faust  #####  🧅\n"))

def print_status_panel(ip: str, is_tor: bool):
    import re
    w = 44
    border = G if is_tor else R
    status_str = green("● ON  — Tor Active") if is_tor else red("● OFF — Not Connected")
    title = "Status"
    pad = (w - len(title)) // 2

    def strip(s):
        return re.sub(r'\033\[[0-9;]*m', '', s)

    def row(label, value):
        content = f" {dim(label)}: {value} "
        visible_len = len(strip(content))
        padding = w - visible_len
        return content + " " * max(padding, 0)

    print(f"{border}  ┌{'─' * w}┐{RST}")
    print(f"{border}  │{RST}{' ' * pad}{white(title)}{' ' * (w - pad - len(title))}{border}│{RST}")
    print(f"{border}  ├{'─' * w}┤{RST}")
    print(f"{border}  │{RST}{row('Tor Routing', status_str)}{border}│{RST}")
    print(f"{border}  │{RST}{row('IP Address ', magenta(ip))}{border}│{RST}")
    print(f"{border}  └{'─' * w}┘{RST}\n")

def print_menu(is_tor: bool):
    print(f"  {white('Options:')}")
    if is_tor:
        print(f"    {yellow('[1]')} Turn {red('OFF')}  — restore normal traffic")
        print(f"    {yellow('[2]')} New Identity  — get a new Tor circuit")
        print(f"    {yellow('[3]')} Refresh Status")
        print(f"    {yellow('[4]')} Exit\n")
    else:
        print(f"    {yellow('[1]')} Turn {green('ON')}   — route traffic through Tor")
        print(f"    {yellow('[2]')} Refresh Status")
        print(f"    {yellow('[3]')} Exit\n")

def goodbye():
    print(f"\n  {yellow('Goodbye 👋')}\n")
    sys.exit(0)

# ─── subprocess helpers ───────────────────────────────────────────────────────

def run(args: list[str]) -> bool:
    try:
        subprocess.run(
            ["sudo"] + args,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        return True
    except subprocess.CalledProcessError as e:
        msg = e.stderr.decode().strip() if e.stderr else "unknown error"
        err(f"Failed: {' '.join(args)}\n      {msg}")
        return False
    except FileNotFoundError:
        err(f"Not found: {args[0]}")
        return False

def get_stdout(args: list[str]) -> str | None:
    try:
        r = subprocess.run(args, check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return r.stdout.decode().strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

# ─── Tor service management ──────────────────────────────────────────────────

def detect_tor_service() -> str | None:
    """Find which systemd unit actually runs Tor (tor@default or tor)."""
    for svc in TOR_SERVICES:
        result = subprocess.run(
            ["systemctl", "cat", svc],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if result.returncode == 0:
            return svc
    return None

def is_tor_service_active(svc: str) -> bool:
    try:
        result = subprocess.run(
            ["systemctl", "is-active", svc],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        return result.stdout.decode().strip() == "active"
    except FileNotFoundError:
        return False

def ensure_tor_running(svc: str) -> bool:
    """Enable + start the real Tor service if not already active."""
    if is_tor_service_active(svc):
        return True

    warn(f"Tor service ({svc}) is not running. Starting ...")

    # Enable it first so it's allowed to start
    subprocess.run(
        ["sudo", "systemctl", "enable", svc],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    if run(["systemctl", "start", svc]):
        time.sleep(2)
        if is_tor_service_active(svc):
            ok(f"Tor service ({svc}) started.")
            return True
        else:
            err(f"Tor started but is not active. Check: sudo systemctl status {svc}")
            return False

    return False

def restart_tor(svc: str):
    run(["systemctl", "restart", svc])

# ─── Firewall detection ───────────────────────────────────────────────────────

def detect_firewall() -> str:
    if get_stdout(["which", "nft"]):
        return "nftables"
    if get_stdout(["which", "iptables"]):
        return "iptables"
    raise RuntimeError("Neither nft nor iptables found. Install one.")

# ─── Dependency / UID checks ─────────────────────────────────────────────────

def detect_tor_uid() -> str | None:
    for user in ["debian-tor", "tor", "toranon"]:
        uid = get_stdout(["id", "-u", user])
        if uid:
            return uid
    err("Could not detect Tor UID. Is tor installed?")
    return None

def check_deps() -> bool:
    ok_flag = True
    for cmd in ["tor", "systemctl"]:
        if not get_stdout(["which", cmd]):
            err(f"'{cmd}' is not installed.")
            ok_flag = False
    return ok_flag

# ─── torrc ───────────────────────────────────────────────────────────────────

def configure_torrc() -> bool:
    try:
        with open(TORRC_PATH, "r") as f:
            content = f.read()
        if TORRC_MARKER in content:
            return True
        run(["cp", TORRC_PATH, TORRC_BACKUP])
        print(f"  {dim(f'torrc backed up → {TORRC_BACKUP}')}")
        with open(TORRC_PATH, "a") as f:
            f.write(TORRC_BLOCK)
        ok("torrc configured.")
        return True
    except PermissionError:
        err("Permission denied writing torrc. Run with sudo.")
    except FileNotFoundError:
        err(f"torrc not found at {TORRC_PATH}.")
    return False

# ─── nftables backend ────────────────────────────────────────────────────────

NFT_TABLE = "tor_router"

def build_nft_ruleset(tor_uid: str) -> str:
    elements = ", ".join(NON_TOR)
    return f"""table ip {NFT_TABLE} {{
    set bypass_nets {{
        type ipv4_addr
        flags interval
        auto-merge
        elements = {{ {elements} }}
    }}

    chain output {{
        type nat hook output priority -100; policy accept;
        meta skuid {tor_uid} return
        udp dport 53 redirect to :{DNS_PORT}
        ip daddr @bypass_nets return
        tcp flags & syn == syn redirect to :{TRANS_PORT}
    }}

    chain filter_output {{
        type filter hook output priority 0; policy accept;
        ct state established,related accept
        ip daddr @bypass_nets accept
        meta skuid {tor_uid} accept
        accept
    }}
}}
"""

def apply_nftables(tor_uid: str) -> bool:
    flush_nftables()
    tmp = "/tmp/tor_router.nft"
    try:
        with open(tmp, "w") as f:
            f.write(build_nft_ruleset(tor_uid))
    except OSError as e:
        err(f"Could not write nft ruleset: {e}")
        return False
    result = run(["nft", "-f", tmp])
    try:
        os.unlink(tmp)
    except OSError:
        pass
    return result

def flush_nftables():
    subprocess.run(
        ["sudo", "nft", "delete", "table", "ip", NFT_TABLE],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

# ─── iptables backend ────────────────────────────────────────────────────────

def ipt(*args) -> bool:
    return run(["iptables"] + list(args))

def apply_iptables(tor_uid: str):
    ipt("-F")
    ipt("-t", "nat", "-F")
    ipt("-t", "nat", "-A", "OUTPUT", "-m", "owner", "--uid-owner", tor_uid, "-j", "RETURN")
    ipt("-t", "nat", "-A", "OUTPUT", "-p", "udp", "--dport", "53", "-j", "REDIRECT", "--to-ports", DNS_PORT)
    for net in NON_TOR:
        ipt("-t", "nat", "-A", "OUTPUT", "-d", net, "-j", "RETURN")
    ipt("-t", "nat", "-A", "OUTPUT", "-p", "tcp", "--syn", "-j", "REDIRECT", "--to-ports", TRANS_PORT)
    ipt("-A", "OUTPUT", "-m", "state", "--state", "ESTABLISHED,RELATED", "-j", "ACCEPT")
    for net in NON_TOR:
        ipt("-A", "OUTPUT", "-d", net, "-j", "ACCEPT")
    ipt("-A", "OUTPUT", "-m", "owner", "--uid-owner", tor_uid, "-j", "ACCEPT")
    ipt("-A", "OUTPUT", "-j", "ACCEPT")

def flush_iptables():
    ipt("-F")
    ipt("-t", "nat", "-F")

# ─── Unified firewall interface ───────────────────────────────────────────────

def apply_rules(tor_uid: str, fw: str) -> bool:
    return apply_nftables(tor_uid) if fw == "nftables" else (apply_iptables(tor_uid) or True)

def flush_rules(fw: str):
    flush_nftables() if fw == "nftables" else flush_iptables()

# ─── Tor status ───────────────────────────────────────────────────────────────

def get_tor_status() -> tuple[str, bool]:
    try:
        resp = requests.get(TOR_CHECK_URL, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        return data.get("IP", "Unknown"), bool(data.get("IsTor", False))
    except requests.exceptions.ConnectionError:
        err("No internet connection.")
    except requests.exceptions.Timeout:
        err("Request timed out.")
    except requests.exceptions.RequestException as e:
        err(f"Network error: {e}")
    return "Unknown", False

# ─── Core actions ─────────────────────────────────────────────────────────────

def turn_on(fw: str, svc: str) -> tuple[str, bool]:
    step("Checking dependencies")
    if not check_deps():
        return "Unknown", False

    step("Detecting Tor UID")
    tor_uid = detect_tor_uid()
    if tor_uid is None:
        return "Unknown", False

    step("Ensuring Tor service is running")
    if not ensure_tor_running(svc):
        return "Unknown", False

    step("Configuring torrc")
    if not configure_torrc():
        return "Unknown", False

    step(f"Applying {fw} rules")
    if not apply_rules(tor_uid, fw):
        return "Unknown", False

    step(f"Restarting {svc}")
    restart_tor(svc)

    step("Waiting for Tor to bootstrap")
    time.sleep(4)

    step("Verifying connection")
    return get_tor_status()

def turn_off(fw: str, svc: str) -> tuple[str, bool]:
    step(f"Flushing {fw} rules")
    flush_rules(fw)
    step(f"Restarting {svc}")
    restart_tor(svc)
    time.sleep(1)
    step("Verifying connection")
    return get_tor_status()

def new_identity(fw: str, svc: str) -> tuple[str, bool]:
    step("Ensuring Tor service is running")
    if not ensure_tor_running(svc):
        return "Unknown", False
    step(f"Restarting {svc} for new circuit")
    restart_tor(svc)
    step("Re-applying firewall rules")
    tor_uid = detect_tor_uid()
    if tor_uid:
        apply_rules(tor_uid, fw)
    step("Waiting for new circuit")
    time.sleep(4)
    step("Verifying connection")
    return get_tor_status()

# ─── Main loop ────────────────────────────────────────────────────────────────

def main():
    clear()
    print_banner()

    # Detect firewall
    try:
        fw = detect_firewall()
        ok(f"Firewall backend  : {white(fw)}")
    except RuntimeError as e:
        err(str(e))
        sys.exit(1)

    # Detect real Tor service unit
    svc = detect_tor_service()
    if svc is None:
        err("Could not find a Tor systemd service. Is tor installed?")
        sys.exit(1)
    ok(f"Tor service unit  : {white(svc)}")

    println()
    info("Checking Tor status ...\n")
    ip, is_tor = get_tor_status()

    while True:
        print_status_panel(ip, is_tor)
        print_menu(is_tor)

        choice = input(f"  {white('Enter option:')} ").strip()
        println()

        if is_tor:
            if choice == "1":
                print(f"  {red('Turning OFF Tor routing ...')}\n")
                anim()
                println()
                ip, is_tor = turn_off(fw, svc)
                println()
                ok("Tor disabled. Normal traffic restored.") if not is_tor else err("Could not fully disable.")

            elif choice == "2":
                print(f"  {magenta('Getting new Tor identity ...')}\n")
                anim()
                println()
                ip, is_tor = new_identity(fw, svc)
                println()
                ok("New identity acquired.") if is_tor else err("Lost Tor connection. Try turning it back on.")

            elif choice == "3":
                info("Refreshing ...\n")
                ip, is_tor = get_tor_status()

            elif choice == "4":
                goodbye()
            else:
                warn("Invalid option.\n")

        else:
            if choice == "1":
                print(f"  {green('Turning ON Tor routing ...')}\n")
                anim()
                println()
                ip, is_tor = turn_on(fw, svc)
                println()
                ok("Connected to Tor.") if is_tor else err(f"Could not connect. Check: sudo systemctl status {svc}")

            elif choice == "2":
                info("Refreshing ...\n")
                ip, is_tor = get_tor_status()

            elif choice == "3":
                goodbye()
            else:
                warn("Invalid option.\n")

        println()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n  {yellow('Interrupted. Goodbye 👋')}\n")
        sys.exit(0)
