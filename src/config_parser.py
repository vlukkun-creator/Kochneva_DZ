"""Разбор учебного конфигурационного языка."""

from pathlib import Path

from lark import Lark, UnexpectedInput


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
        if getattr(error, "token", None) is not None:
            if error.token.type == "$END":
                line = text.count("\n") + 1
                column = len(text.rsplit("\n", 1)[-1]) + 1
        raise ConfigError(
            f"Синтаксическая ошибка: строка {line}, столбец {column}.\n"
            f"{error.get_context(text).rstrip()}"
        ) from None
