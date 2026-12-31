import unittest
from decimal import Decimal
from main import (FormulaError, MinStack, balanced_parentheses, evaluate, evaluate_tokens,
                  infix_to_postfix, postfix_to_prefix, next_threshold, next_threshold_scan)


class TestEngine(unittest.TestCase):
    def test_precedence(self):
        self.assertEqual(evaluate("1 + 2 * 3", {}), Decimal(7))
        self.assertEqual(evaluate("8 / 4 / 2", {}), Decimal(1))
        self.assertEqual(evaluate("8-3-2", {}), Decimal(3))

    def test_signed_decimal(self):
        self.assertEqual(evaluate("-(x + .25)*--2", {"x": Decimal("1.25")}), Decimal("-3"))
        self.assertEqual(evaluate(".1 + .2", {}), Decimal(".3"))

    def test_prefix(self):
        for expression in ("2*-3+4", "-(2 + 4) / 2", "--2", "3-(2-1)"):
            postfix = infix_to_postfix(expression)
            self.assertEqual(evaluate_tokens(postfix, {}),
                             evaluate_tokens(postfix_to_prefix(postfix), {}, prefix=True))

    def test_bad(self):
        for expression in ("", "2 3", "2+", "(2", "2)", "()", "2(3)",
                           "a.b", "1/0", "unknown+2", "2**3", "2/^3"):
            with self.subTest(expression=expression), self.assertRaises(FormulaError):
                evaluate(expression, {})

    def test_invalid_postfix(self):
        for tokens in (["+"], ["1", "2"], []):
            with self.assertRaises(FormulaError):
                evaluate_tokens(tokens, {})

    def test_parentheses(self):
        self.assertTrue(balanced_parentheses("(())()"))
        self.assertFalse(balanced_parentheses(")("))

    def test_monotonic(self):
        for values in ([], [1], [3, 2, 3, 4, 4, 2], [3, 2, 1]):
            for direction in (True, False):
                self.assertEqual(next_threshold(values, direction),
                                 next_threshold_scan(values, direction))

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
