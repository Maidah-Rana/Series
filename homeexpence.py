import tkinter as tk
from tkinter import filedialog, messagebox
import json
import os
from datetime import datetime, timedelta, date
from collections import defaultdict

APP_TITLE = "Luxury Home Planner"
DATA_FILE = "home_planner_data.json"

# -------------------------
# Utilities / Storage
# -------------------------
def load_data():
    if not os.path.exists(DATA_FILE):
        return {
            "settings": {
                "currency": "₹",
                "theme": "lux",  # lux (black sidebar) or light
                "week_start": "Mon"
            },
            "expenses": [],  # {date, category, subcategory, desc, amount, account}
            "accounts": [  # some sample accounts to start
                {"name": "Main Bank", "type": "Savings", "balance": 50000.0},
                {"name": "Wallet", "type": "Cash", "balance": 2000.0},
            ],
            "budgets": [  # optional monthly budgets by category
                {"category": "Home", "amount": 15000.0},
                {"category": "Child", "amount": 8000.0},
                {"category": "Groceries", "amount": 7000.0},
                {"category": "Utilities", "amount": 6000.0},
            ],
            "recurring": [  # recurring bills
                {"name": "Electricity", "amount": 2500.0, "due_day": 10},
                {"name": "Internet", "amount": 1200.0, "due_day": 5},
                {"name": "School Fee", "amount": 3500.0, "due_day": 1},
            ],
        }
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        messagebox.showerror("Error", "Failed to load data file. Creating a new one.")
        return {
            "settings": {"currency": "₹", "theme": "lux", "week_start": "Mon"},
            "expenses": [], "accounts": [], "budgets": [], "recurring": []
        }

def save_data(data):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        messagebox.showerror("Save Error", str(e))


def money(v):
    try:
        return float(v)
    except Exception:
        return 0.0

# Common categories (expandable)
CATEGORIES = [
    "Home", "Child", "Groceries", "Utilities", "Transport", "Healthcare",
    "Entertainment", "Education", "EMI/Loans", "Misc"
]

# -------------------------
# Base View
# -------------------------
class View(tk.Frame):
    """
    Modified View: wraps view content inside a scrollable canvas/frame so each tab will overflow with scrollbars.
    All helper methods (header, card, label, entry, button) place widgets inside the internal content frame.
    """
    def __init__(self, master, app):
        super().__init__(master, bg=app.bg)
        self.app = app
        self.pad = 16

        # create scrollable area for this view
        # container is this Frame itself; inside it we place a Canvas and scrollbars and an inner content frame
        self._canvas = tk.Canvas(self, bg=app.bg, highlightthickness=0)
        self._v_scroll = tk.Scrollbar(self, orient="vertical", command=self._canvas.yview)
        self._h_scroll = tk.Scrollbar(self, orient="horizontal", command=self._canvas.xview)

        # inner frame that will hold all view widgets
        self._inner = tk.Frame(self._canvas, bg=app.bg)

        # ensure canvas scrollregion updates when inner resizes
        self._inner.bind("<Configure>", lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all")))

        self._canvas.create_window((0, 0), window=self._inner, anchor="nw")
        self._canvas.configure(yscrollcommand=self._v_scroll.set, xscrollcommand=self._h_scroll.set)

        # layout: canvas left/top, v_scroll right, h_scroll bottom
        self._canvas.pack(side="left", fill="both", expand=True)
        self._v_scroll.pack(side="right", fill="y")
        self._h_scroll.pack(side="bottom", fill="x")

        # expose content area for helper methods
        self.content = self._inner

    # helper methods create widgets inside self.content (the scrollable area)
    def header(self, text):
        lbl = tk.Label(self.content, text=text, bg=self.app.bg, fg=self.app.fg,
                        font=("Segoe UI", 22, "bold"))
        lbl.pack(anchor="w", padx=self.pad, pady=(self.pad, 8))
        return lbl

    def card(self, parent=None):
        p = parent or self.content
        frame = tk.Frame(p, bg=self.app.card_bg, bd=0, highlightthickness=0)
        frame.pack(fill="x", padx=self.pad, pady=8)
        frame.configure(padx=16, pady=16)
        return frame

    def label(self, parent, text, muted=False):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=(self.app.muted if muted else self.app.fg),
                        font=("Segoe UI", 11))

    def entry(self, parent, width=24):
        e = tk.Entry(parent, width=width, bg="white", fg="#111", relief="flat", highlightthickness=1)
        e.configure(highlightbackground="#E5E7EB", highlightcolor="#9CA3AF", insertbackground="#111")
        return e

    def button(self, parent, text, command=None, kind="primary"):
        if kind == "primary":
            bg, fg = self.app.accent, "white"
        elif kind == "danger":
            bg, fg = "#EF4444", "white"
        else:
            bg, fg = "#111", "white"
        b = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                      activebackground=bg, activeforeground=fg,
                      bd=0, padx=14, pady=10, font=("Segoe UI", 11, "bold"))
        return b

