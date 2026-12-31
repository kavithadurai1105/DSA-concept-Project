import unittest
from decimal import Decimal, DivisionByZero, localcontext

from main import (
    FormulaError,
    MinStack,
    balanced_parentheses,
    evaluate,
    evaluate_tokens,
    infix_to_postfix,
    next_threshold,
    next_threshold_scan,
    postfix_to_prefix,
)


class TestEngine(unittest.TestCase):
    def test_precedence(self):
        self.assertEqual(evaluate("1 + 2 * 3", {}), Decimal(7))
        self.assertEqual(evaluate("8 / 4 / 2", {}), Decimal(1))
        self.assertEqual(evaluate("8-3-2", {}), Decimal(3))

    def test_signed_decimal(self):
        self.assertEqual(
            evaluate("-(x + .25)*--2", {"x": Decimal("1.25")}), Decimal(-3)
        )
        self.assertEqual(evaluate(".1 + .2", {}), Decimal(".3"))

    def test_prefix(self):
        for expression in ("2*-3+4", "-(2 + 4) / 2", "--2", "3-(2-1)"):
            postfix = infix_to_postfix(expression)
            self.assertEqual(
                evaluate_tokens(postfix, {}),
                evaluate_tokens(postfix_to_prefix(postfix), {}, prefix=True),
            )

    def test_bad(self):
        for expression in (
            "",
            "2 3",
            "2+",
            "(2",
            "2)",
            "()",
            "2(3)",
            "a.b",
            "1/0",
            "unknown+2",
            "2**3",
            "2/^3",
        ):
            with self.subTest(expression=expression), self.assertRaises(FormulaError):
                evaluate(expression, {})

    def test_invalid_postfix(self):
        for tokens in (["+"], ["1", "2"], []):
            with self.assertRaises(FormulaError):
                evaluate_tokens(tokens, {})

    def test_numeric_contract(self):
        with localcontext() as ctx:
            ctx.prec = 3
            ctx.traps[DivisionByZero] = False
            self.assertEqual(
                evaluate("1/7", {}), Decimal("0.1428571428571428571428571429")
            )
            with self.assertRaises(FormulaError):
                evaluate("1/0", {})
        self.assertEqual(evaluate("1+2", {"1": Decimal(99)}), Decimal(3))
        for value in (Decimal("NaN"), Decimal("Infinity"), 42):
            with self.subTest(value=value), self.assertRaises(FormulaError):
                evaluate("x+1", {"x": value})
        for tokens in (["("], ["1", "2", "^"], ["."], ["2", "u-", "3"]):
            with self.assertRaises(FormulaError):
                postfix_to_prefix(tokens)

    def test_unary_and_nested_precedence(self):
        for expression, expected in (
            ("3/-(1+2)", -1),
            ("1--2*-3", -5),
            ("-(-(-2))", -2),
            ("8/(4/2)", 4),
        ):
            postfix = infix_to_postfix(expression)
            self.assertEqual(evaluate_tokens(postfix, {}), Decimal(expected))
            self.assertEqual(
                evaluate_tokens(postfix_to_prefix(postfix), {}, prefix=True),
                Decimal(expected),
            )

    def test_parentheses(self):
        self.assertTrue(balanced_parentheses("(())()"))
        self.assertFalse(balanced_parentheses(")("))

    def test_monotonic(self):
        for values in ([], [1], [3, 2, 3, 4, 4, 2], [3, 2, 1]):
            for direction in (True, False):
                self.assertEqual(
                    next_threshold(values, direction),
                    next_threshold_scan(values, direction),
                )

    def test_minimum(self):
        stack = MinStack()
        for n in (3, 1, 1, 2):
            stack.push(Decimal(n))
        stack.pop()
        stack.pop()
        self.assertEqual(stack.minimum(), 1)
        stack.pop()
        self.assertEqual(stack.minimum(), 3)
        stack.pop()
        with self.assertRaises(IndexError):
            stack.minimum()


if __name__ == "__main__":
    unittest.main()
