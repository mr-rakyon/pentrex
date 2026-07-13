from typing import List, Dict, Optional
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.auto_suggest import AutoSuggest, Suggestion, AutoSuggestFromHistory


SUBCOMMANDS = {
    "config":   ["list", "get", "set"],
    "plugins":  ["list", "install", "uninstall"],
    "history":  ["cls", "search"],
    "update":   ["install"],
}

ARG_HINTS: Dict[str, List[str]] = {
    "config.get":       ["<section>"],
    "config.set":       ["<section>", "<key>", "<value>"],
    "plugins.install":  ["<path/url>"],
    "plugins.uninstall":["<name>"],
    "history.search":   ["<term>"],
    "update.install":   [],
    "alias":            ["<name>", "<command>"],
    "unalias":          ["<name>"],
    "help":             ["<command>"],
    "explan":           ["<name>"],
    "env":              ["<environment>"],
    "tools":            ["<environment>"],
}


def _get_remaining_hints(text: str) -> Optional[str]:
    parts = text.split()
    if not parts:
        return None
    root = parts[0]
    has_space = text.endswith(" ")
    if not has_space:
        return None

    if root in SUBCOMMANDS:
        if len(parts) >= 2:
            sub = parts[1]
            if sub in SUBCOMMANDS[root]:
                key = f"{root}.{sub}"
                hints = ARG_HINTS.get(key, [])
                idx = len(parts) - 2
                remaining = hints[idx:]
                if remaining:
                    return " ".join(remaining)
    else:
        hints = ARG_HINTS.get(root, [])
        idx = len(parts) - 1
        remaining = hints[idx:]
        if remaining:
            return " ".join(remaining)
    return None


class ArgHintAutoSuggest(AutoSuggest):
    def get_suggestion(self, buffer, document):
        text = document.text_before_cursor
        hint = _get_remaining_hints(text)
        if hint:
            return Suggestion(hint)
        return None


class CombinedAutoSuggest(AutoSuggest):
    def __init__(self):
        self.arg_hint = ArgHintAutoSuggest()
        self.history = AutoSuggestFromHistory()

    def get_suggestion(self, buffer, document):
        hint = self.arg_hint.get_suggestion(buffer, document)
        if hint:
            return hint
        return self.history.get_suggestion(buffer, document)


class CommandCompleter(Completer):
    def __init__(self, commands: List[str], tools: List[str], aliases: Dict[str, str], env_names: List[str] = None):
        self.commands = commands
        self.tools = tools
        self.aliases = aliases
        self.env_names = env_names or []
        self.all_commands = list(dict.fromkeys(commands + tools + list(aliases.keys())))

    def get_completions(self, document, complete_event):
        word = document.get_word_before_cursor()
        text = document.text_before_cursor

        parts = text.split()
        has_space = text.endswith(" ")

        if not parts:
            for cmd in self.all_commands:
                if cmd.startswith(word):
                    display = None
                    if cmd in self.aliases:
                        display = f"{cmd} -> {self.aliases[cmd]}"
                    yield Completion(cmd, start_position=-len(word), display=display)
            return

        root = parts[0]

        # After first word: show subcommands / env names / command names
        if len(parts) > 1 or has_space:
            query = ""
            if len(parts) > 1 and not has_space:
                query = parts[-1]
            start = -len(query)

            if root == "help":
                for cmd in self.all_commands:
                    if cmd.startswith(query):
                        yield Completion(cmd, start_position=start)
                return
            if root == "explan":
                for cmd in self.all_commands:
                    if cmd.startswith(query):
                        yield Completion(cmd, start_position=start)
                return
            if root == "env":
                for env in self.env_names:
                    if env.startswith(query):
                        yield Completion(env, start_position=start)
                return
            if root == "tools":
                for tool in self.tools:
                    if tool.startswith(query):
                        yield Completion(tool, start_position=start)
                return
            if root in SUBCOMMANDS:
                sub_typed = parts[1] if len(parts) > 1 else ""
                sub_complete = sub_typed in SUBCOMMANDS[root]
                if not (sub_complete and has_space):
                    for sub in SUBCOMMANDS[root]:
                        if sub.startswith(query):
                            yield Completion(sub, start_position=start)
                return
            return

        # First word: complete top-level commands
        for cmd in self.all_commands:
            if cmd.startswith(word):
                display = None
                if cmd in self.aliases:
                    display = f"{cmd} -> {self.aliases[cmd]}"
                yield Completion(cmd, start_position=-len(word), display=display)
