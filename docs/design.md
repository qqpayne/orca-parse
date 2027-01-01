# Parsing ORCA output as it streams

## Public API

`read(path)` and `read(lines)` both run `parse(lex(source))`. Use them to get the abstract syntax tree (AST) for a completed output file.

To build the AST incrementally, create a `Parser` and pass lines to `Parser.extend(lines)` as they arrive. Each `Parser` instance reads the output of a single ORCA run. The returned AST contains all the data parsed so far. Calling `Parser.finish()` closes any remaining open nodes at the end of the output read so far.

## Architecture

The library follows the structure of a compiler front end.

~~~text
lines → lexer → tokens → grammar → events → builder → calculation tree
~~~

1. The lexer identifies tokens and records their source spans.
2. The grammar defines the allowed token sequences and nesting rules.
3. The grammar cursor emits events when it enters and exits named expressions, along with the terminal tokens it accepts.
4. The builder uses these events and tokens to construct a calculation tree whose typed nodes represent the structure of the results.

### Parsing the input file

Some checks need the original input, for example to determine whether ORCA performed a requested calculation. The library provides a simplified input parser for these checks.

~~~text
ORCA input → parse_input → CalculationPlan
~~~

## Package structure

The package has a module for each type of calculation. The modules share types and parsing mechanisms from `core`.

Each module defines its own tokens, lexical rules, grammar, subtree builder, and data model. It can also provide checks and input parsing specific to that calculation. A module can reuse another module by embedding its rules in its own grammar.

## Lexical analysis

The lexer emits one token per line and records each token's position in the source text. The lexicon associates token types with regular expressions.

The lexer strips leading and trailing whitespace before matching. It emits `Blank` for an empty line. For other lines, it uses the first rule in the lexicon that matches the entire line. If no rule matches, the lexer uses one of two fallback types.

1. `Numbers` represents a line consisting of two or more numbers. Depending on the context, the same `Numbers` line could describe an SCF iteration, an IRC step, or an NEB image.
2. `Text` represents any other unrecognized line.

## Grammar

The [EBNF](grammar.ebnf) describes the subset of ORCA output that the parser currently supports. No complete ORCA grammar is available to use as base for developing this library. 

Token classes serve as terminals. Rules form an acyclic graph, so multiple rules can reuse the same expression. Repetition is explicit. The grammar does not support arbitrary recursion.

| Declaration | EBNF | Purpose |
|---|---|---|
| `rule("A", x, y)` | `A = x, y ;` | Named sequence with entry and exit events |
| `seq(x, y)` | `x, y` | Grouping without events of its own |
| `choice(x, y)` | `x \| y` | Choice based on one token of lookahead |
| `optional(x)` | `[ x ]` | Zero or one occurrence |
| `many(x)` | `{ x }` | Zero or more occurrences |
| `one_or_more(x)` | `x, { x }` | One or more occurrences |

[`Expr`](../src/orca_parse/core/syntax.py) stores only the declaration. Object identity matters because two rules with identical contents can have different meanings. For example, `Frequencies` and `Hessian` share the `Vibrations` production.

### Entry points

The grammar module defines two entry points.

1. `Calculation` describes the stages of a calculation.
2. `Termination` describes ORCA's closing messages.

Separate entry points allow the parser to recognize an error message at any point in the calculation, regardless of how much output preceded it. For example, if SCF fails to converge, ORCA can terminate in the middle of an optimization cycle.

### Grammar compilation

The module compiles the grammar at import time to simplify rule processing and catch errors early.

For each expression `x`, the compiler computes the token classes that can start a sequence derived from `x` (FIRST) and those that can immediately follow `x` across all places where it occurs (FOLLOW).

`choice` factors common prefixes of anonymous sequences before compilation. Named rules in a prefix must be the same expression object so their entry and exit events stay unambiguous. If alternatives still share a first token class, compilation fails with a FIRST/FIRST conflict. A FIRST/FOLLOW conflict arises when the same token could either continue the current expression or start the next one. For example, in `seq(optional(A), A)`, the first `A` could match either position.

### Cursor

The cursor uses a stack for predictive parsing. Initially, the stack contains only the root rule. During parsing, it holds expected token classes, expressions, and exit markers for expressions the cursor has already entered.

