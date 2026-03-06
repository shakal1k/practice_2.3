import tkinter as tk
from tkinter import ttk, messagebox
import requests
from urllib3.exceptions import InsecureRequestWarning
import threading

requests.packages.urllib3.disable_warnings(InsecureRequestWarning)


class SiteCheckerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Проверка доступности сайтов")
        self.root.geometry("700x500")
        self.root.resizable(True, True)

        self.urls = [
            "https://github.com/",
            "https://www.binance.com/en",
            "https://tomtit.tomsk.ru/",
            "https://jsonplaceholder.typicode.com/",
            "https://moodle.tomtit-tomsk.ru/"
        ]

        self.create_widgets()
        self.check_all_sites()

    def create_widgets(self):
        title_label = tk.Label(
            self.root,
            text="Проверка доступности сайтов",
            font=("Arial", 16, "bold")
        )
        title_label.pack(pady=10)

        table_frame = tk.Frame(self.root)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        headers = ["Url", "Статус", "Код ответа"]
        for i, header in enumerate(headers):
            label = tk.Label(
                table_frame,
                text=header,
                font=("Arial", 10, "bold"),
                borderwidth=1,
                relief="solid",
                width=40 if i == 0 else 15
            )
            label.grid(row=0, column=i, sticky="nsew", padx=1, pady=1)

        table_frame.grid_columnconfigure(0, weight=3)
        table_frame.grid_columnconfigure(1, weight=1)
        table_frame.grid_columnconfigure(2, weight=1)

        self.rows = []
        for i, url in enumerate(self.urls, 1):
            url_label = tk.Label(
                table_frame,
                text=url,
                borderwidth=1,
                relief="solid",
                anchor="w",
                padx=5
            )
            url_label.grid(row=i, column=0, sticky="nsew", padx=1, pady=1)

            status_label = tk.Label(
                table_frame,
                text="Проверка...",
                borderwidth=1,
                relief="solid"
            )
            status_label.grid(row=i, column=1, sticky="nsew", padx=1, pady=1)

            code_label = tk.Label(
                table_frame,
                text="...",
                borderwidth=1,
                relief="solid"
            )
            code_label.grid(row=i, column=2, sticky="nsew", padx=1, pady=1)

            self.rows.append((url_label, status_label, code_label))

        button_frame = tk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        check_button = tk.Button(
            button_frame,
            text="Проверить все",
            command=self.check_all_sites,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=10,
            pady=5
        )
        check_button.pack(side=tk.LEFT, padx=5)

        add_button = tk.Button(
            button_frame,
            text="Добавить url",
            command=self.add_url_dialog,
            bg="#2196F3",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=10,
            pady=5
        )
        add_button.pack(side=tk.LEFT, padx=5)

        self.status_bar = tk.Label(
            self.root,
            text="Готов к проверке",
            bd=1,
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def check_site(self, url):
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            response = requests.get(url, headers=headers, timeout=5, verify=False)

            if response.status_code == 200:
                status = "доступен"
            elif response.status_code == 403:
                status = "вход запрещен"
            elif response.status_code == 404:
                status = "не найден"
            elif 500 <= response.status_code < 600:
                status = "ошибка сервера"
            else:
                status = "не доступен"

            return status, response.status_code

        except requests.exceptions.ConnectionError:
            return "ошибка соединения", "-"
        except requests.exceptions.Timeout:
            return "таймаут", "-"
        except requests.exceptions.SSLError:
            return "ssl ошибка", "-"
        except Exception as e:
            return f"ошибка", "-"

    def check_all_sites(self):
        self.status_bar.config(text="Проверка сайтов...")

        thread = threading.Thread(target=self._check_all_sites_thread)
        thread.daemon = True
        thread.start()

    def _check_all_sites_thread(self):
        for i, (url_label, status_label, code_label) in enumerate(self.rows):
            url = url_label.cget("text")

            self.root.after(0, lambda l=status_label: l.config(text="Проверка..."))

            status, code = self.check_site(url)

            self.root.after(0, lambda l=status_label, t=status: l.config(text=t))
            self.root.after(0, lambda l=code_label, c=code: l.config(text=str(c)))

            if status == "доступен":
                self.root.after(0, lambda l=status_label: l.config(bg="#C8E6C9"))
            elif status in ["вход запрещен", "не найден"]:
                self.root.after(0, lambda l=status_label: l.config(bg="#FFCDD2"))
            else:
                self.root.after(0, lambda l=status_label: l.config(bg="#FFF9C4"))

        self.root.after(0, lambda: self.status_bar.config(text="Проверка завершена"))

    def add_url_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить url")
        dialog.geometry("400x150")
        dialog.resizable(False, False)

        tk.Label(dialog, text="Введите url для проверки:").pack(pady=10)

        url_entry = tk.Entry(dialog, width=50)
        url_entry.pack(pady=5)

        def add_url():
            url = url_entry.get().strip()
            if url:
                if not url.startswith(('http://', 'https://')):
                    url = 'https://' + url

                self.urls.append(url)

                row_num = len(self.rows) + 1

                url_label = tk.Label(
                    self.root.winfo_children()[1],
                    text=url,
                    borderwidth=1,
                    relief="solid",
                    anchor="w",
                    padx=5
                )
                url_label.grid(row=row_num, column=0, sticky="nsew", padx=1, pady=1)

                status_label = tk.Label(
                    self.root.winfo_children()[1],
                    text="Новый",
                    borderwidth=1,
                    relief="solid"
                )
                status_label.grid(row=row_num, column=1, sticky="nsew", padx=1, pady=1)

                code_label = tk.Label(
                    self.root.winfo_children()[1],
                    text="-",
                    borderwidth=1,
                    relief="solid"
                )
                code_label.grid(row=row_num, column=2, sticky="nsew", padx=1, pady=1)

                self.rows.append((url_label, status_label, code_label))
                dialog.destroy()
            else:
                messagebox.showerror("Ошибка", "Введите url")

        tk.Button(dialog, text="Добавить", command=add_url, bg="#4CAF50", fg="white").pack(pady=10)


def main():
    root = tk.Tk()
    app = SiteCheckerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()