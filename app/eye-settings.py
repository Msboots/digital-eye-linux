#!/usr/bin/python3
import gi,sys,importlib.util,threading
from pathlib import Path
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,GLib
BASE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('eyeconfig',BASE/'eye-config.py');ec=importlib.util.module_from_spec(spec);spec.loader.exec_module(ec)
class Choice(Gtk.Box):
    def __init__(self,options):
        super().__init__(orientation=Gtk.Orientation.VERTICAL,spacing=2)
        self._buttons={};group=None
        for key,text in options:
            button=Gtk.RadioButton.new_with_label_from_widget(group,text)
            if group is None:group=button
            self._buttons[key]=button;self.pack_start(button,False,False,0)
    def set_active_id(self,key):
        if key in self._buttons:self._buttons[key].set_active(True)
    def get_active_id(self):
        return next((key for key,b in self._buttons.items() if b.get_active()),None)
class Window(Gtk.Window):
    def __init__(self):
        super().__init__(title='Digital Eye — настройки')
        self.set_default_size(520,520);self.set_border_width(16);self.connect('destroy',Gtk.main_quit)
        root=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12);self.add(root)
        title=Gtk.Label();title.set_markup('<span size="large" weight="bold">DIGITAL EYE</span>');title.set_xalign(0);root.pack_start(title,False,False,0)
        sub=Gtk.Label(label='Только большой глаз. Mini и другие виджеты не меняются.');sub.set_xalign(0);sub.set_line_wrap(True);root.pack_start(sub,False,False,0)
        tabs=Gtk.Notebook();root.pack_start(tabs,True,True,0)
        grids={};rows={}
        for key,label in [('look','Внешний вид'),('behavior','Поведение')]:
            g=Gtk.Grid(column_spacing=14,row_spacing=10);g.set_border_width(12);tabs.append_page(g,Gtk.Label(label=label));grids[key]=g;rows[key]=0
        self.widgets={};self.busy=False
        def add(k,label,w):
            group='behavior' if k in ('follow','idle_delay','fps','green','black') else 'look'
            grid=grids[group];row=rows[group]
            l=Gtk.Label(label=label);l.set_xalign(0);grid.attach(l,0,row,1,1);grid.attach(w,1,row,1,1);rows[group]+=1;self.widgets[k]=w
        def combo(k,label,options):
            w=Choice(options);w.set_hexpand(True);add(k,label,w)
        def spin(k,label,lo,hi,step):
            w=Gtk.SpinButton.new_with_range(lo,hi,step);w.set_digits(1 if step<1 else 0);w.set_hexpand(True);add(k,label,w)
        def check(k,label):add(k,label,Gtk.Switch())
        combo('monitor','Монитор',[('primary','Основной'),('secondary','Второй')])
        combo('shape','Форма маски',[('almond','Миндаль / веко'),('circle','Круг'),('triangle','Скруглённый треугольник'),('rect','Прямоугольник')])
        spin('size','Размер, px',160,1000,5);spin('fps','Частота кадров',5,60,1);spin('opacity','Непрозрачность, %',20,100,5)
        spin('eye_scale','Масштаб глаза, %',20,47,1);spin('mask_center','Высота центра маски, %',28,62,1)
        spin('offset_x','Сдвиг X, px',-400,400,5);spin('offset_y','Сдвиг Y, px',-400,400,5)
        spin('green','Зелёный дождь, %',0,100,5);spin('idle_delay','Свободный взгляд через, с',.2,10,.2)
        check('follow','Следить за курсором');check('black','Чёрный фон под глазом')
        self.status=Gtk.Label(label='Настройки применяются только после нажатия кнопки.');self.status.set_xalign(0);self.status.set_line_wrap(True);root.pack_start(self.status,False,False,0)
        btns=Gtk.Box(spacing=6);self.buttons=btns;root.pack_start(btns,False,False,0)
        original=Gtk.Button(label='Исходный профиль');original.connect('clicked',lambda *_:self.load(ec.DEFAULT));btns.pack_start(original,True,True,0)
        toggle=Gtk.Button(label='Показать / скрыть');toggle.connect('clicked',self.toggle);btns.pack_start(toggle,True,True,0)
        apply=Gtk.Button(label='Применить');apply.get_style_context().add_class('suggested-action');apply.connect('clicked',self.apply);btns.pack_start(apply,True,True,0)
        self.load(ec.config())
    def load(self,c):
        for k,w in self.widgets.items():
            if isinstance(w,Choice):w.set_active_id(c[k])
            elif isinstance(w,Gtk.Switch):w.set_active(c[k])
            else:w.set_value(c[k])
    def get(self):
        c={}
        for k,w in self.widgets.items():
            if isinstance(w,Choice):c[k]=w.get_active_id()
            elif isinstance(w,Gtk.Switch):c[k]=w.get_active()
            elif k=='idle_delay':c[k]=round(w.get_value(),1)
            else:c[k]=w.get_value_as_int()
        return ec.valid(c)
    def _async(self,work,success):
        if self.busy:return
        self.busy=True;self.buttons.set_sensitive(False);self.status.set_text('Применяю… Окно останется доступным.')
        def finish(message):
            self.busy=False;self.buttons.set_sensitive(True);self.status.set_text(message);return False
        def task():
            try:result=work();msg=success(result)
            except Exception as e:msg='Не удалось выполнить: '+str(e)[:160]
            GLib.idle_add(finish,msg)
        threading.Thread(target=task,daemon=True).start()
    def apply(self,*_):
        try:c=self.get()
        except Exception as e:self.status.set_text('Проверь параметры: '+str(e));return
        self._async(lambda:ec.apply(c),lambda _:'Настройки сохранены и применены. Cinnamon не перезапускался.')
    def toggle(self,*_):
        def task():
            if ec.active():ec.stop();return 'Глаз скрыт, рендер остановлен.'
            ec.start();return 'Глаз запущен.'
        self._async(task,lambda result:result)
w=Window();w.show_all()
if '--test' in sys.argv:
    assert w.get()==ec.config();
    for shape in ('almond','circle','triangle','rect'):
        w.widgets['shape'].set_active_id(shape);assert w.get()['shape']==shape
    w.load(ec.config());print('Settings UI: all four shapes selectable; defaults verified',flush=True)
    GLib.timeout_add(1200,lambda:(Gtk.main_quit(),False)[1])
Gtk.main()
