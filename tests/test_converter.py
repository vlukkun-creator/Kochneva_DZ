"""Проверки синтаксиса, вычислений и командной строки."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from src.config_parser import ConfigError
from src.evaluator import evaluate_config

ROOT = Path(__file__).resolve().parents[1]


def run_converter(*args):
    """Запустить отдельный процесс и получить оба потока вывода."""
    return subprocess.run(
        [sys.executable, "-m", "src.main", *args],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        timeout=10,
        check=False,
    )


class ConverterTests(unittest.TestCase):
    """Проверки конструкций языка варианта 14."""

    def test_scalars(self):
        self.assertEqual(evaluate_config("42"), 42)
        self.assertEqual(evaluate_config('@"Привет"'), "Привет")
        self.assertEqual(evaluate_config('@""'), "")

    def test_nested_arrays(self):
        text = '<< 11, << @"текст", << >> >>, 3 >>'
        self.assertEqual(evaluate_config(text), [11, ["текст", []], 3])

    def test_constants_of_all_types(self):
        text = (
            'def LIMIT := 4\n'
            'def LABEL := @"Старт"\n'
            'def PAIR := << ^[LIMIT 2 +], ^[LABEL] >>\n'
            '<< ^[PAIR], ^[LIMIT], ^[LABEL] >>'
        )
        self.assertEqual(evaluate_config(text), [[6, "Старт"], 4, "Старт"])

    def test_arithmetic_and_postfix_order(self):
        self.assertEqual(evaluate_config("^[10 4 - 2 * 1 +]"), 13)
        self.assertEqual(evaluate_config("^[2 5 -]"), -3)
        self.assertEqual(evaluate_config("^[2 2 -]"), 0)

    def test_functions_and_nested_expressions(self):
        text = "def AREA := ^[3 3 *]\n^[^[AREA sqrt] 4 max()]"
        self.assertEqual(evaluate_config(text), 4)
        self.assertAlmostEqual(evaluate_config("^[2 sqrt()]"), 2 ** 0.5)

    def test_syntax_errors(self):
        sources = (
            "", "0", "03", "-1", "3.5", "1 2", "<< 1 2 >>",
            "<< 1, >>", '<< @"строка"', '@"строка', '"строка"',
            "def lower := 1 1", "def A1 := 1 1", "def A := 1",
            "^[]", "^[1 2 /]", "^[1 unknown]",
        )
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "Синтаксическая"):
                    evaluate_config(source)

    def test_expression_errors(self):
        examples = (
            ("^[MISSING]", "не объявлена"),
            ("def A := 1 def A := 2 ^[A]", "уже объявлена"),
            ("^[5 +]", "Недостаточно операндов"),
            ("^[1 2]", "ровно одно значение"),
            ('^[@"строка" 2 *]', "только числа"),
            ("^[<< 1 >> 2 max]", "только числа"),
            ("^[1 2 - sqrt]", "неотрицательное"),
        )
        for source, message in examples:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, message):
                    evaluate_config(source)


class CommandLineTests(unittest.TestCase):
    """Проверки запуска конвертера и примеров из README."""

    def test_examples(self):
        examples = {
            "server.cfg": ["localhost", 8080, 8],
            "greenhouse.cfg": ["Теплица", [81, 3.0], 22],
            "delivery.cfg": ["Курьерская доставка", 450, ["Север", "Центр"]],
        }
        for name, expected in examples.items():
            with self.subTest(name=name):
                result = run_converter("--input", f"examples/{name}")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertEqual(yaml.safe_load(result.stdout), expected)

    def test_syntax_message_goes_to_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad config.cfg"
            path.write_text("def COUNT := 1\n<< 0 >>\n", encoding="utf-8")
            result = run_converter("-i", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("строка 2, столбец 4", result.stderr)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.cfg"
            result = run_converter("-i", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Ошибка", result.stderr)

    def test_input_option_is_required(self):
        result = run_converter()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("--input", result.stderr)
