#!/usr/bin/python3
"""Render the real shader in an isolated test window with a synthetic pointer."""
from pathlib import Path
import math, re, io, base64, ctypes
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk, GLib
from OpenGL import GL as gl
from OpenGL.GL.shaders import compileShader,compileProgram
from PIL import Image,ImageDraw,ImageFont
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
S=400; FPS=15; COUNT=120
atlas=Image.open(io.BytesIO(base64.b64decode(re.search(r'asset atlas = base64"([^"]+)"',(ROOT/'app/wallpaper-digital-eye.owl').read_text())[1]))).convert('RGBA')
frag=(ROOT/'app/digital-eye.frag').read_text().replace('precision highp float;','').replace('texture2D(', 'texture(').replace('gl_FragColor=', 'outColor=')
frag=frag.replace('outColor=eyeMain(vec2(gl_FragCoord.x,size.y-gl_FragCoord.y));','vec2 px=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y);vec2 q=px/size;float xx=(q.x-.5)/.49;float limit=.32*pow(max(0.,1.-xx*xx),.82);float edge=smoothstep(.0,.075,limit-abs(q.y-.42));outColor=vec4(eyeMain(px).rgb*edge,1.);')
frag='#version 330 core\nout vec4 outColor;\n'+frag
vert='#version 330 core\nlayout(location=0) in vec2 pos;void main(){gl_Position=vec4(pos,0,1);}'
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',16)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',11)
class Demo(Gtk.GLArea):
 def __init__(self):
  super().__init__();self.set_required_version(3,3);self.set_auto_render(False);self.connect('realize',self.setup);self.connect('render',self.render);self.frames=[];self.lx=self.ly=0.;self.err=False
 def setup(self,*_):
  self.make_current()
  if self.get_error(): raise RuntimeError(str(self.get_error()))
  self.program=compileProgram(compileShader(vert,gl.GL_VERTEX_SHADER),compileShader(frag,gl.GL_FRAGMENT_SHADER))
  self.vao=gl.glGenVertexArrays(1);gl.glBindVertexArray(self.vao)
  self.vbo=gl.glGenBuffers(1);gl.glBindBuffer(gl.GL_ARRAY_BUFFER,self.vbo)
  v=np.array([-1,-1,1,-1,-1,1,1,1],dtype=np.float32);gl.glBufferData(gl.GL_ARRAY_BUFFER,v.nbytes,v,gl.GL_STATIC_DRAW);gl.glEnableVertexAttribArray(0);gl.glVertexAttribPointer(0,2,gl.GL_FLOAT,False,0,ctypes.c_void_p(0))
  self.tex=gl.glGenTextures(1);gl.glBindTexture(gl.GL_TEXTURE_2D,self.tex)
  for k in (gl.GL_TEXTURE_MIN_FILTER,gl.GL_TEXTURE_MAG_FILTER):gl.glTexParameteri(gl.GL_TEXTURE_2D,k,gl.GL_LINEAR)
  for k in (gl.GL_TEXTURE_WRAP_S,gl.GL_TEXTURE_WRAP_T):gl.glTexParameteri(gl.GL_TEXTURE_2D,k,gl.GL_CLAMP_TO_EDGE)
  gl.glTexImage2D(gl.GL_TEXTURE_2D,0,gl.GL_RGBA,atlas.width,atlas.height,0,gl.GL_RGBA,gl.GL_UNSIGNED_BYTE,atlas.tobytes())
  self.u={k:gl.glGetUniformLocation(self.program,k) for k in ['font','size','time','look','open','dil','redc','eyeAt']}
  GLib.timeout_add(8,self.tick)
 def tick(self):
  if len(self.frames)>=COUNT:return False
  self.queue_render();return True
 def render(self,*_):
  if len(self.frames)>=COUNT:return True
  t=len(self.frames)/FPS
  p=min(t,3.5); px=S*.5+S*.42*math.sin(p*1.95); py=S*.46+S*.22*math.cos(p*1.55)
  tx=(px-S*.5)/(S*.7);ty=(py-S*.46)/(S*.7)
  if t>=5.5:tx=.82*math.sin((t-5.5)*2.9);ty=.6*math.cos((t-5.5)*2.3)
  self.lx+=(tx-self.lx)*.65;self.ly+=(ty-self.ly)*.65
  op=min([1.]+[abs(t-b-.10)/.12 for b in [1.30,4.15,6.38,6.72]])
  gl.glViewport(0,0,S,S);gl.glUseProgram(self.program);gl.glBindVertexArray(self.vao);gl.glActiveTexture(gl.GL_TEXTURE0);gl.glBindTexture(gl.GL_TEXTURE_2D,self.tex)
  u=self.u;gl.glUniform1i(u['font'],0);gl.glUniform2f(u['size'],S,S);gl.glUniform1f(u['time'],t+6);gl.glUniform2f(u['look'],self.lx,self.ly);gl.glUniform1f(u['open'],op);gl.glUniform1f(u['dil'],-.65*max(0,1-math.hypot(tx,ty)/.8));gl.glUniform4f(u['redc'],227/255,18/255,42/255,1);gl.glUniform2f(u['eyeAt'],.5,.46);gl.glDrawArrays(gl.GL_TRIANGLE_STRIP,0,4)
  raw=gl.glReadPixels(0,0,S,S,gl.GL_RGB,gl.GL_UNSIGNED_BYTE)
  img=Image.frombytes('RGB',(S,S),raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
  frame=Image.new('RGB',(540,370),'#050807');frame.paste(img.crop((0,44,S,328)),(70,30));d=ImageDraw.Draw(frame)
  d.text((24,12),'DIGITAL EYE  /  LIVE SHADER',font=font,fill='#dcfce7')
  mode='CURSOR TRACKING' if t<3.5 else ('CURSOR IDLE  /  2 S' if t<5.5 else 'AUTONOMOUS GAZE')
  if t<5.5:
   x=70+px;y=30+py-44;d.polygon([(x,y),(x,y+19),(x+5,y+14),(x+9,y+21),(x+13,y+19),(x+9,y+12),(x+17,y+12)],fill='#edf7ed',outline='#07140c')
  d.line((24,321,516,321),fill='#245c39');d.text((24,330),mode,font=font,fill='#4bfa87');d.text((24,351),'BLINK  /  MATRIX RAIN  /  SYNTHETIC POINTER',font=small,fill='#87a393')
  self.frames.append(frame)
  if len(self.frames)==COUNT:
   (ROOT/'docs').mkdir(exist_ok=True);self.frames[8].save(ROOT/'docs/preview.png')
   self.frames[0].save(ROOT/'docs/demo.gif',save_all=True,append_images=self.frames[1:],duration=67,loop=0,optimize=True)
   print(f'Wrote {COUNT} frames',flush=True);GLib.idle_add(Gtk.main_quit)
  return True
win=Gtk.Window();win.set_decorated(False);win.set_default_size(S,S);win.add(Demo());win.show_all();Gtk.main()
