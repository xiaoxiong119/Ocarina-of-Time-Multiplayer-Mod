# SPDX-License-Identifier: GPL-3.0-or-later
"""Longshot Duo 0.1.0-preview.2 / 2026-12-26. Windows source installer and LAN launcher."""
import argparse
from contextlib import contextmanager, nullcontext
import getpass
import hashlib
import ipaddress
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import threading

BASE = "9a8960ab865aae765d8265963ffbe31e331872ee"
HERE = Path(__file__).resolve().parent
PATCH = HERE / "longshot-duo.patch"
PATCH_SHA = "1cac8f9f0a07a119e226790900d9e78d76439aaaaedc85d554bc1e8f8faeaa96"
LETTERS = "23456789BCDFGHJKMNPRSTVWXYZ"
MARK = BASE + "\n" + PATCH_SHA + "\n"


def require(condition, why):
    if not condition:
        raise ValueError(why)


def verify():
    require(hashlib.sha256(PATCH.read_bytes()).hexdigest() == PATCH_SHA, "Wrong patch")
    names = set()
    for line in (HERE / "SHA256SUMS").read_text("ascii").splitlines():
        digest, name = line.split("  ", 1)
        require(re.fullmatch(r"[\w.-]+", name) and name not in names, "Bad manifest")
        names.add(name)
        require(hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, "Changed " + name)
    require(names == {"README.md", "NOTICE.txt", "COPYING", "CHANGELOG.md", "EVIDENCE.md",
                      "longshot-duo.patch", "duo.py", "repack.py"}, "Incomplete package")


def clean_path(path):
    for part in (path, *path.parents):
        require(not part.is_symlink() and not part.is_junction(), "Redirected path: " + str(part))
    return path


def git(src, *args):
    return subprocess.check_output(["git", "-C", str(src), *args], text=True).strip()


def stage(home, source):
    require(git(source, "rev-parse", "--verify", BASE + "^{commit}") == BASE, "Missing base commit")
    require(not home.is_relative_to(source.resolve()), "Use a separate target outside the source")
    home.mkdir(exist_ok=False)
    src = home / "src"
    subprocess.run(["git", "clone", "--no-checkout", "--no-hardlinks", "--",
                    str(source.resolve()), str(src)], check=True)
    git(src, "checkout", "--detach", BASE)
    require(git(src, "rev-parse", "HEAD") == BASE, "Unexpected checkout")
    git(src, "apply", "--check", str(PATCH))
    git(src, "apply", str(PATCH))
    git(src, "apply", "--reverse", "--check", str(PATCH))
    (home / ".duo").write_text(MARK, encoding="ascii")
    print("Applied to private copy:", src)


def inspect(home):
    require(clean_path(home / ".duo").read_text("ascii") == MARK, "Unrecognized installation")
    src = clean_path(home / "src")
    require(git(src, "rev-parse", "HEAD") == BASE, "Wrong version")
    git(src, "apply", "--reverse", "--check", str(PATCH))
    return src


def build(home, src, args):
    nup, tools = args.nup.resolve(), args.tools.resolve()
    require(nup.is_file() and nup.suffix.lower() == ".nup", "Expected your own .nup")
    require(1 <= args.jobs <= 64, "Choose 1 to 64 jobs")
    for var in ("RX_CPM", "LONGSHOT_MINGW"):
        require(os.getenv(var) and Path(os.environ[var]).is_absolute()
                and Path(os.environ[var]).is_dir(), "Set " + var + " to an absolute directory")
    game = clean_path(home / "game")
    require(not game.exists() and not (home / ".built").exists(), "Use a fresh destination for each build")
    mandatory = ("sdl2/SDL2.dll", "sdl2/SDL3.dll")
    for file in (*mandatory, "renhdrum/renhdrum.dll", "a64-kit/lift/a64emit.dll", "zbic/zbic.dll"):
        target = clean_path(src / "third_party" / file)
        origin = tools / "third_party" / file
        if file not in mandatory and not origin.exists():
            continue
        require(origin.is_file(), "Missing " + str(origin))
        if target.exists():
            require(target.read_bytes() == origin.read_bytes(), "Unexpected existing " + file)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origin, target)
    python = [sys.executable, "-I", "-X", "utf8"]
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    env.pop("RX_GAME_ONLY", None)
    subprocess.run(python + ["scripts/dev.py", "queue", "run", "DuoBuild", "--mode", "build",
                   "--desc", "Duo preview 2", "--"] + python + ["nx2/make_game.py", "--nup", str(nup),
                   "--out", str(game), "--work", str(clean_path(home / "work")), "--jobs", str(args.jobs),
                   "--language", "en-US", "--no-prepare-shaders", "--log", str(home / "make.log")],
                   cwd=src, env=env, check=True)
    binary(home)
    (home / ".built").write_text(MARK, encoding="ascii")