Each call to `advance(token)` proceeds as follows.

1. The cursor searches from the top of the stack for a symbol that can start with the supplied token. It records any exit markers it passes and skips unmatched expressions that can match the empty sequence. If it reaches a required symbol that cannot match, or exhausts the stack, it returns an empty tuple and leaves the stack unchanged.
2. On a match, the cursor removes the matching symbol and everything above it from the stack.
3. The cursor expands the matching expression until it reaches a terminal. At each expansion, it pushes the remaining symbols onto the stack in reverse order. For each named expression, it records an `Enter` event and leaves a corresponding `Exit` marker on the stack.
4. The cursor returns the `Exit` events recorded during the search, the `Enter` events recorded during expansion, and the accepted token, in that order. It also pops any `Exit` markers now at the top of the stack and emits them immediately after the token.

The meaning of a line in ORCA output depends on its context. Entry and exit events give the builder that context while keeping grammar analysis separate from AST construction.

#### Example

After the `Criteria` header, the stack looks like this, with the top on the left.

```text
Criterion, { Criterion }, Exit(Criteria), Exit(Cycle), { Cycle }, OptimizationResult, …
```

The first `Criterion` is mandatory. The parser ignores a new cycle header until it reads that first criterion. After the first row, the remaining repetition `{ Criterion }` allows zero occurrences. A new cycle header now closes `Criteria` and `Cycle`, then opens a new `Cycle`. The enclosing `Optimization` stays open.

## Calculation tree

All calculation tree nodes extend `Node`, which holds their identity, source positions, and children and provides traversal and formatting. The `Calculation` root provides a common parent for the stages. For an open node, `end = None`.

Subclasses can override `_tree_label()` to define the label shown in the tree and `_tree_parameters()` to supply the values displayed alongside it. `print(calc)` includes those parameters by default. Here is an abbreviated NEB-TS example using `print(calc.format_tree(details=False))`.

~~~text
Calculation
  ReactantOptimization
    Cycle 1
      SCF
    ...
    Cycle 3
      SCF
    FinalEvaluation
      SCF
  ProductOptimization
    ...
  NEB
  TSOptimization
    ...
~~~

A node's identifier combines its parent's path, its kind and its index among siblings of that kind. Scan variants share the `Scan` counter. Top-level optimizations share the `Optimization` counter.

### Building the tree

Each calculation module has an `ENTER_HOOKS` dictionary. Each key is a named expression object. Its value is an `EnterHook` function that the builder calls when the cursor enters that expression.

The [`Builder`](../src/orca_parse/core/builder.py) constructs the tree from events. It maintains a stack of scopes, each with an AST node and a token handler. The builder processes events immediately after each parser step.

1. On `Enter` for an expression in `ENTER_HOOKS`, the builder creates a `Scope` that inherits the current node and handler. The hook can open a child node with `scope.open`. If the hook returns a new `TokenConsumer`, it becomes the handler for this scope. If it returns `None`, the scope keeps the inherited handler.
2. On `Token`, the builder calls `consume` on the current `Scope`.
3. On the matching `Exit`, the builder pops the scope and restores the previous handler. If the scope opened a node, the builder records its end position. If the scope shared its parent's node, that node stays open.

### Node specialization

During streaming, an ORCA header may identify only the general kind of calculation. The builder creates a node of that type immediately and specializes it in place when a later line identifies a subtype. This can happen while the node is open or after its section has closed. Two examples from real ORCA 7.0.0 is included in table for reference.

| Initial type | Specialized type | Evidence in the output |
|---|---|---|
| `Optimization` | `TSOptimization` | `Following TS mode number` in the optimization settings |
| `RelaxedScan` | `ScanTS` | The scan reports that it has passed the maximum, or the subsequent `REFINING TS GUESS STRUCTURE` stage begins |

Specialization preserves the node object, its ID, collected data, and its descendants' paths. Code that saved a reference to the node sees the new type after the parser reads the relevant line. For example, the same node then matches both `isinstance(node, TSOptimization)` and `isinstance(node, Optimization)`.

The builder's `specialize(node, cls)` helper accepts the node's current class or a subclass with a compatible instance layout. It changes the class without running `__init__`, so any new fields need class defaults or explicit initialization.

Note that specialization can happen only from base class to it's derived classes.