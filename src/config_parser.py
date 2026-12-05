"""Разбор учебного конфигурационного языка."""

from pathlib import Path

from lark import Lark, UnexpectedInput, UnexpectedToken


class ConfigError(ValueError):
    """Ошибка во входной конфигурации."""


GRAMMAR = Path(__file__).with_name("config.lark")
PARSER = Lark(
    GRAMMAR.read_text(encoding="utf-8"),
    parser="lalr",
    maybe_placeholders=False,
)


def parse_config(text):
    """Построить дерево разбора из текста конфигурации."""
    try:
        return PARSER.parse(text)
    except UnexpectedInput as error:
        line = error.line
        column = error.column
        if isinstance(error, UnexpectedToken) and error.token.type == "$END":
            line = text.count("\n") + 1
            column = len(text.rsplit("\n", 1)[-1]) + 1
        raise ConfigError(
            f"Синтаксическая ошибка: строка {line}, столбец {column}."
        ) from None
