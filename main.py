"""Sunny — um explorador de arquivos local, leve e ensolarado."""
from __future__ import annotations

import mimetypes
import os
import shutil
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

APP_VERSION = "1.0.0"
HOME = Path.home()
PALETTE = {
    "bg": "#f8f7f1", "surface": "#ffffff", "surface_soft": "#fffaf0",
    "ink": "#26332f", "muted": "#79847e", "line": "#e9e8df",
    "sun": "#f3b63f", "sun_dark": "#d99718", "leaf": "#497b62",
    "leaf_soft": "#e9f1e8", "blue": "#eaf2f5", "danger": "#bd554b",
}
TEXT_SUFFIXES = {".txt", ".md", ".py", ".go", ".rs", ".js", ".ts", ".html", ".css", ".json", ".toml", ".yaml", ".yml", ".csv", ".log", ".ini", ".sh", ".bat", ".xml", ".sql"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}


def human_size(size: int) -> str:
    amount = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if amount < 1024 or unit == "TB":
            return f"{amount:.0f} {unit}" if unit == "B" else f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} TB"


def folder_size(path: Path, budget: int = 2000) -> tuple[int, int]:
    """Return a quick, bounded estimate so large folders never stall the UI."""
    total = count = 0
    try:
        for root, dirs, files in os.walk(path, followlinks=False):
            dirs[:] = [name for name in dirs if not (Path(root) / name).is_symlink()]
            for name in dirs + files:
                count += 1
                item = Path(root) / name
                try:
                    if item.is_file() and not item.is_symlink():
                        total += item.stat().st_size
                except OSError:
                    pass
                if count >= budget:
                    return total, count
    except OSError:
        pass
    return total, count


