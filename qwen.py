import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import os
import re
import shutil
import zipfile
import urllib.request
from urllib.error import URLError

class AltaPPCalculator:
    def __init__(self, root):
        self.root = root
        self.root.title("ALTA PP Calculator")
        self.root.geometry("1100x850")
        
        self.encodings = ['utf-8', 'utf-8-sig', 'cp1251', 'cp866', 'latin1']
        self.db_url = 'https://drive.google.com/uc?export=download&id=1z7XMeIXgCcbODcSNhrlzTJVypxPXaNTF'
        
        self.current_player = None
        self.current_player_pp = 0
        self.current_player_rank = 0
        
        self.selected_levels = set()
        self.levels_data = {}
        
        # Режимы: 'real' - работа с реальным игроком, 'virtual' - виртуальный игрок
        self.mode = 'real'
        self.virtual_levels = set()  # уровни виртуального игрока
        self.custom_levels = []  # кастомные уровни (name, pp)
        
        # Сортировка
        self.players_sort_by = 'name'  # 'name' или 'pp'
        self.levels_sort_by = 'name'
        
        # Кэш данных
        self.all_players_cache = []
        self.all_levels_cache = []
        
        self.setup_ui()
        self.check_database()
        
    def setup_ui(self):
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(1, weight=1)
        
        # Верхняя панель
        top_frame = tk.Frame(self.root)
        top_frame.grid(row=0, column=0, columnspan=2, sticky='ew', padx=5, pady=5)
        
        self.download_btn = tk.Button(top_frame, text="Скачать БД", command=self.download_database)
        self.download_btn.pack(side='left', padx=5)
        
        self.refresh_btn = tk.Button(top_frame, text="Обновить", command=self.refresh_lists)
        self.refresh_btn.pack(side='left', padx=5)
        
        # Переключатель режимов
        self.mode_var = tk.StringVar(value='real')
        self.real_radio = tk.Radiobutton(top_frame, text="Реальный игрок", variable=self.mode_var, 
                                          value='real', command=self.switch_mode)
        self.real_radio.pack(side='left', padx=10)
        self.virtual_radio = tk.Radiobutton(top_frame, text="Виртуальный игрок (с нуля)", variable=self.mode_var, 
                                             value='virtual', command=self.switch_mode)
        self.virtual_radio.pack(side='left', padx=5)
        
        self.status_label = tk.Label(top_frame, text="Статус: Готово")
        self.status_label.pack(side='left', padx=10)
        
        # ===== ЛЕВАЯ ПАНЕЛЬ - ИГРОКИ =====
        left_frame = tk.LabelFrame(self.root, text="Игроки")
        left_frame.grid(row=1, column=0, sticky='nsew', padx=5, pady=5)
        left_frame.grid_rowconfigure(3, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)
        
        # Поиск игроков
        search_frame = tk.Frame(left_frame)
        search_frame.grid(row=0, column=0, sticky='ew', padx=5, pady=2)
        tk.Label(search_frame, text="🔍").pack(side='left')
        self.player_search_var = tk.StringVar()
        self.player_search_var.trace('w', self.filter_players)
        self.player_search_entry = tk.Entry(search_frame, textvariable=self.player_search_var)
        self.player_search_entry.pack(side='left', fill='x', expand=True, padx=2)
        
        # Сортировка игроков
        sort_frame = tk.Frame(left_frame)
        sort_frame.grid(row=1, column=0, sticky='ew', padx=5, pady=2)
        tk.Label(sort_frame, text="Сорт:").pack(side='left')
        self.players_sort_var = tk.StringVar(value='Имя')
        players_sort_menu = tk.OptionMenu(sort_frame, self.players_sort_var, 'Имя', 'PP ↓', 'PP ↑', 
                                           command=self.change_players_sort)
        players_sort_menu.pack(side='left', padx=2)
        
        # Счетчик
        self.players_count_label = tk.Label(left_frame, text="Игроков: 0")
        self.players_count_label.grid(row=2, column=0, sticky='ew', padx=5, pady=2)
        
        # Список игроков
        self.player_listbox = tk.Listbox(left_frame, width=30, font=('Arial', 10))
        self.player_listbox.grid(row=3, column=0, sticky='nsew', padx=5, pady=5)
        self.player_listbox.bind('<<ListboxSelect>>', self.on_player_select)
        
        player_scrollbar = tk.Scrollbar(left_frame, orient='vertical', command=self.player_listbox.yview)
        player_scrollbar.grid(row=3, column=1, sticky='ns')
        self.player_listbox.config(yscrollcommand=player_scrollbar.set)
        
        # ===== ПРАВАЯ ПАНЕЛЬ =====
        right_frame = tk.Frame(self.root)
        right_frame.grid(row=1, column=1, sticky='nsew', padx=5, pady=5)
        right_frame.grid_rowconfigure(5, weight=1)
        right_frame.grid_columnconfigure(0, weight=1)
        
        # Информация об игроке / виртуальном
        self.info_frame = tk.LabelFrame(right_frame, text="Информация")
        self.info_frame.grid(row=0, column=0, sticky='ew', padx=5, pady=5)
        
        self.player_info_text = scrolledtext.ScrolledText(self.info_frame, height=6, width=50, font=('Arial', 9))
        self.player_info_text.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Панель виртуального игрока (добавление кастомных уровней)
        self.virtual_panel = tk.LabelFrame(right_frame, text="Добавить кастомный уровень")
        self.virtual_panel.grid(row=1, column=0, sticky='ew', padx=5, pady=5)
        
        vp_inner = tk.Frame(self.virtual_panel)
        vp_inner.pack(fill='x', padx=5, pady=5)
        
        tk.Label(vp_inner, text="Название:").pack(side='left')
        self.custom_name_entry = tk.Entry(vp_inner, width=25)
        self.custom_name_entry.pack(side='left', padx=2)
        
        tk.Label(vp_inner, text="PP:").pack(side='left')
        self.custom_pp_entry = tk.Entry(vp_inner, width=8)
        self.custom_pp_entry.pack(side='left', padx=2)
        
        self.add_custom_btn = tk.Button(vp_inner, text="+ Добавить", command=self.add_custom_level)
        self.add_custom_btn.pack(side='left', padx=5)
        
        self.clear_custom_btn = tk.Button(vp_inner, text="Очистить все", command=self.clear_custom_levels)
        self.clear_custom_btn.pack(side='left', padx=5)
        
        self.virtual_panel.grid_remove()  # скрыто по умолчанию
        
        # Список кастомных уровней виртуального игрока
        self.custom_list_frame = tk.LabelFrame(right_frame, text="Кастомные уровни виртуального игрока")
        self.custom_list_frame.grid(row=2, column=0, sticky='ew', padx=5, pady=5)
        self.custom_listbox = tk.Listbox(self.custom_list_frame, height=4, font=('Arial', 9))
        self.custom_listbox.pack(fill='x', padx=5, pady=5)
        self.custom_listbox.bind('<Double-Button-1>', self.remove_custom_level)
        tk.Label(self.custom_list_frame, text="(двойной клик для удаления)", font=('Arial', 7)).pack()
        self.custom_list_frame.grid_remove()
        
        # Пройденные уровни (только для реального)
        self.completed_frame = tk.LabelFrame(right_frame, text="Пройденные уровни")
        self.completed_frame.grid(row=3, column=0, sticky='nsew', padx=5, pady=5)
        self.completed_frame.grid_rowconfigure(0, weight=1)
        self.completed_frame.grid_columnconfigure(0, weight=1)
        
        self.completed_listbox = tk.Listbox(self.completed_frame, font=('Arial', 9))
        self.completed_listbox.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)
        
        completed_scrollbar = tk.Scrollbar(self.completed_frame, orient='vertical', command=self.completed_listbox.yview)
        completed_scrollbar.grid(row=0, column=1, sticky='ns')
        self.completed_listbox.config(yscrollcommand=completed_scrollbar.set)
        
        # Доступные уровни с поиском и сортировкой
        self.available_frame = tk.LabelFrame(right_frame, text="Уровни (отметьте галочками для расчета)")
        self.available_frame.grid(row=4, column=0, sticky='nsew', padx=5, pady=5)
        self.available_frame.grid_rowconfigure(3, weight=1)
        self.available_frame.grid_columnconfigure(0, weight=1)
        
        # Поиск уровней
        lvl_search_frame = tk.Frame(self.available_frame)
        lvl_search_frame.grid(row=0, column=0, columnspan=2, sticky='ew', padx=5, pady=2)
        tk.Label(lvl_search_frame, text="🔍").pack(side='left')
        self.level_search_var = tk.StringVar()
        self.level_search_var.trace('w', self.filter_levels)
        self.level_search_entry = tk.Entry(lvl_search_frame, textvariable=self.level_search_var)
        self.level_search_entry.pack(side='left', fill='x', expand=True, padx=2)
        
        # Сортировка уровней
        lvl_sort_frame = tk.Frame(self.available_frame)
        lvl_sort_frame.grid(row=1, column=0, columnspan=2, sticky='ew', padx=5, pady=2)
        tk.Label(lvl_sort_frame, text="Сорт:").pack(side='left')
        self.levels_sort_var = tk.StringVar(value='Имя')
        levels_sort_menu = tk.OptionMenu(lvl_sort_frame, self.levels_sort_var, 'Имя', 'PP ↓', 'PP ↑',
                                          command=self.change_levels_sort)
        levels_sort_menu.pack(side='left', padx=2)
        
        # Кнопки управления отметками
        control_frame = tk.Frame(self.available_frame)
        control_frame.grid(row=2, column=0, columnspan=2, sticky='ew', padx=5, pady=2)
        
        self.select_all_btn = tk.Button(control_frame, text="Отметить все", command=self.select_all_levels)
        self.select_all_btn.pack(side='left', padx=2)
        
        self.deselect_all_btn = tk.Button(control_frame, text="Снять все", command=self.deselect_all_levels)
        self.deselect_all_btn.pack(side='left', padx=2)
        
        self.calculate_btn = tk.Button(control_frame, text="Рассчитать выбранное", command=self.calculate_selected, bg='lightgreen')
        self.calculate_btn.pack(side='left', padx=2)
        
        # Treeview для уровней
        self.available_tree = ttk.Treeview(self.available_frame, columns=('selected', 'name', 'pp'), show='headings', height=8)
        self.available_tree.heading('selected', text='✓')
        self.available_tree.heading('name', text='Уровень')
        self.available_tree.heading('pp', text='PP')
        
        self.available_tree.column('selected', width=30, anchor='center')
        self.available_tree.column('name', width=350)
        self.available_tree.column('pp', width=80, anchor='e')
        
        self.available_tree.grid(row=3, column=0, sticky='nsew', padx=5, pady=5)
        self.available_tree.bind('<ButtonRelease-1>', self.on_tree_click)
        
        available_scrollbar = tk.Scrollbar(self.available_frame, orient='vertical', command=self.available_tree.yview)
        available_scrollbar.grid(row=3, column=1, sticky='ns')
        self.available_tree.config(yscrollcommand=available_scrollbar.set)
        
        # Результаты расчета
        result_frame = tk.LabelFrame(right_frame, text="Результат расчета")
        result_frame.grid(row=5, column=0, sticky='nsew', padx=5, pady=5)
        result_frame.grid_rowconfigure(0, weight=1)
        result_frame.grid_columnconfigure(0, weight=1)
        
        self.result_text = scrolledtext.ScrolledText(result_frame, height=15, font=('Arial', 9))
        self.result_text.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)
        
    # ========== УТИЛИТЫ ==========
    
    def safe_read_file(self, filepath):
        for encoding in self.encodings:
            try:
                with open(filepath, 'r', encoding=encoding) as f:
                    return f.read()
            except (UnicodeDecodeError, UnicodeError):
                continue
        with open(filepath, 'rb') as f:
            return f.read().decode('utf-8', errors='ignore')
    
    def download_database(self):
        self.status_label.config(text="Статус: Скачивание БД...")
        self.root.update()
        
        try:
            urllib.request.urlretrieve(self.db_url, "Base_temp.zip")
            
            if os.path.exists("Base"):
                shutil.rmtree("Base")
            
            with zipfile.ZipFile("Base_temp.zip", 'r') as zip_ref:
                zip_ref.extractall("")
            
            os.remove("Base_temp.zip")
            
            self.status_label.config(text="Статус: БД скачана!")
            self.refresh_lists()
            messagebox.showinfo("Успех", "База данных успешно загружена!")
            
        except URLError as e:
            self.status_label.config(text="Статус: Ошибка сети")
            messagebox.showerror("Ошибка", f"Не удалось скачать БД: {e}")
        except Exception as e:
            self.status_label.config(text="Статус: Ошибка")
            messagebox.showerror("Ошибка", f"Ошибка при загрузке: {e}")
    
    def check_database(self):
        if not os.path.exists("Base"):
            result = messagebox.askyesno("База данных", "База данных не найдена. Скачать сейчас?")
            if result:
                self.download_database()
            else:
                messagebox.showinfo("Внимание", "Программа будет работать в ограниченном режиме")
        else:
            self.refresh_lists()
    
    def refresh_lists(self):
        # Кэш всех игроков
        self.all_players_cache = []
        if os.path.exists("Base"):
            for filename in os.listdir("Base"):
                if filename.endswith('.altapl'):
                    player_name = filename[:-7]
                    pp, _ = self.calculate_player_pp(player_name)
                    self.all_players_cache.append((player_name, pp))
        
        # Кэш всех уровней
        self.all_levels_cache = self.get_all_levels()
        
        self.filter_players()
        self.filter_levels()
        
        self.status_label.config(text=f"Статус: {len(self.all_players_cache)} игроков, {len(self.all_levels_cache)} уровней")
    
    # ========== СОРТИРОВКА И ПОИСК ИГРОКОВ ==========
    
    def change_players_sort(self, choice):
        if choice == 'Имя':
            self.players_sort_by = 'name'
        elif choice == 'PP ↓':
            self.players_sort_by = 'pp_desc'
        elif choice == 'PP ↑':
            self.players_sort_by = 'pp_asc'
        self.filter_players()
    
    def filter_players(self, *args):
        search = self.player_search_var.get().lower()
        filtered = [p for p in self.all_players_cache if search in p[0].lower()]
        
        if self.players_sort_by == 'name':
            filtered.sort(key=lambda x: x[0].lower())
        elif self.players_sort_by == 'pp_desc':
            filtered.sort(key=lambda x: x[1], reverse=True)
        elif self.players_sort_by == 'pp_asc':
            filtered.sort(key=lambda x: x[1])
        
        self.player_listbox.delete(0, tk.END)
        for name, pp in filtered:
            self.player_listbox.insert(tk.END, f"{name} [{pp} PP]")
        
        self.players_count_label.config(text=f"Найдено: {len(filtered)}")
    
    # ========== СОРТИРОВКА И ПОИСК УРОВНЕЙ ==========
    
    def change_levels_sort(self, choice):
        if choice == 'Имя':
            self.levels_sort_by = 'name'
        elif choice == 'PP ↓':
            self.levels_sort_by = 'pp_desc'
        elif choice == 'PP ↑':
            self.levels_sort_by = 'pp_asc'
        self.filter_levels()
    
    def filter_levels(self, *args):
        search = self.level_search_var.get().lower()
        
        for item in self.available_tree.get_children():
            self.available_tree.delete(item)
        
        if self.mode == 'real':
            if not self.current_player:
                return
            _, completed_levels = self.calculate_player_pp(self.current_player)
            completed_names = {level[0] for level in completed_levels}
            levels_to_show = [(n, p) for n, p in self.all_levels_cache if n not in completed_names]
        else:
            levels_to_show = list(self.all_levels_cache)
        
        # Фильтрация
        if search:
            levels_to_show = [(n, p) for n, p in levels_to_show if search in n.lower()]
        
        # Сортировка
        if self.levels_sort_by == 'name':
            levels_to_show.sort(key=lambda x: x[0].lower())
        elif self.levels_sort_by == 'pp_desc':
            levels_to_show.sort(key=lambda x: x[1], reverse=True)
        elif self.levels_sort_by == 'pp_asc':
            levels_to_show.sort(key=lambda x: x[1])
        
        self.levels_data.clear()
        for level_name, level_pp in levels_to_show:
            is_selected = (level_name, level_pp) in self.selected_levels
            mark = '☑' if is_selected else '☐'
            item_id = self.available_tree.insert('', tk.END, values=(mark, level_name, level_pp))
            self.levels_data[item_id] = (level_name, level_pp)
    
    # ========== РАСЧЕТ PP ==========
    
    def calculate_player_pp(self, player_name):
        filepath = f"Base/{player_name}.altapl"
        content = self.safe_read_file(filepath)
        lines = content.split('\n')
        
        if len(lines) < 2:
            return 0, []
        
        levels = []
        total_pp = 0
        hardest = 1
        
        for i in range(1, len(lines)):
            line = lines[i].strip()
            if not line or line == '0':
                break
            
            match = re.search(r':(\d+)', line)
            if match:
                level_pp = int(match.group(1))
                levels.append((line.split(':')[0], level_pp))
                
                contribution = level_pp * (0.85 ** (hardest - 1))
                total_pp += contribution
                hardest += 1
        
        return round(total_pp), levels
    
    def get_all_levels(self):
        levels = []
        db_path = "Base/lvldatabase.altalvl"
        
        if not os.path.exists(db_path):
            return levels
        
        content = self.safe_read_file(db_path)
        lines = content.split('\n')
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            if i % 9 == 0 and line:
                level_name = line
                
                level_pp = 0
                for j in range(i+1, min(i+9, len(lines))):
                    if lines[j].startswith('PP:'):
                        try:
                            level_pp = float(lines[j].split(':')[1].strip())
                        except:
                            pass
                        break
                
                levels.append((level_name, round(level_pp)))
            
            i += 1
        
        return levels
    
    def calculate_virtual_rank(self, virtual_pp):
        """Вычислить место виртуального игрока в общем топе"""
        higher = 0
        for name, pp in self.all_players_cache:
            if pp > virtual_pp:
                higher += 1
        return higher + 1
    
    # ========== ОБРАБОТЧИКИ СОБЫТИЙ ==========
    
    def switch_mode(self):
        self.mode = self.mode_var.get()
        self.selected_levels.clear()
        self.virtual_levels.clear()
        
        if self.mode == 'virtual':
            self.virtual_panel.grid()
            self.custom_list_frame.grid()
            self.completed_frame.grid_remove()
            self.info_frame.config(text="Виртуальный игрок (с нуля)")
            self.player_info_text.delete(1.0, tk.END)
            self.player_info_text.insert(tk.END, "Режим: виртуальный игрок\n")
            self.player_info_text.insert(tk.END, "Добавьте уровни из списка ниже или кастомные\n")
            self.player_info_text.insert(tk.END, "Потом нажмите 'Рассчитать выбранное'")
        else:
            self.virtual_panel.grid_remove()
            self.custom_list_frame.grid_remove()
            self.completed_frame.grid()
            self.info_frame.config(text="Информация об игроке")
            self.player_info_text.delete(1.0, tk.END)
            self.player_info_text.insert(tk.END, "Выберите игрока слева")
        
        self.filter_levels()
        self.result_text.delete(1.0, tk.END)
    
    def on_player_select(self, event):
        if self.mode != 'real':
            return
            
        selection = self.player_listbox.curselection()
        if not selection:
            return
        
        player_display = self.player_listbox.get(selection[0])
        # Извлечь имя (убрать " [XXX PP]")
        player_name = player_display.split(' [')[0]
        self.current_player = player_name
        self.selected_levels.clear()
        
        pp, completed_levels = self.calculate_player_pp(player_name)
        self.current_player_pp = pp
        rank = self.calculate_virtual_rank(pp)
        self.current_player_rank = rank
        
        self.player_info_text.delete(1.0, tk.END)
        self.player_info_text.insert(tk.END, f"Игрок: {player_name}\n")
        self.player_info_text.insert(tk.END, f"Текущее PP: {pp}\n")
        self.player_info_text.insert(tk.END, f"Место в топе: {rank}\n")
        self.player_info_text.insert(tk.END, f"Пройдено уровней: {len(completed_levels)}\n")
        
        self.completed_listbox.delete(0, tk.END)
        for i, (level_name, level_pp) in enumerate(completed_levels, 1):
            contribution = round(level_pp * (0.85 ** (i - 1)))
            self.completed_listbox.insert(tk.END, f"{i}. {level_name} - {level_pp} PP (+{contribution})")
        
        self.filter_levels()
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, "Отметьте уровни галочками и нажмите 'Рассчитать выбранное'")
    
    def on_tree_click(self, event):
        region = self.available_tree.identify("region", event.x, event.y)
        if region != "cell":
            return
        
        column = self.available_tree.identify_column(event.x)
        item = self.available_tree.identify_row(event.y)
        
        if not item:
            return
        
        if column == '#1':
            current_value = self.available_tree.set(item, 'selected')
            new_value = '☑' if current_value == '☐' else '☐'
            self.available_tree.set(item, 'selected', new_value)
            
            level_data = self.levels_data[item]
            if new_value == '☑':
                self.selected_levels.add(level_data)
            else:
                self.selected_levels.discard(level_data)
    
    def select_all_levels(self):
        for item in self.available_tree.get_children():
            self.available_tree.set(item, 'selected', '☑')
            self.selected_levels.add(self.levels_data[item])
    
    def deselect_all_levels(self):
        for item in self.available_tree.get_children():
            self.available_tree.set(item, 'selected', '☐')
        self.selected_levels.clear()
    
    # ========== КАСТОМНЫЕ УРОВНИ ==========
    
    def add_custom_level(self):
        name = self.custom_name_entry.get().strip()
        pp_str = self.custom_pp_entry.get().strip()
        
        if not name:
            messagebox.showwarning("Ошибка", "Введите название уровня")
            return
        
        try:
            pp = round(float(pp_str))
        except ValueError:
            messagebox.showwarning("Ошибка", "Введите корректное число PP")
            return
        
        self.custom_levels.append((name, pp))
        self.custom_listbox.insert(tk.END, f"{name} - {pp} PP")
        
        self.custom_name_entry.delete(0, tk.END)
        self.custom_pp_entry.delete(0, tk.END)
    
    def clear_custom_levels(self):
        self.custom_levels.clear()
        self.custom_listbox.delete(0, tk.END)
    
    def remove_custom_level(self, event):
        selection = self.custom_listbox.curselection()
        if selection:
            idx = selection[0]
            self.custom_listbox.delete(idx)
            del self.custom_levels[idx]
    
    # ========== РАСЧЕТ ==========
    
    def calculate_selected(self):
        if self.mode == 'real':
            if not self.current_player:
                messagebox.showwarning("Внимание", "Сначала выберите игрока")
                return
            
            if not self.selected_levels:
                messagebox.showwarning("Внимание", "Отметьте хотя бы один уровень")
                return
            
            _, current_levels = self.calculate_player_pp(self.current_player)
            new_levels = current_levels + list(self.selected_levels)
            selected_names = {level[0] for level in self.selected_levels}
            title = f"=== Расчет для игрока {self.current_player} ({len(self.selected_levels)} новых уровней) ==="
            current_pp = self.current_player_pp
            current_rank = self.current_player_rank
            
        else:  # virtual
            all_new_levels = list(self.selected_levels) + list(self.custom_levels)
            if not all_new_levels:
                messagebox.showwarning("Внимание", "Добавьте хотя бы один уровень (галочкой или кастомный)")
                return
            
            new_levels = list(all_new_levels)
            selected_names = {level[0] for level in all_new_levels}
            title = f"=== Виртуальный игрок ({len(all_new_levels)} уровней) ==="
            current_pp = 0
            current_rank = len(self.all_players_cache) + 1
        
        # Сортировка по убыванию PP
        new_levels.sort(key=lambda x: x[1], reverse=True)
        
        # Пересчет PP
        new_pp = 0
        for i, (level_name, level_pp) in enumerate(new_levels, 1):
            contribution = level_pp * (0.85 ** (i - 1))
            new_pp += contribution
        new_pp = round(new_pp)
        
        # Новое место
        new_rank = self.calculate_virtual_rank(new_pp)
        
        # Вывод
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, title + "\n\n")
        
        self.result_text.insert(tk.END, "Выбранные уровни:\n")
        for level_name, level_pp in sorted(list(self.selected_levels) + (list(self.custom_levels) if self.mode == 'virtual' else []), 
                                            key=lambda x: x[1], reverse=True):
            src = " (кастом)" if (level_name, level_pp) in self.custom_levels else ""
            self.result_text.insert(tk.END, f"  • {level_name} - {level_pp} PP{src}\n")
        
        self.result_text.insert(tk.END, f"\nТекущее PP: {current_pp}\n")
        self.result_text.insert(tk.END, f"Новое PP: {new_pp}\n")
        self.result_text.insert(tk.END, f"Прирост: +{new_pp - current_pp}\n\n")
        self.result_text.insert(tk.END, f"Текущее место: {current_rank}\n")
        self.result_text.insert(tk.END, f"Новое место: {new_rank}\n")
        self.result_text.insert(tk.END, f"Подъем на позиций: {current_rank - new_rank}\n\n")
        
        self.result_text.insert(tk.END, "=== Детальный расчет ===\n")
        self.result_text.insert(tk.END, f"\nТоп уровней после прохождения:\n")
        for i, (lvl_name, lvl_pp) in enumerate(new_levels, 1):
            contribution = round(lvl_pp * (0.85 ** (i - 1)))
            marker = " <- НОВЫЙ" if lvl_name in selected_names else ""
            self.result_text.insert(tk.END, f"{i}. {lvl_name} - {lvl_pp} PP (+{contribution}){marker}\n")
        
        # Обновить инфо
        if self.mode == 'virtual':
            self.player_info_text.delete(1.0, tk.END)
            self.player_info_text.insert(tk.END, "Режим: виртуальный игрок\n")
            self.player_info_text.insert(tk.END, f"Уровней в наборе: {len(new_levels)}\n")
            self.player_info_text.insert(tk.END, f"Суммарное PP: {new_pp}\n")
            self.player_info_text.insert(tk.END, f"Место в топе: {new_rank}\n")

def main():
    root = tk.Tk()
    app = AltaPPCalculator(root)
    root.mainloop()

if __name__ == "__main__":
    main()