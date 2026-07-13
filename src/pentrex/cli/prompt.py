from typing import Optional, List, Tuple, Dict, Set

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.styles import Style as PtStyle
from prompt_toolkit.lexers import PygmentsLexer
from prompt_toolkit.key_binding import KeyBindings

from pentrex.cli.completer import CommandCompleter, CombinedAutoSuggest, SUBCOMMANDS
from pentrex.cli.theme import build_lexer
from pentrex.models.enums import EnvironmentMode


class PromptBuilder:
    def __init__(
        self,
        history_file: str,
        commands: List[str],
        tools: List[str],
        aliases: Dict[str, str],
        env_names: Optional[List[str]] = None,
    ):
        self.history_file = history_file
        self.commands = commands
        self.tools = tools
        self.aliases = aliases
        self.env_names = env_names or []

    def build_session(self) -> PromptSession:
        completer = CommandCompleter(self.commands, self.tools, self.aliases, self.env_names)
        kb = KeyBindings()

        all_commands: Set[str] = set(self.commands) | set(self.tools) | set(self.aliases.keys())
        lexer_class = build_lexer(all_commands, SUBCOMMANDS, known_names=all_commands)
        lexer = PygmentsLexer(lexer_class)

        pt_style = PtStyle.from_dict(
            {
                "": "#F1FA8C",
                "pygments.keyword.command": "#2ECC71",
                "pygments.keyword.type": "#58D68D",
                "pygments.text": "#F1FA8C",
                "pygments.text.whitespace": "#F1FA8C",
                "pygments.name.attribute": "#FFA908",
                "pygments.name.decorator": "#00FF44",
                "pygments.literal.number.integer": "#6A00FF",
                "pygments.literal.string.double": "#56871D",
                "prompt": "#267eb9",
                "env": "#F2BB14",
                "completion-menu.completion": "bg:#008888 #ffffff",
                "completion-menu.completion.current": "bg:#00aaaa #000000",
            }
        )

        return PromptSession(
            history=FileHistory(self.history_file),
            auto_suggest=CombinedAutoSuggest(),
            completer=completer,
            lexer=lexer,
            key_bindings=kb,
            style=pt_style,
        )

    def get_prompt_fragments(self, current_env: Optional[EnvironmentMode]) -> List[Tuple[str, str]]:
        env_name = current_env.name.lower() if current_env else "+"
        return [
            ("", "\n"),
            ("class:prompt", "\u250C\u2500\u2500("),
            ("class:string", "PenTrex_1TX"),
            ("class:prompt", ")-["),
            ("class:env", env_name),
            ("class:prompt", "]"),
            ("", "\n"),
            ("class:prompt", "\u2514\u2500>>> "),
        ]
