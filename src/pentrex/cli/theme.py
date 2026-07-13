import re
from typing import List, Dict, Set
from rich.theme import Theme
from rich.console import Console
from pygments.lexer import RegexLexer, _TokenType
from pygments.token import Token


custom_theme = Theme(
    {
        "cmd.module": "bold #FF79C6",
        "cmd.command": "#4AFF77",
        "cmd.param": "bold #F1FA8C",
        "cmd.number": "#BD93F9",
        "cmd.path": "#8BE9FD italic",
        "cmd.string": "#F8F8F2",
        "success": "bold #50FA7B",
        "error": "bold #FF5555",
        "develop": "#23DCAA",
        "warning": "bold #EC5916",
        "info": "#8BE9FD",
        "special": "bold #BD93F9",
        "highlight": "bold #FF79C6",
        "command": "bold #50FA7B",
        "module": "bold #FF79C6",
        "param": "bold #F1FA8C",
        "pentrex_color": "#0019F6",
        "debug": "#FFB86C",
        "banner": "#2F9C9C",
        "version": "#F8F8F2",
        "env": "#FF79C6",
        "prompt": "#04EFCC",
        "progress": "#FFA500",
    }
)


def build_lexer(commands: Set[str], subcommands: Dict[str, List[str]], known_names: Set[str] = None):
    """Build a Pygments RegexLexer that colors valid commands/subcommands green.
    Unknown words stay yellow (Token.Text).
    """
    cmd_pattern = "|".join(
        r"\b" + re.escape(c) + r"\b"
        for c in sorted(commands, key=len, reverse=True)
    )
    # Collect all known subcommands
    all_subs: Set[str] = set()
    for subs in subcommands.values():
        all_subs.update(subs)
    sub_pattern = "|".join(
        r"\b" + re.escape(s) + r"\b"
        for s in sorted(all_subs, key=len, reverse=True)
    ) if all_subs else r"(?!x)x"  # never match if empty

    # Names that are valid arguments for help/explan (any command/tool name)
    name_pattern = None
    if known_names:
        name_pattern = "|".join(
            r"\b" + re.escape(n) + r"\b"
            for n in sorted(known_names, key=len, reverse=True)
        )

    sub_rules = [
        (r"\s+", Token.Text.Whitespace),
        (sub_pattern, Token.Keyword.Type, "args"),
    ]
    if name_pattern:
        sub_rules.append((name_pattern, Token.Keyword.Type, "args"))
    sub_rules.append((r"\S+", Token.Text, "args"))

    tokens = {
        "root": [
            (r"\s+", Token.Text.Whitespace),
            (cmd_pattern, Token.Keyword.Command, "subcommand"),
            (r"\S+", Token.Text, "subcommand"),
        ],
        "subcommand": sub_rules,
        "args": [
            (r"\s+", Token.Text.Whitespace),
            (r"-[a-zA-Z0-9_-]+", Token.Name.Attribute),
            (r"--[a-zA-Z0-9_-]+", Token.Name.Decorator),
            (r"\b\d+\b", Token.Literal.Number.Integer),
            (r'".*?"', Token.Literal.String.Double),
            (r"\S+", Token.Text),
        ],
    }

    lexer_class = type("CustomCLILexer", (RegexLexer,), {
        "name": "CustomCLI",
        "tokens": tokens,
    })
    return lexer_class


console = Console(theme=custom_theme, log_time=False, log_path=False)
