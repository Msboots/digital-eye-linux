#!/usr/bin/python3
"""Digital Eye by daniil43ru, MIT; OMA shader port. Atlas: JetBrains Mono ExtraBold, SIL OFL."""
import gi, os, sys, time, random, re, base64, io, argparse, ctypes
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib
import cairo
import math
from OpenGL import GL as gl
from OpenGL.GL.shaders import compileShader,compileProgram
from PIL import Image
import numpy as np
from pathlib import Path
BASE=Path(__file__).resolve().parent
P=argparse.ArgumentParser()
P.add_argument('--preview',action='store_true')
P.add_argument('--primary-only',action='store_true')
P.add_argument('--secondary-only',action='store_true')
P.add_argument('--circle',action='store_true')
P.add_argument('--almond',action='store_true')
P.add_argument('--triangle',action='store_true')
P.add_argument('--follow-mouse',action='store_true')
P.add_argument('--opacity',type=float,default=1.0)
P.add_argument('--offset-y',type=int,default=0)
P.add_argument('--offset-x',type=int,default=0)
P.add_argument('--eye-scale',type=float,default=.32)
P.add_argument('--mask-center',type=float,default=.42)
P.add_argument('--idle-delay',type=float,default=2.0)
P.add_argument('--green-strength',type=float,default=1.0)
P.add_argument('--width',type=int,default=0)
P.add_argument('--height',type=int,default=0)
P.add_argument('--fps',type=int,default=12)
P.add_argument('--test-seconds',type=float,default=0)
args=P.parse_args()
raw=(BASE/"wallpaper-digital-eye.owl").read_text()
atlas=Image.open(io.BytesIO(base64.b64decode(re.search(r'asset atlas = base64"([^"]+)"',raw)[1]))).convert('RGBA')
frag=(BASE/"digital-eye.frag").read_text().replace('precision highp float;','').replace('texture2D(', 'texture(').replace('gl_FragColor=', 'outColor=')
frag=frag.replace('min(size.x, size.y) * 0.32','min(size.x, size.y) * %.4f' % args.eye_scale)
frag=frag.replace('float matrixTrail = far * matrixColumn','float matrixTrail = %.4f * far * matrixColumn' % args.green_strength).replace('float matrixLarge = far * step','float matrixLarge = %.4f * far * step' % args.green_strength)
if args.almond:
    frag=frag.replace('outColor=eyeMain(vec2(gl_FragCoord.x,size.y-gl_FragCoord.y));', 'vec2 px=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y); vec2 q=px/size; float xx=(q.x-0.5)/0.49; float limit=0.32*pow(max(0.0,1.0-xx*xx),0.82); float edge=smoothstep(0.0,0.075,limit-abs(q.y-0.42)); outColor=vec4(eyeMain(px).rgb*edge,1.0);'.replace('q.y-0.42','q.y-%.4f' % args.mask_center))
if args.triangle:
    helper = """
float cross2(vec2 a, vec2 b){return a.x*b.y-a.y*b.x;}
float segmentDist(vec2 p, vec2 a, vec2 b){
 vec2 ab=b-a;return length(p-a-ab*clamp(dot(p-a,ab)/dot(ab,ab),0.0,1.0));
}
float triangleDist(vec2 p){
 vec2 a=vec2(0.5,0.10),b=vec2(0.11,0.78),c=vec2(0.89,0.78);
 float sd=min(segmentDist(p,a,b),min(segmentDist(p,b,c),segmentDist(p,c,a)));
 bool inside=cross2(b-a,p-a)<=0.0 && cross2(c-b,p-b)<=0.0 && cross2(a-c,p-c)<=0.0;
 return inside?-sd:sd;
}
"""
    frag=frag.replace('void main(){'+ 'outColor=eyeMain(vec2(gl_FragCoord.x,size.y-gl_FragCoord.y));}',helper+'void main(){vec2 px=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y);float edge=smoothstep(0.0,0.055,0.09-triangleDist(px/size));outColor=vec4(eyeMain(px).rgb*edge,1.0);}')