# -------------------------
# Dashboard
# -------------------------
class Dashboard(View):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.header("🏠 Home Dashboard")
        self._overview_cards()
        self._upcoming_bills()

    def _overview_cards(self):
        row = self.card()
        # Total this month, Child, Home, All
        totals = calc_month_totals(self.app.data)
        currency = self.app.data["settings"]["currency"]

        def stat(frame, title, value):
            box = tk.Frame(frame, bg=self.app.card_bg)
            box.pack(side="left", padx=8, pady=8)
            tk.Label(box, text=title, bg=self.app.card_bg, fg=self.app.muted, font=("Segoe UI", 10)).pack(anchor="w")
            tk.Label(box, text=f"{currency}{value:,.2f}", bg=self.app.card_bg, fg=self.app.fg,
                     font=("Segoe UI", 18, "bold")).pack(anchor="w")

        stat(row, "Total (This Month)", totals["total"])
        stat(row, "Child Expenses", totals["Child"])
        stat(row, "Home Expenses", totals["Home"])
        stat(row, "Groceries", totals["Groceries"])

        # simple spending bar — place canvas inside the scrollable content
        canvas = tk.Canvas(self.content, height=120, bg=self.app.bg, highlightthickness=0)
        canvas.pack(fill="x", padx=self.pad, pady=4)
        draw_month_bar(canvas, self.app.data)

    def _upcoming_bills(self):
        frm = self.card()
        self.label(frm, "Upcoming Bills (30 days)", muted=False).pack(anchor="w")
        lst = tk.Frame(frm, bg=self.app.card_bg)
        lst.pack(fill="x", pady=(8, 0))
        for b in upcoming_bills(self.app.data, 30):
            line = tk.Frame(lst, bg=self.app.card_bg)
            line.pack(fill="x", pady=4)
            self.label(line, f"{b['name']} — {self.app.data['settings']['currency']}{b['amount']:,.2f}").pack(side="left")
            self.label(line, b["due"].strftime("%Y-%m-%d"), muted=True).pack(side="right")

# -------------------------
# Add Expense
# -------------------------
class AddExpense(View):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.header("➕ Add Expense")
        card = self.card()

        grid = tk.Frame(card, bg=card["bg"]) ; grid.pack(fill="x")
        r = 0
        def row(lbl):
            nonlocal r
            l = self.label(grid, lbl) ; l.grid(row=r, column=0, sticky="w", pady=6)
            r += 1

        row("Date (YYYY-MM-DD)")
        self.date_e = self.entry(grid)
        self.date_e.insert(0, date.today().strftime("%Y-%m-%d"))
        self.date_e.grid(row=0, column=1, sticky="w", padx=12)

        row("Category")
        self.cat_e = tk.StringVar(value=CATEGORIES[0])
        self.cat_menu = tk.OptionMenu(grid, self.cat_e, *CATEGORIES)
        self.cat_menu.configure(bg=card["bg"], fg=self.app.fg, highlightthickness=0, bd=0)
        self.cat_menu.grid(row=1, column=1, sticky="w", padx=12)

        row("Subcategory")
        self.sub_e = self.entry(grid); self.sub_e.grid(row=2, column=1, sticky="w", padx=12)

        row("Description")
        self.desc_e = self.entry(grid, 40); self.desc_e.grid(row=3, column=1, sticky="w", padx=12)

        row("Amount")
        self.amount_e = self.entry(grid); self.amount_e.grid(row=4, column=1, sticky="w", padx=12)

        row("Account")
        names = [a["name"] for a in self.app.data["accounts"]] or ["Cash"]
        self.acc_v = tk.StringVar(value=names[0])
        self.acc_menu = tk.OptionMenu(grid, self.acc_v, *names)
        self.acc_menu.configure(bg=card["bg"], fg=self.app.fg, highlightthickness=0, bd=0)
        self.acc_menu.grid(row=5, column=1, sticky="w", padx=12)

        btns = tk.Frame(card, bg=card["bg"]) ; btns.pack(fill="x", pady=(12,0))
        self.button(btns, "Add", self.add, "primary").pack(side="left")
        self.button(btns, "Reset", self.reset, "ghost").pack(side="left", padx=8)

    def reset(self):
        self.sub_e.delete(0, tk.END)
        self.desc_e.delete(0, tk.END)
        self.amount_e.delete(0, tk.END)

    def add(self):
        try:
            d = datetime.strptime(self.date_e.get().strip(), "%Y-%m-%d").date()
        except Exception:
            messagebox.showerror("Invalid", "Date must be YYYY-MM-DD")
            return
        cat = self.cat_e.get()
        sub = self.sub_e.get().strip()
        desc = self.desc_e.get().strip()
        amt = money(self.amount_e.get())
        acc = self.acc_v.get()
        if amt <= 0:
            messagebox.showerror("Invalid", "Amount must be positive")
            return
        self.app.data["expenses"].append({
            "date": d.strftime("%Y-%m-%d"), "category": cat, "subcategory": sub,
            "desc": desc, "amount": amt, "account": acc
        })
        # deduct from account balance if exists
        for a in self.app.data["accounts"]:
            if a["name"] == acc:
                a["balance"] = round(a.get("balance", 0.0) - amt, 2)
                break
        save_data(self.app.data)
        messagebox.showinfo("Added", "Expense recorded.")
        self.reset()