def binary(home):
    for folder in (home / "game", home / "game/bin"):
        if all(clean_path(folder / x).is_file() for x in ("longshot.exe", "longshot_vk.dll")):
            return folder / "longshot.exe"
    raise ValueError("Missing game or renderer")


def address(raw):
    ip = ipaddress.IPv4Address(raw)
    require(any(ip in ipaddress.ip_network(net) for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")),
            "Use a private LAN IPv4 address")
    require(ip.packed[-1] not in (0, 255), "Use a unicast host address")
    return str(ip)


@contextmanager
def relay_server(src, ip, port, peer):
    sys.path.insert(0, str(src / "scripts"))
    from coop_relay import Relay, open_socket, serve

    class InvitingRelay(Relay):
        # Keep all relay state, including the retry budget, on the serve thread.
        remaining = 60 if peer else 0
        next_invite = 0.0

        def tick(self, now):
            out = super().tick(now)
            if (peer, port) in self.by_addr:
                self.remaining = 0
            if self.remaining and now >= self.next_invite:
                out.append(((peer, port), b"Duo LAN invite"))
                self.remaining -= 1
                self.next_invite = now + 3.0
            return out

    relay = InvitingRelay(max_rooms=1, stun=False)
    stop = threading.Event()
    with open_socket(ip, port) as sock:
        worker = threading.Thread(target=serve, args=(relay, sock, stop), name="Duo LAN relay")
        worker.start()
        try:
            yield
        finally:
            stop.set()
            worker.join()


def configure(home, host, endpoint, secret, *, bind_port=0, check_room=False):
    require(len(secret) == 18 and set(secret) <= set(LETTERS), "Invalid room code")
    role = "P1" if host else "P2"
    if check_room:
        profile = clean_path(home / "check" / (role + "-" + secrets.token_hex(6)))
        profile.mkdir(parents=True, exist_ok=False)
        starter = clean_path(home / "src/assets/saves/kokiri-start/slot_00")
        require(starter.is_dir() and not any(p.is_symlink() or p.is_junction()
                                             for p in starter.rglob("*")), "Missing or redirected starter")
        shutil.copytree(starter, profile / "save/5a3c9e1f0b7d24680000000000000001/slot_00")
        (profile / ".duo-profile").write_text(MARK, encoding="ascii")
    else:
        profile = clean_path(home / "profiles" / role)
    marker = profile / ".duo-profile"
    if not profile.exists():
        profile.mkdir(parents=True)
        marker.write_text(MARK, encoding="ascii")
    for p in profile.rglob("*"):
        require(not p.is_symlink() and not p.is_junction(), "Redirected profile entry")
    require(marker.read_text("ascii") == MARK, "Use a separate Duo profile")
    settings = dict(coop=1, coop_name=role, coop_host=0, coop_port=0, coop_direct="off", coop_direct_lan=0,
                    coop_portmap=0, coop_stun_public="off", coop_room_mode=0, coop_players=1, coop_names=1,
                    coop_presence_permissions=83, coop_warp=1, coop_progress=1, coop_items=1, coop_songs=1,
                    coop_quest=1, coop_keys=2, coop_rupees=2, coop_ammo=2, coop_world_share=1, coop_world=35,
                    coop_clock=1, coop_combat_mode=0, coop_downed=1, coop_downed_hold=30, coop_downed_bleed=45,
                    coop_downed_hearts=12, coop_downed_spectate=0, coop_difficulty=0, coop_damage=0,
                    discord_status=0, skip_title_screen=int(check_room))
    ini = profile / "longshot_options.ini"
    lines = ini.read_text("utf-8-sig").splitlines() if ini.exists() else []
    lines = [s for s in lines if s.partition("=")[0].strip().lower() not in settings]
    lines.extend(f"{k}={v}" for k, v in settings.items())
    tmp = profile / (secrets.token_hex(12) + ".tmp")
    with tmp.open("x", encoding="utf8") as f:
        f.write("\n".join(lines) + "\n")
    tmp.replace(ini)
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("HOS_", "DUO_", "RX_"))}
    env.update(HOS_COOP="1", HOS_COOP_AUTO="create" if host else "join", HOS_COOP_ROOM=secret,
               HOS_COOP_NAME=role, HOS_COOP_SERVER=endpoint, HOS_COOP_HOST="0", HOS_COOP_PORT=str(bind_port),
               HOS_COOP_PORTMAP="0", HOS_COOP_DIRECT="off", HOS_COOP_DIRECT_LAN="0",
               HOS_COOP_STUN_PUBLIC="off", HOS_COOP_RELAY_STUN="0", HOS_DISCORD="0",
               HOS_CRASH_WATCH="0", DUO_HOST_STORY="1", DUO_FIGHT="1")
    if check_room:
        env.update(HOS_COOP_ACCEPT="always", HOS_COOP_TRACE="1", HOS_WINDOW_NOACTIVATE="1",
                   HOS_AUDIO="0", HOS_RES_SCALE="0.5", RX_VK_PRECOMPILE="0",
                   HOS_CONTROL=r"\\.\pipe\DuoCheck-" + profile.name,
                   HOS_COOP_TEST_SET=("01c20002" if host else "b492ac33") + "=1@540")
    return profile, env


