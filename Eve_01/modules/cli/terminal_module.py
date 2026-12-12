import asyncio
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.text import Text
from rich.rule import Rule
from core.events import (
    AssistantReplyEvent,
    SaveMemoryEvent,
    SetProfileEvent,
    SystemErrorEvent,
    UserPromptEvent,
)
from core.interfaces import BaseModule
from core.event_bus import EventBus


class TerminalModule(BaseModule):
    def __init__(self, event_bus: EventBus, assistant_name: str = "Eve"):
        self.bus = event_bus
        self.assistant_name = assistant_name
        self.console = Console()
        self._running = False
        self._reply_event = asyncio.Event()
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        self._running = True
        self.bus.subscribe("assistant_reply", self._on_assistant_reply)
        self.bus.subscribe("system_error", self._on_system_error)
        self._print_header()
        self._task = asyncio.create_task(self._input_loop())

    async def stop(self) -> None:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
        self.console.print("\n[dim]Sessão encerrada.[/dim]")

    def _print_header(self) -> None:
        self.console.clear()
        title = Text.assemble(
            ("◆ ", "bold cyan"),
            (f"{self.assistant_name.upper()}", "bold white"),
            ("  •  ", "dim"),
            ("Terminal Interface", "cyan"),
        )
        subtitle = (
            "[dim]Comandos:[/dim] "
            "[bold cyan]/perfil[/bold cyan] chave = valor  |  "
            "[bold cyan]/lembrar[/bold cyan] nota  |  "
            "[bold cyan]/limpar[/bold cyan]  |  "
            "[bold cyan]/sair[/bold cyan]"
        )
        self.console.print(
            Panel(
                subtitle,
                title=title,
                title_align="left",
                border_style="bright_blue",
                padding=(0, 2),
            )
        )
        self.console.print()

    async def _input_loop(self) -> None:
        while self._running:
            try:
                user_input = await asyncio.to_thread(
                    self.console.input, "[bold green]❯ Você:[/bold green] "
                )
            except (EOFError, KeyboardInterrupt):
                await self.bus.publish("shutdown")
                break

            text = user_input.strip()
            if not text:
                continue

            if text.lower() == "/sair":
                await self.bus.publish("shutdown")
                break

            if text.lower() == "/limpar":
                self._print_header()
                continue

            if text.lower().startswith("/perfil "):
                await self._handle_profile_command(text[8:])
                continue

            if text.lower().startswith("/lembrar "):
                fact = text[9:].strip()
                if fact:
                    await self.bus.publish("save_memory", SaveMemoryEvent(fact))
                    self.console.print("[dim cyan]✓ Memória registrada no banco.[/dim cyan]\n")
                continue

            self._reply_event.clear()
            with self.console.status(
                f"[cyan]{self.assistant_name} processando...[/cyan]",
                spinner="dots"
            ):
                await self.bus.publish("user_prompt", UserPromptEvent(text))
                await self._reply_event.wait()

    async def _handle_profile_command(self, raw: str) -> None:
        if "=" not in raw:
            self.console.print("[yellow]Uso: /perfil chave = valor[/yellow]\n")
            return

        key, value = raw.split("=", 1)
        if key.strip() and value.strip():
            await self.bus.publish(
                "set_profile",
                SetProfileEvent(key.strip(), value.strip()),
            )
            self.console.print(
                f"[dim cyan]✓ Perfil atualizado: {key.strip()} → {value.strip()}[/dim cyan]\n"
            )

    async def _on_assistant_reply(self, data: AssistantReplyEvent) -> None:
        reply_text = data.reply.strip()
        if reply_text:
            self.console.print()
            self.console.print(
                Panel(
                    Markdown(reply_text),
                    title=f"[bold cyan]◆ {self.assistant_name}[/bold cyan]",
                    title_align="left",
                    border_style="cyan",
                    padding=(1, 2),
                )
            )
            self.console.print(Rule(style="dim bright_black"))
            self.console.print()

        self._reply_event.set()

    async def _on_system_error(self, data: SystemErrorEvent) -> None:
        self.console.print(
            f"[bold red]Erro no evento {data.event_name}:[/bold red] {data.error}\n"
        )
        self._reply_event.set()