frag='#version 330 core\nout vec4 outColor;\n'+frag
vert='#version 330 core\nlayout(location=0) in vec2 pos;void main(){gl_Position=vec4(pos,0,1);}'
class Eye(Gtk.GLArea):
    def __init__(self):
        super().__init__(); self.set_required_version(3,3); self.set_auto_render(False)
        self.connect("realize",self.setup); self.connect("render",self.render); self.t=0.; self.lx=self.ly=self.tx=self.ty=self.d=self.w=0.; self.nw=2.; self.nb=3.; self.blink=-10.; self.last=time.monotonic(); self.ready=False; self.rendered=False; self.frame_count=0; self.frame_start=0.; self.fps_reported=False; self.last_pointer=None; self.last_motion=time.monotonic(); self.mouse_active=True; self.double_pending=False
        GLib.timeout_add(max(16,round(1000/max(1,min(args.fps,60)))), self.tick)
    def setup(self,*_):
        self.make_current()
        if self.get_error(): print(self.get_error(),file=sys.stderr,flush=True); Gtk.main_quit(); return
        try:
            self.program=compileProgram(compileShader(vert,gl.GL_VERTEX_SHADER),compileShader(frag,gl.GL_FRAGMENT_SHADER))
            self.vao=gl.glGenVertexArrays(1); gl.glBindVertexArray(self.vao)
            self.vbo=gl.glGenBuffers(1); gl.glBindBuffer(gl.GL_ARRAY_BUFFER,self.vbo)
            v=np.array([-1,-1,1,-1,-1,1,1,1],dtype=np.float32); gl.glBufferData(gl.GL_ARRAY_BUFFER,v.nbytes,v,gl.GL_STATIC_DRAW)
            gl.glEnableVertexAttribArray(0); gl.glVertexAttribPointer(0,2,gl.GL_FLOAT,False,0,ctypes.c_void_p(0))
            self.tex=gl.glGenTextures(1);gl.glBindTexture(gl.GL_TEXTURE_2D,self.tex)
            for k in [gl.GL_TEXTURE_MIN_FILTER,gl.GL_TEXTURE_MAG_FILTER]:gl.glTexParameteri(gl.GL_TEXTURE_2D,k,gl.GL_LINEAR)
            for k in [gl.GL_TEXTURE_WRAP_S,gl.GL_TEXTURE_WRAP_T]:gl.glTexParameteri(gl.GL_TEXTURE_2D,k,gl.GL_CLAMP_TO_EDGE)
            gl.glTexImage2D(gl.GL_TEXTURE_2D,0,gl.GL_RGBA,atlas.width,atlas.height,0,gl.GL_RGBA,gl.GL_UNSIGNED_BYTE,atlas.tobytes())
            self.u={k:gl.glGetUniformLocation(self.program,k) for k in ['font','size','time','look','open','dil','redc','eyeAt']}
            self.ready=True
            print('GL renderer:',gl.glGetString(gl.GL_RENDERER).decode(),flush=True)
        except Exception as e:
            print('GL setup failed:',repr(e),file=sys.stderr,flush=True); Gtk.main_quit()
    def tick(self):
        if self.ready and self.get_mapped(): self.queue_render()
        return True
    def render(self,area,context):
        if not self.ready:return False
        now=time.monotonic(); dt=min(now-self.last,.2); self.last=now; self.t+=dt
        tracking=False
        if args.follow_mouse:
            _,mx,my=Gdk.Display.get_default().get_default_seat().get_pointer().get_position()
            if self.last_pointer!=(mx,my):
                self.last_pointer=(mx,my);self.last_motion=now
            tracking=now-self.last_motion<args.idle_delay
            if tracking!=self.mouse_active:
                self.mouse_active=tracking
                if not tracking:self.nw=self.t-0.01
                if args.test_seconds:print("Pointer mode:", "tracking" if tracking else "idle",flush=True)
            if tracking:
                _,wx,wy=self.get_toplevel().get_window().get_origin()
                width=self.get_allocated_width();height=self.get_allocated_height()
                dx=(mx-wx-width*.5)/max(width*.7,1);dy=(my-wy-height*.46)/max(height*.7,1)
                norm=max(1.0,math.hypot(dx,dy));self.tx=dx/norm;self.ty=dy/norm
                proximity=max(0.0,1.0-math.hypot(dx,dy)/0.8);self.w=-0.65*proximity
        if not tracking and self.t>self.nw:
            self.tx=0 if random.random()<.3 else (random.random()-.5)*2
            self.ty=0 if random.random()<.3 else (random.random()-.5)*1.6
            self.nw=self.t+1+random.random()*3; self.w=1 if random.random()<.25 else 0
        k=min(1,dt*10); self.lx+=(self.tx-self.lx)*k; self.ly+=(self.ty-self.ly)*k; self.d+=(self.w-self.d)*min(1,dt*4)
        if self.t>self.nb:
            self.blink=self.t
            if self.double_pending:
                self.double_pending=False;self.nb=self.t+2.5+random.random()*4
            elif random.random()<0.08:
                self.double_pending=True;self.nb=self.t+0.32
            else:self.nb=self.t+2.5+random.random()*4
        op=min(1,abs(self.t-self.blink-.09)/.09)
        width=self.get_allocated_width()*self.get_scale_factor(); height=self.get_allocated_height()*self.get_scale_factor()
        gl.glViewport(0,0,width,height);gl.glUseProgram(self.program);gl.glBindVertexArray(self.vao);gl.glActiveTexture(gl.GL_TEXTURE0);gl.glBindTexture(gl.GL_TEXTURE_2D,self.tex)
        u=self.u;gl.glUniform1i(u['font'],0);gl.glUniform2f(u['size'],width,height);gl.glUniform1f(u['time'],self.t);gl.glUniform2f(u['look'],self.lx,self.ly);gl.glUniform1f(u['open'],op);gl.glUniform1f(u['dil'],self.d);gl.glUniform4f(u['redc'],227/255,18/255,42/255,1);gl.glUniform2f(u['eyeAt'],.5,.4 if width>height else .46);gl.glDrawArrays(gl.GL_TRIANGLE_STRIP,0,4)
        if not self.fps_reported:
            if not self.frame_start:self.frame_start=now
            self.frame_count+=1
            if now-self.frame_start>=3:
                print(f'Measured rendering: {(self.frame_count-1)/(now-self.frame_start):.1f} FPS',flush=True);self.fps_reported=True
        if not self.rendered:
            self.rendered=True;print(f'Rendered {width}x{height}',flush=True)
        return True
