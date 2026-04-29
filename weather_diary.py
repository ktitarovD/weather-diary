import json
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


DATE_FORMAT = "%Y-%m-%d"
DEFAULT_FILE = Path("weather_records.json")


class WeatherDiaryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Weather Diary")
        self.root.geometry("880x560")
        self.root.minsize(760, 480)

        self.records = []

        self.date_var = tk.StringVar()
        self.temperature_var = tk.StringVar()
        self.description_var = tk.StringVar()
        self.precipitation_var = tk.StringVar(value="Нет")

        self.filter_date_var = tk.StringVar()
        self.filter_temperature_var = tk.StringVar()

        self._build_ui()
        self._load_default_file()

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        input_frame = ttk.LabelFrame(main, text="Новая запись", padding=10)
        input_frame.pack(fill=tk.X)

        ttk.Label(input_frame, text="Дата (ГГГГ-ММ-ДД)").grid(row=0, column=0, sticky=tk.W, padx=(0, 8), pady=4)
        ttk.Entry(input_frame, textvariable=self.date_var, width=18).grid(row=1, column=0, sticky=tk.W, padx=(0, 8))

        ttk.Label(input_frame, text="Температура, °C").grid(row=0, column=1, sticky=tk.W, padx=(0, 8), pady=4)
        ttk.Entry(input_frame, textvariable=self.temperature_var, width=16).grid(row=1, column=1, sticky=tk.W, padx=(0, 8))

        ttk.Label(input_frame, text="Описание погоды").grid(row=0, column=2, sticky=tk.W, padx=(0, 8), pady=4)
        ttk.Entry(input_frame, textvariable=self.description_var, width=32).grid(row=1, column=2, sticky=tk.EW, padx=(0, 8))

        ttk.Label(input_frame, text="Осадки").grid(row=0, column=3, sticky=tk.W, padx=(0, 8), pady=4)
        ttk.Combobox(
            input_frame,
            textvariable=self.precipitation_var,
            values=("Нет", "Да"),
            width=10,
            state="readonly",
        ).grid(row=1, column=3, sticky=tk.W, padx=(0, 8))

        ttk.Button(input_frame, text="Добавить запись", command=self.add_record).grid(row=1, column=4, sticky=tk.E)
        input_frame.columnconfigure(2, weight=1)

        filter_frame = ttk.LabelFrame(main, text="Фильтр", padding=10)
        filter_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Label(filter_frame, text="Дата").grid(row=0, column=0, sticky=tk.W, padx=(0, 8))
        ttk.Entry(filter_frame, textvariable=self.filter_date_var, width=18).grid(row=1, column=0, sticky=tk.W, padx=(0, 8))

        ttk.Label(filter_frame, text="Температура выше, °C").grid(row=0, column=1, sticky=tk.W, padx=(0, 8))
        ttk.Entry(filter_frame, textvariable=self.filter_temperature_var, width=18).grid(row=1, column=1, sticky=tk.W, padx=(0, 8))

        ttk.Button(filter_frame, text="Применить фильтр", command=self.apply_filter).grid(row=1, column=2, padx=(0, 8))
        ttk.Button(filter_frame, text="Сбросить", command=self.reset_filter).grid(row=1, column=3)

        table_frame = ttk.Frame(main)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        columns = ("date", "temperature", "description", "precipitation")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        self.tree.heading("date", text="Дата")
        self.tree.heading("temperature", text="Температура")
        self.tree.heading("description", text="Описание")
        self.tree.heading("precipitation", text="Осадки")
        self.tree.column("date", width=130, anchor=tk.CENTER)
        self.tree.column("temperature", width=130, anchor=tk.CENTER)
        self.tree.column("description", width=420)
        self.tree.column("precipitation", width=100, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        buttons = ttk.Frame(main)
        buttons.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(buttons, text="Сохранить JSON", command=self.save_to_json).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Загрузить JSON", command=self.load_from_json).pack(side=tk.LEFT, padx=(8, 0))

        self.status_var = tk.StringVar(value="Готово")
        ttk.Label(buttons, textvariable=self.status_var).pack(side=tk.RIGHT)

    def add_record(self):
        record = self._read_record_from_form()
        if record is None:
            return

        self.records.append(record)
        self._clear_input_form()
        self._refresh_table(self.records)
        self.status_var.set("Запись добавлена")

    def apply_filter(self):
        filter_date = self.filter_date_var.get().strip()
        filter_temperature = self.filter_temperature_var.get().strip()

        if filter_date:
            if not self._is_valid_date(filter_date):
                messagebox.showerror("Ошибка", "Дата фильтра должна быть в формате ГГГГ-ММ-ДД.")
                return

        min_temperature = None
        if filter_temperature:
            try:
                min_temperature = float(filter_temperature.replace(",", "."))
            except ValueError:
                messagebox.showerror("Ошибка", "Температура фильтра должна быть числом.")
                return

        filtered = []
        for record in self.records:
            if filter_date and record["date"] != filter_date:
                continue
            if min_temperature is not None and record["temperature"] <= min_temperature:
                continue
            filtered.append(record)

        self._refresh_table(filtered)
        self.status_var.set(f"Найдено записей: {len(filtered)}")

    def reset_filter(self):
        self.filter_date_var.set("")
        self.filter_temperature_var.set("")
        self._refresh_table(self.records)
        self.status_var.set("Фильтр сброшен")

    def save_to_json(self):
        file_path = filedialog.asksaveasfilename(
            title="Сохранить записи",
            defaultextension=".json",
            initialfile=str(DEFAULT_FILE),
            filetypes=(("JSON files", "*.json"), ("All files", "*.*")),
        )
        if not file_path:
            return

        try:
            with open(file_path, "w", encoding="utf-8") as file:
                json.dump(self.records, file, ensure_ascii=False, indent=2)
        except OSError as error:
            messagebox.showerror("Ошибка", f"Не удалось сохранить файл:\n{error}")
            return

        self.status_var.set(f"Сохранено: {file_path}")

    def load_from_json(self):
        file_path = filedialog.askopenfilename(
            title="Загрузить записи",
            filetypes=(("JSON files", "*.json"), ("All files", "*.*")),
        )
        if not file_path:
            return

        self._load_file(Path(file_path))

    def _load_default_file(self):
        if DEFAULT_FILE.exists():
            self._load_file(DEFAULT_FILE, show_success=False)

    def _load_file(self, file_path, show_success=True):
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)
            records = self._validate_loaded_records(data)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror("Ошибка", f"Не удалось загрузить файл:\n{error}")
            return

        self.records = records
        self._refresh_table(self.records)
        if show_success:
            self.status_var.set(f"Загружено: {file_path}")

    def _read_record_from_form(self):
        date = self.date_var.get().strip()
        temperature_text = self.temperature_var.get().strip()
        description = self.description_var.get().strip()
        precipitation = self.precipitation_var.get()

        if not self._is_valid_date(date):
            messagebox.showerror("Ошибка", "Дата должна быть в формате ГГГГ-ММ-ДД.")
            return None

        try:
            temperature = float(temperature_text.replace(",", "."))
        except ValueError:
            messagebox.showerror("Ошибка", "Температура должна быть числом.")
            return None

        if not description:
            messagebox.showerror("Ошибка", "Описание погоды не должно быть пустым.")
            return None

        return {
            "date": date,
            "temperature": temperature,
            "description": description,
            "precipitation": precipitation == "Да",
        }

    def _validate_loaded_records(self, data):
        if not isinstance(data, list):
            raise ValueError("JSON должен содержать список записей.")

        records = []
        for index, item in enumerate(data, start=1):
            if not isinstance(item, dict):
                raise ValueError(f"Запись {index} должна быть объектом.")

            date = str(item.get("date", "")).strip()
            description = str(item.get("description", "")).strip()
            precipitation = bool(item.get("precipitation", False))

            if not self._is_valid_date(date):
                raise ValueError(f"В записи {index} неправильная дата.")
            if not description:
                raise ValueError(f"В записи {index} пустое описание.")

            try:
                temperature = float(item.get("temperature"))
            except (TypeError, ValueError):
                raise ValueError(f"В записи {index} температура должна быть числом.")

            records.append(
                {
                    "date": date,
                    "temperature": temperature,
                    "description": description,
                    "precipitation": precipitation,
                }
            )

        return records

    def _refresh_table(self, records):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for record in records:
            self.tree.insert(
                "",
                tk.END,
                values=(
                    record["date"],
                    f'{record["temperature"]:g} °C',
                    record["description"],
                    "Да" if record["precipitation"] else "Нет",
                ),
            )

    def _clear_input_form(self):
        self.date_var.set("")
        self.temperature_var.set("")
        self.description_var.set("")
        self.precipitation_var.set("Нет")

    @staticmethod
    def _is_valid_date(value):
        try:
            datetime.strptime(value, DATE_FORMAT)
        except ValueError:
            return False
        return True


if __name__ == "__main__":
    app_root = tk.Tk()
    WeatherDiaryApp(app_root)
    app_root.mainloop()
