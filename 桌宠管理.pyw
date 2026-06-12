# 桌宠管理器 - 查看和管理正在运行的桌面宠物

import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import os
import ctypes

# ─── 配色 ───
C_BG = '#F5F5F5'
C_CARD = '#FFFFFF'
C_PRIMARY = '#FF6B35'
C_DANGER = '#EF4444'
C_DANGER_HOVER = '#DC2626'
C_TEXT = '#1A1A2E'
C_TEXT_SEC = '#6B7280'
C_BORDER = '#E5E7EB'
C_GREEN = '#22C55E'


def _get_pet_processes():
    """获取正在运行的桌宠进程 [{pid, name, path, hwnd}]"""
    pets = []
    try:
        result = subprocess.run(
            ['wmic', 'process', 'where', "name='pythonw.exe'", 'get',
             'ProcessId,CommandLine', '/format:csv'],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.strip().split('\n')[1:]:
            line = line.strip()
            if not line or line == 'Node':
                continue
            parts = line.split(',', 2)
            if len(parts) < 3:
                continue
            _, cmdline, pid_str = parts
            pid_str = pid_str.strip()
            cmdline = cmdline.strip()
            if not pid_str or not cmdline:
                continue
            # 检查是否运行 .pyw 文件
            if '.pyw' not in cmdline.lower():
                continue
            # 排除管理器自身
            if '桌宠管理' in cmdline:
                continue
            # 提取文件名
            pyw_path = cmdline.strip('"')
            name = os.path.basename(pyw_path)
            pets.append({
                'pid': int(pid_str),
                'name': name,
                'path': pyw_path,
            })
    except Exception:
        pass
    return pets


class PetManager:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('桌宠管理器')
        self.root.geometry('420x400')
        self.root.resizable(False, False)
        self.root.config(bg=C_BG)

        self._build_ui()
        self._refresh()
        self.root.mainloop()

    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg=C_PRIMARY, height=52)
        header.pack(fill='x')
        header.pack_propagate(False)
        tk.Label(header, text='🐾 桌宠管理器', bg=C_PRIMARY, fg='#FFFFFF',
                 font=('Microsoft YaHei UI', 14, 'bold')).pack(pady=(10, 0))

        # 工具栏
        toolbar = tk.Frame(self.root, bg=C_BG)
        toolbar.pack(fill='x', padx=16, pady=(12, 6))

        self.status_label = tk.Label(toolbar, text='', bg=C_BG, fg=C_TEXT_SEC,
                                     font=('Microsoft YaHei UI', 9))
        self.status_label.pack(side='left')

        refresh_btn = tk.Button(toolbar, text='刷新', bg=C_CARD, fg=C_TEXT,
                                font=('Microsoft YaHei UI', 9), relief='flat',
                                bd=1, highlightthickness=1, highlightbackground=C_BORDER,
                                cursor='hand2', padx=12, command=self._refresh)
        refresh_btn.pack(side='right')

        kill_all_btn = tk.Button(toolbar, text='全部退出', bg=C_DANGER, fg='#FFFFFF',
                                 font=('Microsoft YaHei UI', 9, 'bold'), relief='flat',
                                 bd=0, cursor='hand2', padx=12,
                                 command=self._kill_all)
        kill_all_btn.pack(side='right', padx=(0, 8))

        # 列表区域
        self.list_frame = tk.Frame(self.root, bg=C_BG)
        self.list_frame.pack(fill='both', expand=True, padx=16, pady=(0, 16))

    def _refresh(self):
        # 清空列表
        for w in self.list_frame.winfo_children():
            w.destroy()

        pets = _get_pet_processes()

        self.status_label.config(text=f'正在运行: {len(pets)} 个桌宠')

        if not pets:
            empty = tk.Frame(self.list_frame, bg=C_CARD,
                             highlightthickness=1, highlightbackground=C_BORDER)
            empty.pack(fill='both', expand=True)
            tk.Label(empty, text='暂无运行中的桌宠', bg=C_CARD, fg=C_TEXT_SEC,
                     font=('Microsoft YaHei UI', 11)).pack(expand=True)
            return

        for pet in pets:
            self._add_pet_card(pet)

    def _add_pet_card(self, pet):
        card = tk.Frame(self.list_frame, bg=C_CARD,
                        highlightthickness=1, highlightbackground=C_BORDER)
        card.pack(fill='x', pady=(0, 6))

        row = tk.Frame(card, bg=C_CARD)
        row.pack(fill='x', padx=14, pady=10)

        # 状态点
        tk.Label(row, text='●', bg=C_CARD, fg=C_GREEN,
                 font=('Microsoft YaHei UI', 8)).pack(side='left', padx=(0, 8))

        # 信息
        info = tk.Frame(row, bg=C_CARD)
        info.pack(side='left', fill='x', expand=True)

        tk.Label(info, text=pet['name'], bg=C_CARD, fg=C_TEXT,
                 font=('Microsoft YaHei UI', 10, 'bold')).pack(anchor='w')

        tk.Label(info, text=f'PID: {pet["pid"]}', bg=C_CARD, fg=C_TEXT_SEC,
                 font=('Microsoft YaHei UI', 8)).pack(anchor='w')

        # 退出按钮
        kill_btn = tk.Button(row, text='退出', bg=C_DANGER, fg='#FFFFFF',
                             font=('Microsoft YaHei UI', 8, 'bold'), relief='flat',
                             bd=0, cursor='hand2', padx=10, pady=3,
                             command=lambda p=pet: self._kill_pet(p))
        kill_btn.pack(side='right')

    def _kill_pet(self, pet):
        try:
            os.kill(pet['pid'], 9)
            self._refresh()
        except Exception as e:
            messagebox.showerror('错误', f'无法退出 {pet["name"]}:\n{e}')

    def _kill_all(self):
        pets = _get_pet_processes()
        if not pets:
            return
        if not messagebox.askyesno('确认', f'确定要退出全部 {len(pets)} 个桌宠吗？'):
            return
        for pet in pets:
            try:
                os.kill(pet['pid'], 9)
            except Exception:
                pass
        self._refresh()


if __name__ == '__main__':
    PetManager()
