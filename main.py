import hashlib
import json
import os
import re
from datetime import datetime, timedelta

from kivy.app import App
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.graphics import Color, Line, Ellipse, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

Window.softinput_mode = "below_target"


def register_cyrillic_font() -> str:
    """Подключает системный шрифт с поддержкой кириллицы на Android/Desktop."""
    candidates = [
        "/system/fonts/NotoSans-Regular.ttf",
        "/system/fonts/DroidSans.ttf",
        "/system/fonts/Roboto-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    bold_candidates = [
        "/system/fonts/NotoSans-Bold.ttf",
        "/system/fonts/DroidSans-Bold.ttf",
        "/system/fonts/Roboto-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    reg = next((p for p in candidates if os.path.exists(p)), None)
    bold = next((p for p in bold_candidates if os.path.exists(p)), reg)
    if reg:
        LabelBase.register(name="AppFont", fn_regular=reg, fn_bold=bold or reg)
        return "AppFont"
    return "Roboto"


APP_FONT = register_cyrillic_font()

DB_FILE = "users_db.json"
PROFILES_DIR = "profiles"

COLORS = {
    "bg": (1.0, 1.0, 1.0, 1.0),
    "card": (0.965, 0.969, 0.976, 1.0),
    "card_alt": (0.945, 0.953, 0.965, 1.0),
    "border": (0.898, 0.906, 0.922, 1.0),
    "accent": (0.059, 0.616, 0.463, 1.0),
    "accent_soft": (0.902, 0.965, 0.945, 1.0),
    "danger_bg": (0.996, 0.949, 0.949, 1.0),
    "danger_text": (0.600, 0.106, 0.106, 1.0),
    "text": (0.067, 0.094, 0.153, 1.0),
    "muted": (0.420, 0.447, 0.502, 1.0),
    "white": (1.0, 1.0, 1.0, 1.0),
}


def normalize_snils(snils: str) -> str:
    return re.sub(r"\D", "", (snils or "").strip())


def format_snils(digits: str) -> str:
    d = digits[:11]
    if len(d) <= 3:
        return d
    if len(d) <= 6:
        return f"{d[:3]}-{d[3:]}"
    if len(d) <= 9:
        return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    return f"{d[:3]}-{d[3:6]}-{d[6:9]} {d[9:]}"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def build_fio(name: str, surname: str) -> str:
    return f"{name.strip()} {surname.strip()}".strip()


def format_duration_minutes(total_minutes: int) -> str:
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours} ч {minutes:02d} мин"


def ensure_user_defaults(user: dict) -> dict:
    user.setdefault("exams", [])
    user.setdefault("food_diary", [])
    user.setdefault("glucose_logs", [])
    user.setdefault("reminders", [])
    user.setdefault("steps_logs", [])
    user.setdefault("sleep_logs", [])
    user.setdefault("allergy", "Нет")
    return user


def show_alert(title: str, message: str) -> None:
    content = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
    msg_lbl = Label(
        text=message,
        font_name=APP_FONT,
        color=COLORS["text"],
        font_size=dp(14),
        halign="left",
        valign="middle",
        text_size=(dp(260), None),
    )
    msg_lbl.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1] + dp(8)))
    content.add_widget(msg_lbl)

    btn = Button(
        text="ОК",
        font_name=APP_FONT,
        size_hint_y=None,
        height=dp(42),
        background_normal="",
        background_color=COLORS["accent"],
        color=COLORS["white"],
        bold=True,
    )
    content.add_widget(btn)

    popup = Popup(
        title=title,
        title_font=APP_FONT,
        content=content,
        size_hint=(0.86, None),
        height=dp(220),
        background_color=COLORS["white"],
        title_color=COLORS["text"],
    )
    btn.bind(on_press=popup.dismiss)
    popup.open()


class StyledCard(BoxLayout):
    def __init__(self, bg_color=COLORS["card"], **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            self._color_instr = Color(*bg_color)
            self._rect_instr = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *_args):
        self._rect_instr.pos = self.pos
        self._rect_instr.size = self.size


def make_label(text: str, size: float = 14, color=COLORS["text"], bold: bool = False, halign: str = "left"):
    lbl = Label(
        text=text,
        font_name=APP_FONT,
        font_size=dp(size),
        color=color,
        bold=bold,
        halign=halign,
        valign="middle",
        size_hint_y=None,
    )
    lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (max(w, dp(10)), None)))
    lbl.bind(texture_size=lambda inst, val: setattr(inst, "height", max(val[1], dp(20))))
    return lbl


def make_input(hint: str = "", password: bool = False, readonly: bool = False, text: str = ""):
    return TextInput(
        text=text,
        hint_text=hint,
        font_name=APP_FONT,
        password=password,
        readonly=readonly,
        multiline=False,
        font_size=dp(14),
        foreground_color=COLORS["muted"] if readonly else COLORS["text"],
        hint_text_color=(0.60, 0.63, 0.69, 1.0),
        background_normal="",
        background_active="",
        background_color=COLORS["card_alt"] if readonly else COLORS["white"],
        padding=[dp(12), dp(10)],
        size_hint_y=None,
        height=dp(42),
    )


def make_primary_button(text: str, callback=None):
    btn = Button(
        text=text,
        font_name=APP_FONT,
        size_hint_y=None,
        height=dp(44),
        font_size=dp(14),
        bold=True,
        background_normal="",
        background_color=COLORS["accent"],
        color=COLORS["white"],
    )
    if callback:
        btn.bind(on_press=lambda _btn: callback())
    return btn


def make_secondary_button(text: str, callback=None, danger: bool = False):
    btn = Button(
        text=text,
        font_name=APP_FONT,
        size_hint_y=None,
        height=dp(40),
        font_size=dp(13),
        bold=danger,
        background_normal="",
        background_color=COLORS["danger_bg"] if danger else COLORS["white"],
        color=COLORS["danger_text"] if danger else COLORS["text"],
    )
    if callback:
        btn.bind(on_press=lambda _btn: callback())
    return btn


class GlucoseChartWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.entries = []
        self.bind(pos=self.redraw, size=self.redraw)

    def set_entries(self, entries: list[dict]):
        self.entries = entries or []
        self.redraw()

    def redraw(self, *_args):
        self.canvas.clear()
        if self.width < dp(40) or self.height < dp(40):
            return

        with self.canvas:
            Color(*COLORS["white"])
            Rectangle(pos=self.pos, size=self.size)

            Color(*COLORS["border"])
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)

            if not self.entries:
                return

            pad_l = dp(18)
            pad_r = dp(18)
            pad_t = dp(22)
            pad_b = dp(22)
            plot_w = max(dp(10), self.width - pad_l - pad_r)
            plot_h = max(dp(10), self.height - pad_t - pad_b)

            vals = [float(e.get("value", 0.0)) for e in self.entries]
            min_v = min(vals)
            max_v = max(vals)
            if abs(max_v - min_v) < 0.01:
                min_v = max(0.0, min_v - 1.0)
                max_v = max_v + 1.0
            else:
                margin = (max_v - min_v) * 0.15
                min_v = max(0.0, min_v - margin)
                max_v = max_v + margin

            Color(0.90, 0.91, 0.93, 1.0)
            for i in range(4):
                gy = self.y + pad_b + plot_h * (i / 3.0)
                Line(points=[self.x + pad_l, gy, self.x + self.width - pad_r, gy], width=1.0)

            pts = []
            coords = []
            n = len(self.entries)
            for idx, item in enumerate(self.entries):
                px = (
                    self.x + pad_l + plot_w / 2.0
                    if n == 1
                    else self.x + pad_l + (idx / (n - 1)) * plot_w
                )
                v = float(item.get("value", 0.0))
                norm = (v - min_v) / (max_v - min_v)
                py = self.y + pad_b + plot_h * norm
                pts.extend([px, py])
                coords.append((px, py))

            if len(pts) >= 4:
                Color(*COLORS["accent"])
                Line(points=pts, width=dp(2))

            for px, py in coords:
                Color(*COLORS["accent"])
                Ellipse(pos=(px - dp(5), py - dp(5)), size=(dp(10), dp(10)))
                Color(*COLORS["white"])
                Ellipse(pos=(px - dp(2.5), py - dp(2.5)), size=(dp(5), dp(5)))


class BaseMobileScreen(Screen):
    def __init__(self, app_ref, title_tag: str, heading: str, **kwargs):
        super().__init__(**kwargs)
        self.app_ref = app_ref

        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*COLORS["bg"])
            self._bg_rect = Rectangle(pos=root.pos, size=root.size)
        root.bind(
            pos=lambda inst, val: setattr(self._bg_rect, "pos", val),
            size=lambda inst, val: setattr(self._bg_rect, "size", val),
        )

        topbar = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(56),
            padding=[dp(12), dp(8)],
            spacing=dp(8),
        )
        with topbar.canvas.before:
            Color(*COLORS["white"])
            self._tb_rect = Rectangle(pos=topbar.pos, size=topbar.size)
            Color(*COLORS["border"])
            self._tb_line = Line(points=[0, 0, 1, 0], width=1.0)
        topbar.bind(pos=self._sync_topbar, size=self._sync_topbar)

        self.btn_back = Button(
            text="←",
            font_name=APP_FONT,
            size_hint=(None, None),
            size=(dp(36), dp(36)),
            font_size=dp(16),
            bold=True,
            background_normal="",
            background_color=COLORS["card"],
            color=COLORS["text"],
            on_press=lambda _b: self.app_ref.go_to("home"),
        )
        topbar.add_widget(self.btn_back)

        brand_lbl = Label(
            text="+  ЛечилкаGPT",
            font_name=APP_FONT,
            font_size=dp(16),
            bold=True,
            color=COLORS["text"],
            halign="left",
            valign="middle",
        )
        brand_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        topbar.add_widget(brand_lbl)

        self.profile_badge = Button(
            text="Гость",
            font_name=APP_FONT,
            size_hint=(None, None),
            size=(dp(120), dp(34)),
            font_size=dp(11),
            bold=True,
            background_normal="",
            background_color=COLORS["card"],
            color=COLORS["muted"],
            on_press=lambda _b: self.app_ref.on_badge_click(),
        )
        topbar.add_widget(self.profile_badge)
        root.add_widget(topbar)

        scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.body = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=[dp(16), dp(14), dp(16), dp(28)],
            spacing=dp(10),
        )
        self.body.bind(minimum_height=self.body.setter("height"))

        self.body.add_widget(make_label(title_tag, size=11, color=COLORS["accent"], bold=True))
        self.body.add_widget(make_label(heading, size=22, color=COLORS["text"], bold=True))

        scroll.add_widget(self.body)
        root.add_widget(scroll)
        self.add_widget(root)

    def _sync_topbar(self, inst, _val):
        self._tb_rect.pos = inst.pos
        self._tb_rect.size = inst.size
        self._tb_line.points = [inst.x, inst.y, inst.x + inst.width, inst.y]

    def refresh_header(self, user: dict | None, show_back: bool):
        self.btn_back.opacity = 1.0 if (user and show_back) else 0.0
        self.btn_back.disabled = not (user and show_back)
        if user:
            short_name = user.get("name") or user.get("fio", "Профиль")
            self.profile_badge.text = f"● {short_name}"
            self.profile_badge.background_color = COLORS["accent_soft"]
            self.profile_badge.color = COLORS["accent"]
        else:
            self.profile_badge.text = "Гость"
            self.profile_badge.background_color = COLORS["card"]
            self.profile_badge.color = COLORS["muted"]


class LoginScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "ЛЕЧИЛКАGPT • ВХОД", "Вход в аккаунт", **kwargs)

        card = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        card.bind(minimum_height=card.setter("height"))

        card.add_widget(make_label("ФИО *", size=12, color=COLORS["muted"], bold=True))
        self.fio_input = make_input("Иван Иванов")
        card.add_widget(self.fio_input)

        card.add_widget(make_label("СНИЛС *", size=12, color=COLORS["muted"], bold=True))
        self.snils_input = make_input("123-456-789 01")
        self.snils_input.bind(text=self._on_snils_change)
        card.add_widget(self.snils_input)

        card.add_widget(make_label("Пароль *", size=12, color=COLORS["muted"], bold=True))
        self.pass_input = make_input("Введите пароль", password=True)
        card.add_widget(self.pass_input)

        cb_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(6))
        self.show_cb = CheckBox(size_hint=(None, None), size=(dp(24), dp(24)))
        self.show_cb.bind(active=lambda _cb, val: setattr(self.pass_input, "password", not val))
        cb_row.add_widget(self.show_cb)
        cb_row.add_widget(make_label("Показать пароль", size=12, color=COLORS["muted"]))
        card.add_widget(cb_row)

        card.add_widget(make_primary_button("Войти", self._submit_login))
        card.add_widget(make_secondary_button("Регистрация нового аккаунта", lambda: self.app_ref.go_to("register")))

        self.body.add_widget(card)

    def _on_snils_change(self, inst, value):
        formatted = format_snils(normalize_snils(value))
        if value != formatted:
            inst.text = formatted
            inst.cursor = (len(formatted), 0)

    def _submit_login(self):
        self.app_ref.login(self.fio_input.text, self.snils_input.text, self.pass_input.text)


class RegisterScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "РЕГИСТРАЦИЯ", "Создание аккаунта", **kwargs)

        card = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        card.bind(minimum_height=card.setter("height"))

        fields = [
            ("Имя *", "Например: Иван", "name"),
            ("Фамилия *", "Например: Иванов", "surname"),
            ("СНИЛС *", "123-456-789 01", "snils"),
            ("Телефон *", "+7 (999) 123-45-67", "phone"),
            ("Страна *", "Россия", "country"),
            ("Город проживания *", "Самара", "city"),
            ("Прописка *", "ул. Примерная, д. 10, кв. 5", "address"),
            ("Заболевания *", "Нет / укажите при наличии", "diseases"),
            ("Пароль (от 4 символов) *", "Введите пароль", "password"),
            ("Повторите пароль *", "Повторите пароль", "password_confirm"),
        ]
        self.inputs = {}
        for label_txt, hint_txt, key in fields:
            card.add_widget(make_label(label_txt, size=12, color=COLORS["muted"], bold=True))
            inp = make_input(hint_txt, password=("password" in key))
            if key == "snils":
                inp.bind(text=self._format_snils)
            self.inputs[key] = inp
            card.add_widget(inp)

        card.add_widget(make_primary_button("Зарегистрироваться", self._submit_register))
        card.add_widget(make_secondary_button("Уже есть аккаунт — войти", lambda: self.app_ref.go_to("login")))
        self.body.add_widget(card)

    def _format_snils(self, inst, value):
        formatted = format_snils(normalize_snils(value))
        if value != formatted:
            inst.text = formatted
            inst.cursor = (len(formatted), 0)

    def _submit_register(self):
        self.app_ref.register({k: v.text for k, v in self.inputs.items()})

    def clear_fields(self):
        for inp in self.inputs.values():
            inp.text = ""


class HomeScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "ГЛАВНАЯ", "Карманный центр здоровья", **kwargs)

        self.allergy_box = StyledCard(
            orientation="vertical",
            bg_color=COLORS["danger_bg"],
            size_hint_y=None,
            padding=dp(12),
        )
        self.allergy_box.bind(minimum_height=self.allergy_box.setter("height"))
        self.allergy_lbl = make_label("", size=13, color=COLORS["danger_text"], bold=True)
        self.allergy_box.add_widget(self.allergy_lbl)
        self.body.add_widget(self.allergy_box)

        modules = [
            ("Дневник питания", "Ежедневный контроль рациона и калорий.", "food_diary"),
            ("Трекер глюкозы", "Мониторинг уровня сахара и график.", "glucose"),
            ("Электронная медкарта", "Болезни пациента и результаты обследований.", "medcard"),
            ("Счётчик шагов", "Ручной ввод шагов и контроль активности.", "steps"),
            ("Время сна", "Учёт времени отхода ко сну и пробуждения.", "sleep"),
        ]
        for title, desc, screen_name in modules:
            c = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(14), spacing=dp(6))
            c.bind(minimum_height=c.setter("height"))
            c.add_widget(make_label(title, size=16, color=COLORS["text"], bold=True))
            c.add_widget(make_label(desc, size=12, color=COLORS["muted"]))
            btn = make_secondary_button("Открыть", lambda target=screen_name: self.app_ref.go_to(target))
            c.add_widget(btn)
            self.body.add_widget(c)

    def refresh_data(self, user: dict | None):
        allergy = (user or {}).get("allergy", "").strip()
        none_vals = {"", "нет", "не указано", "не указаны", "отсутствует", "нет аллергии", "-"}
        if allergy and allergy.lower() not in none_vals:
            self.allergy_lbl.text = f"⚠ Аллергия: {allergy}"
            self.allergy_box.height = dp(44)
            self.allergy_box.opacity = 1.0
        else:
            self.allergy_lbl.text = ""
            self.allergy_box.height = 0
            self.allergy_box.opacity = 0.0


class FoodDiaryScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "ДНЕВНИК ПИТАНИЯ", "Контроль рациона", **kwargs)

        form = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        form.bind(minimum_height=form.setter("height"))

        form.add_widget(make_label("Приём пищи *", size=12, color=COLORS["muted"], bold=True))
        self.meal_spinner = Spinner(
            text="Завтрак",
            font_name=APP_FONT,
            values=["Завтрак", "Обед", "Ужин", "Перекус"],
            size_hint_y=None,
            height=dp(40),
            background_normal="",
            background_color=COLORS["white"],
            color=COLORS["text"],
        )
        form.add_widget(self.meal_spinner)

        form.add_widget(make_label("Блюдо / продукты *", size=12, color=COLORS["muted"], bold=True))
        self.dish_in = make_input("Например: Овсянка на воде с ягодами")
        form.add_widget(self.dish_in)

        form.add_widget(make_label("Калории (ккал) *", size=12, color=COLORS["muted"], bold=True))
        self.kcal_in = make_input("Например: 320")
        form.add_widget(self.kcal_in)

        form.add_widget(make_label("Комментарий", size=12, color=COLORS["muted"], bold=True))
        self.note_in = make_input("Необязательно")
        form.add_widget(self.note_in)

        form.add_widget(make_primary_button("Сохранить запись", self._save))
        self.body.add_widget(form)

        hist_card = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(6))
        hist_card.bind(minimum_height=hist_card.setter("height"))
        hist_card.add_widget(make_label("История записей", size=15, color=COLORS["text"], bold=True))
        self.hist_lbl = make_label("", size=12, color=COLORS["text"])
        hist_card.add_widget(self.hist_lbl)
        self.body.add_widget(hist_card)

    def _save(self):
        dish = self.dish_in.text.strip()
        kcal_raw = self.kcal_in.text.strip()
        if not dish:
            show_alert("Ошибка", "Укажите блюдо или продукты.")
            return
        if not kcal_raw.isdigit() or int(kcal_raw) <= 0:
            show_alert("Неверные данные", "Укажите калории положительным числом.")
            return
        self.app_ref.add_food_entry(self.meal_spinner.text, dish, int(kcal_raw), self.note_in.text.strip())
        self.dish_in.text = ""
        self.kcal_in.text = ""
        self.note_in.text = ""

    def refresh_data(self, user: dict | None):
        entries = (user or {}).get("food_diary", [])
        if not entries:
            self.hist_lbl.text = "Записей пока нет."
            return
        total = sum(int(e.get("calories", 0)) for e in entries)
        lines = [f"Всего калорий: {total} ккал", "-" * 28]
        for e in reversed(entries):
            row = f"[{e.get('time', '')}] {e.get('meal_type', '')}: {e.get('dish', '')} — {e.get('calories', 0)} ккал"
            if e.get("note"):
                row += f" ({e.get('note')})"
            lines.append(row)
        self.hist_lbl.text = "\n".join(lines)


class GlucoseScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "ТРЕКЕР ГЛЮКОЗЫ", "Уровень сахара в крови", **kwargs)

        form = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        form.bind(minimum_height=form.setter("height"))

        form.add_widget(make_label("Уровень глюкозы (ммоль/л) *", size=12, color=COLORS["muted"], bold=True))
        self.val_in = make_input("Например: 05.40 или 6.25")
        form.add_widget(self.val_in)

        form.add_widget(make_label("Дата и время замера *", size=12, color=COLORS["muted"], bold=True))
        self.dt_in = make_input("ДД.ММ.ГГГГ ЧЧ:ММ")
        form.add_widget(self.dt_in)

        form.add_widget(make_label("Время относительно еды", size=12, color=COLORS["muted"], bold=True))
        self.ctx_spinner = Spinner(
            text="Натощак",
            font_name=APP_FONT,
            values=["Натощак", "До еды", "После еды (2 ч)", "Перед сном", "Другое"],
            size_hint_y=None,
            height=dp(40),
            background_normal="",
            background_color=COLORS["white"],
            color=COLORS["text"],
        )
        form.add_widget(self.ctx_spinner)

        form.add_widget(make_label("Комментарий", size=12, color=COLORS["muted"], bold=True))
        self.note_in = make_input("Необязательно")
        form.add_widget(self.note_in)

        form.add_widget(make_primary_button("Сохранить замер", self._save))
        self.body.add_widget(form)

        chart_card = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        chart_card.bind(minimum_height=chart_card.setter("height"))

        self.avg_lbl = make_label("Средний уровень: --", size=14, color=COLORS["accent"], bold=True)
        chart_card.add_widget(self.avg_lbl)

        self.chart = GlucoseChartWidget(size_hint_y=None, height=dp(170))
        chart_card.add_widget(self.chart)

        self.hist_lbl = make_label("", size=12, color=COLORS["text"])
        chart_card.add_widget(self.hist_lbl)
        self.body.add_widget(chart_card)

    def _save(self):
        raw_val = self.val_in.text.strip().replace(",", ".")
        try:
            g_val = float(raw_val)
        except ValueError:
            show_alert("Неверные данные", "Укажите уровень глюкозы числом (например: 5.40).")
            return
        if g_val <= 0 or g_val > 50:
            show_alert("Неверные данные", "Значение должно быть от 0 до 50 ммоль/л.")
            return
        parsed_dt = self.app_ref.parse_dt(self.dt_in.text.strip())
        if not parsed_dt:
            show_alert("Неверная дата", "Формат даты и времени: ДД.ММ.ГГГГ ЧЧ:ММ.")
            return

        self.app_ref.add_glucose_entry(
            round(g_val, 2),
            parsed_dt.strftime("%d.%m.%Y %H:%M"),
            self.ctx_spinner.text,
            self.note_in.text.strip(),
        )
        self.val_in.text = ""
        self.note_in.text = ""
        self.dt_in.text = datetime.now().strftime("%d.%m.%Y %H:%M")

    def refresh_data(self, user: dict | None):
        if not self.dt_in.text.strip():
            self.dt_in.text = datetime.now().strftime("%d.%m.%Y %H:%M")
        entries = list((user or {}).get("glucose_logs", []))
        entries.sort(key=lambda x: self.app_ref.parse_dt(x.get("datetime", "")) or datetime.min)
        self.chart.set_entries(entries)

        if len(entries) < 2:
            self.avg_lbl.text = "Средний уровень: --"
        else:
            avg_v = sum(float(e.get("value", 0.0)) for e in entries) / len(entries)
            self.avg_lbl.text = f"Средний уровень: {avg_v:05.2f} ммоль/л"

        if not entries:
            self.hist_lbl.text = "Измерений пока нет."
            return
        lines = [
            f"[{e.get('datetime', '')}] {float(e.get('value', 0.0)):05.2f} ммоль/л • {e.get('context', '')}"
            + (f" ({e.get('note')})" if e.get("note") else "")
            for e in reversed(entries)
        ]
        self.hist_lbl.text = "\n".join(lines)


class StepsScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "СЧЁТЧИК ШАГОВ", "Ручной ввод шагов", **kwargs)

        form = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        form.bind(minimum_height=form.setter("height"))

        form.add_widget(make_label("Количество шагов *", size=12, color=COLORS["muted"], bold=True))
        self.steps_in = make_input("Например: 7500")
        form.add_widget(self.steps_in)

        form.add_widget(make_label("Дата и время *", size=12, color=COLORS["muted"], bold=True))
        self.dt_in = make_input("ДД.ММ.ГГГГ ЧЧ:ММ")
        form.add_widget(self.dt_in)

        form.add_widget(make_label("Комментарий", size=12, color=COLORS["muted"], bold=True))
        self.note_in = make_input("Необязательно: прогулка, тренировка")
        form.add_widget(self.note_in)

        form.add_widget(make_primary_button("Сохранить шаги", self._save))
        self.body.add_widget(form)

        hist_card = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(6))
        hist_card.bind(minimum_height=hist_card.setter("height"))
        hist_card.add_widget(make_label("История шагов", size=15, color=COLORS["text"], bold=True))
        self.hist_lbl = make_label("", size=12, color=COLORS["text"])
        hist_card.add_widget(self.hist_lbl)
        self.body.add_widget(hist_card)

    def _save(self):
        raw_steps = self.steps_in.text.strip().replace(" ", "")
        if not raw_steps.isdigit() or int(raw_steps) <= 0:
            show_alert("Неверные данные", "Введите количество шагов положительным числом.")
            return
        parsed_dt = self.app_ref.parse_dt(self.dt_in.text.strip())
        if not parsed_dt:
            show_alert("Неверная дата", "Формат даты и времени: ДД.ММ.ГГГГ ЧЧ:ММ.")
            return
        self.app_ref.add_steps_entry(int(raw_steps), parsed_dt.strftime("%d.%m.%Y %H:%M"), self.note_in.text.strip())
        self.steps_in.text = ""
        self.note_in.text = ""
        self.dt_in.text = datetime.now().strftime("%d.%m.%Y %H:%M")

    def refresh_data(self, user: dict | None):
        if not self.dt_in.text.strip():
            self.dt_in.text = datetime.now().strftime("%d.%m.%Y %H:%M")
        entries = (user or {}).get("steps_logs", [])
        if not entries:
            self.hist_lbl.text = "Записей о шагах пока нет."
            return
        total = sum(int(e.get("steps", 0)) for e in entries)
        lines = [f"Всего шагов: {total}", "-" * 28]
        for e in reversed(entries):
            row = f"[{e.get('datetime', '')}] {int(e.get('steps', 0))} шагов"
            if e.get("note"):
                row += f" ({e.get('note')})"
            lines.append(row)
        self.hist_lbl.text = "\n".join(lines)


class SleepScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "ВРЕМЯ СНА", "Отслеживание сна", **kwargs)

        form = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        form.bind(minimum_height=form.setter("height"))

        form.add_widget(make_label("Когда уснул (дата и время) *", size=12, color=COLORS["muted"], bold=True))
        self.sleep_in = make_input("ДД.ММ.ГГГГ ЧЧ:ММ")
        form.add_widget(self.sleep_in)

        form.add_widget(make_label("Когда встал (дата и время) *", size=12, color=COLORS["muted"], bold=True))
        self.wake_in = make_input("ДД.ММ.ГГГГ ЧЧ:ММ")
        form.add_widget(self.wake_in)

        form.add_widget(make_label("Комментарий", size=12, color=COLORS["muted"], bold=True))
        self.note_in = make_input("Необязательно: качество сна")
        form.add_widget(self.note_in)

        form.add_widget(make_primary_button("Сохранить сон", self._save))
        self.body.add_widget(form)

        hist_card = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(6))
        hist_card.bind(minimum_height=hist_card.setter("height"))
        hist_card.add_widget(make_label("История сна", size=15, color=COLORS["text"], bold=True))
        self.hist_lbl = make_label("", size=12, color=COLORS["text"])
        hist_card.add_widget(self.hist_lbl)
        self.body.add_widget(hist_card)

    def _save(self):
        s_dt = self.app_ref.parse_dt(self.sleep_in.text.strip())
        w_dt = self.app_ref.parse_dt(self.wake_in.text.strip())
        if not s_dt:
            show_alert("Ошибка", "Укажите время когда уснул в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
            return
        if not w_dt:
            show_alert("Ошибка", "Укажите время когда встал в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
            return
        if w_dt <= s_dt:
            show_alert("Ошибка", "Время пробуждения должно быть позже времени засыпания.")
            return
        dur_min = int((w_dt - s_dt).total_seconds() // 60)
        self.app_ref.add_sleep_entry(
            s_dt.strftime("%d.%m.%Y %H:%M"),
            w_dt.strftime("%d.%m.%Y %H:%M"),
            dur_min,
            self.note_in.text.strip(),
        )
        self.note_in.text = ""

    def refresh_data(self, user: dict | None):
        if not self.sleep_in.text.strip() and not self.wake_in.text.strip():
            now = datetime.now()
            prev = (now - timedelta(days=1)).replace(hour=23, minute=0, second=0, microsecond=0)
            self.sleep_in.text = prev.strftime("%d.%m.%Y %H:%M")
            self.wake_in.text = now.strftime("%d.%m.%Y %H:%M")

        entries = (user or {}).get("sleep_logs", [])
        if not entries:
            self.hist_lbl.text = "Записей о сне пока нет."
            return
        avg_min = round(sum(int(e.get("duration_min", 0)) for e in entries) / len(entries))
        lines = [f"Средняя длительность: {format_duration_minutes(avg_min)}", "-" * 28]
        for e in reversed(entries):
            dur = format_duration_minutes(int(e.get("duration_min", 0)))
            row = f"[{e.get('sleep_dt', '')} -> {e.get('wake_dt', '')}] {dur}"
            if e.get("note"):
                row += f" ({e.get('note')})"
            lines.append(row)
        self.hist_lbl.text = "\n".join(lines)


class MedcardScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "ЭЛЕКТРОННАЯ МЕДКАРТА", "Болезни и обследования", **kwargs)

        form = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        form.bind(minimum_height=form.setter("height"))

        form.add_widget(make_label("Болезни пациента *", size=12, color=COLORS["muted"], bold=True))
        self.diseases_in = make_input("Например: Гипертония")
        form.add_widget(self.diseases_in)

        form.add_widget(make_label("Обследование / анализ *", size=12, color=COLORS["muted"], bold=True))
        self.exam_title_in = make_input("Например: HbA1c")
        form.add_widget(self.exam_title_in)

        form.add_widget(make_label("Результат обследования *", size=12, color=COLORS["muted"], bold=True))
        self.exam_res_in = make_input("Например: 5.8% (норма)")
        form.add_widget(self.exam_res_in)

        form.add_widget(make_label("Комментарий врача", size=12, color=COLORS["muted"], bold=True))
        self.exam_note_in = make_input("Необязательно")
        form.add_widget(self.exam_note_in)

        form.add_widget(make_primary_button("Сохранить запись", self._save))
        self.body.add_widget(form)

        hist_card = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(6))
        hist_card.bind(minimum_height=hist_card.setter("height"))
        hist_card.add_widget(make_label("Данные медкарты", size=15, color=COLORS["text"], bold=True))
        self.hist_lbl = make_label("", size=12, color=COLORS["text"])
        hist_card.add_widget(self.hist_lbl)
        self.body.add_widget(hist_card)

    def _save(self):
        diseases = self.diseases_in.text.strip()
        title = self.exam_title_in.text.strip()
        res = self.exam_res_in.text.strip()
        note = self.exam_note_in.text.strip()
        if not diseases:
            show_alert("Ошибка", "Укажите заболевания пациента.")
            return
        if not title and not res:
            self.app_ref.update_diseases(diseases)
            return
        if not title or not res:
            show_alert("Ошибка", "Укажите название и результат обследования.")
            return
        self.app_ref.add_medcard_exam(diseases, title, res, note)
        self.exam_title_in.text = ""
        self.exam_res_in.text = ""
        self.exam_note_in.text = ""

    def refresh_data(self, user: dict | None):
        if not user:
            return
        self.diseases_in.text = user.get("diseases", "")
        lines = [
            f"Пациент: {user.get('fio', '')} ({user.get('snils', '')})",
            f"Болезни: {user.get('diseases', 'Не указаны')}",
            "-" * 28,
        ]
        for ex in reversed(user.get("exams", [])):
            row = f"[{ex.get('date', '')}] {ex.get('title', '')}: {ex.get('result', '')}"
            if ex.get("note"):
                row += f" ({ex.get('note')})"
            lines.append(row)
        self.hist_lbl.text = "\n".join(lines)


class RemindersScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "УМНЫЕ УВЕДОМЛЕНИЯ", "Напоминания пациента", **kwargs)

        form = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        form.bind(minimum_height=form.setter("height"))

        form.add_widget(make_label("Напоминание *", size=12, color=COLORS["muted"], bold=True))
        self.title_in = make_input("Например: Принять таблетку")
        form.add_widget(self.title_in)

        form.add_widget(make_label("Время *", size=12, color=COLORS["muted"], bold=True))
        self.time_in = make_input("Например: 08:30 или 20:00")
        form.add_widget(self.time_in)

        form.add_widget(make_label("Когда повторять напоминание *", size=12, color=COLORS["muted"], bold=True))
        self.repeat_spinner = Spinner(
            text="Ежедневно",
            font_name=APP_FONT,
            values=["Ежедневно", "По будням", "По выходным", "Один раз"],
            size_hint_y=None,
            height=dp(40),
            background_normal="",
            background_color=COLORS["white"],
            color=COLORS["text"],
        )
        form.add_widget(self.repeat_spinner)

        form.add_widget(make_label("Комментарий", size=12, color=COLORS["muted"], bold=True))
        self.note_in = make_input("Необязательно")
        form.add_widget(self.note_in)

        form.add_widget(make_primary_button("Добавить напоминание", self._add))
        form.add_widget(make_secondary_button("Очистить список", self.app_ref.clear_reminders, danger=True))
        self.body.add_widget(form)

        list_card = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(6))
        list_card.bind(minimum_height=list_card.setter("height"))
        list_card.add_widget(make_label("Сохранённые напоминания", size=15, color=COLORS["text"], bold=True))
        self.list_lbl = make_label("", size=12, color=COLORS["text"])
        list_card.add_widget(self.list_lbl)
        self.body.add_widget(list_card)

    def _add(self):
        title = self.title_in.text.strip()
        raw_t = self.time_in.text.strip()
        if not title:
            show_alert("Ошибка", "Введите текст напоминания.")
            return
        parsed_t = None
        for fmt in ("%H:%M", "%H.%M"):
            try:
                parsed_t = datetime.strptime(raw_t, fmt).strftime("%H:%M")
                break
            except ValueError:
                continue
        if not parsed_t:
            show_alert("Неверное время", "Введите время в формате ЧЧ:ММ (например: 08:30).")
            return

        self.app_ref.add_reminder(parsed_t, title, self.repeat_spinner.text, self.note_in.text.strip())
        self.title_in.text = ""
        self.time_in.text = ""
        self.note_in.text = ""

    def refresh_data(self, user: dict | None):
        reminders = (user or {}).get("reminders", [])
        if not reminders:
            self.list_lbl.text = "Напоминаний пока нет."
            return
        lines = []
        for idx, r in enumerate(reminders, start=1):
            row = f"{idx}. [{r.get('time', '')}] {r.get('title', '')} • {r.get('repeat', 'Ежедневно')}"
            if r.get("note"):
                row += f" ({r.get('note')})"
            lines.append(row)
        self.list_lbl.text = "\n".join(lines)