class SunnyApp:
    def __init__(self, root: tk.Tk, start_path: Path | None = None):
        self.root = root
        self.root.title(f"Sunny — Explorador de arquivos  ·  {APP_VERSION}")
        self.root.geometry("1320x820")
        self.root.minsize(980, 650)
        self.root.configure(bg=PALETTE["bg"])
        self.current = (start_path or HOME).expanduser().resolve()
        if not self.current.is_dir():
            self.current = HOME
        self.history = [self.current]
        self.history_index = 0
        self.show_hidden = tk.BooleanVar(value=False)
        self.search_var = tk.StringVar()
        self.path_var = tk.StringVar()
        self.status_var = tk.StringVar()
        self.clipboard_path: Path | None = None
        self.clipboard_mode = "copy"
        self._preview_image = None
        self._configure_style()
        self._build()
        self._bind_keys()
        self.search_var.trace_add("write", lambda *_: self.refresh())
        self.navigate(self.current, add_history=False)

    def _configure_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Sunny.Treeview", background=PALETTE["surface"], fieldbackground=PALETTE["surface"], foreground=PALETTE["ink"], rowheight=38, borderwidth=0, font=("TkDefaultFont", 10))
        style.configure("Sunny.Treeview.Heading", background=PALETTE["surface"], foreground=PALETTE["muted"], relief="flat", font=("TkDefaultFont", 9, "bold"), padding=(8, 12))
        style.map("Sunny.Treeview", background=[("selected", "#edf4e9")], foreground=[("selected", PALETTE["ink"])])
        style.configure("Sunny.Vertical.TScrollbar", background=PALETTE["surface"], troughcolor=PALETTE["bg"], bordercolor=PALETTE["bg"], arrowcolor=PALETTE["muted"])

    def _build(self):
        header = tk.Frame(self.root, bg=PALETTE["surface"], height=76, highlightbackground=PALETTE["line"], highlightthickness=1)
        header.pack(fill="x")
        header.pack_propagate(False)
        brand = tk.Frame(header, bg=PALETTE["surface"])
        brand.pack(side="left", padx=(24, 30))
        self.logo = tk.Canvas(brand, width=42, height=42, bg=PALETTE["surface"], highlightthickness=0)
        self.logo.pack(side="left", padx=(0, 11))
        self._draw_sun(self.logo, 21, 21, 14)
        word = tk.Frame(brand, bg=PALETTE["surface"]); word.pack(side="left")
        tk.Label(word, text="sunny", bg=PALETTE["surface"], fg=PALETTE["ink"], font=("TkDefaultFont", 19, "bold")).pack(anchor="w")
        tk.Label(word, text="FILE EXPLORER", bg=PALETTE["surface"], fg=PALETTE["leaf"], font=("TkDefaultFont", 8, "bold")).pack(anchor="w")

        self._button(header, "←", self.go_back, width=3).pack(side="left", padx=(0, 5))
        self._button(header, "→", self.go_forward, width=3).pack(side="left", padx=5)
        self._button(header, "↑", self.go_up, width=3).pack(side="left", padx=5)
        self._button(header, "↻", self.refresh, width=3).pack(side="left", padx=(5, 12))
        self.path_entry = tk.Entry(header, textvariable=self.path_var, bg=PALETTE["bg"], fg=PALETTE["ink"], insertbackground=PALETTE["ink"], relief="flat", font=("TkDefaultFont", 10), highlightthickness=1, highlightbackground=PALETTE["line"], highlightcolor=PALETTE["leaf"])
        self.path_entry.pack(side="left", fill="x", expand=True, ipady=9, padx=4)
        self.path_entry.bind("<Return>", self._go_to_path)
        self._button(header, "Abrir pasta", self.choose_folder, accent=True).pack(side="left", padx=(10, 22))

        body = tk.Frame(self.root, bg=PALETTE["bg"]); body.pack(fill="both", expand=True, padx=16, pady=(14, 10))
        self.sidebar = tk.Frame(body, bg=PALETTE["surface"], width=205, highlightbackground=PALETTE["line"], highlightthickness=1)
        self.sidebar.pack(side="left", fill="y", padx=(0, 12)); self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="SEUS LUGARES", bg=PALETTE["surface"], fg=PALETTE["muted"], font=("TkDefaultFont", 8, "bold")).pack(anchor="w", padx=18, pady=(20, 10))
        places = [("⌂", "Início", HOME), ("▣", "Área de trabalho", HOME / "Desktop"), ("↓", "Downloads", HOME / "Downloads"), ("▧", "Documentos", HOME / "Documents"), ("▧", "Imagens", HOME / "Pictures"), ("◉", "Disco do sistema", Path(HOME.anchor or "/"))]
        self.place_buttons = []
        for icon, label, path in places:
            if path.exists():
                btn = tk.Button(self.sidebar, text=f"{icon}   {label}", command=lambda p=path: self.navigate(p), anchor="w", bg=PALETTE["surface"], fg=PALETTE["ink"], activebackground=PALETTE["leaf_soft"], activeforeground=PALETTE["leaf"], relief="flat", bd=0, padx=18, pady=9, font=("TkDefaultFont", 10), cursor="hand2")
                btn.pack(fill="x", padx=7, pady=1); self.place_buttons.append((btn, path))
        tk.Frame(self.sidebar, bg=PALETTE["line"], height=1).pack(fill="x", padx=17, pady=17)
        tk.Label(self.sidebar, text="ATALHOS", bg=PALETTE["surface"], fg=PALETTE["muted"], font=("TkDefaultFont", 8, "bold")).pack(anchor="w", padx=18, pady=(0, 8))
        self.hidden_check = tk.Checkbutton(self.sidebar, text="Mostrar ocultos", variable=self.show_hidden, command=self.refresh, bg=PALETTE["surface"], fg=PALETTE["muted"], activebackground=PALETTE["surface"], selectcolor=PALETTE["surface"], font=("TkDefaultFont", 9), cursor="hand2")
        self.hidden_check.pack(anchor="w", padx=14, pady=4)
        self._button(self.sidebar, "＋  Nova pasta", self.new_folder, fill=True).pack(fill="x", padx=12, pady=(12, 5))
        self._button(self.sidebar, "＋  Novo arquivo", self.new_file, fill=True).pack(fill="x", padx=12, pady=5)
        tk.Label(self.sidebar, text="Sunny mantém seus arquivos\nno seu próprio dispositivo.", bg=PALETTE["surface"], fg=PALETTE["muted"], font=("TkDefaultFont", 8), justify="left").pack(side="bottom", anchor="w", padx=18, pady=18)

        content = tk.Frame(body, bg=PALETTE["bg"]); content.pack(side="left", fill="both", expand=True)
        toolbar = tk.Frame(content, bg=PALETTE["bg"]); toolbar.pack(fill="x", pady=(0, 10))
        self.breadcrumbs = tk.Frame(toolbar, bg=PALETTE["bg"]); self.breadcrumbs.pack(side="left", fill="x", expand=True)
        search_box = tk.Frame(toolbar, bg=PALETTE["surface"], highlightbackground=PALETTE["line"], highlightthickness=1)
        search_box.pack(side="right")
        tk.Label(search_box, text="⌕", bg=PALETTE["surface"], fg=PALETTE["muted"], font=("TkDefaultFont", 15)).pack(side="left", padx=(10, 4))
        self.search_entry = tk.Entry(search_box, textvariable=self.search_var, width=22, bg=PALETTE["surface"], fg=PALETTE["ink"], insertbackground=PALETTE["ink"], relief="flat", font=("TkDefaultFont", 9))
        self.search_entry.pack(side="left", ipady=8, padx=(0, 8)); self.search_entry.insert(0, "")

        split = tk.PanedWindow(content, orient="horizontal", bg=PALETTE["bg"], sashwidth=5, sashrelief="flat", bd=0, opaqueresize=True)
        split.pack(fill="both", expand=True)
        table_card = tk.Frame(split, bg=PALETTE["surface"], highlightbackground=PALETTE["line"], highlightthickness=1)
        self.tree = ttk.Treeview(table_card, columns=("kind", "size", "modified"), show="tree headings", style="Sunny.Treeview", selectmode="browse")
        self.tree.heading("#0", text="NOME", anchor="w"); self.tree.heading("kind", text="TIPO", anchor="w"); self.tree.heading("size", text="TAMANHO", anchor="e"); self.tree.heading("modified", text="MODIFICADO", anchor="w")
        self.tree.column("#0", width=250, minwidth=140, stretch=True); self.tree.column("kind", width=100, minwidth=75); self.tree.column("size", width=85, minwidth=70, anchor="e"); self.tree.column("modified", width=145, minwidth=115)
        self.tree.tag_configure("folder", foreground=PALETTE["leaf"]); self.tree.tag_configure("file", foreground=PALETTE["ink"]); self.tree.tag_configure("hidden", foreground="#a9aaa1")
        scroll = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview, style="Sunny.Vertical.TScrollbar"); self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6); scroll.pack(side="right", fill="y", pady=6, padx=(0, 4))
        split.add(table_card, minsize=430, width=660)

        self.inspector = tk.Frame(split, bg=PALETTE["surface"], width=260, highlightbackground=PALETTE["line"], highlightthickness=1)
        self.inspector.pack_propagate(False); split.add(self.inspector, minsize=220, width=260)
        self._empty_inspector()
        self.tree.bind("<Double-1>", self._open_selected); self.tree.bind("<<TreeviewSelect>>", self._selection_changed); self.tree.bind("<Button-3>", self._context_menu)

        footer = tk.Frame(self.root, bg=PALETTE["surface"], height=34, highlightbackground=PALETTE["line"], highlightthickness=1); footer.pack(fill="x", side="bottom"); footer.pack_propagate(False)
        tk.Label(footer, textvariable=self.status_var, bg=PALETTE["surface"], fg=PALETTE["muted"], font=("TkDefaultFont", 8)).pack(side="left", padx=23)
        tk.Label(footer, text="☀  Seus arquivos, no seu ritmo.", bg=PALETTE["surface"], fg=PALETTE["leaf"], font=("TkDefaultFont", 8)).pack(side="right", padx=23)

    def _draw_sun(self, canvas, cx, cy, radius):
        canvas.create_oval(cx-radius, cy-radius, cx+radius, cy+radius, fill=PALETTE["sun"], outline="")
        for angle in range(0, 360, 45):
            import math
            a=math.radians(angle); x1=cx+math.cos(a)*(radius+4); y1=cy+math.sin(a)*(radius+4)
            x2=cx+math.cos(a)*(radius+8); y2=cy+math.sin(a)*(radius+8)
            canvas.create_line(x1,y1,x2,y2,fill=PALETTE["sun_dark"],width=2,capstyle="round")

    def _button(self, parent, text, command, accent=False, width=None, fill=False):
        bg = PALETTE["sun"] if accent else (PALETTE["surface_soft"] if fill else PALETTE["surface"])
        fg = PALETTE["ink"] if accent else PALETTE["leaf"]
        return tk.Button(parent, text=text, command=command, bg=bg, fg=fg, activebackground="#f8cb6a" if accent else PALETTE["leaf_soft"], activeforeground=fg, relief="flat", bd=0, padx=13, pady=8, font=("TkDefaultFont", 9, "bold" if accent else "normal"), cursor="hand2", width=width)

    def _bind_keys(self):
        self.root.bind("<Control-l>", lambda e: (self.path_entry.focus_set(), self.path_entry.select_range(0, "end")))
        self.root.bind("<Control-f>", lambda e: self.search_entry.focus_set())
        self.root.bind("<Alt-Left>", lambda e: self.go_back()); self.root.bind("<Alt-Right>", lambda e: self.go_forward())
        self.root.bind("<BackSpace>", lambda e: self.go_up() if e.widget not in (self.path_entry, self.search_entry) else None)
        self.root.bind("<F2>", lambda e: self.rename_selected()); self.root.bind("<Delete>", lambda e: self.delete_selected())
        self.root.bind("<Control-c>", lambda e: self.copy_selected()); self.root.bind("<Control-x>", lambda e: self.cut_selected()); self.root.bind("<Control-v>", lambda e: self.paste_item())
        self.root.bind("<Control-n>", lambda e: self.new_folder())

    def _go_to_path(self, _event=None):
        path = Path(self.path_var.get()).expanduser()
        if path.is_dir(): self.navigate(path)
        else: messagebox.showerror("Pasta não encontrada", "Confira o caminho e tente novamente.", parent=self.root)

    def navigate(self, path: Path, add_history=True):
        try: target = path.expanduser().resolve(strict=True)
        except (OSError, RuntimeError):
            messagebox.showerror("Não foi possível abrir", "Esta pasta não está disponível.", parent=self.root); return
        if not target.is_dir():
            self.open_item(target); return
        self.current = target
        if add_history:
            self.history = self.history[:self.history_index+1] + [target]; self.history_index += 1
        self.path_var.set(str(target)); self.search_var.set(""); self._draw_breadcrumbs(); self.refresh()

    def _draw_breadcrumbs(self):
        for child in self.breadcrumbs.winfo_children(): child.destroy()
        parts = self.current.parts
        path = Path(parts[0])
        for i, part in enumerate(parts):
            if i: path = path / part
            btn = tk.Button(self.breadcrumbs, text=(part or "/") + ("   ›" if i < len(parts)-1 else ""), command=lambda p=path: self.navigate(p), bg=PALETTE["bg"], fg=PALETTE["leaf"] if i < len(parts)-1 else PALETTE["ink"], relief="flat", bd=0, padx=4, pady=7, font=("TkDefaultFont", 9, "bold" if i==len(parts)-1 else "normal"), cursor="hand2")
            btn.pack(side="left")

    def refresh(self):
        if not hasattr(self, "tree"): return
        self.tree.delete(*self.tree.get_children())
        query = self.search_var.get().strip().casefold()
        try: entries = list(self.current.iterdir())
        except OSError as exc:
            self.status_var.set(f"Não foi possível ler a pasta: {exc}"); return
        visible = [p for p in entries if (self.show_hidden.get() or not p.name.startswith(".")) and (not query or query in p.name.casefold())]
        visible.sort(key=lambda p: (not p.is_dir(), p.name.casefold()))
        for path in visible:
            try:
                stat = path.stat(); is_dir = path.is_dir()
                kind = "Pasta" if is_dir else (path.suffix[1:].upper() or "Arquivo")
                size = "—" if is_dir else human_size(stat.st_size)
                modified = datetime.fromtimestamp(stat.st_mtime).strftime("%d %b %Y  %H:%M")
                icon = "▰" if is_dir else self._file_icon(path)
                tag = "hidden" if path.name.startswith(".") else ("folder" if is_dir else "file")
                self.tree.insert("", "end", iid=str(path), text=f"{icon}  {path.name}", values=(kind, size, modified), tags=(tag,))
            except (OSError, ValueError): continue
        count = len(visible); label = f"{count} item" if count == 1 else f"{count} itens"
        if query: label += f"  ·  filtro: {query}"
        self.status_var.set(f"{label}  ·  {self.current}")

    def _file_icon(self, path: Path) -> str:
        ext = path.suffix.lower()
        if ext in IMAGE_SUFFIXES: return "▧"
        if ext in TEXT_SUFFIXES: return "≡"
        if ext in {".zip", ".tar", ".gz", ".7z", ".rar"}: return "▤"
        if ext in {".mp3", ".wav", ".ogg", ".flac"}: return "♫"
        if ext in {".mp4", ".mov", ".mkv", ".webm"}: return "▷"
        if ext in {".pdf", ".doc", ".docx", ".odt"}: return "▧"
        return "•"

    def _selected_path(self) -> Path | None:
        selected = self.tree.selection()
        return Path(selected[0]) if selected else None

    def _selection_changed(self, _event=None):
        path = self._selected_path()
        if path: self._show_details(path)

    def _empty_inspector(self):
        for child in self.inspector.winfo_children(): child.destroy()
        tk.Label(self.inspector, text="✳", bg=PALETTE["surface"], fg=PALETTE["sun"], font=("TkDefaultFont", 42)).pack(pady=(70, 8))
        tk.Label(self.inspector, text="Detalhes ao sol", bg=PALETTE["surface"], fg=PALETTE["ink"], font=("TkDefaultFont", 12, "bold")).pack()
        tk.Label(self.inspector, text="Selecione um item para ver\nmais informações e prévia.", bg=PALETTE["surface"], fg=PALETTE["muted"], font=("TkDefaultFont", 9), justify="center").pack(pady=7)

    def _show_details(self, path: Path):
        for child in self.inspector.winfo_children(): child.destroy()
        self._preview_image = None
        tk.Label(self.inspector, text="PRÉ-VISUALIZAÇÃO", bg=PALETTE["surface"], fg=PALETTE["muted"], font=("TkDefaultFont", 8, "bold")).pack(anchor="w", padx=17, pady=(19, 12))
        preview = tk.Frame(self.inspector, bg=PALETTE["surface_soft"], height=155, highlightbackground=PALETTE["line"], highlightthickness=1)
        preview.pack(fill="x", padx=14); preview.pack_propagate(False)
        is_dir = path.is_dir()
        if is_dir:
            tk.Label(preview, text="▰", bg=PALETTE["surface_soft"], fg=PALETTE["sun_dark"], font=("TkDefaultFont", 54)).pack(expand=True)
        elif path.suffix.lower() in IMAGE_SUFFIXES:
            try:
                from PIL import Image, ImageTk
                image = Image.open(path); image.thumbnail((225, 140)); self._preview_image = ImageTk.PhotoImage(image)
                tk.Label(preview, image=self._preview_image, bg=PALETTE["surface_soft"]).pack(expand=True)
            except Exception:
                tk.Label(preview, text="▧", bg=PALETTE["surface_soft"], fg=PALETTE["leaf"], font=("TkDefaultFont", 46)).pack(expand=True)
        else:
            tk.Label(preview, text=self._file_icon(path), bg=PALETTE["surface_soft"], fg=PALETTE["leaf"], font=("TkDefaultFont", 44)).pack(expand=True)
        tk.Label(self.inspector, text=path.name, bg=PALETTE["surface"], fg=PALETTE["ink"], font=("TkDefaultFont", 11, "bold"), wraplength=225, justify="left").pack(anchor="w", padx=17, pady=(14, 4))
        tk.Label(self.inspector, text=str(path.parent), bg=PALETTE["surface"], fg=PALETTE["muted"], font=("TkDefaultFont", 8), wraplength=225, justify="left").pack(anchor="w", padx=17)
        tk.Frame(self.inspector, bg=PALETTE["line"], height=1).pack(fill="x", padx=17, pady=15)
        try:
            stat=path.stat(); info=[("Tipo", "Pasta" if is_dir else (mimetypes.guess_type(path.name)[0] or path.suffix.upper().lstrip(".") or "Arquivo")), ("Tamanho", "Calculando…" if is_dir else human_size(stat.st_size)), ("Modificado", datetime.fromtimestamp(stat.st_mtime).strftime("%d/%m/%Y às %H:%M"))]
            if is_dir:
                total, count=folder_size(path); info[1]=(f"Conteúdo ({count} itens)",human_size(total))
            for key,value in info:
                row=tk.Frame(self.inspector,bg=PALETTE["surface"]);row.pack(fill="x",padx=17,pady=4)
                tk.Label(row,text=key,bg=PALETTE["surface"],fg=PALETTE["muted"],font=("TkDefaultFont",8)).pack(side="left")
                tk.Label(row,text=value,bg=PALETTE["surface"],fg=PALETTE["ink"],font=("TkDefaultFont",8),wraplength=135,justify="right").pack(side="right")
            if not is_dir and path.suffix.lower() in TEXT_SUFFIXES:
                self._text_preview(path)
        except OSError: pass
        self._button(self.inspector, "Abrir", lambda: self.open_item(path), accent=True).pack(fill="x", padx=16, pady=(16, 5))
        self._button(self.inspector, "Renomear", self.rename_selected, fill=True).pack(fill="x", padx=16, pady=4)

    def _text_preview(self, path: Path):
        try:
            text=path.read_bytes()[:12000].decode("utf-8",errors="replace")
            box=tk.Text(self.inspector,height=6,wrap="word",bg=PALETTE["bg"],fg=PALETTE["ink"],relief="flat",font=("TkFixedFont",8),padx=8,pady=8)
            box.pack(fill="x",padx=15,pady=(13,2));box.insert("1.0",text);box.configure(state="disabled")
        except OSError: pass

    def open_item(self, path: Path):
        if path.is_dir(): self.navigate(path); return
        try:
            if sys.platform == "win32": os.startfile(str(path))
            elif sys.platform == "darwin": subprocess.Popen(["open", str(path)])
            else: subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as exc: messagebox.showerror("Não foi possível abrir", str(exc), parent=self.root)

    def _open_selected(self, _event=None):
        path=self._selected_path()
        if path: self.open_item(path)

    def choose_folder(self):
        path=filedialog.askdirectory(title="Abrir pasta no Sunny", initialdir=self.current, parent=self.root)
        if path: self.navigate(Path(path))

    def go_back(self):
        if self.history_index > 0: self.history_index-=1; self.navigate(self.history[self.history_index],add_history=False)
    def go_forward(self):
        if self.history_index < len(self.history)-1: self.history_index+=1; self.navigate(self.history[self.history_index],add_history=False)
    def go_up(self):
        if self.current.parent != self.current: self.navigate(self.current.parent)

    def new_folder(self):
        name=simpledialog.askstring("Nova pasta", "Nome da pasta:", parent=self.root)
        if not name: return
        target=self.current/name.strip()
        try: target.mkdir(); self.refresh()
        except (OSError,ValueError) as exc: messagebox.showerror("Não foi possível criar a pasta",str(exc),parent=self.root)

    def new_file(self):
        name=simpledialog.askstring("Novo arquivo", "Nome do arquivo:", parent=self.root)
        if not name: return
        target=self.current/name.strip()
        try:
            with target.open("x",encoding="utf-8") as file: file.write("")
            self.refresh()
        except (OSError,ValueError) as exc: messagebox.showerror("Não foi possível criar o arquivo",str(exc),parent=self.root)

    def rename_selected(self):
        path=self._selected_path()
        if not path: return
        name=simpledialog.askstring("Renomear", "Novo nome:", initialvalue=path.name, parent=self.root)
        if not name or name==path.name: return
        try: path.rename(path.with_name(name)); self.refresh()
        except OSError as exc: messagebox.showerror("Não foi possível renomear",str(exc),parent=self.root)

    def delete_selected(self):
        path=self._selected_path()
        if not path: return
        if not messagebox.askyesno("Mover para a lixeira?", f"O Sunny vai mover este item para a lixeira do sistema:\n\n{path.name}", parent=self.root): return
        try:
            from send2trash import send2trash
            send2trash(str(path))
        except ImportError:
            messagebox.showinfo("Lixeira indisponível", "Instale a dependência send2trash para mover itens para a lixeira com segurança.", parent=self.root); return
        except Exception as exc: messagebox.showerror("Não foi possível mover para a lixeira",str(exc),parent=self.root); return
        self.refresh(); self._empty_inspector()

    def copy_selected(self):
        path=self._selected_path()
        if path: self.clipboard_path=path; self.clipboard_mode="copy"; self.status_var.set(f"Copiando: {path.name}  ·  navegue até o destino e pressione Ctrl+V")
    def cut_selected(self):
        path=self._selected_path()
        if path: self.clipboard_path=path; self.clipboard_mode="cut"; self.status_var.set(f"Movendo: {path.name}  ·  navegue até o destino e pressione Ctrl+V")
    def paste_item(self):
        src=self.clipboard_path
        if not src or not src.exists(): return
        dst=self.current/src.name
        if src.resolve()==dst.resolve(): messagebox.showinfo("Mesmo local", "O item já está nesta pasta.", parent=self.root); return
        if dst.exists(): messagebox.showerror("Destino já existe", f"Já existe um item chamado {dst.name} nesta pasta.", parent=self.root); return
        try:
            if self.clipboard_mode=="cut": shutil.move(str(src),str(dst)); self.clipboard_path=None
            elif src.is_dir(): shutil.copytree(src,dst)
            else: shutil.copy2(src,dst)
            self.refresh()
        except OSError as exc: messagebox.showerror("Não foi possível concluir",str(exc),parent=self.root)

    def _context_menu(self, event):
        row=self.tree.identify_row(event.y)
        if row: self.tree.selection_set(row)
        path=self._selected_path()
        menu=tk.Menu(self.root,tearoff=False,bg=PALETTE["surface"],fg=PALETTE["ink"])
        if path:
            menu.add_command(label="Abrir",command=lambda:self.open_item(path));menu.add_command(label="Renomear",command=self.rename_selected)
            menu.add_separator();menu.add_command(label="Copiar",command=self.copy_selected);menu.add_command(label="Recortar",command=self.cut_selected)
            menu.add_command(label="Mover para a lixeira…",command=self.delete_selected)
        else: menu.add_command(label="Nova pasta",command=self.new_folder)
        menu.add_separator();menu.add_command(label="Colar",command=self.paste_item);menu.add_command(label="Atualizar",command=self.refresh)
        menu.tk_popup(event.x_root,event.y_root)


def main():
    start=Path(sys.argv[1]).expanduser() if len(sys.argv)>1 else None
    root=tk.Tk();SunnyApp(root,start);root.mainloop()


if __name__ == "__main__": main()
