import functools  # для functools.wraps в декораторах
import random     # чтобы проверить retry

#Задание 1. Фабрики фильтров
def create_priority_filter(min_priority: int):  # фабрика, принимает минимальный приоритет
    def priority_filter(tasks):  # вложенная функция, она запоминает min_priority
        return [t for t in tasks if t["priority"] >= min_priority]  # оставляем где приоритет не ниже
    priority_filter.__name__ = f"priority_filter(>={min_priority})"  # даю имя, чтобы в истории было понятно
    return priority_filter  # возвращаем саму функцию без скобок

def create_status_filter(status: str):  # фабрика для фильтра по статусу
    def status_filter(tasks):  # запоминает status
        return [t for t in tasks if t["status"] == status]  # берём только с нужным статусом
    status_filter.__name__ = f"status_filter({status})"  # имя с параметром
    return status_filter

def create_deadline_filter(days_left: int):  # фабрика для фильтра по дедлайну
    def deadline_filter(tasks):  # запоминает days_left
        return [t for t in tasks if t["days_left"] <= days_left]  # осталось не больше days_left дней
    deadline_filter.__name__ = f"deadline_filter(<={days_left}d)"  # имя с параметром
    return deadline_filter

def create_pipeline(filters):  # склеивает несколько фильтров в один
    filters = list(filters)  # делаю копию списка
    def pipeline(tasks):  # запоминает список filters
        result = tasks  # сначала берём все задачи
        for f in filters:  # идём слева направо
            result = f(result)  # результат передаём в следующий фильтр
        return result  # то что осталось в конце
    pipeline.__name__ = "pipeline"  # имя для логов
    return pipeline

#Задание 2. Декораторы
def log_calls(func):  # декоратор принимает функцию
    @functools.wraps(func)  # чтобы не потерять имя и docstring
    def wrapper(*args, **kwargs):  # args и kwargs чтобы работало с любой функцией
        print(f"[LOG] Вызов '{func.__name__}' с аргументами {args}"
              + (f" и {kwargs}" if kwargs else ""))  # пишем имя и аргументы
        result = func(*args, **kwargs)  # вызываем настоящую функцию
        print(f"[LOG] Результат: {result}")  # пишем что вернулось
        return result  # обязательно возвращаем результат
    return wrapper

def count_calls(func):  # считаем сколько раз вызвали функцию
    @functools.wraps(func)  # сохраняем метаданные
    def wrapper(*args, **kwargs):
        wrapper.call_count += 1  # +1 при каждом вызове
        return func(*args, **kwargs)  # вызываем функцию
    wrapper.call_count = 0  # ставим 0 тут, снаружи wrapper, иначе будет обнуляться
    return wrapper  # теперь можно писать func.call_count

def retry(times=3):  # декоратор с параметром, поэтому три уровня
    def decorator(func):  # второй уровень, сам декоратор
        @functools.wraps(func)  # метаданные
        def wrapper(*args, **kwargs):  # третий уровень, обёртка
            last_exception = None  # тут запоминаем последнюю ошибку
            for _ in range(times):  # пробуем times раз
                try:
                    return func(*args, **kwargs)  # получилось, сразу выходим
                except Exception as e:  # если упало
                    last_exception = e  # запоминаем ошибку и пробуем снова
            raise last_exception  # все попытки неудачные, кидаем последнюю ошибку
        return wrapper
    return decorator

#Задание 3. Класс TaskBoard
class TaskBoard:  # доска задач
    def __init__(self, tasks):  # принимаем список задач
        self._tasks = list(tasks)  # текущие задачи
        self._history = []  # сюда пишем имена применённых фильтров

    def __call__(self, filter_func):  # чтобы можно было вызвать board(фильтр)
        self._tasks = filter_func(self._tasks)  # меняем сам объект
        self._history.append(filter_func.__name__)  # добавляем имя фильтра в историю
        return self  # возвращаю self, так удобнее

    def __len__(self):  # сколько задач на доске
        return len(self._tasks)

    def __str__(self):  # красивый вывод
        first = self._tasks[:3]  # берём первые 3 задачи
        lines = [f"  - {t['title']} (приоритет {t['priority']}, {t['status']}, "
                 f"{t['days_left']} дн.)" for t in first]  # по строке на задачу
        more = f"\n  ... и ещё {len(self._tasks) - 3}" if len(self._tasks) > 3 else ""  # если задач больше трёх
        return f"TaskBoard: {len(self._tasks)} задач\n" + "\n".join(lines) + more

    def history(self):  # метод истории
        return list(self._history)  # возвращаем список имён фильтров