class UserProfileScreen(BaseMobileScreen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "ЛИЧНЫЙ ПРОФИЛЬ", "Данные пациента", **kwargs)

        card = StyledCard(orientation="vertical", size_hint_y=None, padding=dp(16), spacing=dp(8))
        card.bind(minimum_height=card.setter("height"))

        card.add_widget(make_label("Имя", size=12, color=COLORS["muted"], bold=True))
        self.name_in = make_input(readonly=True)
        card.add_widget(self.name_in)

        card.add_widget(make_label("Фамилия", size=12, color=COLORS["muted"], bold=True))
        self.surname_in = make_input(readonly=True)
        card.add_widget(self.surname_in)

        card.add_widget(make_label("Телефон *", size=12, color=COLORS["muted"], bold=True))
        self.phone_in = make_input("+7 (999) 123-45-67")
        card.add_widget(self.phone_in)

        card.add_widget(make_label("Страна *", size=12, color=COLORS["muted"], bold=True))
        self.country_in = make_input("Россия")
        card.add_widget(self.country_in)

        card.add_widget(make_label("Город проживания *", size=12, color=COLORS["muted"], bold=True))
        self.city_in = make_input("Город")
        card.add_widget(self.city_in)

        card.add_widget(make_label("Прописка *", size=12, color=COLORS["muted"], bold=True))
        self.addr_in = make_input("Адрес регистрации")
        card.add_widget(self.addr_in)

        card.add_widget(make_label("Аллергия", size=12, color=COLORS["muted"], bold=True))
        self.allergy_in = make_input("Нет / укажите аллергены")
        card.add_widget(self.allergy_in)

        self.notif_btn = Button(
            text="Умные уведомления (0 нап.) ›",
            font_name=APP_FONT,
            size_hint_y=None,
            height=dp(42),
            font_size=dp(13),
            bold=True,
            background_normal="",
            background_color=COLORS["accent_soft"],
            color=COLORS["accent"],
            on_press=lambda _b: self.app_ref.go_to("reminders"),
        )
        card.add_widget(self.notif_btn)

        card.add_widget(make_primary_button("Сохранить профиль", self._save))
        card.add_widget(make_secondary_button("Выйти из аккаунта", self.app_ref.logout, danger=True))
        self.body.add_widget(card)

    def _save(self):
        self.app_ref.save_user_profile(
            self.phone_in.text.strip(),
            self.country_in.text.strip(),
            self.city_in.text.strip(),
            self.addr_in.text.strip(),
            self.allergy_in.text.strip(),
        )

    def refresh_data(self, user: dict | None):
        if not user:
            return
        self.name_in.text = user.get("name", "")
        self.surname_in.text = user.get("surname", "")
        self.phone_in.text = user.get("phone", "")
        self.country_in.text = user.get("country", "")
        self.city_in.text = user.get("city", "")
        self.addr_in.text = user.get("registration", "")
        self.allergy_in.text = user.get("allergy", "Нет")
        rem_cnt = len(user.get("reminders", []))
        self.notif_btn.text = f"Умные уведомления ({rem_cnt} нап.) ›"


class LechilkaAndroidApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_user: dict | None = None
        self.sm: ScreenManager | None = None

    def build(self):
        self.title = "ЛечилкаGPT"
        self.sm = ScreenManager(transition=SlideTransition(duration=0.18))

        self.sm.add_widget(LoginScreen(self, name="login"))
        self.sm.add_widget(RegisterScreen(self, name="register"))
        self.sm.add_widget(HomeScreen(self, name="home"))
        self.sm.add_widget(FoodDiaryScreen(self, name="food_diary"))
        self.sm.add_widget(GlucoseScreen(self, name="glucose"))
        self.sm.add_widget(MedcardScreen(self, name="medcard"))
        self.sm.add_widget(StepsScreen(self, name="steps"))
        self.sm.add_widget(SleepScreen(self, name="sleep"))
        self.sm.add_widget(RemindersScreen(self, name="reminders"))
        self.sm.add_widget(UserProfileScreen(self, name="user_profile"))

        self.go_to("login")
        return self.sm

    def _storage_dir(self) -> str:
        base = self.user_data_dir or os.getcwd()
        os.makedirs(base, exist_ok=True)
        return base

    def _db_path(self) -> str:
        return os.path.join(self._storage_dir(), DB_FILE)

    def _load_db(self) -> dict:
        p = self._db_path()
        if not os.path.exists(p):
            return {}
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_db(self, db: dict) -> None:
        with open(self._db_path(), "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=4)

    def _export_txt(self, user: dict) -> None:
        ensure_user_defaults(user)
        p_dir = os.path.join(self._storage_dir(), PROFILES_DIR)
        os.makedirs(p_dir, exist_ok=True)
        out_path = os.path.join(p_dir, f"profile_{user['snils_digits']}.txt")

        lines = [
            "ЭЛЕКТРОННАЯ МЕДКАРТА",
            "=" * 36,
            f"ФИО: {user.get('fio', '')}",
            f"СНИЛС: {user.get('snils', '')}",
            f"Телефон: {user.get('phone', '')}",
            f"Страна: {user.get('country', '')}",
            f"Город: {user.get('city', '')}",
            f"Прописка: {user.get('registration', '')}",
            f"Аллергия: {user.get('allergy', 'Нет')}",
            f"Заболевания: {user.get('diseases', '')}",
            "-" * 36,
            "ДНЕВНИК ПИТАНИЯ:",
        ]
        for e in user.get("food_diary", []):
            lines.append(f"  - [{e.get('time', '')}] {e.get('meal_type', '')}: {e.get('dish', '')} ({e.get('calories', 0)} ккал)")

        lines.append("ТРЕКЕР ГЛЮКОЗЫ:")
        for g in user.get("glucose_logs", []):
            lines.append(f"  - [{g.get('datetime', '')}] {float(g.get('value', 0.0)):.2f} ммоль/л ({g.get('context', '')})")

        lines.append("СЧЁТЧИК ШАГОВ:")
        for s in user.get("steps_logs", []):
            lines.append(f"  - [{s.get('datetime', '')}] {int(s.get('steps', 0))} шагов")

        lines.append("ВРЕМЯ СНА:")
        for sl in user.get("sleep_logs", []):
            lines.append(f"  - {sl.get('sleep_dt', '')} -> {sl.get('wake_dt', '')} ({format_duration_minutes(int(sl.get('duration_min', 0)))})")

        lines.append("УМНЫЕ УВЕДОМЛЕНИЯ:")
        for r in user.get("reminders", []):
            lines.append(f"  - [{r.get('time', '')}] {r.get('title', '')} (Повтор: {r.get('repeat', 'Ежедневно')})")

        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    def persist_current_user(self) -> None:
        if not self.current_user:
            return
        ensure_user_defaults(self.current_user)
        db = self._load_db()
        db[self.current_user["snils_digits"]] = self.current_user
        self._save_db(db)
        self._export_txt(self.current_user)

    def parse_dt(self, raw: str) -> datetime | None:
        for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y %H:%M:%S"):
            try:
                return datetime.strptime(raw.strip(), fmt)
            except ValueError:
                continue
        return None

    def on_badge_click(self) -> None:
        if self.current_user:
            self.go_to("user_profile")

    def go_to(self, target_name: str) -> None:
        protected = {"home", "food_diary", "glucose", "medcard", "steps", "sleep", "reminders", "user_profile"}
        if target_name in protected and not self.current_user:
            target_name = "login"

        screen = self.sm.get_screen(target_name)
        if hasattr(screen, "refresh_header"):
            screen.refresh_header(self.current_user, show_back=(target_name != "home"))
        if hasattr(screen, "refresh_data"):
            screen.refresh_data(self.current_user)

        self.sm.current = target_name

    def login(self, fio_raw: str, snils_raw: str, password: str) -> None:
        fio = " ".join((fio_raw or "").strip().split())
        snils_digits = normalize_snils(snils_raw)
        if not fio:
            show_alert("Ошибка", "Введите ФИО.")
            return
        if len(snils_digits) != 11:
            show_alert("Ошибка", "СНИЛС должен содержать 11 цифр.")
            return
        if not password:
            show_alert("Ошибка", "Введите пароль.")
            return

        db = self._load_db()
        user = db.get(snils_digits)
        if not user:
            show_alert("Ошибка входа", "Аккаунт с таким СНИЛС не найден.")
            return
        if " ".join(user.get("fio", "").split()).lower() != fio.lower():
            show_alert("Ошибка входа", "ФИО не совпадает с данными аккаунта.")
            return
        if user.get("password_hash") != hash_password(password):
            show_alert("Ошибка входа", "Неверный пароль.")
            return

        ensure_user_defaults(user)
        self.current_user = user
        self._export_txt(user)
        self.go_to("home")

    def register(self, data: dict) -> None:
        snils_digits = normalize_snils(data.get("snils", ""))
        if len(snils_digits) != 11:
            show_alert("Ошибка", "СНИЛС должен содержать ровно 11 цифр.")
            return

        db = self._load_db()
        if snils_digits in db:
            show_alert("Аккаунт существует", "Такой СНИЛС уже зарегистрирован. Выполните вход.")
            self.go_to("login")
            return

        name = (data.get("name") or "").strip()
        surname = (data.get("surname") or "").strip()
        phone = (data.get("phone") or "").strip()
        country = (data.get("country") or "").strip()
        city = (data.get("city") or "").strip()
        address = (data.get("address") or "").strip()
        diseases = (data.get("diseases") or "").strip()
        pw = data.get("password") or ""
        pw2 = data.get("password_confirm") or ""

        if not all([name, surname, phone, country, city, address, diseases]):
            show_alert("Ошибка", "Заполните все обязательные поля.")
            return
        if len(pw) < 4:
            show_alert("Слабый пароль", "Пароль должен быть не короче 4 символов.")
            return
        if pw != pw2:
            show_alert("Ошибка", "Пароли не совпадают.")
            return

        user = ensure_user_defaults({
            "fio": build_fio(name, surname),
            "name": name,
            "surname": surname,
            "snils": format_snils(snils_digits),
            "snils_digits": snils_digits,
            "phone": phone,
            "country": country,
            "city": city,
            "registration": address,
            "allergy": "Нет",
            "diseases": diseases,
            "exams": [],
            "food_diary": [],
            "glucose_logs": [],
            "reminders": [],
            "steps_logs": [],
            "sleep_logs": [],
            "password_hash": hash_password(pw),
        })
        self.current_user = user
        self.persist_current_user()
        self.sm.get_screen("register").clear_fields()
        show_alert("Готово", f"Аккаунт для {user['fio']} создан!")
        self.go_to("home")

    def logout(self) -> None:
        self.current_user = None
        self.go_to("login")

    def add_food_entry(self, meal_type: str, dish: str, calories: int, note: str) -> None:
        if not self.current_user:
            return
        self.current_user.setdefault("food_diary", []).append({
            "time": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "meal_type": meal_type,
            "dish": dish,
            "calories": calories,
            "note": note,
        })
        self.persist_current_user()
        self.sm.get_screen("food_diary").refresh_data(self.current_user)
        show_alert("Сохранено", "Запись добавлена в дневник питания.")

    def add_glucose_entry(self, value: float, dt_str: str, context: str, note: str) -> None:
        if not self.current_user:
            return
        self.current_user.setdefault("glucose_logs", []).append({
            "value": value,
            "datetime": dt_str,
            "context": context,
            "note": note,
        })
        self.persist_current_user()
        self.sm.get_screen("glucose").refresh_data(self.current_user)
        show_alert("Сохранено", f"Замер {value:05.2f} ммоль/л сохранён.")

    def add_steps_entry(self, steps: int, dt_str: str, note: str) -> None:
        if not self.current_user:
            return
        self.current_user.setdefault("steps_logs", []).append({
            "steps": steps,
            "datetime": dt_str,
            "note": note,
        })
        self.persist_current_user()
        self.sm.get_screen("steps").refresh_data(self.current_user)
        show_alert("Сохранено", f"Добавлено {steps} шагов.")

    def add_sleep_entry(self, sleep_dt: str, wake_dt: str, duration_min: int, note: str) -> None:
        if not self.current_user:
            return
        self.current_user.setdefault("sleep_logs", []).append({
            "sleep_dt": sleep_dt,
            "wake_dt": wake_dt,
            "duration_min": duration_min,
            "note": note,
        })
        self.persist_current_user()
        self.sm.get_screen("sleep").refresh_data(self.current_user)
        show_alert("Сохранено", f"Сон ({format_duration_minutes(duration_min)}) сохранён.")

    def update_diseases(self, diseases: str) -> None:
        if not self.current_user:
            return
        self.current_user["diseases"] = diseases
        self.persist_current_user()
        self.sm.get_screen("medcard").refresh_data(self.current_user)
        show_alert("Сохранено", "Список болезней обновлён.")

    def add_medcard_exam(self, diseases: str, title: str, result: str, note: str) -> None:
        if not self.current_user:
            return
        self.current_user["diseases"] = diseases
        self.current_user.setdefault("exams", []).append({
            "date": datetime.now().strftime("%d.%m.%Y"),
            "title": title,
            "result": result,
            "note": note,
        })
        self.persist_current_user()
        self.sm.get_screen("medcard").refresh_data(self.current_user)
        show_alert("Сохранено", "Результат обследования сохранён.")

    def add_reminder(self, time_str: str, title: str, repeat_mode: str, note: str) -> None:
        if not self.current_user:
            return
        self.current_user.setdefault("reminders", []).append({
            "time": time_str,
            "title": title,
            "repeat": repeat_mode,
            "note": note,
        })
        self.current_user["reminders"].sort(key=lambda x: x.get("time", ""))
        self.persist_current_user()
        self.sm.get_screen("reminders").refresh_data(self.current_user)
        show_alert("Сохранено", "Напоминание добавлено.")

    def clear_reminders(self) -> None:
        if not self.current_user:
            return
        self.current_user["reminders"] = []
        self.persist_current_user()
        self.sm.get_screen("reminders").refresh_data(self.current_user)
        show_alert("Готово", "Список напоминаний очищен.")

    def save_user_profile(self, phone: str, country: str, city: str, address: str, allergy: str) -> None:
        if not self.current_user:
            return
        if len(re.sub(r"\D", "", phone)) < 7:
            show_alert("Неверные данные", "Укажите корректный номер телефона.")
            return
        if not all([country, city, address]):
            show_alert("Неверные данные", "Заполните страну, город и прописку.")
            return

        self.current_user["phone"] = phone
        self.current_user["country"] = country
        self.current_user["city"] = city
        self.current_user["registration"] = address
        self.current_user["allergy"] = allergy if allergy else "Нет"

        self.persist_current_user()
        self.go_to("user_profile")
        show_alert("Сохранено", "Профиль обновлён.")


if __name__ == "__main__":
    LechilkaAndroidApp().run()