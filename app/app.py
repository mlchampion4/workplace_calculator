import tkinter as tk
from tkinter import ttk, messagebox

from calculations.microclimate import *
from calculations.illuminance import *
from calculations.em_fields import *
from calculations.noise import *
from .config import INPUT_LIMITS

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Калькулятор условий труда IT-специалиста (БЖЧ)")
        self.geometry("1050x720")
        self.results = []
        self.vars = {}
        self._build_ui()

    def _build_ui(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)

        f1 = ttk.Frame(nb); nb.add(f1, text="1. Микроклимат")
        self._row(f1, "Период года:", "period", "combo", ["тёплый", "холодный"], 0)
        self._row(f1, "Температура воздуха, °C:", "temp", "entry", "23", 1)
        self._row(f1, "Отн. влажность, %:", "hum", "entry", "45", 2)
        self._row(f1, "Скорость движения воздуха, м/с:", "airv", "entry", "0.1", 3)
        self._row(f1, "Δt (воздух − поверхность), °C:", "dtsurf", "entry", "2", 4)

        f2 = ttk.Frame(nb); nb.add(f2, text="2. Освещение")
        self._row(f2, "Освещённость на рабочем месте, лк:", "lux", "entry", "450", 0)
        self._row(f2, "Коэффициент пульсации, %:", "puls", "entry", "5", 1)
        self._row(f2, "Яркость экрана, кд/м²:", "bright", "entry", "150", 2)
        self._row(f2, "Контраст (≥3:1):", "contrast", "entry", "3", 3)
        self._row(f2, "Неравномерность (max/min):", "uneven", "entry", "3", 4)
        self._row(f2, "КЕО, %:", "keo", "entry", "1.0", 5)

        f3 = ttk.Frame(nb); nb.add(f3, text="3. ЭМП от ПЭВМ")
        self._row(f3, "Электростат. потенциал экрана, В:", "esp", "entry", "500", 0)
        self._row(f3, "ЭП 5 Гц–2 кГц, В/м:", "ef_low", "entry", "25", 1)
        self._row(f3, "ЭП 2–400 кГц, В/м:", "ef_high", "entry", "2.5", 2)
        self._row(f3, "МП 5 Гц–2 кГц, нТл:", "mf_low", "entry", "250", 3)
        self._row(f3, "МП 2–400 кГц, нТл:", "mf_high", "entry", "25", 4)
        self._row(f3, "ППЭ СВЧ, мкВт/см²:", "svhf", "entry", "10", 5)
        self._row(f3, "Расстояние до экрана, см:", "dist", "entry", "60", 6)

        f4 = ttk.Frame(nb); nb.add(f4, text="4. Шум")
        self._row(f4, "Уровень звука на рабочем месте, дБА:", "noise", "entry", "50", 0)

        bar = ttk.Frame(self); bar.pack(fill="x", padx=6)
        ttk.Button(bar, text="Рассчитать", command=self.calculate).pack(side="left", padx=4, pady=4)
        ttk.Button(bar, text="Очистить", command=self.clear).pack(side="left", padx=4, pady=4)

        out = ttk.Frame(self); out.pack(fill="both", expand=True, padx=6, pady=6)
        self.summary = tk.Text(out, height=4, bg="#f0f0f0", font=("Consolas", 10, "bold"))
        self.summary.pack(fill="x")
        cols = ("block", "param", "value", "score", "status", "rec")
        self.tree = ttk.Treeview(out, columns=cols, show="headings", height=16)
        for c, w in zip(cols, (110, 240, 90, 60, 120, 430)):
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True, pady=4)

    def _row(self, parent, label, key, kind, default, r):
        ttk.Label(parent, text=label).grid(row=r, column=0, sticky="w", padx=6, pady=3)
        if kind == "combo":
            var = tk.StringVar(value=default[0])
            ttk.Combobox(parent, textvariable=var, values=default, state="readonly", width=12).grid(
                row=r, column=1, sticky="w", padx=6, pady=3)
        else:
            var = tk.StringVar(value=str(default))
            ttk.Entry(parent, textvariable=var, width=15).grid(
                row=r, column=1, sticky="w", padx=6, pady=3)
        self.vars[key] = var

    def _get_value(self, key, label):
        raw = self.vars[key].get().replace(",", ".").strip()
        if not raw:
            raise ValueError(f"Поле «{label}» не заполнено.")
        try:
            val = float(raw)
        except ValueError:
            raise ValueError(f"Поле «{label}»: введите число (получено «{raw}»).")
        lo, hi = INPUT_LIMITS[key]
        if not (lo <= val <= hi):
            raise ValueError(
                f"Поле «{label}»: значение {val} вне допустимого диапазона "
                f"[{lo}; {hi}]."
            )
        return val

    def calculate(self):
        self.results = []
        try:
            period = "warm" if self.vars["period"].get() == "тёплый" else "cold"

            self._add("Микроклимат", "Температура воздуха",
                      f"{self._get_value('temp','Температура')} °C",
                      *score_temperature(self._get_value('temp','Температура'), period))
            self._add("Микроклимат", "Отн. влажность",
                      f"{self._get_value('hum','Влажность')} %",
                      *score_humidity(self._get_value('hum','Влажность')))
            self._add("Микроклимат", "Скорость воздуха",
                      f"{self._get_value('airv','Скорость воздуха')} м/с",
                      *score_air_speed(self._get_value('airv','Скорость воздуха')))
            self._add("Микроклимат", "Δt поверхностей",
                      f"{self._get_value('dtsurf','Δt')} °C",
                      *score_surface_temp(self._get_value('dtsurf','Δt')))

            self._add("Освещённость", "Освещённость",
                      f"{self._get_value('lux','Освещённость')} лк",
                      *score_illuminance(self._get_value('lux','Освещённость')))
            self._add("Освещённость", "Коэф. пульсации",
                      f"{self._get_value('puls','Пульсация')} %",
                      *score_pulsation(self._get_value('puls','Пульсация')))
            self._add("Освещённость", "Яркость экрана",
                      f"{self._get_value('bright','Яркость')} кд/м²",
                      *score_brightness(self._get_value('bright','Яркость')))
            self._add("Освещённость", "Контраст",
                      f"{self._get_value('contrast','Контраст')}:1",
                      *score_contrast(self._get_value('contrast','Контраст')))
            self._add("Освещённость", "Неравномерность",
                      f"{self._get_value('uneven','Неравномерность')}",
                      *score_unevenness(self._get_value('uneven','Неравномерность')))
            self._add("Освещённость", "КЕО",
                      f"{self._get_value('keo','КЕО')} %",
                      *score_keo(self._get_value('keo','КЕО')))

            self._add("ЭМП", "Электростат. потенциал",
                      f"{self._get_value('esp','ЭСП')} В",
                      *score_esp(self._get_value('esp','ЭСП')))
            self._add("ЭМП", "ЭП 5 Гц–2 кГц",
                      f"{self._get_value('ef_low','ЭП н/ч')} В/м",
                      *score_ef_low(self._get_value('ef_low','ЭП н/ч')))
            self._add("ЭМП", "ЭП 2–400 кГц",
                      f"{self._get_value('ef_high','ЭП в/ч')} В/м",
                      *score_ef_high(self._get_value('ef_high','ЭП в/ч')))
            self._add("ЭМП", "МП 5 Гц–2 кГц",
                      f"{self._get_value('mf_low','МП н/ч')} нТл",
                      *score_mf_low(self._get_value('mf_low','МП н/ч')))
            self._add("ЭМП", "МП 2–400 кГц",
                      f"{self._get_value('mf_high','МП в/ч')} нТл",
                      *score_mf_high(self._get_value('mf_high','МП в/ч')))
            self._add("ЭМП", "ППЭ СВЧ",
                      f"{self._get_value('svhf','ППЭ СВЧ')} мкВт/см²",
                      *score_svhf(self._get_value('svhf','ППЭ СВЧ')))
            self._add("ЭМП", "Расстояние до экрана",
                      f"{self._get_value('dist','Расстояние')} см",
                      *score_distance(self._get_value('dist','Расстояние')))

            self._add("Шум", "Уровень звука",
                      f"{self._get_value('noise','Шум')} дБА",
                      *score_noise(self._get_value('noise','Шум')))

        except ValueError as e:
            messagebox.showerror("Ошибка ввода", str(e))
            return

        self._render()

    def _add(self, block, param, value, score, status, rec):
        self.results.append((block, param, value, score, status, rec))

    def _render(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for r in self.results:
            self.tree.insert("", "end", values=r)

        total = sum(r[3] for r in self.results)
        critical = sum(1 for r in self.results if r[3] >= 3)
        bad = sum(1 for r in self.results if r[3] == 2)
        warns = sum(1 for r in self.results if r[3] == 1)
        n = len(self.results)
        max_possible = 3 * n

        if critical:
            cat = "КРИТИЧНО — устранить немедленно"
        elif bad >= 5:
            cat = "ВРЕДНО (2 ст.) — требуется план улучшений"
        elif bad >= 1:
            cat = "ВРЕДНО (1 ст.) — корректировка условий"
        elif warns >= 3:
            cat = "ДОПУСТИМО — есть отклонения"
        else:
            cat = "ОПТИМАЛЬНО"

        text = (
            f"ИТОГО: {total} баллов из {max_possible}  |  "
            f"Критично: {critical}  Вредно: {bad}  Допустимо: {warns}  "
            f"Оптимально: {n - critical - bad - warns}\n"
            f"КАТЕГОРИЯ УСЛОВИЙ ТРУДА: {cat}\n"
            f"Приоритетные рекомендации:\n"
        )
        recs = [r[5] for r in self.results if r[3] >= 1 and r[5]]
        text += "\n".join(f"  • {x}" for x in recs[:8]) if recs else "  • Существенных замечаний нет."
        self.summary.delete("1.0", "end")
        self.summary.insert("1.0", text)

    def clear(self):
        for k, v in self.vars.items():
            if k == "period":
                v.set("тёплый")
        self.results = []
        for i in self.tree.get_children():
            self.tree.delete(i)
        self.summary.delete("1.0", "end")
