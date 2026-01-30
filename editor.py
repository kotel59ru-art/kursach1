import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os

# Файл для хранения списка недавних документов
RECENT_FILES_DB = "recent_files.json"

class RecentFileManager:
    def __init__(self, limit=5):
        self.limit = limit
        self.files = self.load_data()

    def load_data(self):
        """Загрузка списка из файла"""
        if os.path.exists(RECENT_FILES_DB):
            try:
                with open(RECENT_FILES_DB, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_data(self):
        """Сохранение списка в файл"""
        try:
            with open(RECENT_FILES_DB, "w", encoding="utf-8") as f:
                json.dump(self.files, f)
        except Exception as e:
            print(f"Ошибка сохранения истории: {e}")

    def add(self, file_path):
        """Добавление файла в начало списка"""
        if file_path in self.files:
            self.files.remove(file_path)
        
        self.files.insert(0, file_path)
        self.files = self.files[:self.limit]
        self.save_data()

class DocumentTab(tk.Frame):
    def __init__(self, master, file_path=None):
        super().__init__(master)
        self.master_notebook = master
        self.file_path = file_path
        self.is_modified = False
        
        # Текстовое поле
        self.text_area = tk.Text(self, wrap="word", undo=True)
        self.text_area.pack(expand=True, fill="both", side="left")
        
        # Скроллбар
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.text_area.yview)
        scroll.pack(side="right", fill="y")
        self.text_area.config(yscrollcommand=scroll.set)

        # Отслеживание изменений
        self.text_area.bind("<<Modified>>", self._on_modified)

        if file_path:
            self.load_content()

    def _on_modified(self, event=None):
        """Обработчик изменения текста"""
        if self.text_area.edit_modified():
            if not self.is_modified:
                self.is_modified = True
                self.update_title()
            self.text_area.edit_modified(False)

    @property
    def short_name(self):
        """Короткое имя файла для вкладки"""
        if self.file_path:
            return os.path.basename(self.file_path)
        return "Без имени"

    def update_title(self):
        """Обновление заголовка вкладки"""
        title = self.short_name
        if self.is_modified:
            title += "*"
        try:
            index = self.master_notebook.index(self)
            self.master_notebook.tab(index, text=title)
        except tk.TclError:
            pass

    def load_content(self):
        """Загрузка текста из файла"""
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                content = f.read()
                self.text_area.delete(1.0, tk.END)
                self.text_area.insert(1.0, content)
            self.is_modified = False
            self.text_area.edit_modified(False)
            self.update_title()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось открыть файл:\n{e}")

    def get_content(self):
        return self.text_area.get(1.0, "end-1c")

class TextEditorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторная №1 - Python Text Editor")
        self.geometry("800x600")

        self.recent_manager = RecentFileManager()

        # Управление вкладками
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(expand=True, fill="both")
        
        self.create_menu()
        
        # Создаем первую пустую вкладку
        self.new_doc()

        self.protocol("WM_DELETE_WINDOW", self.on_exit)

    def create_menu(self):
        menubar = tk.Menu(self)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New", command=self.new_doc)
        file_menu.add_command(label="Open...", command=self.open_doc_dialog)
        file_menu.add_command(label="Save", command=self.save_doc)
        file_menu.add_command(label="Save As...", command=self.save_doc_as)
        file_menu.add_command(label="Close Tab", command=self.close_active_doc)
        
        file_menu.add_separator()
        
        self.recent_menu = tk.Menu(file_menu, tearoff=0)
        self.update_recent_menu()
        file_menu.add_cascade(label="Recent Files", menu=self.recent_menu)
        
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_exit)
        
        menubar.add_cascade(label="File", menu=file_menu)
        self.config(menu=menubar)

    def update_recent_menu(self):
        self.recent_menu.delete(0, tk.END)
        files = self.recent_manager.files
        if not files:
            self.recent_menu.add_command(label="(Empty)", state="disabled")
        else:
            for file_path in files:
                self.recent_menu.add_command(
                    label=os.path.basename(file_path),
                    command=lambda p=file_path: self.open_doc(p)
                )

    def new_doc(self):
        tab = DocumentTab(self.notebook)
        self.notebook.add(tab, text="Без имени")
        self.notebook.select(tab)

    def open_doc_dialog(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        if file_path:
            self.open_doc(file_path)

    def open_doc(self, file_path):
        for tab_id in self.notebook.tabs():
            tab = self.notebook.nametowidget(tab_id)
            if tab.file_path == file_path:
                self.notebook.select(tab)
                return

        new_tab = DocumentTab(self.notebook, file_path)
        self.notebook.add(new_tab, text=os.path.basename(file_path))
        self.notebook.select(new_tab)
        
        self.recent_manager.add(file_path)
        self.update_recent_menu()

    def get_active_tab(self):
        if not self.notebook.tabs():
            return None
        tab_widget_name = self.notebook.select()
        return self.notebook.nametowidget(tab_widget_name)

    def save_doc(self):
        tab = self.get_active_tab()
        if not tab: return False

        if tab.file_path:
            try:
                with open(tab.file_path, "w", encoding="utf-8") as f:
                    f.write(tab.get_content())
                tab.is_modified = False
                tab.update_title()
                
                self.recent_manager.add(tab.file_path) 
                self.update_recent_menu()
                return True
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка сохранения: {e}")
                return False
        else:
            return self.save_doc_as()

    def save_doc_as(self):
        tab = self.get_active_tab()
        if not tab: return False

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        
        if file_path:
            tab.file_path = file_path
            tab.update_title()
            return self.save_doc()
        return False

    def close_active_doc(self):
        tab = self.get_active_tab()
        if not tab: return

        if tab.is_modified:
            response = messagebox.askyesnocancel(
                "Сохранение", 
                f"Файл '{tab.short_name}' изменен. Сохранить изменения?"
            )
            
            if response is True:
                if not self.save_doc():
                    return
            elif response is False:
                pass 
            else:
                return

        self.notebook.forget(tab)
        tab.destroy()

    def on_exit(self):
        while self.notebook.tabs():
            self.notebook.select(0)
            self.close_active_doc()
            
            if self.notebook.tabs() and self.get_active_tab().is_modified:
                 return

        self.destroy()

if __name__ == "__main__":
    app = TextEditorApp()
    app.mainloop()
