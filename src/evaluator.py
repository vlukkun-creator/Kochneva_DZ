"""Вычисление констант и постфиксных выражений."""

import math
import operator
from copy import deepcopy

from lark import Token, Transformer
from lark.exceptions import VisitError

from .config_parser import ConfigError, parse_config

OPERATIONS = {
    "+": (2, operator.add),
    "-": (2, operator.sub),
    "*": (2, operator.mul),
    "max": (2, max),
    "sqrt": (1, math.sqrt),
}
RESULT_COUNT = 1


def apply_operation(stack, name):
    """Снять операнды со стека и положить результат обратно."""
    count, function = OPERATIONS[name]
    if len(stack) < count:
        raise ConfigError(f"Недостаточно операндов для операции {name}.")

    operands = stack[-count:]
    if any(not isinstance(value, (int, float)) for value in operands):
        raise ConfigError(f"Операция {name} принимает только числа.")
    try:
        result = function(*operands)
    except ValueError:
        raise ConfigError("sqrt требует неотрицательное число.") from None
    except OverflowError:
        raise ConfigError("Слишком большое число для вычисления.") from None
    if isinstance(result, float) and not math.isfinite(result):
        raise ConfigError("Результат вычисления слишком велик.")

    stack[-count:] = [result]


class ConfigEvaluator(Transformer):
    """Преобразовать дерево Lark в итоговое значение."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def start(self, children):
        """Вернуть последнее значение после вычисления объявлений."""
        return children[-1]

    def number(self, children):
        """Преобразовать числовой литерал в целое число."""
        return int(children[0])

    def string(self, children):
        """Убрать префикс @ и кавычки."""
        return children[0][2:-1]

    def array(self, children):
        """Собрать значения в список."""
        return children

    def declaration(self, children):
        """Сохранить значение новой константы."""
        name, value = children
        if name in self.constants:
            raise ConfigError(f"Константа {name} уже объявлена.")
        self.constants[name] = value

    def reference(self, children):
        """Подставить значение ранее объявленной константы."""
        name = children[0]
        if name not in self.constants:
            raise ConfigError(f"Константа {name} не объявлена.")
        return deepcopy(self.constants[name])

    def operation(self, children):
        """Сохранить обозначение операции для последующего вычисления."""
        return children[0]

    def expression(self, children):
        """Выполнить операции по порядку с помощью стека."""
        stack = []
        for item in children:
            if isinstance(item, Token):
                apply_operation(stack, item.removesuffix("()"))
            else:
                stack.append(item)
        if len(stack) != RESULT_COUNT:
            raise ConfigError("Выражение должно давать ровно одно значение.")
        return stack[0]


def evaluate_config(text):
    """Разобрать и вычислить конфигурацию."""
    tree = parse_config(text)
    try:
        return ConfigEvaluator().transform(tree)
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from None
        raise
