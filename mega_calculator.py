"""MEGACALC 9000 - the gloriously overdone calculator.
Run:  pip install customtkinter   then   python mega_calculator.py
"""
import ast, colorsys, json, math, operator as op, random, re
from pathlib import Path
import tkinter as tk
import customtkinter as ctk

SAVE = Path.home() / ".megacalc_history.json"
THEMES = {"Neon": "#7c3aed", "Ocean": "#0284c7", "Lava": "#dc2626",
          "Matrix": "#15803d", "Gold": "#b45309", "Bubblegum": "#db2777"}

# ---------------- safe math engine (no eval) ----------------
def limited_pow(a, b):
    if abs(b) > 10000 or (abs(a) > 1 and b * math.log10(abs(a)) > 4000):
        raise OverflowError
    return a ** b

def limited_shift(a, b):
    if b > 4096:
        raise OverflowError
    return a << b

def factorial(x):
    if x < 0 or x != int(x) or x > 1000:
        raise ValueError
    return math.factorial(int(x))

BIN = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
       ast.FloorDiv: op.floordiv, ast.Mod: op.mod, ast.Pow: limited_pow,
       ast.BitAnd: op.and_, ast.BitOr: op.or_, ast.BitXor: op.xor,
       ast.LShift: limited_shift, ast.RShift: op.rshift}
UN = {ast.UAdd: op.pos, ast.USub: op.neg, ast.Invert: op.invert}

