"""Run with Python 3.12, an extracted installer directory and trusted local upstream."""
import sys, os, runpy, subprocess
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory

mod, repo = (Path(x).resolve() for x in sys.argv[1:])
with TemporaryDirectory() as tmp:
    import shutil
    shutil.copytree(mod, Path(tmp)/"Mod")
    old = os.getcwd()
    os.chdir(tmp)
    try:
        main = runpy.run_path("Mod/install.py")["main"]
        env = main.__globals__
        tools = Path(tmp)/"tools"
        for f in ["sdl2/SDL2.dll","sdl2/SDL3.dll","renhdrum/renhdrum.dll"]:
            target = tools/"third_party"/f
            target.parent.mkdir(parents=True,exist_ok=True)
            target.touch()
        calls = []
        def run(*cmd):
            if cmd[1:3] == ("-I","Mod/duo.py") and cmd[3] in ("build","host","join"):
                calls.append(cmd[3])
                if cmd[3]=="build":
                    Path("Duo-private/.built").touch()
            else:
                subprocess.run(cmd,check=True)
        with patch.dict(env,run=run), patch.dict(os.environ), patch("tkinter.messagebox.askyesno",return_value=True), patch("builtins.input",side_effect=["1","192.168.1.1","2","192.168.1.1"]):
            picks = iter([Path("dummy.nup"),tools,tools,tools,repo])
            env["pick"] = lambda *args: next(picks)
            main()
            main()
        assert calls == ["build","host","join"]
        print("PASS: real prepare + pip, simulated build/host/join")
    finally:
        os.chdir(old)
