"""Export the studio UI for the owner-private ChatGPT Sites Worker."""
import os
import shutil
import sys
import subprocess
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.template.loader import render_to_string

target = Path(sys.argv[1]).resolve()
assets = target / "src"
assets.mkdir(parents=True, exist_ok=True)
user = SimpleNamespace(is_authenticated=True, is_superuser=False, username="Studio")
context = {"user": user, "studio_name": "AI Motion Studio", "page": "studio",
           "config": {"generation_enabled": True}, "request_id":"REQUEST_UUID"}
(assets / "workspace.html").write_text(render_to_string("studio/workspace.html", context), encoding="utf-8")
for sub in ("static", "samples"):
    (assets/sub).mkdir(exist_ok=True)
shutil.copytree(ROOT/"studio/static/studio", assets/"static", dirs_exist_ok=True)
for clip in (ROOT/"runtime/samples").glob("*p.mp4"):
    output = assets/"samples"/clip.name
    if not output.exists():
        subprocess.run(["ffmpeg","-loglevel","error","-i",str(clip),"-vf","fps=12","-c:v","libx264","-crf","35","-movflags","+faststart",str(output)],check=True)
if len(list((assets/"samples").glob("*.mp4"))) != 12:
    raise RuntimeError("Build the studio simulation samples first.")
for name in ("worker.js", "admin.js", "build.mjs", "drizzle", ".openai", "package.json"):
    source = ROOT/"sites"/name
    if source.is_dir():
        shutil.copytree(source,target/name,dirs_exist_ok=True)
    else:
        shutil.copy2(source,target/name)
(target / ".gitignore").write_text("dist/\nnode_modules/\n.sites-checkout/\n", encoding="utf-8")
