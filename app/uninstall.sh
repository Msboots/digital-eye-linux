#!/usr/bin/env bash
set -euo pipefail
base="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
state="${XDG_CONFIG_HOME:-$HOME/.config}/digital-eye-linux"
command_path="$HOME/.local/bin/digital-eye"
[[ "$base" == "$data/digital-eye-linux" && -f "$base/.digital-eye-linux-installed" ]] || { echo 'Not an installed Digital Eye directory'; exit 1; }
systemctl --user stop digital-eye-linux.service digital-eye-linux-settings.service 2>/dev/null || true
/usr/bin/python3 - "$state" <<'PY'
from pathlib import Path
import subprocess,json,ast,sys
s=Path(sys.argv[1])
def get(schema,key):return subprocess.check_output(['gsettings','get',schema,key],text=True).strip()
def setv(schema,key,value):subprocess.run(['gsettings','set',schema,key,value],check=True)
try:
 schema='org.cinnamon.desktop.background'; f=s/'wallpaper-before.json'
 if f.exists() and (s/'generated-wallpaper.png').as_uri() in get(schema,'picture-uri'):
  for k,v in json.loads(f.read_text()).items():setv(schema,k,v)
 schema='org.cinnamon';items=ast.literal_eval(get(schema,'enabled-desklets'))
 kept=[v for v in items if not v.startswith('digital-eye-mini@digitaleye:')]
 if items!=kept:setv(schema,'enabled-desklets',repr(kept))
except Exception as ex:print('Desktop cleanup:',ex,file=sys.stderr)
PY
sleep .5
rm -f -- "$data/applications/digital-eye-linux-settings.desktop" "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/digital-eye-linux.desktop"
if [[ -L "$command_path" && "$(readlink "$command_path")" == "$base/digital-eye" ]]; then rm -f "$command_path";fi
mini="$data/cinnamon/desklets/digital-eye-mini@digitaleye"
if [[ -f "$mini/.digital-eye-linux-installed" ]]; then rm -rf -- "$mini"; fi
rm -rf -- "$base"
echo "Digital Eye removed. Your preferences are retained in $state."