# -------------------------
# Expenses List & Filter
# -------------------------
class Expenses(View):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.header("📒 Expenses")
        self._filters()
        self._table()
        self.refresh()

    def _filters(self):
        frm = self.card()
        self.label(frm, "Quick Filters", muted=True).pack(anchor="w")
        row = tk.Frame(frm, bg=frm["bg"]) ; row.pack(fill="x", pady=(8,0))
        tk.Label(row, text="From", bg=frm["bg"], fg=self.app.fg).pack(side="left")
        self.from_e = self.entry(row, 12) ; self.from_e.pack(side="left", padx=6)
        self.from_e.insert(0, first_of_month().strftime("%Y-%m-%d"))
        tk.Label(row, text="To", bg=frm["bg"], fg=self.app.fg).pack(side="left")
        self.to_e = self.entry(row, 12) ; self.to_e.pack(side="left", padx=6)
        self.to_e.insert(0, date.today().strftime("%Y-%m-%d"))

        tk.Label(row, text="Category", bg=frm["bg"], fg=self.app.fg).pack(side="left", padx=(12,0))
        self.cat_v = tk.StringVar(value="All")
        tk.OptionMenu(row, self.cat_v, "All", *CATEGORIES).pack(side="left")
        self.button(row, "Apply", self.refresh).pack(side="left", padx=10)
        self.button(row, "Export CSV", self.export_csv).pack(side="left")

    def _table(self):
        frm = self.card()
        # simple headings row
        head = tk.Frame(frm, bg=frm["bg"]) ; head.pack(fill="x")
        cols = ["Date", "Category", "Subcategory", "Description", "Amount", "Account"]
        widths = [12, 12, 14, 28, 10, 12]
        self._col_labels = []
        for i, (t, w) in enumerate(zip(cols, widths)):
            lab = tk.Label(head, text=t, width=w, anchor="w", bg=frm["bg"], fg=self.app.muted,
                           font=("Segoe UI", 10, "bold"))
            lab.grid(row=0, column=i, padx=4, pady=4, sticky="w")
            self._col_labels.append(lab)
        self.body = tk.Frame(frm, bg=frm["bg"]) ; self.body.pack(fill="both", expand=True)

    def refresh(self):
        for w in self.body.winfo_children():
            w.destroy()
        currency = self.app.data["settings"]["currency"]
        # collect filter
        try:
            f = datetime.strptime(self.from_e.get().strip(), "%Y-%m-%d").date()
            t = datetime.strptime(self.to_e.get().strip(), "%Y-%m-%d").date()
        except Exception:
            f, t = first_of_month(), date.today()
        cat = self.cat_v.get()
        rows = []
        for e in self.app.data["expenses"]:
            d = datetime.strptime(e["date"], "%Y-%m-%d").date()
            if d < f or d > t:
                continue
            if cat != "All" and e["category"] != cat:
                continue
            rows.append(e)
        # render rows
        alt = False
        self.total_label = tk.Label(self.body, text="", bg=self.body["bg"], fg=self.app.fg, font=("Segoe UI", 11, "bold"))
        for i, e in enumerate(rows):
            line = tk.Frame(self.body, bg=("#F9FAFB" if alt else self.body["bg"]))
            alt = not alt
            line.pack(fill="x")
            vals = [e["date"], e["category"], e.get("subcategory", ""), e.get("desc", ""), f"{currency}{e['amount']:,.2f}", e.get("account", "")]
            widths = [12, 12, 14, 28, 10, 12]
            for j, (v, w) in enumerate(zip(vals, widths)):
                tk.Label(line, text=v, width=w, anchor="w", bg=line["bg"], fg="#111").grid(row=0, column=j, padx=4, pady=4, sticky="w")
        # total
        total_amt = sum(e["amount"] for e in rows)
        tk.Label(self.body, text=f"Total: {currency}{total_amt:,.2f}", bg=self.body["bg"], fg=self.app.fg,
                 font=("Segoe UI", 12, "bold")).pack(anchor="e", padx=8, pady=8)

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("date,category,subcategory,description,amount,account\n")
                for e in self.app.data["expenses"]:
                    row = [e.get("date",""), e.get("category",""), e.get("subcategory",""),
                           e.get("desc",""), str(e.get("amount",0)), e.get("account","")]
                    f.write(",".join(r.replace(","," ") for r in row) + "\n")
            messagebox.showinfo("Exported", "CSV exported successfully.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

# -------------------------
# Budgets
# -------------------------
class Budgets(View):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.header("🎯 Budgets")
        self._list()

    def _list(self):
        self.wrapper = self.card()
        self.render()

    def render(self):
        for w in self.wrapper.winfo_children():
            w.destroy()
        currency = self.app.data["settings"]["currency"]
        # list budgets with progress
        now = date.today()
        month_exp = sum(e["amount"] for e in self.app.data["expenses"] if same_month(e["date"], now))
        cat_exp = defaultdict(float)
        for e in self.app.data["expenses"]:
            d = datetime.strptime(e["date"], "%Y-%m-%d").date()
            if d.year == now.year and d.month == now.month:
                cat_exp[e["category"]] += e["amount"]

        for b in self.app.data.get("budgets", []):
            line = tk.Frame(self.wrapper, bg=self.wrapper["bg"]) ; line.pack(fill="x", pady=6)
            tk.Label(line, text=b["category"], bg=line["bg"], fg=self.app.fg, font=("Segoe UI", 12, "bold")).pack(anchor="w")
            spent = cat_exp.get(b["category"], 0.0)
            mx = max(b["amount"], 1)
            pct = max(0.0, min(1.0, spent/mx))
            bar = tk.Canvas(line, height=12, bg=line["bg"], highlightthickness=0)
            bar.pack(fill="x", pady=6)
            w = bar.winfo_reqwidth()
            bar.update_idletasks()
            w = bar.winfo_width() or 400
            fill_w = int(pct * w)
            bar.create_rectangle(0, 0, w, 12, fill="#E5E7EB", width=0)
            bar.create_rectangle(0, 0, fill_w, 12, fill=("#111" if pct < 0.9 else "#EF4444"), width=0)
            info = f"{currency}{spent:,.2f} / {currency}{b['amount']:,.2f} ({int(pct*100)}%)"
            tk.Label(line, text=info, bg=line["bg"], fg=self.app.muted).pack(anchor="w")

        # add new
        add = tk.Frame(self.wrapper, bg=self.wrapper["bg"]) ; add.pack(fill="x", pady=12)
        tk.Label(add, text="Add / Update Budget", bg=add["bg"], fg=self.app.muted).pack(anchor="w")
        row = tk.Frame(add, bg=add["bg"]) ; row.pack(fill="x", pady=6)
        self.new_cat = tk.StringVar(value=CATEGORIES[0])
        tk.OptionMenu(row, self.new_cat, *CATEGORIES).pack(side="left")
        self.new_amt = self.entry(row, 12) ; self.new_amt.pack(side="left", padx=8)
        self.button(row, "Save", self.save_budget).pack(side="left")

    def save_budget(self):
        cat = self.new_cat.get()
        amt = money(self.new_amt.get())
        if amt <= 0:
            messagebox.showerror("Invalid", "Amount must be positive")
            return
        found = False
        for b in self.app.data["budgets"]:
            if b["category"] == cat:
                b["amount"] = amt
                found = True
                break
        if not found:
            self.app.data["budgets"].append({"category": cat, "amount": amt})
        save_data(self.app.data)
        self.render()

# -------------------------
# Accounts
# -------------------------
class Accounts(View):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.header("🏦 Bank & Cash Accounts")
        self.list_card = self.card()
        self.render()

    def render(self):
        for w in self.list_card.winfo_children():
            w.destroy()
        currency = self.app.data["settings"]["currency"]
        for acc in self.app.data["accounts"]:
            row = tk.Frame(self.list_card, bg=self.list_card["bg"]) ; row.pack(fill="x", pady=6)
            tk.Label(row, text=f"{acc['name']} • {acc['type']}", bg=row["bg"], fg=self.app.fg,
                     font=("Segoe UI", 12, "bold")).pack(side="left")
            tk.Label(row, text=f"{currency}{acc['balance']:,.2f}", bg=row["bg"], fg=self.app.fg,
                     font=("Segoe UI", 12)).pack(side="right")
        add = tk.Frame(self.list_card, bg=self.list_card["bg"]) ; add.pack(fill="x", pady=(12,0))
        tk.Label(add, text="Add Account", bg=add["bg"], fg=self.app.muted).pack(anchor="w")
        row = tk.Frame(add, bg=add["bg"]) ; row.pack(fill="x", pady=6)
        self.acc_name = self.entry(row, 18); self.acc_name.pack(side="left", padx=6)
        self.acc_type = self.entry(row, 12); self.acc_type.insert(0, "Savings"); self.acc_type.pack(side="left", padx=6)
        self.acc_bal = self.entry(row, 12); self.acc_bal.insert(0, "0"); self.acc_bal.pack(side="left", padx=6)
        self.button(row, "Add", self.add_acc).pack(side="left")

    def add_acc(self):
        name = self.acc_name.get().strip()
        typ = self.acc_type.get().strip() or "Other"
        bal = money(self.acc_bal.get())
        if not name:
            return
        self.app.data["accounts"].append({"name": name, "type": typ, "balance": bal})
        save_data(self.app.data)
        self.render()

# -------------------------
# Recurring Bills
# -------------------------
class Recurring(View):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.header("🔁 Recurring Bills")
        self.wrap = self.card()
        self.render()

    def render(self):
        for w in self.wrap.winfo_children():
            w.destroy()
        currency = self.app.data["settings"]["currency"]
        for b in self.app.data["recurring"]:
            row = tk.Frame(self.wrap, bg=self.wrap["bg"]) ; row.pack(fill="x", pady=6)
            tk.Label(row, text=f"{b['name']} (every month, day {b['due_day']})",
                     bg=row["bg"], fg=self.app.fg, font=("Segoe UI", 12, "bold")).pack(side="left")
            tk.Label(row, text=f"{currency}{b['amount']:,.2f}", bg=row["bg"], fg=self.app.fg).pack(side="right")
        add = tk.Frame(self.wrap, bg=self.wrap["bg"]) ; add.pack(fill="x", pady=(12,0))
        tk.Label(add, text="Add Bill", bg=add["bg"], fg=self.app.muted).pack(anchor="w")
        row = tk.Frame(add, bg=add["bg"]) ; row.pack(fill="x", pady=6)
        self.rb_name = self.entry(row, 18); self.rb_name.pack(side="left", padx=6)
        self.rb_amt = self.entry(row, 10); self.rb_amt.pack(side="left", padx=6)
        self.rb_day = self.entry(row, 6); self.rb_day.insert(0, "1"); self.rb_day.pack(side="left", padx=6)
        self.button(row, "Add", self.add_bill).pack(side="left")

    def add_bill(self):
        name = self.rb_name.get().strip()
        amt = money(self.rb_amt.get())
        try:
            day = int(self.rb_day.get())
        except Exception:
            day = 1
        if not name or amt <= 0:
            return
        self.app.data["recurring"].append({"name": name, "amount": amt, "due_day": max(1, min(28, day))})
        save_data(self.app.data)
        self.render()

# -------------------------
# Planner (Calendar-ish)
# -------------------------
class Planner(View):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.header("🗓 Planner")
        self.draw()

    def draw(self):
        frm = self.card()
        today = date.today()
        weeks = self.month_grid(today.year, today.month)
        # header row
        hdr = tk.Frame(frm, bg=frm["bg"]) ; hdr.pack(fill="x")
        for wday in ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]:
            tk.Label(hdr, text=wday, bg=hdr["bg"], fg=self.app.muted, width=12).pack(side="left", padx=2)
        # weeks
        for wk in weeks:
            row = tk.Frame(frm, bg=frm["bg"]) ; row.pack(fill="x", pady=2)
            for d in wk:
                cell = tk.Frame(row, bg="#F9FAFB", width=120, height=80)
                cell.pack_propagate(False)
                cell.pack(side="left", padx=2)
                if d is not None:
                    tk.Label(cell, text=str(d.day), bg=cell["bg"], fg="#111", font=("Segoe UI", 10, "bold")).pack(anchor="ne", padx=6, pady=4)
                    # sum expenses this day
                    day_total = sum(e["amount"] for e in self.app.data["expenses"] if e["date"] == d.strftime("%Y-%m-%d"))
                    if day_total:
                        tk.Label(cell, text=f"{self.app.data['settings']['currency']}{day_total:,.0f}", bg=cell["bg"], fg="#111").pack(anchor="sw", padx=6, pady=4)

    def month_grid(self, y, m):
        first = date(y, m, 1)
        start_idx = (first.weekday())  # Mon=0
        days = (date(y + (m//12), (m % 12) + 1, 1) - timedelta(days=1)).day
        cells = [None]*start_idx + [date(y, m, i) for i in range(1, days+1)]
        # chunk by 7
        weeks = []
        for i in range(0, len(cells), 7):
            weeks.append(cells[i:i+7] + [None]*max(0, 7 - len(cells[i:i+7])))
        return weeks

# -------------------------
# Reports (Month Bar Chart)
# -------------------------
class Reports(View):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.header("📊 Reports")
        # put canvas inside the scrollable content
        self.canvas = tk.Canvas(self.content, height=240, bg=self.app.bg, highlightthickness=0)
        self.canvas.pack(fill="x", padx=self.pad, pady=8)
        self.draw()

    def draw(self):
        draw_month_bar(self.canvas, self.app.data)

# -------------------------
# Settings
# -------------------------
class Settings(View):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.header("⚙ Settings")
        frm = self.card()
        tk.Label(frm, text="Currency Symbol", bg=frm["bg"], fg=self.app.fg).grid(row=0, column=0, sticky="w", pady=6)
        self.cur_e = self.entry(frm, 8) ; self.cur_e.insert(0, self.app.data["settings"].get("currency", "₹"))
        self.cur_e.grid(row=0, column=1, sticky="w", padx=12)

        tk.Label(frm, text="Theme", bg=frm["bg"], fg=self.app.fg).grid(row=1, column=0, sticky="w", pady=6)
        self.theme_v = tk.StringVar(value=self.app.data["settings"].get("theme", "lux"))
        tk.OptionMenu(frm, self.theme_v, "lux", "light").grid(row=1, column=1, sticky="w", padx=12)

        row = tk.Frame(frm, bg=frm["bg"]) ; row.grid(row=2, column=0, columnspan=2, sticky="w", pady=(12,0))
        self.button(row, "Save Settings", self.save).pack(side="left")
        self.button(row, "Export Backup", self.export_backup).pack(side="left", padx=8)
        self.button(row, "Import Backup", self.import_backup).pack(side="left")

        danger = self.card()
        tk.Label(danger, text="Danger Zone", bg=danger["bg"], fg="#EF4444", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.button(danger, "Reset All Data", self.reset_all, kind="danger").pack(anchor="w", pady=8)

    def save(self):
        self.app.data["settings"]["currency"] = self.cur_e.get() or "₹"
        self.app.data["settings"]["theme"] = self.theme_v.get()
        save_data(self.app.data)
        self.app.apply_theme()  # refresh colors
        messagebox.showinfo("Saved", "Settings updated.")

    def export_backup(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not path: return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.app.data, f, indent=2)
        messagebox.showinfo("Exported", "Backup exported.")

    def import_backup(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path: return
        try:
            with open(path, "r", encoding="utf-8") as f:
                self.app.data = json.load(f)
            save_data(self.app.data)
            self.app.show_view("Dashboard")
            messagebox.showinfo("Imported", "Backup imported.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def reset_all(self):
        if messagebox.askyesno("Confirm", "This will erase all data. Continue?"):
            self.app.data = load_data.__defaults__[0]() if hasattr(load_data, "__defaults__") else {"settings": {"currency":"₹","theme":"lux","week_start":"Mon"},"expenses":[],"accounts":[],"budgets":[],"recurring":[]}
            save_data(self.app.data)
            self.app.show_view("Dashboard")

# -------------------------
# Helper calcs & drawing
# -------------------------
def first_of_month(today=None):
    t = today or date.today()
    return date(t.year, t.month, 1)

def same_month(datestr, ref_date):
    d = datetime.strptime(datestr, "%Y-%m-%d").date()
    return d.year == ref_date.year and d.month == ref_date.month

def calc_month_totals(data):
    now = date.today()
    totals = {"total": 0.0}
    for c in CATEGORIES:
        totals[c] = 0.0
    for e in data["expenses"]:
        if same_month(e["date"], now):
            totals["total"] += e["amount"]
            if e["category"] in totals:
                totals[e["category"]] += e["amount"]
    return totals

def group_by_month(data):
    buckets = defaultdict(float)
    for e in data["expenses"]:
        d = datetime.strptime(e["date"], "%Y-%m-%d")
        key = f"{d.year}-{d.month:02d}"
        buckets[key] += e["amount"]
    # last 6 months sorted
    keys = sorted(buckets.keys())[-6:]
    return keys, [buckets[k] for k in keys]

def draw_month_bar(canvas, data):
    canvas.delete("all")
    keys, vals = group_by_month(data)
    if not keys:
        canvas.create_text(10, 20, anchor="w", text="No data yet", fill="#6B7280", font=("Segoe UI", 11))
        return
    w = canvas.winfo_width() or 600
    h = canvas.winfo_height() or 240
    pad = 32
    max_v = max(vals) if vals else 1
    bw = (w - pad*2) / max(1, len(vals)) * 0.6
    for i, (k, v) in enumerate(zip(keys, vals)):
        x = pad + i * ((w - pad*2) / max(1, len(vals)))
        bh = int((v / max_v) * (h - pad*2))
        canvas.create_rectangle(x, h-pad-bh, x+bw, h-pad, fill="#111", width=0)
        canvas.create_text(x+bw/2, h-pad+12, text=k, fill="#6B7280", font=("Segoe UI", 9))
        canvas.create_text(x+bw/2, h-pad-bh-10, text=f"{data['settings']['currency']}{v:,.0f}", fill="#111", font=("Segoe UI", 9))


def upcoming_bills(data, days_ahead=30):
    out = []
    today = date.today()
    for b in data["recurring"]:
        # next due this month or next
        due = date(today.year, today.month, min(28, b["due_day"]))
        if due < today:
            # next month
            y, m = (today.year + (today.month==12), 1 if today.month==12 else today.month+1)
            due = date(y, m, min(28, b["due_day"]))
        if 0 <= (due - today).days <= days_ahead:
            out.append({"name": b["name"], "amount": b["amount"], "due": due})
    return sorted(out, key=lambda x: x["due"])

# -------------------------
# Application Shell with Sidebar
# -------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.minsize(1100, 700)
        self.data = load_data()
        # theme colors
        self.apply_theme(init=True)

        # layout
        self.sidebar = tk.Frame(self, bg=self.side_bg, width=260)
        self.sidebar.pack(side="left", fill="y")
        self.main = tk.Frame(self, bg=self.bg)
        self.main.pack(side="right", fill="both", expand=True)

        self.views = {}
        self.current = None

        # Sidebar buttons (lots of options)
        self.nav_items = [
            ("Dashboard", lambda: self.show_view("Dashboard")),
            ("Add Expense", lambda: self.show_view("AddExpense")),
            ("Expenses", lambda: self.show_view("Expenses")),
            ("Budgets", lambda: self.show_view("Budgets")),
            ("Accounts", lambda: self.show_view("Accounts")),
            ("Recurring Bills", lambda: self.show_view("Recurring")),
            ("Planner", lambda: self.show_view("Planner")),
            ("Reports", lambda: self.show_view("Reports")),
            ("Settings", lambda: self.show_view("Settings")),
            ("Help / About", self.show_about),
        ]
        self.nav_buttons = []
        tk.Label(self.sidebar, text=APP_TITLE, bg=self.side_bg, fg="white", font=("Segoe UI", 14, "bold")).pack(pady=(20,10), padx=20, anchor="w")
        for text, cmd in self.nav_items:
            b = tk.Button(self.sidebar, text=text, command=cmd, bg=self.side_bg, fg="white",
                          activebackground="#1F2937", activeforeground="white",
                          bd=0, relief="flat", anchor="w", padx=24, pady=12,
                          font=("Segoe UI", 12, "bold"))
            b.pack(fill="x")
            b.bind("<Enter>", lambda e, btn=b: btn.configure(bg="#1F2937"))
            b.bind("<Leave>", lambda e, btn=b: btn.configure(bg=self.side_bg if btn!=self.current_btn else "#0B1220"))
            self.nav_buttons.append(b)
        self.current_btn = None

        # default view
        self.show_view("Dashboard")

        # Menu bar (simple)
        menubar = tk.Menu(self)
        filemenu = tk.Menu(menubar, tearoff=0)
        filemenu.add_command(label="Backup Export", command=lambda: Settings(self.main, self).export_backup())
        filemenu.add_command(label="Backup Import", command=lambda: Settings(self.main, self).import_backup())
        filemenu.add_separator()
        filemenu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=filemenu)
        self.config(menu=menubar)

    def apply_theme(self, init=False):
        theme = self.data.get("settings", {}).get("theme", "lux")
        if theme == "light":
            self.bg = "white"; self.fg = "#111"; self.muted = "#6B7280"; self.card_bg = "#FFFFFF"; self.accent = "#111"; self.side_bg = "#111"
        else:  # lux
            self.bg = "#FFFFFF"; self.fg = "#0B1220"; self.muted = "#6B7280"; self.card_bg = "#FFFFFF"; self.accent = "#0B1220"; self.side_bg = "#0B1220"
        if not init:
            # propagate new colors
            self.configure(bg=self.bg)
            if hasattr(self, 'sidebar'):
                self.sidebar.configure(bg=self.side_bg)
                for b in getattr(self, 'nav_buttons', []):
                    b.configure(bg=self.side_bg, fg="white")
            if hasattr(self, 'main'):
                self.main.configure(bg=self.bg)

    def set_active_button(self, btn):
        if self.current_btn is not None:
            self.current_btn.configure(bg=self.side_bg)
        self.current_btn = btn
        if btn is not None:
            btn.configure(bg="#0B1220")

    def build_view(self, key):
        # reuse cached view if present
        if key in self.views:
            return self.views[key]
        if key == "Dashboard": view = Dashboard(self.main, self)
        elif key == "AddExpense": view = AddExpense(self.main, self)
        elif key == "Expenses": view = Expenses(self.main, self)
        elif key == "Budgets": view = Budgets(self.main, self)
        elif key == "Accounts": view = Accounts(self.main, self)
        elif key == "Recurring": view = Recurring(self.main, self)
        elif key == "Planner": view = Planner(self.main, self)
        elif key == "Reports": view = Reports(self.main, self)
        elif key == "Settings": view = Settings(self.main, self)
        else:
            view = Dashboard(self.main, self)
        self.views[key] = view
        return view

    def show_view(self, key):
        # swap center view WITHOUT destroying the cached widget
        if self.current is not None:
            try:
                self.current.pack_forget()
            except Exception:
                # fallback: if widget was destroyed, remove it from cache
                for k, v in list(self.views.items()):
                    if v == self.current:
                        del self.views[k]
                        break
        view = self.build_view(key)
        # if view's widget was previously destroyed (rare), rebuild
        if not str(view):
            view = self.build_view(key)
        view.pack(fill="both", expand=True)
        self.current = view
        # highlight active sidebar button
        mapping = {
            "Dashboard": 0, "AddExpense": 1, "Expenses": 2, "Budgets": 3, "Accounts": 4,
            "Recurring": 5, "Planner": 6, "Reports": 7, "Settings": 8, "Help / About": 9
        }
        idx = mapping.get(key, 0)
        if 0 <= idx < len(self.nav_buttons):
            self.set_active_button(self.nav_buttons[idx])

    def show_about(self):
        messagebox.showinfo(APP_TITLE, "Luxury Home Planner\nNo database • JSON file storage\nBlack & White luxury UI\n© 2025")

# -------------------------
# Run
# -------------------------
if __name__ == "__main__":
    App().mainloop()
