"""Запуск преобразования файла в YAML из командной строки."""

import argparse
import sys
from pathlib import Path

import yaml

from .config_parser import ConfigError
from .evaluator import evaluate_config


def main():
    """Прочитать файл по ключу --input и напечатать YAML."""
    parser = argparse.ArgumentParser(description="Конвертация в YAML")
    parser.add_argument(
        "-i", "--input", required=True, type=Path, help="входной файл UTF-8"
    )
    args = parser.parse_args()

    try:
        text = args.input.read_text(encoding="utf-8-sig")
        result = evaluate_config(text)
    except (OSError, UnicodeError, ConfigError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1

    print(yaml.safe_dump(result, allow_unicode=True), end="")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
