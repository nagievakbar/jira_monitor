import importlib
import pkgutil


def load_all_handlers():
    # Импортируем все модули внутри пакета handlers (sbms.py, task.py, …),
    # чтобы их register(...) реально выполнился.
    pkg = __name__
    for m in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{pkg}.{m.name}")
