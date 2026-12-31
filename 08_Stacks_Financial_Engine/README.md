# Financial Formula Validation Engine
**Status:** Runnable learning implementation, not production accounting software.

## Business problem and design
A finance team needs to check formulas before computing fictional ledger totals. Evaluating untrusted strings with Python's eval would expose code execution and make grammar validation hard. This engine tokenizes a small explicit arithmetic language, checks syntax and operator precedence with a shunting-yard stack, converts infix into postfix and prefix, then evaluates both safely. A secondary balance-monitoring example locates the next higher/lower observation and tracks minima as records are pushed and popped.

## Run
Python 3.10+; no third-party dependencies.
```sh
python main.py
python main.py --formula "revenue - (cost + refund) * fee"
python -m unittest -v
python benchmark.py
```
The default result is 46625.00000 synthetic currency units. The CLI prints equivalent prefix/postfix forms and the balance indicators.

## Dataset and schema
Inputs are deterministic synthetic demonstration records defined in main.py: revenue=125000.00, cost=80000.00, refund=1500.00 (fictional currency units), fee=0.025 (dimensionless). Daily balance sequence is synthetic and indexed by observation order. No real customer data, actual firm results, investment decisions or private data are used. Input formulas permit decimal literals, named Decimal variables, parentheses, unary +/-, binary + - * /; decimals use 28-digit arithmetic context. Scientific notation, functions, exponentiation and arbitrary code are rejected. Unknown variables, malformed expressions and division by zero raise FormulaError.

## Algorithm choices
- LIFO operator stack handles nested groups and precedence; unary operators associate right, binary operators associate left.
- Postfix-to-prefix builds a syntax tree using a stack, then emits iterative preorder; both forms are evaluated with operand stacks.
- A monotonic stack resolves next strictly higher/lower observations with one push and at most one pop per index; equal values are not strictly higher/lower.
- MinStack stores each value with the minimum so far. Duplicates are preserved; empty access raises IndexError.

For n tokens, conversion/evaluation is O(n) stack operations and O(n) memory (decimal arithmetic cost depends on precision). Parenthesis checking is O(n) time and O(n) worst space. Next-threshold scan is O(n²) worst time, monotonic stack O(n) time/O(n) auxiliary space. MinStack push/pop/minimum are O(1) amortized, O(n) storage.

## Analysis and measured benchmarking
Run benchmark.py; benchmark_results.txt records an actual run. Both approaches receive the same descending deterministic values; outputs are asserted equal before timing. Median of three timed executions, no universal performance guarantee. Descending values intentionally stress next-higher scans; other sequences may favor a short early scan. Tests cover malformed grammar, associativity, unary signs, Decimal arithmetic, prefix equivalence, strict thresholds and duplicate minimum handling.

## Limitations & interview guide
This is a narrow grammar and does not implement tax rules, account currency conversion, company-specific rounding or real-time alerts. A deployed service would bound expression lengths, vet business rules, use explicit money units and require independent review.
1. Why does multiplication pop before a lower-precedence addition?
2. Why does right associativity matter for chained unary signs?
3. Why is the monotonic stack linear despite a nested while loop?
4. Why keep a minimum at every depth instead of one shared value?
