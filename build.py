"""做出 dist/ 的兩個檔：Claude 桌面版的 nycu-e3.mcpb，和 Claude Code 用的 nycu-e3-plugin.zip。跑：python3 build.py"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {"manifest.json": "claude-desktop/manifest.json", "pyproject.toml": "claude-desktop/pyproject.toml",
         "server.py": "plugins/nycu-e3/server.py", "LICENSE": "LICENSE"}
PLUGIN = [".claude-plugin/plugin.json", ".mcp.json", "server.py", "skills/e3/SKILL.md"]
OUT = ROOT / "dist"


def pack(name, files):
    with zipfile.ZipFile(OUT / name, "w", zipfile.ZIP_DEFLATED) as z:
        for inside, src in files.items():
            z.write(ROOT / src, inside)
    print(OUT / name)


OUT.mkdir(exist_ok=True)
pack("nycu-e3.mcpb", FILES)
pack("nycu-e3-plugin.zip", {f: "plugins/nycu-e3/" + f for f in PLUGIN})