def play(home, src, args):
    import msvcrt
    require((home / ".built").read_text("ascii") == MARK, "Build first")
    exe = binary(home)
    ip = address(args.host_ip)
    require(1024 <= args.port <= 65535, "Invalid UDP port")
    host = args.command == "host"
    peer = address(args.peer_ip) if host and args.peer_ip is not None else None
    require(peer != ip, "Use P2's address for --peer-ip")
    bind_port = 0
    if not host and args.bind_port is not None:
        require(args.bind_port is True or args.bind_port == args.port, "--bind-port must match --port")
        bind_port = args.port
    with clean_path(home / ".playing").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        if host:
            secret = "".join(secrets.choice(LETTERS) for _ in range(18))
        elif args.room_stdin:
            require(not sys.stdin.isatty(), "--room-stdin requires a private input pipe")
            secret = sys.stdin.readline(80).strip().upper().replace("-", "")
        else:
            secret = getpass.getpass("Private room code: ").strip().upper().replace("-", "")
        profile, env = configure(home, host, f"{ip}:{args.port}", secret,
                                 bind_port=bind_port, check_room=args.check_room)
        with relay_server(src, ip, args.port, peer) if host else nullcontext():
            if host:
                print("Private room code (share only with P2):", secret, flush=True)
            return subprocess.call([str(exe), "--user", str(profile)], cwd=exe.parent, env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=HERE.parent / "Duo-private")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verify")
    sub.add_parser("prepare").add_argument("source", type=Path)
    b = sub.add_parser("build")
    b.add_argument("nup", type=Path)
    b.add_argument("tools", type=Path)
    b.add_argument("--jobs", type=int, default=4)
    for name in ("host", "join"):
        p = sub.add_parser(name)
        p.add_argument("host_ip")
        p.add_argument("--port", type=int, default=24680)
        p.add_argument("--check-room", action="store_true", help="Disposable co-op diagnostic profile")
        if name == "host":
            p.add_argument("--peer-ip", metavar="PRIVATE_IPV4", help="Send bounded UDP invitations to P2")
        else:
            p.add_argument("--bind-port", type=int, nargs="?", const=True, help="Bind P2 to the relay port")
            p.add_argument("--room-stdin", action="store_true", help="Read one private code from a pipe")
    sub.add_parser("revert")
    args = parser.parse_args()
    verify()
    if args.command == "verify":
        print("Package checksums OK")
        return
    home = clean_path(Path(os.path.abspath(args.home)))
    require(home.drive and not home.drive.startswith("\\") and not home.is_relative_to(HERE),
            "Use a local target outside the distribution")
    if args.command == "prepare":
        return stage(home, args.source.resolve())
    src = inspect(home)
    if args.command == "revert":
        git(src, "apply", "--reverse", str(PATCH))
        print("Private source reverted. Saves and private binaries retained.")
    elif args.command == "build":
        build(home, src, args)
    else:
        return play(home, src, args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
