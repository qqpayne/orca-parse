"""Production events can be consumed without building a calculation."""

import pytest

from orca_parse import lex
from orca_parse.core.syntax import (
    Cursor,
    Enter,
    Exit,
    Grammar,
    choice,
    many,
    optional,
    rule,
    seq,
)
from orca_parse.core.tokens import Blank, Numbers, Text


def test_follow_includes_both_callers():
    block = rule("Block", Text, Blank)
    grammar = Grammar(rule("Root", block, Numbers, block, Text))
    assert grammar.first(block) == {Text}
    assert grammar.follow(block) == {Numbers, Text}
    assert not grammar.nullable(block)


def test_first_and_follow_propagate_through_nullable_suffix_and_loop():
    item = rule("Item", Text)
    items = many(item)
    root = rule("Root", items, optional(Blank))
    grammar = Grammar(root)
    assert grammar.nullable(root)
    assert grammar.first(root) == {Text, Blank}
    assert grammar.follow(items) == {Blank, None}
    assert grammar.follow(item) == {Text, Blank, None}
    assert grammar.follow(Text) == grammar.follow(item)


def test_matching_terminal_is_consumed_by_the_innermost_sequence():
    inner = rule("Inner", Text, Blank, Numbers)
    root = rule("Root", inner, Blank)
    cursor = Cursor(Grammar(root))
    header, blank, row = lex(["header", "", "1 2"])
    cursor.advance(header)
    assert cursor.advance(blank) == (blank,)
    assert cursor.advance(row) == (row, Exit(inner))
    assert cursor.advance(blank) == (blank, Exit(root))


def test_cursors_progress_independently_with_one_grammar():
    root = rule("Root", optional(Text, greedy=True), Text)
    grammar = Grammar(root)
    a, b = Cursor(grammar), Cursor(grammar)
    first, second = lex(["one", "two"])
    assert a.advance(first) == b.advance(first) == (Enter(root, first), first)
    assert a.advance(second) == b.advance(second) == (second, Exit(root))


def test_shared_prefix_runs_once_before_the_branch_is_known():
    header = rule("Header", Text, optional(Blank))
    mode = rule("Mode", Text)
    body = rule("Body", Numbers)
    plain = seq(header, body)
    special = seq(header, mode, body)
    root = rule("Root", choice(plain, special))
    grammar = Grammar(root)
    assert grammar.first(root) == {Text}
    assert grammar.follow(header) == {Text, Numbers}
    assert grammar.follow(body) == {None}

    a, b = Cursor(grammar), Cursor(grammar)
    start, settings, marker, row = lex(["start", "", "mode", "1 2"])
    assert a.advance(start) == b.advance(start) == (
        Enter(root, start), Enter(header, start), start,
    )
    assert a.advance(settings) == (settings, Exit(header))
    assert a.advance(settings) == ()  # An unrelated line leaves the choice open.
    assert b.advance(marker) == (
        Exit(header), Enter(mode, marker), marker, Exit(mode),
    )
    assert a.advance(row) == b.advance(row) == (
        Enter(body, row), row, Exit(body), Exit(root),
    )


def test_nested_prefixes_and_a_shorter_alternative():
    end = rule("End", Blank)
    number = rule("Number", Numbers)
    root = rule(
        "Root",
        choice(
            seq(Text, Text, end),
            Blank,
            seq(seq(Text, Text), number),
            Text,
        ),
    )
    grammar = Grammar(root)
    start, second, row, blank = lex(["one", "two", "1 2", ""])
    short = Cursor(grammar)
    assert short.advance(start) == (Enter(root, start), start)
    assert short.finish() == (Exit(root),)
    for token, tail in [(row, number), (blank, end)]:
        cursor = Cursor(grammar)
        cursor.advance(start)
        assert cursor.advance(second) == (second,)
        assert cursor.advance(token) == (
            Enter(tail, token), token, Exit(tail), Exit(root),
        )
    assert Cursor(grammar).advance(blank) == (Enter(root, blank), blank, Exit(root))


def test_shared_ending_does_not_hide_a_longer_prefix():
    root = rule(
        "Root",
        choice(seq(Text, Text), seq(Text, Text, Text), seq(Text, Blank, Text)),
    )
    grammar = Grammar(root)
    for lines in (["a", "b"], ["a", "b", "c"], ["a", "", "c"]):
        cursor = Cursor(grammar)
        tokens = list(lex(lines))
        events = [e for t in tokens for e in cursor.advance(t)]
        events.extend(cursor.finish())
        assert events == [Enter(root, tokens[0]), *tokens, Exit(root)]


def test_independently_declared_optional_settings_share_a_prefix():
    plain = seq(Text, optional(Blank), Numbers)
    special = seq(Text, optional(Blank), Text, Numbers)
    root = rule("Root", choice(plain, special))
    grammar = Grammar(root)
    for lines in (["begin", "", "mode", "1 2"], ["begin", "1 2"]):
        cursor = Cursor(grammar)
        tokens = list(lex(lines))
        events = [e for t in tokens for e in cursor.advance(t)]
        assert events == [Enter(root, tokens[0]), *tokens, Exit(root)]


@pytest.mark.parametrize(
    "expr, message",
    [
        (choice(Blank, seq(optional(Text), Blank)), "FIRST/FIRST"),
        (choice(rule("A", Text, Numbers), rule("B", Text, Blank)), "FIRST/FIRST"),
        (seq(choice(Text, seq(Text, Blank)), Blank), "FIRST/FOLLOW"),
        (choice(seq(Text, Blank), seq(Text, Blank)), "empty alternative"),
        (seq(Text, optional(Blank), Blank), "FIRST/FOLLOW"),
        (
            seq(rule("Inner", Text, many(Blank)), Blank),
            "FIRST/FOLLOW",
        ),
        (seq(choice(Blank, seq()), Blank), "FIRST/FOLLOW"),
        (choice(optional(Blank), optional(Text)), "empty alternative"),
        (many(optional(Text)), "consume"),
    ],
)
def test_conflicts_are_reported_when_compiling_the_root(expr, message):
    with pytest.raises(ValueError, match=message):
        Grammar(rule("Root", expr))