#Задание 4. Класс TaskPipeline
class TaskPipeline:  # конвейер
    def __init__(self, filters):  # принимает список фильтров
        self._filters = list(filters)  # сохраняем

    def process(self, tasks):  # прогоняем задачи через все фильтры
        current = tasks  # начинаем с исходных задач
        for f in self._filters:  # по порядку
            current = f(current)  # применяем фильтр
            print(f"[{f.__name__}] -> {[t['title'] for t in current]}")  # печатаем имя фильтра и что осталось
        return current  # итог

    def __len__(self):  # сколько фильтров
        return len(self._filters)

    def __iter__(self):  # перебор самих фильтров
        return iter(self._filters)

#Демонстрация
if __name__ == "__main__":
    tasks = [  # тестовые задачи
        {"title": "Починить баг",     "priority": 5, "status": "open", "days_left": 1},
        {"title": "Написать тесты",   "priority": 3, "status": "open", "days_left": 4},
        {"title": "Обновить доки",    "priority": 2, "status": "done", "days_left": 10},
        {"title": "Релиз версии 2.0", "priority": 4, "status": "open", "days_left": 2},
        {"title": "Рефакторинг",      "priority": 1, "status": "open", "days_left": 20},
    ]

    print("===== Задание 1 =====")
    f1 = create_priority_filter(3)  # первый фильтр
    f2 = create_priority_filter(5)  # второй, с другим параметром
    print(len(f1(tasks)), len(f2(tasks)))  # получается 3 и 1, значит фильтры независимы
    pipe = create_pipeline([create_status_filter("open"), create_deadline_filter(5)])  # два фильтра в одном
    print([t["title"] for t in pipe(tasks)])  # open и не больше 5 дней

    print("\n===== Задание 2 =====")
    @log_calls
    def add(a, b):
        """Складывает два числа."""
        return a + b
    add(3, 5)  # смотрим что выводит лог
    print(add.__name__, "|", add.__doc__)  # имя и docstring на месте

    @count_calls
    def greet(name):
        return f"Привет, {name}!"
    @count_calls
    def other():
        pass
    greet("Мир"); greet("Python"); greet("Мир")  # три вызова
    other()  # один вызов
    print(greet.call_count, other.call_count)  # 3 и 1

    @retry(times=3)
    def unstable():
        """Падает с вероятностью 50%."""
        if random.random() < 0.5:
            raise ValueError("Случайная ошибка!")
        return "Успех!"
    for i in range(5):  # запускаем несколько раз
        try:
            print(f"Попытка {i + 1}: {unstable()}")
        except ValueError as e:  # если все 3 раза упало
            print(f"Попытка {i + 1}: все 3 раза упали с ошибкой: {e}")

    print("\n===== Задание 3 =====")
    board = TaskBoard(tasks)  # создаём доску
    print(board)  # проверяем __str__
    board(create_status_filter("open"))  # первый фильтр
    board(create_priority_filter(3))  # второй фильтр
    board(create_deadline_filter(3))  # третий фильтр
    print(board)  # что осталось
    print("Длина:", len(board))  # __len__
    print("История:", board.history())  # какие фильтры применили

    print("\n===== Задание 4 =====")
    tp = TaskPipeline([create_status_filter("open"),
                       create_priority_filter(3),
                       create_deadline_filter(3)])  # конвейер из трёх фильтров
    result = tp.process(tasks)  # тут будет логирование шагов
    print("Итог:", [t["title"] for t in result])
    print("Фильтров в конвейере:", len(tp))  # __len__
    print("Фильтры:", [f.__name__ for f in tp])  # __iter__ отдаёт сами фильтры