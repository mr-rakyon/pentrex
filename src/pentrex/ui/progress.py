from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn

from pentrex.ui.console import console


class LoadingIndicator:
    def __init__(self, message: str = "Loading..."):
        self.message = message
        self.progress = Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            "[progress.percentage]{task.percentage:>3.0f}%",
            TimeRemainingColumn(),
        )
        self.task_id = None

    def __enter__(self):
        self.progress.start()
        self.task_id = self.progress.add_task(self.message, total=100)
        return self

    def update(self, advance: int = 1):
        if self.task_id is not None:
            self.progress.update(self.task_id, advance=advance)

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.progress.stop()
        if exc_type:
            console.print(f"[red]Error: {exc_val}[/]")
        return True