def walk(node, names):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp):
        return BIN[type(node.op)](walk(node.left, names), walk(node.right, names))
    if isinstance(node, ast.UnaryOp):
        return UN[type(node.op)](walk(node.operand, names))
    if isinstance(node, ast.Name) and not callable(names[node.id]):
        return names[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        return names[node.func.id](*[walk(a, names) for a in node.args])
    raise ValueError

def evaluate(text, degrees=True, ans=0, x=0):
    text = text.replace("×", "*").replace("÷", "/").replace("−", "-").replace("^", "**")
    text = text.replace("√", "sqrt").replace("π", "pi").replace("%", "/100")
    tokens = re.findall(r"\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+|[A-Za-z_]\w*|\*\*|//|\S", text)
    out, prev = [], ""
    for t in tokens:
        value_end = prev == ")" or prev[:1].isdigit() or prev[:1] == "." or prev in ("pi", "e", "tau", "x", "ans")
        if value_end and (t == "(" or t[0].isalnum() or t[0] == "."):
            out.append("*")
        out.append(t)
        prev = t
    text = "".join(out)
    text += ")" * max(0, text.count("(") - text.count(")"))  # auto-close
    to_rad = math.radians if degrees else (lambda v: v)
    from_rad = math.degrees if degrees else (lambda v: v)
    names = {"pi": math.pi, "e": math.e, "tau": math.tau, "x": x, "ans": ans,
             "sqrt": math.sqrt, "ln": math.log, "log": math.log10, "abs": abs,
             "exp": math.exp, "fact": factorial,
             "cbrt": lambda v: math.copysign(abs(v) ** (1 / 3), v),
             "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh}
    for f in ("sin", "cos", "tan"):
        names[f] = lambda v, f=getattr(math, f): f(to_rad(v))
        names["a" + f] = lambda v, f=getattr(math, "a" + f): from_rad(f(v))
    return walk(ast.parse(text, mode="eval").body, names)

def pretty(v):
    if isinstance(v, int):
        if abs(v) < 10**18:
            return str(v)
        s = str(v)
        sign, s = ("-", s[1:]) if v < 0 else ("", s)
        return f"{sign}{s[0]}.{s[1:11]}e+{len(s) - 1}"
    if isinstance(v, complex) or not math.isfinite(v):
        raise ValueError
    return "0" if abs(v) < 1e-12 else f"{v:.12g}"

# ---------------- app ----------------
class MegaCalc(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title("MEGACALC 9000")
        self.geometry("960x760")
        self.minsize(860, 700)
        self.accent, self.buttons, self.ans, self.memory = THEMES["Neon"], [], 0, 0
        self.party, self.hue, self.base = False, 0.0, 10
        self.view = [-10.0, 10.0, -7.0, 7.0]
        try:
            self.history = json.loads(SAVE.read_text())[-50:]
        except (OSError, ValueError):
            self.history = []
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.build_main()
        self.build_side()
        for item in self.history:
            self.add_history_row(*item)
        self.bind("<Escape>", lambda e: self.press("AC"))
        self.entry.focus_set()

    def button(self, parent, text, command, accent=False, **kw):
        b = ctk.CTkButton(parent, text=text, command=command, corner_radius=12,
                          font=("Segoe UI", 17, "bold"),
                          fg_color=self.accent if accent else ("#d4d4d8", "#27272a"),
                          text_color="white" if accent else ("black", "white"),
                          hover_color="#52525b", **kw)
        if accent:
            self.buttons.append(b)
        return b

    def build_main(self):
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        self.fx = tk.Canvas(main, height=34, bg="#18181b", highlightthickness=0)
        self.fx.pack(fill="x")
        screen = ctk.CTkFrame(main, corner_radius=18)
        screen.pack(fill="x", pady=8)
        self.status = ctk.CTkLabel(screen, text="DEG", anchor="w")
        self.status.pack(fill="x", padx=16)
        self.entry = ctk.CTkEntry(screen, font=("Consolas", 30), justify="right", height=54, border_width=0)
        self.entry.pack(fill="x", padx=10)
        self.result = ctk.CTkLabel(screen, text="0", font=("Consolas", 40, "bold"), anchor="e", text_color=self.accent)
        self.result.pack(fill="x", padx=16, pady=(0, 8))
        self.entry.bind("<Return>", lambda e: self.press("="))
        self.entry.bind("<KeyRelease>", lambda e: self.preview())

        self.tabs = ctk.CTkTabview(main, command=self.tab_changed)
        self.tabs.pack(fill="both", expand=True)
        for name in ("Standard", "Scientific", "Programmer", "Graph", "Convert", "CHAOS"):
            self.tabs.add(name)
        self.keypad("Standard", ["MC MR M+ M−", "AC ( ) ⌫", "7 8 9 ÷", "4 5 6 ×",
                                 "1 2 3 −", "± 0 . +", "% ans ^ ="])
        self.keypad("Scientific", ["sin cos tan DEG AC ⌫", "asin acos atan π e ^",
                                   "sinh cosh tanh ( ) ÷", "ln log exp 7 8 9",
                                   "√ cbrt fact 4 5 6", "abs x² 1/x 1 2 3", "× − + 0 . ="])
        prog = self.tabs.tab("Programmer")
        ctk.CTkSegmentedButton(prog, values=["BIN", "OCT", "DEC", "HEX"],
                               command=self.set_base, variable=ctk.StringVar(value="DEC")).pack(fill="x")
        self.bases = ctk.CTkLabel(prog, text="", font=("Consolas", 13), justify="left")
        self.bases.pack(pady=4)
        holder = ctk.CTkFrame(prog, fg_color="transparent")
        holder.pack(fill="both", expand=True)
        self.keypad(holder, ["A B C D E F", "& | ^ ~ << >>", "7 8 9 ( ) ⌫",
                             "4 5 6 × // %", "1 2 3 − + AC", "0 ="])
        self.build_graph()
        self.build_convert()
        self.build_chaos()

    def keypad(self, where, rows):
        frame = self.tabs.tab(where) if isinstance(where, str) else where
        for r, row in enumerate(rows):
            line = ctk.CTkFrame(frame, fg_color="transparent")
            line.pack(fill="both", expand=True)
            for key in row.split():
                b = self.button(line, key, lambda k=key: self.press(k),
                                accent=key in ("=", "÷", "×", "−", "+"), width=40, height=30)
                b.pack(side="left", fill="both", expand=True, padx=3, pady=3)

    # ---------- logic ----------
    def compute(self, text):
        if self.tabs.get() == "Programmer":
            src = re.sub(r"[0-9A-Fa-f]+", lambda m: str(int(m[0], self.base)), text)
            src = src.replace("×", "*").replace("−", "-")
            return walk(ast.parse(src, mode="eval").body, {})
        return evaluate(text, self.status.cget("text").startswith("DEG"), self.ans)

    def show(self, v):
        if self.tabs.get() == "Programmer":
            spec = {2: "b", 8: "o", 10: "d", 16: "X"}[self.base]
            self.bases.configure(text="   ".join(f"{n} {format(v, s)[:40]}" for n, s in
                                 (("HEX", "X"), ("DEC", "d"), ("OCT", "o"))) + f"\nBIN {format(v, 'b')[:64]}")
            return format(v, spec)
        return pretty(v)

    def preview(self):
        try:
            self.result.configure(text=self.show(self.compute(self.entry.get())), text_color="gray")
        except Exception:
            pass  # half-typed expression

    def press(self, key):
        e = self.entry
        inserts = {f: f + "(" for f in "sin cos tan asin acos atan sinh cosh tanh ln log exp cbrt fact abs".split()}
        inserts.update({"√": "√(", "x²": "^2"})
        if key == "AC":
            e.delete(0, "end")
            self.result.configure(text="0")
        elif key == "⌫":
            pos = e.index("insert")
            if pos:
                e.delete(pos - 1)
        elif key == "DEG":
            now = self.status.cget("text")
            self.status.configure(text=now.replace("DEG", "RAD") if "DEG" in now else now.replace("RAD", "DEG"))
        elif key in ("±", "1/x"):
            old = e.get() or "ans"
            e.delete(0, "end")
            e.insert(0, f"-({old})" if key == "±" else f"1/({old})")
        elif key in ("MC", "MR", "M+", "M−"):
            self.memory_key(key)
        elif key == "=":
            self.solve()
        else:
            e.insert("insert", inserts.get(key, key))
        if key != "=":
            self.preview()
        e.focus_set()

    def memory_key(self, key):
        if key == "MC":
            self.memory = 0
        elif key == "MR":
            self.entry.insert("insert", f"({pretty(self.memory)})")
        else:
            try:
                v = self.compute(self.entry.get() or "ans")
                self.memory = self.memory + v if key == "M+" else self.memory - v
            except Exception:
                self.bell()
                return
        mode = self.status.cget("text")[:3]
        self.status.configure(text=mode + (f"   M = {pretty(self.memory)}" if self.memory else ""))

    def solve(self):
        expr = self.entry.get()
        if not expr:
            return
        try:
            value = self.compute(expr)
            answer = self.show(value)
        except ZeroDivisionError:
            return self.oops("Nice try. Can't divide by zero")
        except OverflowError:
            return self.oops("Too big, even for me")
        except Exception:
            return self.oops("Math says no")
        self.ans = value
        self.result.configure(text=answer, text_color=self.accent)
        self.history = (self.history + [[expr, answer]])[-50:]
        self.save()
        self.add_history_row(expr, answer)
        self.entry.delete(0, "end")
        self.entry.insert(0, answer)
        if self.party or answer in ("42", "1337"):
            self.confetti()
        self.nonsense(value)

    def oops(self, message):
        self.result.configure(text=message, text_color="#ef4444")
        x, y = self.winfo_x(), self.winfo_y()
        for i, dx in enumerate((14, -14, 10, -10, 5, -5, 0)):  # window shake
            self.after(i * 35, lambda d=dx: self.geometry(f"+{x + d}+{y}"))

    def confetti(self):
        width = self.fx.winfo_width()
        bits = []
        for _ in range(70):
            px, py = random.randrange(width or 500), random.randrange(-30, 0)
            color = random.choice(list(THEMES.values()))
            bits.append((self.fx.create_rectangle(px, py, px + 6, py + 6, fill=color, width=0),
                         random.uniform(-2, 2), random.uniform(1, 4)))
        def fall(n=0):
            for item, dx, dy in bits:
                self.fx.move(item, dx, dy) if n < 35 else self.fx.delete(item)
            if n < 35:
                self.after(30, fall, n + 1)
        fall()

    def tab_changed(self):
        self.bases.configure(text="")
        self.entry.delete(0, "end")
        self.result.configure(text="0")
        if self.tabs.get() == "Graph":
            self.after(50, self.plot)

    def set_base(self, name):
        try:
            value = self.compute(self.entry.get()) if self.entry.get() else None
        except Exception:
            value = None
        self.base = {"BIN": 2, "OCT": 8, "DEC": 10, "HEX": 16}[name]
        if value is not None:
            self.entry.delete(0, "end")
            self.entry.insert(0, self.show(value))
            self.preview()

    # ---------- CHAOS: none of this was requested ----------
    def build_chaos(self):
        tab = self.tabs.tab("CHAOS")
        self.fed, self.dodges, self.badges, self.pet_x, self.pet_dir = 0, 0, set(), 20, 6
        self.say = ctk.CTkLabel(tab, text="You should not be in here.", wraplength=520,
                                font=("Segoe UI", 16, "bold"), height=70)
        self.say.pack(fill="x")
        grid = ctk.CTkFrame(tab, fg_color="transparent")
        grid.pack(fill="x")
        stunts = [("🔮 Horoscope", self.horoscope), ("🎰 Slot math", self.slots),
                  ("🔀 Scramble digits", self.scramble), ("💣 Self-destruct", self.destruct),
                  ("🙃 Say hello", self.hello), ("🍞 Toast mode", self.toast),
                  ("🥺 Compliment me", self.compliment), ("🏆 Achievements", self.trophies)]
        for i, (text, command) in enumerate(stunts):
            grid.grid_columnconfigure(i % 2, weight=1)
            self.button(grid, text, command, True).grid(row=i // 2, column=i % 2, sticky="ew", padx=3, pady=3)
        arena = ctk.CTkFrame(tab)
        arena.pack(fill="both", expand=True, pady=6)
        self.coward = self.button(arena, "Press me", self.caught, True, width=110)
        self.coward.place(relx=.5, rely=.5, anchor="center")
        self.coward.bind("<Enter>", self.flee)
        self.pet = self.fx.create_text(20, 17, text="🐹", font=("Segoe UI Emoji", 18), fill="white")
        self.walk_pet()

    def unlock(self, name):
        if name not in self.badges:
            self.badges.add(name)
            self.say.configure(text=f"🏆 Achievement unlocked: {name}")

    def walk_pet(self):
        width = max(self.fx.winfo_width(), 100)
        if not 10 < self.pet_x + self.pet_dir < width - 10:
            self.pet_dir *= -1
        self.pet_x += self.pet_dir
        self.fx.coords(self.pet, self.pet_x, 17)
        self.after(150, self.walk_pet)

    def nonsense(self, value):
        self.fed += 1
        self.fx.itemconfigure(self.pet, font=("Segoe UI Emoji", min(18 + self.fed // 3, 26)))
        bananas = f"That is {pretty(value)} bananas, or about {float(value) * 0.18:.4g} m of banana." if abs(value) < 1e12 else "That is too many bananas."
        roman = ""
        if value == int(value) and 0 < value < 4000:
            n = int(value)
            for num, sym in zip((1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1),
                                "M CM D CD C XC L XL X IX V IV I".split()):
                count, n = divmod(n, num)
                roman += sym * count
            roman = f"\nThe Romans would call it {roman}."
        mood = random.choice(["The hamster ate your math.", "I could have told you that.",
                              "Bold choice of numbers.", "The hamster demands more."])
        self.say.configure(text=f"{mood}\n{bananas}{roman}")
        if self.fed == 1:
            self.unlock("Baby's First Equals")
        if self.fed == 10:
            self.unlock("Hamster Overfeeder")

    def horoscope(self):
        sign = random.choice(["7", "π", "zero", "a suspicious fraction", "the square root of Tuesday"])
        fate = random.choice(["avoid long division", "a remainder will find you", "carry the one, emotionally",
                              "your decimals are in retrograde"])
        self.say.configure(text=f"Your ruling number is {sign}: {fate}.")

    def slots(self, spins=15):
        a, b = random.randint(1, 12), random.randint(1, 12)
        o = random.choice("+−×")
        self.result.configure(text=f"{a} {o} {b}")
        if spins:
            self.after(80, self.slots, spins - 1)
        else:
            self.entry.delete(0, "end")
            self.entry.insert(0, f"{a}{o}{b}")
            self.say.configure(text="The slots have chosen your homework. Press = somewhere.")

    def scramble(self):
        found, stack = [], [self.tabs]
        while stack:
            w = stack.pop()
            stack += w.winfo_children()
            if isinstance(w, ctk.CTkButton) and w.cget("text") in list("0123456789"):
                found.append(w)
        by_frame = {}
        for w in found:
            by_frame.setdefault(str(w.master.master), []).append(w)
        for group in by_frame.values():
            digits = [w.cget("text") for w in group]
            random.shuffle(digits)
            for w, d in zip(group, digits):
                w.configure(text=d, command=lambda k=d: self.press(k))
        self.say.configure(text="Digits scrambled. Good luck. Press again to make it worse.")
        self.unlock("Agent of Disorder")

    def destruct(self, n=5):
        if n:
            self.say.configure(text=f"💣 Self-destruct in {n}...")
            self.bell()
            self.after(1000, self.destruct, n - 1)
        else:
            self.say.configure(text="💥 ...the budget only covered confetti.")
            self.confetti()

    def hello(self):
        self.result.configure(text="0.7734")
        self.say.configure(text="Turn your monitor upside down. I'll wait.")

    def toast(self, n=0):
        stages = ["🍞 Inserting bread...", "🔥 Toasting...", "🔥🔥 Calculating crispiness...", "🍞 Ding! Toast = 1 (imaginary)"]
        self.say.configure(text=stages[n])
        if n < 3:
            self.after(900, self.toast, n + 1)

    def compliment(self):
        self.say.configure(text=random.choice(["Your parentheses are beautifully balanced.",
                           "You press buttons like a professional.", "Even the hamster respects you."]))

    def trophies(self):
        self.say.configure(text=", ".join(sorted(self.badges)) or "Nothing yet. The hamster is disappointed.")

    def flee(self, _event):
        if self.dodges < 8:
            self.dodges += 1
            self.coward.place(relx=random.uniform(.15, .85), rely=random.uniform(.2, .8))
            self.coward.configure(text=random.choice(["Nope", "Too slow", "Missed", "Hehe"]))
        else:
            self.coward.configure(text="Fine. Click.")

    def caught(self):
        self.dodges = 0
        self.coward.configure(text="Press me")
        self.unlock("Button Catcher")
        self.confetti()

    # ---------- graph ----------
    def build_graph(self):
        tab = self.tabs.tab("Graph")
        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(fill="x")
        self.func = ctk.CTkEntry(bar, placeholder_text="y = ...   separate curves with ;")
        self.func.insert(0, "sin(x)*3; x^2/10")
        self.func.pack(side="left", fill="x", expand=True)
        self.button(bar, "Plot", self.plot, True, width=70).pack(side="left", padx=4)
        self.func.bind("<Return>", lambda e: self.plot())
        self.graph = c = tk.Canvas(tab, bg="#111113", highlightthickness=0, height=240)
        c.pack(fill="both", expand=True, pady=6)
        c.bind("<Configure>", lambda e: self.plot())
        c.bind("<MouseWheel>", lambda e: self.zoom(0.85 if e.delta > 0 else 1.18))
        c.bind("<Button-4>", lambda e: self.zoom(0.85))
        c.bind("<Button-5>", lambda e: self.zoom(1.18))
        c.bind("<ButtonPress-1>", lambda e: setattr(self, "drag", (e.x, e.y)))
        c.bind("<B1-Motion>", self.pan)
        c.bind("<Motion>", self.hover)

    def plot(self):
        c, (x0, x1, y0, y1) = self.graph, self.view
        w, h = c.winfo_width(), c.winfo_height()
        c.delete("all")
        sx = lambda x: (x - x0) / (x1 - x0) * w
        sy = lambda y: h - (y - y0) / (y1 - y0) * h
        step = 10 ** math.floor(math.log10((x1 - x0) / 4))
        for lo, hi, vertical in ((x0, x1, True), (y0, y1, False)):
            for i in range(math.ceil(lo / step), math.floor(hi / step) + 1):
                v = i * step
                color = "#a1a1aa" if i == 0 else "#27272a"
                if vertical:
                    c.create_line(sx(v), 0, sx(v), h, fill=color)
                    c.create_text(sx(v) + 3, h - 8, text=f"{v:g}", fill="gray", anchor="w")
                else:
                    c.create_line(0, sy(v), w, sy(v), fill=color)
                    c.create_text(4, sy(v) - 7, text=f"{v:g}", fill="gray", anchor="w")
        colors = ["#22d3ee", "#f472b6", "#a3e635", "#fbbf24"]
        for n, f in enumerate(self.func.get().split(";")[:4]):
            last = None
            for px in range(0, w, 3):
                try:
                    y = evaluate(f, degrees=False, x=x0 + px / w * (x1 - x0))
                    point = (px, sy(y)) if -h < sy(y) < 2 * h else None
                except Exception:
                    point = None
                if last and point and abs(point[1] - last[1]) < h:
                    c.create_line(*last, *point, fill=colors[n], width=2)
                last = point

    def zoom(self, k):
        x0, x1, y0, y1 = self.view
        if not 0.01 < (x1 - x0) * k < 100000:
            return
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * k / 2, (y1 - y0) * k / 2
        self.view = [cx - rx, cx + rx, cy - ry, cy + ry]
        self.plot()

    def pan(self, e):
        x0, x1, y0, y1 = self.view
        dx = (e.x - self.drag[0]) * (x1 - x0) / self.graph.winfo_width()
        dy = (e.y - self.drag[1]) * (y1 - y0) / self.graph.winfo_height()
        self.view, self.drag = [x0 - dx, x1 - dx, y0 + dy, y1 + dy], (e.x, e.y)
        self.plot()

    def hover(self, e):
        x0, x1, y0, y1 = self.view
        x = x0 + e.x / self.graph.winfo_width() * (x1 - x0)
        y = y1 - e.y / self.graph.winfo_height() * (y1 - y0)
        self.graph.delete("tip")
        self.graph.create_text(self.graph.winfo_width() - 8, 12, anchor="e", fill="white",
                               text=f"({x:.3f}, {y:.3f})", tags="tip")

    # ---------- converter ----------
    def build_convert(self):
        self.units = {
            "Length": {"m": 1, "km": 1000, "cm": .01, "mi": 1609.344, "ft": .3048, "in": .0254},
            "Mass": {"kg": 1, "g": .001, "lb": .45359237, "oz": .028349523125, "tonne": 1000},
            "Data": {"B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9, "KiB": 1024, "MiB": 1024**2},
            "Time": {"s": 1, "min": 60, "hour": 3600, "day": 86400, "week": 604800},
            "Speed": {"m/s": 1, "km/h": 1 / 3.6, "mph": .44704, "knot": 1852 / 3600},
            "Temp": {"C": 0, "F": 0, "K": 0}}
        tab = self.tabs.tab("Convert")
        ctk.CTkSegmentedButton(tab, values=list(self.units), command=self.category,
                               variable=ctk.StringVar(value="Length")).pack(fill="x", pady=8)
        self.amount = ctk.StringVar(value="1")
        ctk.CTkEntry(tab, textvariable=self.amount, font=("Consolas", 24), height=46).pack(fill="x", pady=6)
        self.src = ctk.CTkOptionMenu(tab, command=lambda _: self.convert())
        self.src.pack(pady=6)
        self.dst = ctk.CTkOptionMenu(tab, command=lambda _: self.convert())
        self.dst.pack(pady=6)
        self.button(tab, "⇅ Swap", self.swap, True).pack(pady=6)
        self.converted = ctk.CTkLabel(tab, font=("Consolas", 30, "bold"))
        self.converted.pack(pady=12)
        self.amount.trace_add("write", lambda *a: self.convert())
        self.category("Length")

    def category(self, name):
        self.cat = name
        keys = list(self.units[name])
        for menu, value in ((self.src, keys[0]), (self.dst, keys[1])):
            menu.configure(values=keys)
            menu.set(value)
        self.convert()

    def swap(self):
        a, b = self.src.get(), self.dst.get()
        self.src.set(b)
        self.dst.set(a)
        self.convert()

    def convert(self):
        try:
            v, a, b = float(self.amount.get()), self.src.get(), self.dst.get()
            if self.cat == "Temp":
                c = {"C": v, "F": (v - 32) * 5 / 9, "K": v - 273.15}[a]
                out = {"C": c, "F": c * 9 / 5 + 32, "K": c + 273.15}[b]
            else:
                out = v * self.units[self.cat][a] / self.units[self.cat][b]
            self.converted.configure(text=f"{out:.10g} {b}")
        except ValueError:
            self.converted.configure(text="—")

    # ---------- history + theming ----------
    def build_side(self):
        side = ctk.CTkFrame(self, width=250, corner_radius=0)
        side.grid(row=0, column=1, sticky="nsew")
        ctk.CTkLabel(side, text="MEGACALC 9000", font=("Segoe UI", 22, "bold")).pack(pady=12)
        ctk.CTkOptionMenu(side, values=list(THEMES), command=self.set_theme).pack(pady=4)
        ctk.CTkSwitch(side, text="Light mode", command=self.toggle_light).pack(pady=4)
        ctk.CTkSwitch(side, text="🎉 PARTY MODE", command=self.toggle_party).pack(pady=4)
        self.log = ctk.CTkScrollableFrame(side, label_text="History (click to reuse)", width=220)
        self.log.pack(fill="both", expand=True, padx=8, pady=8)
        self.button(side, "Copy result", self.copy).pack(fill="x", padx=12, pady=3)
        self.button(side, "Clear history", self.clear, True).pack(fill="x", padx=12, pady=(3, 12))

    def add_history_row(self, expr, answer):
        ctk.CTkButton(self.log, text=f"{expr[:28]}\n= {answer[:24]}", anchor="e", fg_color="transparent",
                      text_color=("black", "white"), font=("Consolas", 13),
                      command=lambda: self.reuse(answer)).pack(fill="x")

    def reuse(self, answer):
        if self.tabs.get() in ("Graph", "Convert", "CHAOS"):
            self.tabs.set("Standard")
        self.entry.insert("insert", answer)
        self.preview()

    def save(self):
        try:
            SAVE.write_text(json.dumps(self.history))
        except OSError:
            pass

    def clear(self):
        self.history = []
        self.save()
        for row in self.log.winfo_children():
            row.destroy()

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.result.cget("text"))

    def paint(self, color):
        self.accent = color
        for b in self.buttons:
            b.configure(fg_color=color)
        self.result.configure(text_color=color)

    def set_theme(self, name):
        self.paint(THEMES[name])
        self.theme = name

    def toggle_light(self):
        ctk.set_appearance_mode("light" if ctk.get_appearance_mode() == "Dark" else "dark")

    def toggle_party(self):
        self.party = not self.party
        if self.party:
            self.rainbow()
        else:
            self.paint(THEMES[getattr(self, "theme", "Neon")])

    def rainbow(self):
        if not self.party:
            return
        self.hue = (self.hue + 0.02) % 1
        r, g, b = colorsys.hsv_to_rgb(self.hue, 0.8, 0.85)
        self.paint(f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}")
        if random.random() < 0.05:
            self.confetti()
        self.after(120, self.rainbow)

if __name__ == "__main__":
    MegaCalc().mainloop()
