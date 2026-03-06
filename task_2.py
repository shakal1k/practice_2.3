import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import os
from datetime import datetime
import threading


class CurrencyMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Мониторинг курса валют")
        self.root.geometry("800x600")

        self.api_url = "https://www.cbr-xml-daily.ru/daily_json.js"
        self.save_file = "resource/save.json"
        self.currencies = {}
        self.groups = {}

        os.makedirs("resource", exist_ok=True)
        self.load_groups()

        self.create_widgets()
        self.fetch_currencies()

    def create_widgets(self):
        title_frame = tk.Frame(self.root)
        title_frame.pack(fill=tk.X, padx=10, pady=5)

        title_label = tk.Label(
            title_frame,
            text="Мониторинг курса валют цб рф",
            font=("Arial", 16, "bold")
        )
        title_label.pack(side=tk.LEFT)

        self.update_label = tk.Label(title_frame, text="", font=("Arial", 9))
        self.update_label.pack(side=tk.RIGHT)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.all_currencies_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.all_currencies_frame, text="Все валюты")
        self.create_all_currencies_tab()

        self.search_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.search_frame, text="Поиск валюты")
        self.create_search_tab()

        self.groups_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.groups_frame, text="Группы валют")
        self.create_groups_tab()

        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(fill=tk.X, padx=10, pady=5)

        refresh_button = tk.Button(
            bottom_frame,
            text="Обновить курсы",
            command=self.refresh_currencies,
            bg="#4CAF50",
            fg="white",
            padx=10
        )
        refresh_button.pack(side=tk.LEFT, padx=5)

    def create_all_currencies_tab(self):
        columns = ("code", "name", "value", "change")
        self.tree = ttk.Treeview(
            self.all_currencies_frame,
            columns=columns,
            show="headings",
            height=20
        )

        self.tree.heading("code", text="Код")
        self.tree.heading("name", text="Название")
        self.tree.heading("value", text="Курс (руб)")
        self.tree.heading("change", text="Изменение")

        self.tree.column("code", width=80)
        self.tree.column("name", width=300)
        self.tree.column("value", width=100)
        self.tree.column("change", width=150)

        scrollbar = ttk.Scrollbar(
            self.all_currencies_frame,
            orient=tk.VERTICAL,
            command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def create_search_tab(self):
        search_input_frame = tk.Frame(self.search_frame)
        search_input_frame.pack(fill=tk.X, padx=10, pady=10)

        tk.Label(search_input_frame, text="Код валюты:").pack(side=tk.LEFT, padx=5)

        self.search_entry = tk.Entry(search_input_frame, width=10)
        self.search_entry.pack(side=tk.LEFT, padx=5)

        search_button = tk.Button(
            search_input_frame,
            text="Найти",
            command=self.search_currency,
            bg="#2196F3",
            fg="white"
        )
        search_button.pack(side=tk.LEFT, padx=5)

        self.search_result_frame = tk.LabelFrame(self.search_frame, text="Результат поиска")
        self.search_result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.search_result_text = tk.Text(self.search_result_frame, height=10, state=tk.DISABLED)
        self.search_result_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def create_groups_tab(self):
        left_frame = tk.Frame(self.groups_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        tk.Label(left_frame, text="Группы", font=("Arial", 10, "bold")).pack()

        self.groups_listbox = tk.Listbox(left_frame, height=15)
        self.groups_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        self.groups_listbox.bind('<<ListboxSelect>>', self.on_group_select)

        group_buttons_frame = tk.Frame(left_frame)
        group_buttons_frame.pack(fill=tk.X)

        tk.Button(
            group_buttons_frame,
            text="Создать",
            command=self.create_group_dialog,
            bg="#4CAF50",
            fg="white",
            width=8
        ).pack(side=tk.LEFT, padx=2)

        tk.Button(
            group_buttons_frame,
            text="Удалить",
            command=self.delete_group,
            bg="#f44336",
            fg="white",
            width=8
        ).pack(side=tk.LEFT, padx=2)

        right_frame = tk.Frame(self.groups_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        tk.Label(right_frame, text="Валюты в группе", font=("Arial", 10, "bold")).pack()

        self.group_currencies_listbox = tk.Listbox(right_frame, height=15)
        self.group_currencies_listbox.pack(fill=tk.BOTH, expand=True, pady=5)

        currency_buttons_frame = tk.Frame(right_frame)
        currency_buttons_frame.pack(fill=tk.X)

        tk.Button(
            currency_buttons_frame,
            text="Добавить",
            command=self.add_currency_dialog,
            bg="#4CAF50",
            fg="white",
            width=8
        ).pack(side=tk.LEFT, padx=2)

        tk.Button(
            currency_buttons_frame,
            text="Удалить",
            command=self.remove_currency,
            bg="#f44336",
            fg="white",
            width=8
        ).pack(side=tk.LEFT, padx=2)

    def fetch_currencies(self):
        def fetch():
            try:
                response = requests.get(self.api_url, timeout=10)

                if response.status_code == 200:
                    data = response.json()
                    self.currencies = data['Valute']
                    update_time = data.get('Date', '')

                    self.root.after(0, lambda: self.update_label.config(
                        text=f"Обновлено: {update_time[:10]} {update_time[11:16]}"
                    ))

                    self.root.after(0, self.update_currencies_table)
                else:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Ошибка",
                        f"Не удалось загрузить данные: код {response.status_code}"
                    ))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", str(e)))

        thread = threading.Thread(target=fetch)
        thread.daemon = True
        thread.start()

    def update_currencies_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for code, currency in sorted(self.currencies.items()):
            name = currency['Name']
            value = currency['Value']
            previous = currency.get('Previous', value)

            change = value - previous
            change_percent = (change / previous) * 100 if previous else 0

            if change > 0:
                change_str = f"+{change:.2f} (+{change_percent:.1f}%)"
                tag = "positive"
            elif change < 0:
                change_str = f"{change:.2f} ({change_percent:.1f}%)"
                tag = "negative"
            else:
                change_str = "0.00 (0.0%)"
                tag = "neutral"

            self.tree.insert(
                "",
                tk.END,
                values=(code, name, f"{value:.2f}", change_str),
                tags=(tag,)
            )

        self.tree.tag_configure("positive", foreground="green")
        self.tree.tag_configure("negative", foreground="red")
        self.tree.tag_configure("neutral", foreground="black")

    def search_currency(self):
        code = self.search_entry.get().strip().upper()

        if not code:
            messagebox.showwarning("Предупреждение", "Введите код валюты")
            return

        if code in self.currencies:
            currency = self.currencies[code]

            result_text = f"Код: {code}\n"
            result_text += f"Название: {currency['Name']}\n"
            result_text += f"Курс: {currency['Value']:.2f} руб.\n"

            if 'Previous' in currency:
                prev = currency['Previous']
                change = currency['Value'] - prev
                change_percent = (change / prev) * 100
                result_text += f"Изменение: {change:+.2f} руб. ({change_percent:+.1f}%)\n"

            result_text += f"\nСтоимость:\n"
            result_text += f"  1 {code} = {currency['Value']:.2f} руб.\n"
            result_text += f"  10 {code} = {currency['Value'] * 10:.2f} руб.\n"
            result_text += f"  100 {code} = {currency['Value'] * 100:.2f} руб."

            self.search_result_text.config(state=tk.NORMAL)
            self.search_result_text.delete(1.0, tk.END)
            self.search_result_text.insert(tk.END, result_text)
            self.search_result_text.config(state=tk.DISABLED)
        else:
            messagebox.showerror("Ошибка", f"Валюта с кодом '{code}' не найдена")

    def refresh_currencies(self):
        self.fetch_currencies()

    def load_groups(self):
        try:
            if os.path.exists(self.save_file):
                with open(self.save_file, 'r', encoding='utf-8') as f:
                    self.groups = json.load(f)
            else:
                self.groups = {}
        except:
            self.groups = {}

    def save_groups(self):
        try:
            with open(self.save_file, 'w', encoding='utf-8') as f:
                json.dump(self.groups, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить группы: {e}")

    def update_groups_listbox(self):
        self.groups_listbox.delete(0, tk.END)
        for group in self.groups.keys():
            self.groups_listbox.insert(tk.END, group)

    def create_group_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Создать группу")
        dialog.geometry("300x150")
        dialog.resizable(False, False)

        tk.Label(dialog, text="Введите название группы:").pack(pady=10)

        entry = tk.Entry(dialog, width=30)
        entry.pack(pady=5)

        def create():
            name = entry.get().strip()
            if name:
                if name in self.groups:
                    messagebox.showerror("Ошибка", "Группа с таким названием уже существует")
                else:
                    self.groups[name] = []
                    self.save_groups()
                    self.update_groups_listbox()
                    dialog.destroy()
            else:
                messagebox.showerror("Ошибка", "Введите название группы")

        tk.Button(dialog, text="Создать", command=create, bg="#4CAF50", fg="white").pack(pady=10)

    def delete_group(self):
        selection = self.groups_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите группу для удаления")
            return

        group_name = self.groups_listbox.get(selection[0])

        if messagebox.askyesno("Подтверждение", f"Удалить группу '{group_name}'?"):
            del self.groups[group_name]
            self.save_groups()
            self.update_groups_listbox()
            self.group_currencies_listbox.delete(0, tk.END)

    def on_group_select(self, event):
        selection = self.groups_listbox.curselection()
        if not selection:
            return

        group_name = self.groups_listbox.get(selection[0])

        self.group_currencies_listbox.delete(0, tk.END)

        if group_name in self.groups:
            for code in self.groups[group_name]:
                self.group_currencies_listbox.insert(tk.END, code)

    def add_currency_dialog(self):
        selection = self.groups_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите группу")
            return

        group_name = self.groups_listbox.get(selection[0])

        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить валюту")
        dialog.geometry("300x200")

        tk.Label(dialog, text=f"Группа: {group_name}").pack(pady=5)
        tk.Label(dialog, text="Введите код валюты:").pack(pady=5)

        entry = tk.Entry(dialog, width=10)
        entry.pack(pady=5)

        tk.Label(dialog, text="Доступные валюты:").pack(pady=5)

        listbox = tk.Listbox(dialog, height=5)
        listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        for code in sorted(self.currencies.keys())[:10]:
            listbox.insert(tk.END, code)

        def add():
            code = entry.get().strip().upper()
            if not code:
                if listbox.curselection():
                    code = listbox.get(listbox.curselection()[0])
                else:
                    messagebox.showerror("Ошибка", "Выберите или введите код валюты")
                    return

            if code:
                if code not in self.currencies:
                    messagebox.showerror("Ошибка", f"Валюта '{code}' не найдена")
                elif code in self.groups[group_name]:
                    messagebox.showerror("Ошибка", f"Валюта '{code}' уже есть в группе")
                else:
                    self.groups[group_name].append(code)
                    self.save_groups()
                    self.on_group_select(None)
                    dialog.destroy()
            else:
                messagebox.showerror("Ошибка", "Выберите или введите код валюты")

        tk.Button(dialog, text="Добавить", command=add, bg="#4CAF50", fg="white").pack(pady=5)

    def remove_currency(self):
        group_selection = self.groups_listbox.curselection()
        currency_selection = self.group_currencies_listbox.curselection()

        if not group_selection or not currency_selection:
            messagebox.showwarning("Предупреждение", "Выберите группу и валюту для удаления")
            return

        group_name = self.groups_listbox.get(group_selection[0])
        code = self.group_currencies_listbox.get(currency_selection[0])

        if messagebox.askyesno("Подтверждение", f"Удалить валюту '{code}' из группы?"):
            self.groups[group_name].remove(code)
            self.save_groups()
            self.on_group_select(None)


def main():
    try:
        import requests
    except ImportError:
        print("Ошибка: Библиотека requests не установлена")
        print("Установите её командой: pip install requests")
        return

    root = tk.Tk()
    app = CurrencyMonitorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()