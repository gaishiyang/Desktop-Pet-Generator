# 桌面宠物生成器 - 可生成多个独立的桌面宠物运行器
# https://github.com/your-username/desktop-pet-generator

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ─── 配色方案 ───
C_BG = '#F5F5F5'
C_CARD = '#FFFFFF'
C_PRIMARY = '#FF6B35'
C_PRIMARY_HOVER = '#E55A2B'
C_TEXT = '#1A1A2E'
C_TEXT_SEC = '#6B7280'
C_BORDER = '#E5E7EB'
C_ACCENT = '#4F46E5'
C_GREEN = '#22C55E'

RUNNER_TEMPLATE = '''\
# 桌面宠物运行器 - {runner_name}
# 由「桌面宠物生成器」自动生成

import tkinter as tk
from tkinter import messagebox
import subprocess
import os
import time
import json
from PIL import Image, ImageTk, ImageSequence
import ctypes

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, '{config_name}')
PAD = 1

user32 = ctypes.windll.user32


def _embed_to_desktop(hwnd):
    \"\"\"将窗口挂到桌面图标层下方，使其在壁纸之上、应用窗口之下\"\"\"
    progman = user32.FindWindowW('Progman', None)
    user32.SendMessageTimeoutW(progman, 0x052C, 0, 0, 0, 1000, None)
    SHELLDLL_DefView = user32.FindWindowExW(progman, 0, 'SHELLDLL_DefView', None)
    if not SHELLDLL_DefView:
        worker = None
        def enum_callback(hwnd_enum, _):
            nonlocal worker
            cls = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd_enum, cls, 256)
            if cls.value == 'WorkerW':
                sv = user32.FindWindowExW(hwnd_enum, 0, 'SHELLDLL_DefView', None)
                if sv:
                    worker = hwnd_enum
            return True
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        user32.EnumWindows(WNDENUMPROC(enum_callback), 0)
        if worker:
            SHELLDLL_DefView = user32.FindWindowExW(worker, 0, 'SHELLDLL_DefView', None)
    if SHELLDLL_DefView:
        user32.SetParent(hwnd, SHELLDLL_DefView)


def _rgb_to_hex(r, g, b):
    return '#{{:02x}}{{:02x}}{{:02x}}'.format(r, g, b)


class PetRunner:
    def __init__(self):
        if not os.path.exists(CONFIG_PATH):
            messagebox.showerror('错误', f'找不到配置文件:\\n{{CONFIG_PATH}}')
            return

        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            self.cfg = json.load(f)

        rgb = self.cfg.get('bg_color', [255, 255, 255])
        self.bg_color = _rgb_to_hex(*rgb)

        self.root = tk.Tk()
        self.root.title('')
        self.root.overrideredirect(True)
        self.root.config(bg=self.bg_color)
        self.root.wm_attributes('-toolwindow', True)

        self.size = self.cfg.get('size', 40)
        self.pinned = False
        self.drag_x = 0
        self.drag_y = 0
        self.last_click = 0
        self.frames = []
        self.frame_durations = []
        self.current_frame = 0
        self.gif_label = None

        self._load_icon()
        self._setup_window()
        self._bind_events()

        _embed_to_desktop(self.root.winfo_id())

        if len(self.frames) > 1:
            self._animate()

        self.root.mainloop()

    def _load_icon(self):
        icon_path = self.cfg.get('icon', '')
        if not os.path.isabs(icon_path):
            icon_path = os.path.join(BASE_DIR, icon_path)

        if not os.path.exists(icon_path):
            messagebox.showerror('错误', f'找不到图标:\\n{{icon_path}}')
            return

        img = Image.open(icon_path)

        if getattr(img, 'is_animated', False):
            for frame in ImageSequence.Iterator(img):
                rgba = frame.convert('RGBA').resize((self.size, self.size), Image.LANCZOS)
                bg = Image.new('RGBA', rgba.size, self.bg_color)
                self.frames.append(ImageTk.PhotoImage(Image.alpha_composite(bg, rgba)))
                self.frame_durations.append(frame.info.get('duration', 100))
        else:
            rgba = img.convert('RGBA').resize((self.size, self.size), Image.LANCZOS)
            bg = Image.new('RGBA', rgba.size, self.bg_color)
            self.frames.append(ImageTk.PhotoImage(Image.alpha_composite(bg, rgba)))
            self.frame_durations.append(0)

    def _setup_window(self):
        win_size = self.size + PAD * 2
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.root.geometry(f'{{win_size}}x{{win_size}}+{{screen_w - win_size - 80}}+{{screen_h - win_size - 60}}')

        self.gif_label = tk.Label(self.root, bg=self.bg_color, borderwidth=0, highlightthickness=0)
        self.gif_label.pack(padx=PAD, pady=PAD)
        if self.frames:
            self.gif_label.config(image=self.frames[0])

    def _bind_events(self):
        self.gif_label.bind('<Button-1>', self.on_click)
        self.gif_label.bind('<Button-3>', self.show_menu)

    def _animate(self):
        self.current_frame = (self.current_frame + 1) % len(self.frames)
        self.gif_label.config(image=self.frames[self.current_frame])
        delay = self.frame_durations[self.current_frame]
        if delay < 20:
            delay = 100
        self.root.after(delay, self._animate)

    def on_click(self, event):
        now = time.time()
        self.drag_x = event.x_root
        self.drag_y = event.y_root
        self.dragged = False
        if now - self.last_click < 0.4:
            self._run_action(self.cfg.get('double_click', ''))
            self.last_click = 0
        else:
            self.last_click = now
            self.gif_label.bind('<B1-Motion>', self.do_drag)
            self.gif_label.bind('<ButtonRelease-1>', self.on_release)

    def do_drag(self, event):
        if self.pinned:
            return
        dx = event.x_root - self.drag_x
        dy = event.y_root - self.drag_y
        if abs(dx) > 3 or abs(dy) > 3:
            self.dragged = True
        if self.dragged:
            x = self.root.winfo_x() + dx
            y = self.root.winfo_y() + dy
            self.root.geometry(f'+{{x}}+{{y}}')
            self.drag_x = event.x_root
            self.drag_y = event.y_root

    def on_release(self, event):
        self.gif_label.unbind('<B1-Motion>')
        self.gif_label.unbind('<ButtonRelease-1>')

    def toggle_pin(self):
        self.pinned = not self.pinned

    def show_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0)

        for item in self.cfg.get('right_click_menu', []):
            label = item.get('label', '')
            action = item.get('action', '')
            menu.add_command(label=label, command=lambda a=action: self._run_action(a))

        if self.cfg.get('right_click_menu'):
            menu.add_separator()

        pin_label = '取消固定' if self.pinned else '固定'
        menu.add_command(label=pin_label, command=self.toggle_pin)
        menu.add_separator()
        menu.add_command(label='退出', command=self.root.destroy)
        menu.post(event.x_root, event.y_root)

    def _run_action(self, action):
        if not action:
            return
        action = action.strip('"').strip("'")
        if not os.path.isabs(action):
            action = os.path.join(BASE_DIR, action)
        try:
            ext = os.path.splitext(action)[1].lower()
            if ext in ('.bat', '.cmd'):
                subprocess.Popen(f'start cmd /c "{{action}}"', shell=True)
            elif ext in ('.py', '.pyw'):
                subprocess.Popen(['python', action])
            else:
                subprocess.Popen(action, shell=True)
        except Exception as e:
            messagebox.showerror('错误', f'执行失败:\\n{{action}}\\n{{e}}')


if __name__ == '__main__':
    PetRunner()
'''


