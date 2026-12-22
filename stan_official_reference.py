"""Human-only lookup over a small, fixed catalogue of benign official docs."""
import re
import time
from stan_user_preferences import feature_allowed
from html.parser import HTMLParser
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

SOURCES = ("Python", "MDN", "Godot", "Unity", "Roblox", "Unreal")
_PY = "https://docs.python.org/3/"
_MDN = "https://developer.mozilla.org/en-US/docs/Web/"
# Russian descriptions remain available offline; official excerpts are never executed.
_CATALOGUE = {
    "Python": (
        ("Сортировка", _PY+"howto/sorting.html", "Сортировка коллекций: sorted, list.sort, ключи и стабильность.", "сортировка сортировки sorted sort sorting"),
        ("Дата и время", _PY+"library/datetime.html", "Классы для дат, времени, часовых поясов и интервалов.", "дата даты время времени datetime timedelta timezone date time"),
        ("CSV", _PY+"library/csv.html", "Чтение и запись табличных файлов CSV.", "csv таблица таблицы dictreader dictwriter"),
        ("JSON", _PY+"library/json.html", "Преобразование JSON и объектов Python друг в друга.", "json сериализация loads dumps"),
        ("Словари и списки", _PY+"tutorial/datastructures.html", "Работа со списками, словарями, множествами и кортежами.", "список списки словарь словари list dict set tuple коллекции"),
        ("Математические функции", _PY+"library/math.html", "Арифметика и обычные математические функции.", "math математика округление sqrt ceil floor"),
        ("Статистика", _PY+"library/statistics.html", "Среднее, медиана и разброс числовых данных.", "statistics статистика среднее медиана median mean"),
        ("Итераторы", _PY+"library/itertools.html", "Комбинаторы и обработка последовательностей.", "iterator iterators itertools итератор итераторы chain groupby"),
        ("Ошибки и исключения", _PY+"tutorial/errors.html", "Как обрабатывать исключения в обычном Python-коде.", "ошибка ошибки исключения исключение exception exceptions try except"),
    ),
    "MDN": (
        ("CSS Grid", _MDN+"CSS/CSS_grid_layout", "Двумерная раскладка элементов по сетке.", "css grid сетка сетки раскладка"),
        ("CSS Flexbox", _MDN+"CSS/CSS_flexible_box_layout", "Одномерная раскладка, выравнивание и интервалы.", "css flexbox flex выравнивание"),
        ("Array.map", _MDN+"JavaScript/Reference/Global_Objects/Array/map", "Создание нового массива преобразованием каждого элемента.", "array map массив массивы преобразование"),
        ("Array.filter", _MDN+"JavaScript/Reference/Global_Objects/Array/filter", "Отбор элементов массива с помощью функции.", "array filter фильтр фильтрация массив"),
        ("HTML button", _MDN+"HTML/Reference/Elements/button", "Семантическая кнопка HTML и её базовые атрибуты.", "html button кнопка кнопки aria"),
        ("HTML table", _MDN+"HTML/Reference/Elements/table", "Создание семантической таблицы на странице.", "html table таблица таблицы"),
    ),
    "Godot": (
        ("Пауза игры", "https://docs.godotengine.org/en/stable/tutorials/scripting/pausing_games.html", "SceneTree.paused и режим обработки узлов позволяют реализовать паузу в собственной игре.", "pause пауза меню"),
        ("Сигналы", "https://docs.godotengine.org/en/stable/getting_started/step_by_step/signals.html", "Сигналы связывают события узлов, включая нажатия кнопок.", "signals сигнал сигналы кнопка"),
        ("GDScript", "https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_basics.html", "Основы языка GDScript и структуры сценариев Godot.", "gdscript godot"),
    ),
    "Unity": (
        ("Time.timeScale", "https://docs.unity.com/en-us/engine/6000.0/script-reference/unityengine/time/timescale", "Масштаб игрового времени используется для паузы и изменения скорости времени собственного проекта.", "timescale pause пауза"),
        ("UI Toolkit", "https://docs.unity.com/en-us/engine/6000.0/manual/uitoolkits/uielements", "Официальное руководство по созданию интерфейса Unity.", "uitoolkit ui интерфейс меню"),
    ),
    "Roblox": (
        ("Roblox Studio: интерфейс", "https://create.roblox.com/docs/ui", "Стандартные ScreenGui и GuiObject для интерфейса собственной игры в Studio.", "roblox studio интерфейс"),
        ("Roblox Studio: кнопки", "https://create.roblox.com/docs/ui/buttons", "Официальное руководство по TextButton, ImageButton и событию Activated.", "buttons button кнопка"),
    ),
    "Unreal": (
        ("Unreal: UI и HUD", "https://dev.epicgames.com/documentation/en-us/unreal-engine/user-interfaces-and-huds-in-unreal-engine", "Обзор средств UMG и Slate для интерфейса собственного проекта.", "umg hud ui интерфейс"),
        ("Unreal: UMG", "https://dev.epicgames.com/documentation/en-us/unreal-engine/umg-ui-designer-quick-start-guide-in-unreal-engine", "Руководство по созданию базовых виджетов UI.", "widgets widget меню"),
    ),
}
_WORDS = re.compile(r"[^\W_]+", re.UNICODE)
_STOP = frozenset("как что для делать сделать в на с и по документация python js javascript mdn how to a an the in with reference".split())


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _Description(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.description = ""

    def handle_starttag(self, tag, attrs):
        if tag != "meta" or self.description:
            return
        attrs = dict(attrs)
        if (attrs.get("name") or attrs.get("property") or "").lower() in ("description", "og:description"):
            self.description = " ".join((attrs.get("content") or "").split())[:130]


_ALLOWED = frozenset(url for rows in _CATALOGUE.values() for _, url, _, _ in rows)
_FALLBACK = "Локальный указатель · "
_LIVE = "Описание с официального сайта · "


def _live_description(url):
    if not feature_allowed("official_network"):
        return ""
    if url not in _ALLOWED:
        return ""
    # No redirect, credentials, proxy, project data, or model output.
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    request = Request(url, headers={"Accept": "text/html", "User-Agent": "Stan-Reference/1.0"})
    try:
        until = time.monotonic() + 2.5
        with opener.open(request, timeout=1.5) as response:
            if response.geturl() != url or response.headers.get_content_type() != "text/html":
                return ""
            parser = _Description()
            for _ in range(16):
                if time.monotonic() > until:
                    break
                chunk = response.read1(4096)
                if not chunk:
                    break
                parser.feed(chunk.decode("utf-8", errors="replace"))
                if parser.description:
                    return parser.description
    except (OSError, URLError, ValueError):
        return ""
    return ""


def search_official(source, query):
    """Return up to three approved article links for a matching reference topic."""
    if source not in _CATALOGUE:
        raise ValueError("Неизвестный источник.")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Введи тему, например «сортировка» или «CSS Grid».")
    if len(query) > 90 or not re.fullmatch(r"[\w\s.-]+", query, re.UNICODE):
        return []
    tokens = set(_WORDS.findall(query.casefold())) - _STOP
    if not tokens or len(tokens) > 4:
        return []
    ranked = []
    for title, url, summary, keys in _CATALOGUE[source]:
        if tokens <= set(keys.split()):
            ranked.append((title, url, summary))
    rows = []
    for i, (title, url, summary) in enumerate(ranked[:3]):
        live = _live_description(url) if i == 0 else ""
        rows.append((title, url, (_LIVE+live) if live else (_FALLBACK+summary)))
    return rows

