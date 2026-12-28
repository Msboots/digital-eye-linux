#!/usr/bin/python3
"""Independent Digital Eye user settings. No Cinnamon restart."""
from pathlib import Path
import os,json,sys,subprocess,ast,urllib.parse,time
BASE=Path(__file__).resolve().parent
STATE=Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))/'digital-eye-linux'; STATE.mkdir(parents=True,exist_ok=True)
CONFIG=STATE/'settings.json'
DEFAULT=json.loads((BASE/'eye-settings-original.json').read_text())
def config():
    return {**DEFAULT,**(json.loads(CONFIG.read_text()) if CONFIG.exists() else {})}
def valid(c):
    assert c['monitor'] in ('primary','secondary')
    assert c['shape'] in ('almond','circle','triangle','rect')
    for k,lo,hi in [('size',160,1000),('fps',5,60),('opacity',20,100),('eye_scale',20,47),('mask_center',28,62),('idle_delay',0.2,10),('offset_x',-400,400),('offset_y',-400,400),('green',0,100)]:
        assert lo<=float(c[k])<=hi,k
    return c
def args(c):
    c=valid(c)
    cmd=['/usr/bin/python3',str(BASE/'digital-eye-live.py'),'--fps',str(c['fps']),'--'+c['monitor']+'-only','--width',str(c['size']),'--height',str(c['size']),'--opacity',str(c['opacity']/100),'--eye-scale',str(c['eye_scale']/100),'--mask-center',str(c['mask_center']/100),'--idle-delay',str(c['idle_delay']),'--offset-x',str(c['offset_x']),'--offset-y',str(c['offset_y']),'--green-strength',str(c['green']/100)]
    if c['shape']!='rect':cmd.append('--'+c['shape'])
    if c['follow']:cmd.append('--follow-mouse')
    return cmd
def run(*cmd,check=True):
    return subprocess.run(cmd,check=check,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=8)
def active():return run('systemctl','--user','is-active','--quiet','digital-eye-linux.service',check=False).returncode==0
def start():
    if active():return
    run('systemd-run','--user','--unit=digital-eye-linux','--collect','--setenv=DISPLAY='+os.environ.get('DISPLAY',':0'),'--setenv=XAUTHORITY='+os.environ.get('XAUTHORITY',str(Path.home()/'.Xauthority')),*args(config()))
def stop():run('systemctl','--user','stop','digital-eye-linux.service',check=False)
def background(c):
    keys=('picture-uri','picture-options')
    previous=STATE/'wallpaper-before.json'
    current={k:run('gsettings','get','org.cinnamon.desktop.background',k).stdout.strip() for k in keys}
    generated=STATE/'generated-wallpaper.png'
    orig=json.loads(previous.read_text()) if previous.exists() else None
    if c['black']:
        from PIL import Image,ImageOps
        import re
        if not orig or generated.as_uri() not in current['picture-uri']:
            orig=current;previous.write_text(json.dumps(orig,indent=2))
        rows=[]
        for line in run('xrandr','--listmonitors').stdout.splitlines()[1:]:
            m=re.search(r'(\d+)/\d+x(\d+)/\d+([+-]\d+)([+-]\d+)',line)
            if m:rows.append((*map(int,m.groups()),'*' in line.split()[1]))
        if not rows:raise RuntimeError('No X11 monitors detected')
        minx=min(x for w,h,x,y,p in rows);miny=min(y for w,h,x,y,p in rows)
        maxx=max(x+w for w,h,x,y,p in rows);maxy=max(y+h for w,h,x,y,p in rows)
        canvas=Image.new('RGB',(maxx-minx,maxy-miny),'black')
        uri=ast.literal_eval(orig['picture-uri']);src=Path(urllib.parse.unquote(urllib.parse.urlparse(uri).path))
        source=ImageOps.exif_transpose(Image.open(src)).convert('RGB') if src.is_file() else None
        mode=ast.literal_eval(orig['picture-options'])
        for w,h,x,y,p in rows:
            if p==(c['monitor']=='primary') or source is None:continue
            tile=Image.new('RGB',(w,h),'black')
            im=source.copy()
            if mode=='zoom':im=ImageOps.fit(im,(w,h))
            elif mode=='scaled':im.thumbnail((w,h),Image.Resampling.LANCZOS)
            elif mode in ('stretched','spanned'):im=im.resize((w,h),Image.Resampling.LANCZOS)
            if mode!='none':tile.paste(im,((w-im.width)//2,(h-im.height)//2))
            canvas.paste(tile,(x-minx,y-miny))
        canvas.save(generated)
        run('gsettings','set','org.cinnamon.desktop.background','picture-uri',generated.as_uri())
        run('gsettings','set','org.cinnamon.desktop.background','picture-options','spanned')
    elif orig and generated.as_uri() in current['picture-uri']:
        for k in keys:run('gsettings','set','org.cinnamon.desktop.background',k,orig[k])
def apply(c):
    valid(c);old=CONFIG.read_bytes() if CONFIG.exists() else (json.dumps(DEFAULT,indent=2)+'\n').encode();oldbg=[run('gsettings','get','org.cinnamon.desktop.background',k).stdout.strip() for k in ('picture-uri','picture-options')];was=active()
    (STATE/'settings-previous.json').write_bytes(old)
    tmp=CONFIG.with_suffix('.tmp');tmp.write_text(json.dumps(c,indent=2)+'\n');tmp.replace(CONFIG)
    try:
        stop();background(c);start()
        time.sleep(1.2)
        if not active():raise RuntimeError('Не удалось запустить Digital Eye')
    except Exception:
        stop();CONFIG.write_bytes(old)
        for k,v in zip(('picture-uri','picture-options'),oldbg):run('gsettings','set','org.cinnamon.desktop.background',k,v,check=False)
        if was:start()
        raise
if __name__=='__main__':
    if '--start' in sys.argv:start()
    elif '--check' in sys.argv:print(json.dumps(args(config()),ensure_ascii=False))