class PetGenerator:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('桌面宠物生成器')
        self.root.geometry('560x640')
        self.root.resizable(False, False)
        self.root.config(bg=C_BG)

        self._setup_style()
        self.menu_items = []
        self._build_ui()
        self.root.mainloop()

    def _setup_style(self):
        self.style = ttk.Style()
        self.style.theme_use('clam')

        self.style.configure('Card.TFrame', background=C_CARD)
        self.style.configure('Card.TLabel', background=C_CARD, foreground=C_TEXT,
                             font=('Microsoft YaHei UI', 9))
        self.style.configure('CardBold.TLabel', background=C_CARD, foreground=C_TEXT,
                             font=('Microsoft YaHei UI', 10, 'bold'))
        self.style.configure('Section.TLabel', background=C_CARD, foreground=C_PRIMARY,
                             font=('Microsoft YaHei UI', 11, 'bold'))
        self.style.configure('Hint.TLabel', background=C_CARD, foreground=C_TEXT_SEC,
                             font=('Microsoft YaHei UI', 8))
        self.style.configure('Header.TLabel', background=C_PRIMARY, foreground='#FFFFFF',
                             font=('Microsoft YaHei UI', 16, 'bold'))
        self.style.configure('SubHeader.TLabel', background=C_PRIMARY, foreground='#FFE0CC',
                             font=('Microsoft YaHei UI', 9))
        self.style.configure('Bg.TFrame', background=C_BG)

        self.style.configure('Action.TButton', font=('Microsoft YaHei UI', 11, 'bold'),
                             foreground=C_CARD, background=C_PRIMARY, borderwidth=0,
                             padding=(20, 10))
        self.style.map('Action.TButton',
                       background=[('active', C_PRIMARY_HOVER), ('pressed', C_PRIMARY_HOVER)])
        self.style.configure('Browse.TButton', font=('Microsoft YaHei UI', 8),
                             padding=(8, 2))
        self.style.configure('Add.TButton', font=('Microsoft YaHei UI', 9),
                             foreground=C_ACCENT, padding=(8, 3))

    def _card(self, parent, title):
        outer = ttk.Frame(parent, style='Bg.TFrame')
        outer.pack(fill='x', padx=16, pady=(0, 10))
        inner = tk.Frame(outer, bg=C_CARD, bd=0, highlightthickness=1,
                         highlightbackground=C_BORDER, highlightcolor=C_BORDER)
        inner.pack(fill='x')
        header = tk.Frame(inner, bg=C_CARD)
        header.pack(fill='x', padx=16, pady=(12, 6))
        ttk.Label(header, text=title, style='Section.TLabel').pack(side='left')
        body = tk.Frame(inner, bg=C_CARD)
        body.pack(fill='x', padx=16, pady=(0, 14))
        return body

    def _row(self, parent, label_text, widget_factory, hint=''):
        row = tk.Frame(parent, bg=C_CARD)
        row.pack(fill='x', pady=4)
        ttk.Label(row, text=label_text, style='Card.TLabel', width=10, anchor='e').pack(side='left', padx=(0, 8))
        widget = widget_factory(row)
        widget.pack(side='left', fill='x', expand=True)
        if hint:
            ttk.Label(row, text=hint, style='Hint.TLabel').pack(side='left', padx=(6, 0))
        return widget

    def _build_ui(self):
        # ─── Header ───
        header = tk.Frame(self.root, bg=C_PRIMARY, height=64)
        header.pack(fill='x')
        header.pack_propagate(False)
        tk.Label(header, text='🐾 桌面宠物生成器', bg=C_PRIMARY, fg='#FFFFFF',
                 font=('Microsoft YaHei UI', 16, 'bold')).pack(pady=(12, 0))
        tk.Label(header, text='生成独立运行的桌面宠物，支持自定义图标、动作和菜单',
                 bg=C_PRIMARY, fg='#FFE0CC', font=('Microsoft YaHei UI', 9)).pack()

        # ─── 滚动区域用 Canvas ───
        canvas = tk.Canvas(self.root, bg=C_BG, highlightthickness=0)
        canvas.pack(fill='both', expand=True)
        content = ttk.Frame(canvas, style='Bg.TFrame')
        canvas.create_window((0, 0), window=content, anchor='nw', tags='content')
        content.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfig('content', width=e.width))
        # 鼠标滚轮
        canvas.bind_all('<MouseWheel>', lambda e: canvas.yview_scroll(-e.delta // 120, 'units'))

        # ─── 输出设置 ───
        sec1 = self._card(content, '📁 输出设置')

        name_row = tk.Frame(sec1, bg=C_CARD)
        name_row.pack(fill='x', pady=4)
        ttk.Label(name_row, text='运行器名称', style='Card.TLabel', width=10, anchor='e').pack(side='left', padx=(0, 8))
        self.name_var = tk.StringVar(value='宠物运行器')
        name_entry = ttk.Entry(name_row, textvariable=self.name_var, width=28)
        name_entry.pack(side='left', fill='x', expand=True)
        ttk.Label(name_row, text='.pyw', style='Hint.TLabel').pack(side='left', padx=(6, 0))

        self.outdir_var = tk.StringVar(value=BASE_DIR)
        out_row = tk.Frame(sec1, bg=C_CARD)
        out_row.pack(fill='x', pady=4)
        ttk.Label(out_row, text='输出目录', style='Card.TLabel', width=10, anchor='e').pack(side='left', padx=(0, 8))
        ttk.Entry(out_row, textvariable=self.outdir_var, width=28).pack(side='left', fill='x', expand=True)
        ttk.Button(out_row, text='浏览', style='Browse.TButton',
                   command=self._browse_outdir).pack(side='left', padx=(6, 0))

        # ─── 宠物设置 ───
        sec2 = self._card(content, '🎨 宠物设置')

        icon_row = tk.Frame(sec2, bg=C_CARD)
        icon_row.pack(fill='x', pady=4)
        ttk.Label(icon_row, text='图标文件', style='Card.TLabel', width=10, anchor='e').pack(side='left', padx=(0, 8))
        self.icon_var = tk.StringVar()
        ttk.Entry(icon_row, textvariable=self.icon_var, width=28).pack(side='left', fill='x', expand=True)
        ttk.Button(icon_row, text='浏览', style='Browse.TButton',
                   command=self._browse_icon).pack(side='left', padx=(6, 0))

        size_row = tk.Frame(sec2, bg=C_CARD)
        size_row.pack(fill='x', pady=4)
        ttk.Label(size_row, text='大小 (px)', style='Card.TLabel', width=10, anchor='e').pack(side='left', padx=(0, 8))
        self.size_var = tk.StringVar(value='40')
        ttk.Entry(size_row, textvariable=self.size_var, width=8).pack(side='left')
        ttk.Label(size_row, text='像素，推荐 30-80', style='Hint.TLabel').pack(side='left', padx=(8, 0))

        # ─── 底色 RGB ───
        rgb_row = tk.Frame(sec2, bg=C_CARD)
        rgb_row.pack(fill='x', pady=4)
        ttk.Label(rgb_row, text='底色 RGB', style='Card.TLabel', width=10, anchor='e').pack(side='left', padx=(0, 8))

        rgb_box = tk.Frame(rgb_row, bg=C_CARD)
        rgb_box.pack(side='left')

        self.r_var = tk.StringVar(value='255')
        self.g_var = tk.StringVar(value='255')
        self.b_var = tk.StringVar(value='255')

        for label, var in [('R', self.r_var), ('G', self.g_var), ('B', self.b_var)]:
            tk.Label(rgb_box, text=label, bg=C_CARD, fg=C_TEXT_SEC,
                     font=('Microsoft YaHei UI', 8, 'bold')).pack(side='left', padx=(0, 2))
            e = ttk.Entry(rgb_box, textvariable=var, width=5, justify='center')
            e.pack(side='left', padx=(0, 10))

        self.color_preview = tk.Label(rgb_box, text='  ', bg='#FFFFFF', relief='flat',
                                      bd=1, highlightthickness=1, highlightbackground=C_BORDER)
        self.color_preview.pack(side='left', padx=(4, 0))
        for var in (self.r_var, self.g_var, self.b_var):
            var.trace_add('write', self._update_color_preview)

        # ─── 交互设置 ───
        sec3 = self._card(content, '⚡ 交互设置')

        dbl_row = tk.Frame(sec3, bg=C_CARD)
        dbl_row.pack(fill='x', pady=4)
        ttk.Label(dbl_row, text='双击执行', style='Card.TLabel', width=10, anchor='e').pack(side='left', padx=(0, 8))
        self.dblclick_var = tk.StringVar()
        ttk.Entry(dbl_row, textvariable=self.dblclick_var, width=28).pack(side='left', fill='x', expand=True)
        ttk.Button(dbl_row, text='浏览', style='Browse.TButton',
                   command=self._browse_dblclick).pack(side='left', padx=(6, 0))

        # ─── 右键菜单 ───
        sec4 = self._card(content, '📋 右键菜单')
        menu_header = tk.Frame(sec4, bg=C_CARD)
        menu_header.pack(fill='x', pady=(0, 6))
        ttk.Label(menu_header, text='自定义右键菜单项', style='Hint.TLabel').pack(side='left')
        ttk.Button(menu_header, text='＋ 添加', style='Add.TButton',
                   command=self._add_menu_item).pack(side='right')

        self.menu_frame = tk.Frame(sec4, bg=C_CARD)
        self.menu_frame.pack(fill='x')

        # ─── 生成按钮 ───
        btn_frame = tk.Frame(content, bg=C_BG)
        btn_frame.pack(fill='x', padx=16, pady=(6, 16))
        gen_btn = ttk.Button(btn_frame, text='🚀  生成宠物运行器', style='Action.TButton',
                             command=self._generate)
        gen_btn.pack(fill='x')

    def _update_color_preview(self, *args):
        try:
            r = max(0, min(255, int(self.r_var.get())))
            g = max(0, min(255, int(self.g_var.get())))
            b = max(0, min(255, int(self.b_var.get())))
            self.color_preview.config(bg=f'#{r:02x}{g:02x}{b:02x}')
        except ValueError:
            pass

    def _browse_outdir(self):
        path = filedialog.askdirectory()
        if path:
            self.outdir_var.set(path)

    def _browse_icon(self):
        path = filedialog.askopenfilename(filetypes=[
            ('图片文件', '*.png *.jpg *.jpeg *.gif *.bmp *.ico *.webp'),
            ('所有文件', '*.*')
        ])
        if path:
            self.icon_var.set(path)

    def _browse_dblclick(self):
        path = filedialog.askopenfilename(filetypes=[
            ('可执行文件', '*.exe *.bat *.py *.pyw'),
            ('所有文件', '*.*')
        ])
        if path:
            self.dblclick_var.set(path)

    def _add_menu_item(self, label='', action=''):
        frame = tk.Frame(self.menu_frame, bg=C_CARD, pady=3)
        frame.pack(fill='x')

        tk.Label(frame, text='名称', bg=C_CARD, fg=C_TEXT_SEC,
                 font=('Microsoft YaHei UI', 8)).pack(side='left', padx=(0, 4))
        lbl = ttk.Entry(frame, width=10)
        lbl.pack(side='left', padx=(0, 10))
        lbl.insert(0, label)

        tk.Label(frame, text='执行', bg=C_CARD, fg=C_TEXT_SEC,
                 font=('Microsoft YaHei UI', 8)).pack(side='left', padx=(0, 4))
        act = ttk.Entry(frame, width=24)
        act.pack(side='left', fill='x', expand=True, padx=(0, 6))
        act.insert(0, action)

        ttk.Button(frame, text='浏览', style='Browse.TButton',
                   command=lambda: self._browse_action(act)).pack(side='left', padx=(0, 4))

        del_btn = tk.Label(frame, text='✕', bg=C_CARD, fg='#EF4444',
                           font=('Microsoft YaHei UI', 9, 'bold'), cursor='hand2')
        del_btn.pack(side='left')

        def remove(e=None):
            frame.destroy()
            self.menu_items.remove((lbl, act))
        del_btn.bind('<Button-1>', remove)

        self.menu_items.append((lbl, act))

    def _browse_action(self, entry):
        path = filedialog.askopenfilename(filetypes=[
            ('可执行文件', '*.exe *.bat *.py *.pyw'),
            ('所有文件', '*.*')
        ])
        if path:
            entry.delete(0, tk.END)
            entry.insert(0, path)

    def _show_done(self, config_path, runner_path, name):
        win = tk.Toplevel(self.root)
        win.title('生成完成')
        win.geometry('400x200')
        win.resizable(False, False)
        win.config(bg=C_CARD)
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text='✅ 生成成功', bg=C_CARD, fg=C_GREEN,
                 font=('Microsoft YaHei UI', 14, 'bold')).pack(pady=(20, 10))

        def _open_path(path):
            subprocess.Popen(f'explorer /select,"{path}"', shell=True)

        for label, path in [('配置文件', config_path), ('运行器', runner_path)]:
            row = tk.Frame(win, bg=C_CARD)
            row.pack(fill='x', padx=24, pady=2)
            tk.Label(row, text=f'{label}:', bg=C_CARD, fg=C_TEXT_SEC,
                     font=('Microsoft YaHei UI', 9)).pack(side='left')
            link = tk.Label(row, text=os.path.basename(path), bg=C_CARD, fg=C_ACCENT,
                            font=('Microsoft YaHei UI', 9, 'underline'), cursor='hand2')
            link.pack(side='left', padx=(4, 0))
            link.bind('<Button-1>', lambda e, p=path: _open_path(p))

        tk.Label(win, text=f'双击「{name}.pyw」启动宠物', bg=C_CARD, fg=C_TEXT_SEC,
                 font=('Microsoft YaHei UI', 9)).pack(pady=(10, 0))

        tk.Button(win, text='关闭', bg=C_PRIMARY, fg='#FFFFFF',
                  font=('Microsoft YaHei UI', 10, 'bold'), relief='flat', bd=0,
                  padx=24, pady=4, command=win.destroy).pack(pady=(12, 0))

    def _generate(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning('提示', '请输入运行器名称')
            return

        outdir = self.outdir_var.get().strip()
        if not outdir:
            messagebox.showwarning('提示', '请选择输出目录')
            return
        if not os.path.isdir(outdir):
            messagebox.showwarning('提示', '输出目录不存在')
            return

        icon = self.icon_var.get().strip()
        if not icon:
            messagebox.showwarning('提示', '请选择图标文件')
            return

        if os.path.isabs(icon):
            try:
                icon = os.path.relpath(icon, outdir)
            except ValueError:
                pass

        try:
            size = int(self.size_var.get())
        except ValueError:
            messagebox.showwarning('提示', '大小必须是数字')
            return

        menu = []
        for lbl, act in self.menu_items:
            l = lbl.get().strip()
            a = act.get().strip()
            if l and a:
                menu.append({'label': l, 'action': a})

        try:
            r = max(0, min(255, int(self.r_var.get())))
            g = max(0, min(255, int(self.g_var.get())))
            b = max(0, min(255, int(self.b_var.get())))
        except ValueError:
            messagebox.showwarning('提示', 'RGB 必须是 0-255 的数字')
            return

        cfg = {
            'icon': icon,
            'size': size,
            'bg_color': [r, g, b],
            'double_click': self.dblclick_var.get().strip(),
            'right_click_menu': menu
        }

        config_name = f'{name}.json'
        config_path = os.path.join(outdir, config_name)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)

        runner_path = os.path.join(outdir, f'{name}.pyw')
        runner_code = RUNNER_TEMPLATE.format(
            runner_name=name,
            config_name=config_name,
        )
        with open(runner_path, 'w', encoding='utf-8') as f:
            f.write(runner_code)

        self._show_done(config_path, runner_path, name)


if __name__ == '__main__':
    PetGenerator()
