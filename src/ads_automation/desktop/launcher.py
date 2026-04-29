from __future__ import annotations

import json
import sys
import threading
import tkinter as tk
from queue import Empty, Queue
from tkinter import filedialog, messagebox, ttk

from ads_automation.bootstrap import build_browser_session, build_orchestrator
from ads_automation.core.enums import FlowType, SocialPlatform
from ads_automation.core.models import OrchestrationRequest
from ads_automation.services.socialite.runtime import register_log_listener, unregister_log_listener


class LauncherApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Netflix Ads Automation Studio")
        self.root.geometry("1520x980")
        self.root.minsize(1360, 860)
        self.root.configure(bg="#060c16")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.browser_session = build_browser_session()
        self.orchestrator = build_orchestrator(self.browser_session)

        self.socialite_url_var = tk.StringVar()
        self.download_dir_var = tk.StringVar(value="~/Downloads/netflix_assets")
        self.browser_profile_dir_var = tk.StringVar(value="")
        self.flow_var = tk.StringVar(value=FlowType.META_BUSINESS_SUITE.value)
        self.status_var = tk.StringVar(value="All systems operational")
        self.last_run_var = tk.StringVar(value="Last run: never")

        self.log_queue: Queue[tuple[str, object]] = Queue()
        self.is_running = False

        self._configure_theme()
        self._build_ui()
        self._load_sample()
        self.root.after(150, self._process_log_queue)

    def _configure_theme(self) -> None:
        self.colors = {
            "app_bg": "#060c16",
            "sidebar_bg": "#08111d",
            "sidebar_border": "#142133",
            "shell_bg": "#0a1220",
            "card_bg": "#0f192a",
            "card_alt": "#111d31",
            "panel_bg": "#131f34",
            "border": "#22314a",
            "text": "#f4f7fb",
            "muted": "#a4b1c4",
            "subtle": "#7d8aa0",
            "netflix": "#e50914",
            "primary": "#d91f34",
            "primary_hover": "#ea3549",
            "primary_press": "#b21426",
            "gold": "#d2a85d",
            "purple": "#8b5cf6",
            "blue": "#3b82f6",
            "teal": "#14b8a6",
            "orange": "#f97316",
            "green": "#22c55e",
            "entry_bg": "#111b2b",
            "result_bg": "#0b1422",
            "log_bg": "#08111b",
        }

        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("Shell.TFrame", background=self.colors["shell_bg"])
        style.configure("Card.TFrame", background=self.colors["card_bg"])
        style.configure(
            "SidebarSection.TLabel",
            background=self.colors["sidebar_bg"],
            foreground=self.colors["subtle"],
            font=("Avenir Next", 10, "bold"),
        )
        style.configure(
            "MainTitle.TLabel",
            background=self.colors["shell_bg"],
            foreground=self.colors["text"],
            font=("Avenir Next", 34, "bold"),
        )
        style.configure(
            "MainSub.TLabel",
            background=self.colors["shell_bg"],
            foreground=self.colors["muted"],
            font=("Avenir Next", 14),
        )
        style.configure(
            "CardTitle.TLabel",
            background=self.colors["card_bg"],
            foreground=self.colors["text"],
            font=("Avenir Next", 18, "bold"),
        )
        style.configure(
            "CardBody.TLabel",
            background=self.colors["card_bg"],
            foreground=self.colors["muted"],
            font=("Avenir Next", 12),
        )
        style.configure(
            "Field.TLabel",
            background=self.colors["card_bg"],
            foreground=self.colors["text"],
            font=("Avenir Next", 12, "bold"),
        )
        style.configure(
            "Secondary.TButton",
            background=self.colors["panel_bg"],
            foreground=self.colors["text"],
            padding=(14, 11),
            font=("Avenir Next", 11, "bold"),
        )
        style.map(
            "Secondary.TButton",
            background=[("active", "#1a2a43"), ("pressed", "#142033")],
        )
        style.configure(
            "Primary.TButton",
            background=self.colors["primary"],
            foreground="#ffffff",
            padding=(18, 14),
            font=("Avenir Next", 13, "bold"),
        )
        style.map(
            "Primary.TButton",
            background=[("active", self.colors["primary_hover"]), ("pressed", self.colors["primary_press"])],
        )
        style.configure(
            "Ghost.TButton",
            background=self.colors["panel_bg"],
            foreground=self.colors["text"],
            padding=(12, 10),
            font=("Avenir Next", 11, "bold"),
        )
        style.map(
            "Ghost.TButton",
            background=[("active", "#1a2740"), ("pressed", "#101a2b")],
        )
        style.configure(
            "Dark.TCombobox",
            fieldbackground=self.colors["entry_bg"],
            background=self.colors["entry_bg"],
            foreground=self.colors["text"],
            padding=12,
            bordercolor=self.colors["border"],
            lightcolor=self.colors["border"],
            darkcolor=self.colors["border"],
            arrowcolor=self.colors["muted"],
        )

    def _build_ui(self) -> None:
        app = tk.Frame(self.root, bg=self.colors["app_bg"])
        app.pack(fill="both", expand=True)
        app.grid_columnconfigure(1, weight=1)
        app.grid_rowconfigure(0, weight=1)

        self._build_sidebar(app)
        self._build_main(app)

    def _build_sidebar(self, parent: tk.Frame) -> None:
        sidebar = tk.Frame(
            parent,
            bg=self.colors["sidebar_bg"],
            width=250,
            highlightthickness=1,
            highlightbackground=self.colors["sidebar_border"],
        )
        sidebar.grid(row=0, column=0, sticky="nsw", padx=(0, 18), pady=18)
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)

        brand = tk.Frame(sidebar, bg=self.colors["sidebar_bg"])
        brand.pack(fill="x", padx=22, pady=(26, 18))
        tk.Label(
            brand,
            text="NETFLIX",
            bg=self.colors["sidebar_bg"],
            fg=self.colors["netflix"],
            font=("Avenir Next Condensed", 28, "bold"),
        ).pack(anchor="w")
        tk.Label(
            brand,
            text="Ads Automation Studio",
            bg=self.colors["sidebar_bg"],
            fg=self.colors["text"],
            font=("Avenir Next", 14, "bold"),
        ).pack(anchor="w")

        nav_card = tk.Frame(
            sidebar,
            bg="#0a1321",
            highlightthickness=1,
            highlightbackground=self.colors["sidebar_border"],
        )
        nav_card.pack(fill="x", padx=18, pady=(0, 20))
        self._sidebar_item(nav_card, "Overview", active=True)

        self._sidebar_section(sidebar, "AUTOMATION")
        self._sidebar_item(sidebar, "Login & Session Starters")
        self._sidebar_item(sidebar, "Run Automation")

        self._sidebar_divider(sidebar)
        self._sidebar_section(sidebar, "CONFIGURATION")
        self._sidebar_item(sidebar, "Session Controls")

        self._sidebar_divider(sidebar)
        self._sidebar_section(sidebar, "RESULTS")
        self._sidebar_item(sidebar, "Result Snapshot")
        self._sidebar_item(sidebar, "Live Activity")

        footer = tk.Frame(sidebar, bg=self.colors["sidebar_bg"])
        footer.pack(side="bottom", fill="x", padx=22, pady=24)
        tk.Label(
            footer,
            text="Need help?\nContact support",
            bg=self.colors["sidebar_bg"],
            fg=self.colors["muted"],
            justify="left",
            font=("Avenir Next", 10),
        ).pack(anchor="w")

    def _build_main(self, parent: tk.Frame) -> None:
        shell = tk.Frame(parent, bg=self.colors["shell_bg"])
        shell.grid(row=0, column=1, sticky="nsew", padx=(0, 18), pady=18)
        shell.grid_columnconfigure(0, weight=1)
        shell.grid_rowconfigure(1, weight=1)

        header = tk.Frame(shell, bg=self.colors["shell_bg"])
        header.grid(row=0, column=0, sticky="ew", pady=(6, 18))
        header.grid_columnconfigure(0, weight=1)

        header_text = tk.Frame(header, bg=self.colors["shell_bg"])
        header_text.grid(row=0, column=0, sticky="w")
        ttk.Label(header_text, text="Netflix Ads Automation Studio", style="MainTitle.TLabel").pack(anchor="w")
        ttk.Label(
            header_text,
            text=(
                "Open shared browser sessions on the left, then run a Socialite-led automation "
                "workflow on the right using the same browser context."
            ),
            style="MainSub.TLabel",
        ).pack(anchor="w", pady=(10, 0))

        status = self._card(header, padding=20, width=290)
        status.grid(row=0, column=1, sticky="e")
        status.grid_propagate(False)
        top = tk.Frame(status, bg=self.colors["card_bg"])
        top.pack(fill="x")
        dot = tk.Canvas(top, width=14, height=14, bg=self.colors["card_bg"], highlightthickness=0)
        dot.create_oval(2, 2, 12, 12, fill=self.colors["green"], outline=self.colors["green"])
        dot.pack(side="left", pady=(2, 0))
        tk.Label(
            top,
            text="Session Status",
            bg=self.colors["card_bg"],
            fg=self.colors["text"],
            font=("Avenir Next", 13, "bold"),
        ).pack(side="left", padx=(10, 0))
        ready = tk.Label(
            top,
            text="Ready",
            bg="#183b24",
            fg="#88e0a7",
            font=("Avenir Next", 10, "bold"),
            padx=12,
            pady=5,
        )
        ready.pack(side="right")
        tk.Label(
            status,
            textvariable=self.last_run_var,
            bg=self.colors["card_bg"],
            fg=self.colors["muted"],
            font=("Avenir Next", 10),
        ).pack(anchor="w", pady=(14, 4))
        tk.Label(
            status,
            textvariable=self.status_var,
            bg=self.colors["card_bg"],
            fg=self.colors["muted"],
            font=("Avenir Next", 10),
            wraplength=250,
            justify="left",
        ).pack(anchor="w")

        content = tk.Frame(shell, bg=self.colors["shell_bg"])
        content.grid(row=1, column=0, sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(1, weight=1)
        content.grid_rowconfigure(2, weight=1)

        self._build_login_card(content)
        self._build_run_card(content)
        self._build_live_card(content)

    def _build_login_card(self, parent: tk.Frame) -> None:
        card = self._card(parent, padding=20)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))

        self._card_heading(card, "Login & Session Starters", self.colors["purple"])
        self._card_text(
            card,
            "Open the browser tabs your automation needs.\nKeep the shared session alive so each flow can reuse\n"
            "the same browser context.",
        )

        grid = tk.Frame(card, bg=self.colors["card_bg"])
        grid.pack(fill="both", expand=True, pady=(18, 0))
        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)

        self._login_tile(
            grid,
            0,
            0,
            "Socialite",
            "Open the Socialite\nworkspace tab.",
            "Open Socialite",
            self.colors["purple"],
            lambda: self._open_login_tabs(["https://socialite.prod.netflixstudios.com"], "Socialite"),
        )
        self._login_tile(
            grid,
            0,
            1,
            "Meta Business Suite",
            "Open the Meta Business\nSuite login.",
            "Open Meta Business Suite",
            self.colors["blue"],
            lambda: self._open_login_tabs(["https://business.facebook.com/latest/"], "Meta Business Suite"),
        )
        self._login_tile(
            grid,
            1,
            0,
            "Sprinklr",
            "Open Sprinklr for\ncampaign planning.",
            "Open Sprinklr",
            self.colors["teal"],
            lambda: self._open_login_tabs(["https://app.sprinklr.com/"], "Sprinklr"),
        )
        self._login_tile(
            grid,
            1,
            1,
            "Native Platforms",
            "Open Facebook and\nInstagram tabs.",
            "Open Native Platforms",
            self.colors["orange"],
            lambda: self._open_login_tabs(
                ["https://www.facebook.com/", "https://www.instagram.com/"],
                "Native Platforms",
            ),
        )

    def _build_run_card(self, parent: tk.Frame) -> None:
        card = self._card(parent, padding=20)
        card.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=(0, 10))

        self._card_heading(card, "Run Automation", self.colors["primary"])
        self._card_text(
            card,
            "Enter the Socialite URL and choose a flow. The app will fetch Socialite data\n"
            "first and then execute the selected backend flow.",
        )

        form = tk.Frame(card, bg=self.colors["card_bg"])
        form.pack(fill="x", pady=(22, 0))
        form.grid_columnconfigure(0, weight=1)

        self._field_label(form, "Socialite URL").grid(row=0, column=0, sticky="w")
        url_row = tk.Frame(form, bg=self.colors["card_bg"])
        url_row.grid(row=1, column=0, sticky="ew", pady=(8, 18))
        url_row.grid_columnconfigure(0, weight=1)
        self._entry(url_row, self.socialite_url_var).grid(row=0, column=0, sticky="ew")
        ok = tk.Canvas(url_row, width=24, height=24, bg=self.colors["card_bg"], highlightthickness=0)
        ok.create_oval(2, 2, 22, 22, fill="#55c96b", outline="#55c96b")
        ok.create_line(7, 12, 10, 15, 17, 8, fill="#0f1b16", width=2)
        ok.grid(row=0, column=1, padx=(10, 0))

        self._field_label(form, "Flow Type").grid(row=2, column=0, sticky="w")
        combo = ttk.Combobox(
            form,
            textvariable=self.flow_var,
            values=[flow.value for flow in FlowType],
            state="readonly",
            style="Dark.TCombobox",
        )
        combo.grid(row=3, column=0, sticky="ew", pady=(8, 20), ipady=6)

        run_button = ttk.Button(
            form,
            text="Run Automation",
            command=self._handle_run_orchestrator,
            style="Primary.TButton",
        )
        run_button.grid(row=4, column=0, sticky="ew", pady=(8, 0), ipady=6)

    def _build_live_card(self, parent: tk.Frame) -> None:
        card = self._card(parent, padding=20)
        card.grid(row=1, column=1, sticky="nsew", padx=(10, 0), pady=(10, 0), rowspan=2)

        top = tk.Frame(card, bg=self.colors["card_bg"])
        top.pack(fill="x")
        self._card_heading_in(top, "Live Activity", self.colors["purple"])
        ttk.Button(top, text="View all", command=self._focus_logs, style="Ghost.TButton").pack(side="right")

        self.log_text = tk.Text(
            card,
            height=24,
            wrap="word",
            bg=self.colors["log_bg"],
            fg="#b5c9e3",
            insertbackground="#ffffff",
            relief="flat",
            highlightthickness=1,
            highlightbackground=self.colors["border"],
            font=("SF Mono", 11),
            padx=16,
            pady=16,
        )
        self.log_text.pack(fill="both", expand=True, pady=(14, 0))

    def _card(self, parent, *, padding: int, width: int | None = None) -> tk.Frame:
        frame = tk.Frame(
            parent,
            bg=self.colors["card_bg"],
            highlightthickness=1,
            highlightbackground=self.colors["border"],
            padx=padding,
            pady=padding,
        )
        if width is not None:
            frame.configure(width=width)
        return frame

    def _sidebar_section(self, parent: tk.Frame, title: str) -> None:
        ttk.Label(parent, text=title, style="SidebarSection.TLabel").pack(anchor="w", padx=22, pady=(12, 8))

    def _sidebar_item(self, parent: tk.Widget, title: str, *, active: bool = False) -> None:
        bg = "#2a1420" if active else self.colors["sidebar_bg"]
        fg = self.colors["text"] if active else self.colors["muted"]
        item = tk.Frame(parent, bg=bg)
        item.pack(fill="x", padx=12 if not active else 10, pady=4)
        tk.Label(
            item,
            text=title,
            bg=bg,
            fg=fg,
            anchor="w",
            padx=16,
            pady=10,
            font=("Avenir Next", 12, "bold" if active else "normal"),
        ).pack(fill="x")

    def _sidebar_divider(self, parent: tk.Frame) -> None:
        tk.Frame(parent, bg=self.colors["sidebar_border"], height=1).pack(fill="x", padx=22, pady=14)

    def _card_heading(self, parent: tk.Frame, title: str, color: str) -> None:
        row = tk.Frame(parent, bg=self.colors["card_bg"])
        row.pack(fill="x")
        badge = tk.Canvas(row, width=40, height=40, bg=self.colors["card_bg"], highlightthickness=0)
        badge.create_oval(2, 2, 38, 38, fill=color, outline=color)
        badge.pack(side="left")
        labels = tk.Frame(row, bg=self.colors["card_bg"])
        labels.pack(side="left", padx=(14, 0))
        tk.Label(
            labels,
            text=title,
            bg=self.colors["card_bg"],
            fg=self.colors["text"],
            font=("Avenir Next", 18, "bold"),
        ).pack(anchor="w")

    def _card_heading_in(self, parent: tk.Frame, title: str, color: str) -> None:
        badge = tk.Canvas(parent, width=34, height=34, bg=self.colors["card_bg"], highlightthickness=0)
        badge.create_oval(2, 2, 32, 32, fill=color, outline=color)
        badge.pack(side="left")
        tk.Label(
            parent,
            text=title,
            bg=self.colors["card_bg"],
            fg=self.colors["text"],
            font=("Avenir Next", 16, "bold"),
        ).pack(side="left", padx=(12, 0))

    def _card_text(self, parent: tk.Frame, text: str) -> None:
        tk.Label(
            parent,
            text=text,
            bg=self.colors["card_bg"],
            fg=self.colors["muted"],
            justify="left",
            font=("Avenir Next", 12),
            anchor="w",
        ).pack(anchor="w", pady=(12, 0))

    def _card_text_in(self, parent: tk.Frame, text: str) -> None:
        tk.Label(
            parent,
            text=text,
            bg=self.colors["card_bg"],
            fg=self.colors["muted"],
            justify="left",
            font=("Avenir Next", 12),
            anchor="w",
        ).pack(anchor="w", pady=(12, 0))

    def _login_tile(
        self,
        parent: tk.Frame,
        row: int,
        column: int,
        title: str,
        subtitle: str,
        button_text: str,
        accent: str,
        command,
    ) -> None:
        tile = tk.Frame(
            parent,
            bg=self.colors["panel_bg"],
            highlightthickness=1,
            highlightbackground=self.colors["border"],
            padx=18,
            pady=18,
        )
        tile.grid(row=row, column=column, sticky="nsew", padx=(0 if column == 0 else 10, 0), pady=(0, 18))
        icon = tk.Canvas(tile, width=42, height=42, bg=self.colors["panel_bg"], highlightthickness=0)
        icon.create_oval(2, 2, 40, 40, fill=accent, outline=accent)
        icon.pack(anchor="w")
        tk.Label(
            tile,
            text=title,
            bg=self.colors["panel_bg"],
            fg=self.colors["text"],
            font=("Avenir Next", 15, "bold"),
        ).pack(anchor="w", pady=(14, 6))
        tk.Label(
            tile,
            text=subtitle,
            bg=self.colors["panel_bg"],
            fg=self.colors["muted"],
            justify="left",
            font=("Avenir Next", 12),
        ).pack(anchor="w")
        button = tk.Button(
            tile,
            text=button_text,
            command=command,
            bg=self.colors["panel_bg"],
            fg=accent,
            activebackground="#19263b",
            activeforeground=accent,
            relief="flat",
            highlightthickness=1,
            highlightbackground=accent,
            padx=12,
            pady=11,
            font=("Avenir Next", 11, "bold"),
            cursor="hand2",
        )
        button.pack(fill="x", pady=(18, 0))

    def _field_label(self, parent: tk.Frame, text: str) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            bg=self.colors["card_bg"],
            fg=self.colors["text"],
            font=("Avenir Next", 11, "bold"),
        )

    def _entry(self, parent: tk.Frame, variable: tk.StringVar) -> tk.Entry:
        return tk.Entry(
            parent,
            textvariable=variable,
            bg=self.colors["entry_bg"],
            fg=self.colors["text"],
            insertbackground=self.colors["text"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=self.colors["border"],
            highlightcolor=self.colors["gold"],
            font=("Avenir Next", 13),
        )

    def _pick_directory(self, variable: tk.StringVar) -> None:
        selected = filedialog.askdirectory()
        if selected:
            variable.set(selected)

    def _load_sample(self) -> None:
        self.socialite_url_var.set(
            "https://socialite.prod.netflixstudios.com/organic/example/posts?openPost=%5B%22sample%22%5D"
        )
        self._set_summary(
            {
                "welcome": "Shared-session launcher is ready.",
                "steps": [
                    "Use the left-side buttons to open login tabs.",
                    "Fill the Socialite URL and flow on the right.",
                    "Run the backend flow using the same browser session.",
                ],
            }
        )

    def _build_request(self) -> OrchestrationRequest:
        if not self.socialite_url_var.get().strip():
            raise ValueError("Socialite URL is required.")

        target_flow = FlowType(self.flow_var.get())
        return OrchestrationRequest(
            socialite_url=self.socialite_url_var.get().strip(),
            source_platform=SocialPlatform.INSTAGRAM,
            target_flow=target_flow,
            target_platforms=self._resolve_flow_targets(target_flow),
            download_dir=self.download_dir_var.get().strip() or "~/Downloads/netflix_assets",
            browser_profile_dir=self.browser_profile_dir_var.get().strip(),
            metadata={},
        )

    def _resolve_flow_targets(self, flow: FlowType) -> list[SocialPlatform]:
        if flow == FlowType.NATIVE_FACEBOOK:
            return [SocialPlatform.FACEBOOK]
        if flow == FlowType.NATIVE_INSTAGRAM:
            return [SocialPlatform.INSTAGRAM]
        return [SocialPlatform.FACEBOOK, SocialPlatform.INSTAGRAM]

    def _required_urls_for_flow(self, flow: FlowType) -> list[str]:
        if flow == FlowType.META_BUSINESS_SUITE:
            return ["https://socialite.prod.netflixstudios.com", "https://business.facebook.com/latest/"]
        if flow == FlowType.SPRINKLR:
            return ["https://socialite.prod.netflixstudios.com", "https://app.sprinklr.com/"]
        if flow == FlowType.NATIVE_FACEBOOK:
            return ["https://socialite.prod.netflixstudios.com", "https://www.facebook.com/"]
        if flow == FlowType.NATIVE_INSTAGRAM:
            return ["https://socialite.prod.netflixstudios.com", "https://www.instagram.com/"]
        return ["https://socialite.prod.netflixstudios.com"]

    def _open_login_tabs(self, urls: list[str], label: str) -> None:
        def worker() -> None:
            try:
                opened = self.browser_session.open_urls(urls, self.browser_profile_dir_var.get().strip())
                self.log_queue.put(("summary", {"opened_tabs": opened}))
                self.log_queue.put(("done", f"{label} tab(s) opened in the shared session."))
            except Exception as exc:
                self.log_queue.put(("error", f"{label} login failed: {exc}"))

        threading.Thread(target=worker, daemon=True).start()
        self._set_status(f"Opening {label} in the shared browser session...")

    def _handle_run_orchestrator(self) -> None:
        self._run_in_background(self._orchestrator_worker)

    def _run_in_background(self, worker) -> None:
        if self.is_running:
            self._set_status("An automation task is already running.")
            return

        try:
            request = self._build_request()
        except Exception as exc:
            messagebox.showerror("Invalid Input", str(exc))
            self._set_status(f"Validation failed: {exc}")
            return

        self.is_running = True
        self._set_status("Working on your automation request...")
        threading.Thread(target=worker, args=(request,), daemon=True).start()

    def _orchestrator_worker(self, request: OrchestrationRequest) -> None:
        def listener(line: str) -> None:
            self.log_queue.put(("log", line))

        register_log_listener(listener)
        try:
            self.browser_session.open_urls(self._required_urls_for_flow(request.target_flow), request.browser_profile_dir)
            result = self.orchestrator.run(request)
            payload = {
                "publish_result": {
                    "success": result.success,
                    "flow_name": result.flow_name,
                    "target_platforms": [platform.value for platform in result.target_platforms],
                    "external_ids": result.external_ids,
                    "message": result.message,
                }
            }
            self.log_queue.put(("summary", payload))
            self.log_queue.put(("done", result.message or "Orchestration completed."))
        except Exception as exc:
            self.log_queue.put(("error", f"Run failed: {exc}"))
        finally:
            unregister_log_listener(listener)

    def _process_log_queue(self) -> None:
        try:
            while True:
                event_type, payload = self.log_queue.get_nowait()
                if event_type == "log":
                    self._append_log(str(payload))
                elif event_type == "summary":
                    self._set_summary(payload)
                elif event_type == "done":
                    self.is_running = False
                    self._set_status(str(payload))
                elif event_type == "error":
                    self.is_running = False
                    self._set_status(str(payload))
                    self._append_log(str(payload))
                    messagebox.showerror("Automation Error", str(payload))
        except Empty:
            pass
        self.root.after(150, self._process_log_queue)

    def _append_log(self, line: str) -> None:
        self.log_text.insert("end", f"{line}\n")
        self.log_text.see("end")

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)
        if "run" in message.lower() or "scheduled" in message.lower():
            self.last_run_var.set("Last run: just now")

    def _set_summary(self, payload: object) -> None:
        if hasattr(self, "log_text"):
            self.log_text.delete("1.0", "end")
            self.log_text.insert("end", json.dumps(payload, indent=2, default=str))

    def _copy_summary(self) -> None:
        content = self.log_text.get("1.0", "end").strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        self._set_status("Result snapshot copied to clipboard.")

    def _focus_logs(self) -> None:
        self.log_text.focus_set()
        self._set_status("Showing live activity panel.")

    def _on_close(self) -> None:
        try:
            self.browser_session.shutdown()
        finally:
            self.root.destroy()


def main() -> int:
    root = tk.Tk()
    LauncherApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
