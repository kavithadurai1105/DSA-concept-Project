"""Safe arithmetic engine for financial formula validation (not financial advice)."""

from __future__ import annotations

import argparse
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import (
    Context,
    Decimal,
    DecimalException,
    DivisionByZero,
    InvalidOperation,
    Overflow,
    localcontext,
)

NUMBER = re.compile(r"[0-9]+(?:\.[0-9]*)?|\.[0-9]+")
IDENTIFIER = re.compile(r"[A-Za-z_]\w*")
TOKEN = re.compile(r"\s*(?:([0-9]+(?:\.[0-9]*)?|\.[0-9]+)|([A-Za-z_]\w*)|([()+\-*/]))")
OPS = {"+": (1, 2), "-": (1, 2), "*": (2, 2), "/": (2, 2), "u+": (3, 1), "u-": (3, 1)}


class FormulaError(ValueError):
    """A malformed or invalid business formula."""


def tokenize(source: str) -> list[str]:
    """Return only supported tokens; reject all other characters."""
    tokens, cursor = [], 0
    while cursor < len(source):
        match = TOKEN.match(source, cursor)
        if not match:
            if not source[cursor:].strip():
                break
            raise FormulaError(f"invalid token at offset {cursor}")
        tokens.append(next(item for item in match.groups() if item is not None))
        cursor = match.end()
    if not tokens:
        raise FormulaError("empty expression")
    return tokens


def balanced_parentheses(text: str) -> bool:
    stack = []
    for ch in text:
        if ch == "(":
            stack.append(ch)
        if ch == ")":
            if not stack:
                return False
            stack.pop()
    return not stack


def infix_to_postfix(source: str) -> list[str]:
    """Shunting-yard stack; unary +/- are right-associative."""
    output, operators = [], []
    expect_operand = True
    for token in tokenize(source):
        if token == "(":
            if not expect_operand:
                raise FormulaError("missing operator before (")
            operators.append(token)
        elif token == ")":
            if expect_operand:
                raise FormulaError("missing operand before )")
            while operators and operators[-1] != "(":
                output.append(operators.pop())
            if not operators:
                raise FormulaError("unmatched )")
            operators.pop()
            expect_operand = False
        elif token in OPS:
            if expect_operand:
                if token not in {"+", "-"}:
                    raise FormulaError("expected operand")
                token = "u" + token
            precedence = OPS[token][0]
            while operators and operators[-1] in OPS:
                top = OPS[operators[-1]][0]
                if top > precedence or (
                    top == precedence and not token.startswith("u")
                ):
                    output.append(operators.pop())
                else:
                    break
            operators.append(token)
            expect_operand = True
        else:
            if not expect_operand:
                raise FormulaError("missing operator")
            output.append(token)
            expect_operand = False
    if expect_operand:
        raise FormulaError("incomplete expression")
    while operators:
        token = operators.pop()
        if token == "(":
            raise FormulaError("unmatched (")
        output.append(token)
    return output


@dataclass(frozen=True)
class Node:
    token: str
    children: tuple[Node, ...] = ()


def postfix_to_prefix(tokens: Iterable[str]) -> list[str]:
    """Build a syntax tree using a stack; emit prefix iteratively."""
    stack: list[Node] = []
    for token in tokens:
        arity = OPS[token][1] if token in OPS else 0
        if not arity and not (NUMBER.fullmatch(token) or IDENTIFIER.fullmatch(token)):
            raise FormulaError(f"invalid operand: {token}")
        if len(stack) < arity:
            raise FormulaError("missing operand")
        children = tuple(stack[-arity:]) if arity else ()
        if arity:
            del stack[-arity:]
        stack.append(Node(token, children))
    if len(stack) != 1:
        raise FormulaError("invalid postfix")
    output, pending = [], [stack[0]]
    while pending:
        node = pending.pop()
        output.append(node.token)
        pending.extend(reversed(node.children))
    return output


