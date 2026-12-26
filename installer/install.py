import os, sys, subprocess, shutil, pathlib
from pathlib import Path
from tkinter import Tk, filedialog, messagebox

def run(*cmd):
    subprocess.run(cmd, check=True)

def pick(title, game=False):
    value = (filedialog.askopenfilename(title=title, filetypes=[("Game","*.nup")]) if game
             else filedialog.askdirectory(title=title, mustexist=True))
    if not value:
        raise SystemExit(1)
    return Path(value).resolve()

def prepare(repo):
    run(sys.executable, "-I", "Mod/duo.py", "prepare", repo)

def main():
    run(sys.executable, "-I", "Mod/duo.py", "verify")
    py = Path("Duo-venv/Scripts/python.exe").absolute()
    duo = [py, "-I", "Mod/duo.py"]
    if not Path("Duo-private/.built").exists():
        if sys.version_info[:2] != (3,12) or sys.maxsize < 2**32:
            raise RuntimeError("Python 3.12 x64 required")
        run("git","--version")
        if shutil.disk_usage(".").free < 60*1024**3:
            raise RuntimeError("60 GiB free space required")
        ui = Tk()
        ui.withdraw()
        game = pick("选择自己的游戏文件 / Select your own game", True)
        tools = pick("Builder tools (contains third_party)")
        for f in ["sdl2/SDL2.dll","sdl2/SDL3.dll","renhdrum/renhdrum.dll"]:
            if not (tools/"third_party"/f).is_file():
                raise FileNotFoundError(f)
        os.environ["LONGSHOT_MINGW"] = str(pick("llvm-mingw UCRT x64"))
        os.environ["RX_CPM"] = str(pick("CPM"))
        if not Path("Duo-private/src").exists():
            if messagebox.askyesno("Longshot Duo","已有 Longshot Git 仓库？选否将联网下载。\nUse an existing Longshot repository?"):
                repo = pick("Longshot Git")
            else:
                repo = Path("Longshot").absolute()
                if not repo.exists():
                    run("git","clone","--no-checkout","https://git.magicbean.dev/MagicBeanDev/Longshot.git",repo)
                run("git","-C",repo,"fetch","origin","9a8960ab865aae765d8265963ffbe31e331872ee")
            prepare(repo)
        ui.destroy()
        if not py.exists():
            run(sys.executable,"-I","-m","venv","Duo-venv")
        run(py,"-I","-m","pip","install","-r","Duo-private/src/requirements.txt")
        run(*duo,"build",game,tools,"--jobs","4")
        if not Path("Duo-private/.built").exists():
            raise RuntimeError("Build incomplete")
    choice = input("1 Host / 创建房间    2 Join / 加入房间    Enter Exit / 退出 > ")
    if choice in ("1","2"):
        run(*duo, "host" if choice=="1" else "join", input("Host LAN IPv4 / 主机内网地址 > ").strip())

if __name__ == "__main__":
    main()