def create_window(rect,index):
    win=Gtk.Window(title=f"Digital Eye — {index+1}")
    win.set_decorated(args.preview)
    if args.preview:
        win.set_default_size(840,540)
    else:
        win.set_type_hint(Gdk.WindowTypeHint.DESKTOP);win.set_skip_taskbar_hint(True);win.set_skip_pager_hint(True);win.set_accept_focus(False);win.set_focus_on_map(False);win.set_keep_below(True);win.stick();win.set_resizable(False)
        win.set_default_size(rect.width,rect.height);win.move(rect.x,rect.y)
        def lower(*_):
            w=win.get_window()
            if w:
                if args.triangle:
                    width,height=rect.width,rect.height
                    region=cairo.Region()
                    xx=(np.arange(width,dtype=float)+.5)/width
                    verts=[(.5,.10),(.11,.78),(.89,.78)]
                    for yy in range(height):
                        y=(yy+.5)/height;inside=np.ones(width,dtype=bool);ds=np.full(width,10.)
                        for i,a in enumerate(verts):
                            b=verts[(i+1)%3];ex=b[0]-a[0];ey=b[1]-a[1];px=xx-a[0];py=y-a[1]
                            inside &= (ex*py-ey*px)<=0
                            t=np.clip((px*ex+py*ey)/(ex*ex+ey*ey),0,1)
                            ds=np.minimum(ds,np.hypot(px-t*ex,py-t*ey))
                        keep=np.flatnonzero(inside|(ds<=.09))
                        if keep.size:region.union(cairo.RectangleInt(int(keep[0]),yy,int(keep[-1]-keep[0]+1),1))
                    w.shape_combine_region(region,0,0)
                elif args.almond:
                    width,height=rect.width,rect.height;region=cairo.Region();rx=width*.49;ry=height*.32;cy=height*args.mask_center
                    for yy in range(height):
                        dy=abs(yy+.5-cy)/ry
                        if dy>=1:continue
                        dx=rx*math.sqrt(max(0,1-dy**(1/.82)));x=max(0,math.ceil(width/2-dx));right=min(width,math.floor(width/2+dx))
                        if right>x:region.union(cairo.RectangleInt(x,yy,right-x,1))
                    w.shape_combine_region(region,0,0)
                elif args.circle:
                    size=min(rect.width,rect.height);r=size/2;region=cairo.Region()
                    for yy in range(size):
                        dx=math.sqrt(max(0,r*r-(yy+.5-r)**2));x=max(0,math.ceil(r-dx));right=min(size,math.floor(r+dx));
                        if right>x:region.union(cairo.RectangleInt(x,yy,right-x,1))
                    w.shape_combine_region(region,0,0)
                w.input_shape_combine_region(cairo.Region(),0,0);w.lower()
                if args.opacity<1.0:
                    from Xlib import display, Xatom
                    xd=display.Display();xw=xd.create_resource_object('window',w.get_xid());xw.change_property(xd.intern_atom('_NET_WM_WINDOW_OPACITY'),Xatom.CARDINAL,32,[int(max(0,min(1,args.opacity))*0xffffffff)]);xd.sync();xd.close()
            return False
        win.connect("map-event",lower)
    win.connect('destroy',lambda *_:Gtk.main_quit());win.add(Eye());win.show_all()
    if not args.preview:GLib.timeout_add(300,lambda: (win.move(rect.x,rect.y),win.get_window().lower(),False)[-1])
    return win
display=Gdk.Display.get_default();wins=[]
for i in range(display.get_n_monitors()):
    monitor=display.get_monitor(i)
    if args.primary_only and monitor!=display.get_primary_monitor():continue
    if args.secondary_only and monitor==display.get_primary_monitor():continue
    rect=monitor.get_geometry()
    if not args.preview and args.width and args.height:
        w=min(rect.width,max(100,args.width));h=min(rect.height,max(100,args.height));r=Gdk.Rectangle();r.x=rect.x+max(0,min(rect.width-w,(rect.width-w)//2+args.offset_x));r.y=rect.y+max(0,min(rect.height-h,(rect.height-h)//2+args.offset_y));r.width=w;r.height=h;rect=r
    wins.append(create_window(rect,i))
    if args.preview:break
if args.test_seconds:GLib.timeout_add(int(args.test_seconds*1000),lambda:(Gtk.main_quit(),False)[1])
Gtk.main()