def operand(token: str, variables: dict[str, Decimal]) -> Decimal:
    if IDENTIFIER.fullmatch(token) and token in variables:
        value = variables[token]
        if not isinstance(value, Decimal):
            raise FormulaError("variables must be Decimal")
    else:
        if not NUMBER.fullmatch(token):
            raise FormulaError(f"unknown operand: {token}")
        value = Decimal(token)
    if not value.is_finite():
        raise FormulaError("nonfinite number")
    return value


def calculate(op: str, args: Sequence[Decimal]) -> Decimal:
    if op == "u+":
        return +args[0]
    if op == "u-":
        return -args[0]
    left, right = args
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    if op == "/":
        return left / right
    raise FormulaError(f"unknown operator {op}")


def evaluate_tokens(
    tokens: Iterable[str], variables: dict[str, Decimal], *, prefix: bool = False
) -> Decimal:
    stack: list[Decimal] = []
    ordered = reversed(list(tokens)) if prefix else tokens
    try:
        with localcontext(
            Context(prec=28, traps=[DivisionByZero, InvalidOperation, Overflow])
        ):
            for token in ordered:
                if token not in OPS:
                    stack.append(operand(token, variables))
                    continue
                arity = OPS[token][1]
                if len(stack) < arity:
                    raise FormulaError("missing operand")
                args = stack[-arity:]
                del stack[-arity:]
                if prefix:
                    args.reverse()
                result = calculate(token, args)
                if not result.is_finite():
                    raise FormulaError("nonfinite arithmetic result")
                stack.append(result)
    except DecimalException as exc:
        raise FormulaError("invalid decimal arithmetic") from exc
    if len(stack) != 1:
        raise FormulaError("invalid expression")
    return stack.pop()


def evaluate(source: str, variables: dict[str, Decimal]) -> Decimal:
    return evaluate_tokens(infix_to_postfix(source), variables)


def next_threshold(values: Sequence[Decimal], greater: bool = True) -> list[int | None]:
    """Indices of next strictly greater/smaller value; None if absent."""
    stack: list[int] = []
    result: list[int | None] = [None] * len(values)
    for i, value in enumerate(values):
        while stack and (
            values[stack[-1]] < value if greater else values[stack[-1]] > value
        ):
            result[stack.pop()] = i
        stack.append(i)
    return result


def next_threshold_scan(
    values: Sequence[Decimal], greater: bool = True
) -> list[int | None]:
    return [
        next(
            (
                j
                for j in range(i + 1, len(values))
                if (values[j] > value if greater else values[j] < value)
            ),
            None,
        )
        for i, value in enumerate(values)
    ]


class MinStack:
    """Track minimum balance without scanning the transaction history."""

    def __init__(self) -> None:
        self._items: list[tuple[Decimal, Decimal]] = []

    def push(self, value: Decimal) -> None:
        self._items.append(
            (value, min(value, self._items[-1][1]) if self._items else value)
        )

    def pop(self) -> Decimal:
        return self._items.pop()[0]

    def minimum(self) -> Decimal:
        return self._items[-1][1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--formula", default="revenue - cost - refund + revenue * fee")
    args = parser.parse_args()
    # Deterministic fictional accounting data, currency units.
    variables = {
        k: Decimal(v)
        for k, v in {
            "revenue": "125000.00",
            "cost": "80000.00",
            "refund": "1500.00",
            "fee": "0.025",
        }.items()
    }
    try:
        postfix = infix_to_postfix(args.formula)
        prefix = postfix_to_prefix(postfix)
        print("Synthetic ledger inputs:", variables)
        print("Infix:", args.formula)
        print("Postfix:", " ".join(postfix))
        print("Prefix:", " ".join(prefix))
        result = evaluate_tokens(postfix, variables)
        assert result == evaluate_tokens(prefix, variables, prefix=True)
        print("Result:", result)
    except FormulaError as error:
        parser.error(str(error))
    balances = list(map(Decimal, ["100", "95", "120", "90", "110"]))
    stack = MinStack()
    for balance in balances:
        stack.push(balance)
    print("Next higher index:", next_threshold(balances))
    print("Next lower index:", next_threshold(balances, False))
    print("Minimum balance:", stack.minimum())


if __name__ == "__main__":
    main()
