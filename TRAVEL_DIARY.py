#!/usr/bin/env python3
"""
Travel Companion App (Mini-Suite)
- Single-file Tkinter app, standard library only.
- Saves data to ~/.travel_companion/*.json
- Dark red themed UI.
- Tabs/Tools:
  1) Trip Planner (Itinerary)
  2) Packing Checklist
  3) Currency Converter (manual rates)
  4) World Clock (manual offsets, save favorites)
  5) Language Helper (common phrases, add your own)
  6) Expense Splitter (group trips)
  7) Offline Map Notes (places, visited toggle)
  8) Travel Diary (entries with photo file paths)
"""

import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox, scrolledtext
import json, os, datetime, time
from datetime import timedelta

# -----------------------
# Config / Storage
# -----------------------
APP_DIR = os.path.join(os.path.expanduser("~"), ".travel_companion")
os.makedirs(APP_DIR, exist_ok=True)

FILES = {
    "trips": os.path.join(APP_DIR, "trips.json"),
    "packing": os.path.join(APP_DIR, "packing.json"),
    "rates": os.path.join(APP_DIR, "rates.json"),
    "worldclock": os.path.join(APP_DIR, "worldclock.json"),
    "phrases": os.path.join(APP_DIR, "phrases.json"),
    "expenses": os.path.join(APP_DIR, "expenses.json"),
    "mapnotes": os.path.join(APP_DIR, "mapnotes.json"),
    "diary": os.path.join(APP_DIR, "diary.json"),
}

def load_json(path, default):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return default

def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False

def today_iso():
    return datetime.date.today().isoformat()

# -----------------------
# Theme (Dark Red)
# -----------------------
PALETTE = {
    "bg": "#fff5f5",           # soft light rose/cream
    "panel": "#ffffff",
    "sidebar": "#5b0a0a",      # dark burgundy
    "sidebar_btn": "#7d1111",  # deep red
    "accent": "#8B0000",       # dark red
    "accent_dark": "#5c0000",  # deeper red
    "muted": "#7a5353",
    "danger": "#b34747",
    "font": ("Segoe UI", 10)
}

# -----------------------
# App
# -----------------------
class TravelCompanionApp:
    def __init__(self, root):
        self.root = root
        root.title("Travel Companion App")
        root.geometry("1200x760")
        root.configure(bg=PALETTE["bg"])
        root.option_add("*Font", PALETTE["font"])

        # load persisted data
        self.trips = load_json(FILES["trips"], [])                 # [{name,start,end,activities:[{date,time,title,notes}]}]
        self.packing = load_json(FILES["packing"], [])             # [{list_name, items:[{name,packed}]}]
        self.rates = load_json(FILES["rates"], [])                 # [{base, target, rate}]
        self.worldclock = load_json(FILES["worldclock"], [])       # [{city, offset_hours}]
        self.phrases = load_json(FILES["phrases"], self._default_phrases())
        self.expenses = load_json(FILES["expenses"], [])           # [{group_name, members:[...], expenses:[{desc,amount,paid_by,participants}]}]
        self.mapnotes = load_json(FILES["mapnotes"], [])           # [{place, coords, note, visited}]
        self.diary = load_json(FILES["diary"], [])                 # [{date,title,text,photos:[],ts}]

        # layout
        self._build_ui()
        self.show_dashboard()

    def _build_ui(self):
        # Sidebar
        sidebar = tk.Frame(self.root, bg=PALETTE["sidebar"], width=230)
        sidebar.pack(side="left", fill="y")

        logo = tk.Label(
            sidebar,
            text="TRAVEL\nCOMPANION",
            bg=PALETTE["sidebar"],
            fg="white",
            font=(PALETTE["font"][0], 14, "bold"),
            justify="left"
        )
        logo.pack(pady=18, anchor="w", padx=14)

        buttons = [
            ("Dashboard", self.show_dashboard),
            ("Trip Planner", self.show_trip_planner),
            ("Packing Checklist", self.show_packing),
            ("Currency Converter", self.show_currency),
            ("World Clock", self.show_world_clock),
            ("Language Helper", self.show_language_helper),
            ("Expense Splitter", self.show_expense_splitter),
            ("Offline Map Notes", self.show_map_notes),
            ("Travel Diary", self.show_travel_diary),
            ("Export Data", self.export_data),
            ("Import Data", self.import_data),
            ("Quit", self.root.quit),
        ]
        for txt, cmd in buttons:
            b = tk.Button(
                sidebar,
                text=txt,
                bg=PALETTE["sidebar_btn"],
                fg="white",
                relief="flat",
                anchor="w",
                padx=12,
                pady=9,
                command=cmd
            )
            b.pack(fill="x", padx=12, pady=6)

        # Main area
        self.main = tk.Frame(self.root, bg=PALETTE["bg"])
        self.main.pack(side="right", expand=True, fill="both")

        # Toolbar
        toolbar = tk.Frame(self.main, bg=PALETTE["panel"], height=48)
        toolbar.pack(fill="x")
        self.status_label = tk.Label(toolbar, text="Ready", bg=PALETTE["panel"], fg=PALETTE["muted"])
        self.status_label.pack(side="left", padx=10)

        save_btn = tk.Button(toolbar, text="Save All", bg=PALETTE["accent"], fg="white", command=self.save_all)
        save_btn.pack(side="right", padx=8, pady=6)
        clear_btn = tk.Button(toolbar, text="Clear All Data", bg=PALETTE["danger"], fg="white", command=self.clear_all_confirm)
        clear_btn.pack(side="right", padx=8, pady=6)

        # Content frame
        self.content = tk.Frame(self.main, bg=PALETTE["bg"])
        self.content.pack(fill="both", expand=True, padx=12, pady=12)

    def set_status(self, text, timeout=4):
        self.status_label.config(text=text)
        if timeout:
            self.root.after(timeout*1000, lambda: self.status_label.config(text="Ready"))

    def save_all(self):
        ok = True
        ok &= save_json(FILES["trips"], self.trips)
        ok &= save_json(FILES["packing"], self.packing)
        ok &= save_json(FILES["rates"], self.rates)
        ok &= save_json(FILES["worldclock"], self.worldclock)
        ok &= save_json(FILES["phrases"], self.phrases)
        ok &= save_json(FILES["expenses"], self.expenses)
        ok &= save_json(FILES["mapnotes"], self.mapnotes)
        ok &= save_json(FILES["diary"], self.diary)
        self.set_status("Saved data." if ok else "Save failed.")
        return ok

    def clear_all_confirm(self):
        if messagebox.askyesno("Clear All", "This will erase all locally stored travel data. Continue?"):
            for k in FILES.values():
                try:
                    if os.path.exists(k):
                        os.remove(k)
                except Exception:
                    pass
            # reset in-memory
            self.trips = []
            self.packing = []
            self.rates = []
            self.worldclock = []
            self.phrases = self._default_phrases()
            self.expenses = []
            self.mapnotes = []
            self.diary = []
            self.set_status("Cleared all data.")
            self.show_dashboard()

    def export_data(self):
        p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON","*.json")])
        if not p: return
        data = {
            "trips": self.trips,
            "packing": self.packing,
            "rates": self.rates,
            "worldclock": self.worldclock,
            "phrases": self.phrases,
            "expenses": self.expenses,
            "mapnotes": self.mapnotes,
            "diary": self.diary,
        }
        try:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            self.set_status("Exported data.")
        except Exception as e:
            messagebox.showerror("Export error", str(e))

    def import_data(self):
        p = filedialog.askopenfilename(filetypes=[("JSON","*.json")])
        if not p: return
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.trips = data.get("trips", self.trips)
            self.packing = data.get("packing", self.packing)
            self.rates = data.get("rates", self.rates)
            self.worldclock = data.get("worldclock", self.worldclock)
            self.phrases = data.get("phrases", self.phrases)
            self.expenses = data.get("expenses", self.expenses)
            self.mapnotes = data.get("mapnotes", self.mapnotes)
            self.diary = data.get("diary", self.diary)
            self.set_status("Imported data.")
            self.show_dashboard()
        except Exception as e:
            messagebox.showerror("Import error", str(e))

    # -----------------------
    # DASHBOARD
    # -----------------------
    def show_dashboard(self):
        self._clear_content()
        tk.Label(self.content, text="Travel Dashboard", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 18, "bold")).pack(anchor="w", pady=(4, 10))

        cards = tk.Frame(self.content, bg=PALETTE["bg"])
        cards.pack(fill="x")

        def card(frame, title, value, footer):
            f = tk.Frame(frame, bg=PALETTE["panel"], bd=1, relief="solid", padx=12, pady=8)
            tk.Label(f, text=title, bg=PALETTE["panel"], fg=PALETTE["muted"]).pack(anchor="w")
            tk.Label(f, text=value, bg=PALETTE["panel"], fg=PALETTE["accent_dark"],
                     font=(PALETTE["font"][0], 14, "bold")).pack(anchor="w", pady=4)
            tk.Label(f, text=footer, bg=PALETTE["panel"], fg=PALETTE["muted"],
                     font=(PALETTE["font"][0], 9)).pack(anchor="w")
            return f

        next_trip = self.trips[0]["name"] if self.trips else "—"
        packed_lists = len(self.packing)
        fav_cities = len(self.worldclock)
        diary_entries = len(self.diary)

        c1 = card(cards, "Next Trip", next_trip, "Most recently added trip")
        c2 = card(cards, "Packing Lists", str(packed_lists), "Saved lists")
        c3 = card(cards, "World Clock Favorites", str(fav_cities), "Cities stored")
        c4 = card(cards, "Diary Entries", str(diary_entries), "Memories saved")

        for c in (c1, c2, c3, c4):
            c.pack(side="left", padx=8, pady=6, ipadx=10, ipady=6)

        mid = tk.Frame(self.content, bg=PALETTE["bg"])
        mid.pack(fill="both", expand=True, pady=10)
        left = tk.Frame(mid, bg=PALETTE["bg"])
        left.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(mid, bg=PALETTE["bg"], width=360)
        right.pack(side="right", fill="y")

        tk.Label(left, text="Recent Itinerary Items", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 12, "bold")).pack(anchor="w")
        wbox = scrolledtext.ScrolledText(left, width=80, height=10)
        wbox.pack(padx=6, pady=6)
        recent = []
        for t in self.trips[:4]:
            for a in t.get("activities", [])[:6]:
                recent.append(f"{t['name']} — {a.get('date')} {a.get('time','')} — {a.get('title')}")
        wbox.insert("end", "\n".join(recent) if recent else "No activities yet.")

        tk.Label(right, text="Map Notes", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 12, "bold")).pack(anchor="w")
        gbox = scrolledtext.ScrolledText(right, width=44, height=12)
        gbox.pack(padx=6, pady=6)
        if self.mapnotes:
            gbox.insert("end", "\n".join([f"{'✓' if m.get('visited') else '○'} {m.get('place')} — {m.get('coords','')}" for m in self.mapnotes[:10]]))
        else:
            gbox.insert("end", "No places yet")

    # -----------------------
    # TRIP PLANNER
    # -----------------------
    def show_trip_planner(self):
        self._clear_content()
        tk.Label(self.content, text="Trip Planner (Itinerary Builder)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        mid = tk.Frame(frame, bg=PALETTE["bg"]); mid.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"], width=360); right.pack(side="right", fill="y")

        tk.Label(left, text="Trips", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        trip_list = tk.Listbox(left, width=36, height=18); trip_list.pack(padx=6, pady=6)
        for t in self.trips:
            trip_list.insert("end", f"{t.get('name')} ({t.get('start','?')} → {t.get('end','?')})")

        def add_trip():
            name = simpledialog.askstring("Trip Name", "Name of trip:")
            if not name: return
            start = simpledialog.askstring("Start date", "Start date (YYYY-MM-DD):", initialvalue=today_iso())
            end = simpledialog.askstring("End date", "End date (YYYY-MM-DD):", initialvalue=today_iso())
            trip = {"name": name, "start": start or "", "end": end or "", "activities": [], "created": today_iso()}
            self.trips.insert(0, trip)
            trip_list.insert(0, f"{trip['name']} ({trip['start']} → {trip['end']})")
            save_json(FILES["trips"], self.trips)
            self.set_status("Trip added.")

        def delete_trip():
            sel = trip_list.curselection()
            if not sel: return
            i = sel[0]
            if messagebox.askyesno("Delete", f"Delete trip '{self.trips[i]['name']}'?"):
                self.trips.pop(i)
                trip_list.delete(i)
                save_json(FILES["trips"], self.trips)
                self.set_status("Trip deleted.")
                render_activities(None)

        def render_activities(index):
            activities_box.delete("1.0","end")
            if index is None: return
            t = self.trips[index]
            if not t.get("activities"):
                activities_box.insert("end", "No activities yet.")
                return
            for a in t["activities"]:
                activities_box.insert("end", f"{a.get('date')} {a.get('time','')} — {a.get('title')}\n  {a.get('notes','')}\n\n")

        def add_activity():
            sel = trip_list.curselection()
            if not sel:
                messagebox.showwarning("Select Trip", "Choose a trip first.")
                return
            i = sel[0]
            date = simpledialog.askstring("Date", "Date (YYYY-MM-DD):", initialvalue=today_iso())
            time_s = simpledialog.askstring("Time", "Time (e.g., 09:30):", initialvalue="")
            title = simpledialog.askstring("Title", "Activity title:")
            if not title: return
            notes = simpledialog.askstring("Notes", "Notes:")
            act = {"date": date or "", "time": time_s or "", "title": title, "notes": notes or ""}
            self.trips[i]["activities"].insert(0, act)
            save_json(FILES["trips"], self.trips)
            render_activities(i)
            self.set_status("Activity added.")

        def remove_activity():
            sel = trip_list.curselection()
            if not sel: return
            i = sel[0]
            t = self.trips[i]
            if not t.get("activities"):
                return
            # simple delete by title match
            title = simpledialog.askstring("Remove Activity", "Enter activity title to remove:")
            if not title: return
            before = len(t["activities"])
            t["activities"] = [a for a in t["activities"] if a.get("title") != title]
            save_json(FILES["trips"], self.trips)
            removed = before - len(t["activities"])
            render_activities(i)
            self.set_status(f"Removed {removed} activity(ies).")

        tk.Button(left, text="Add Trip", bg=PALETTE["accent"], fg="white", command=add_trip).pack(fill="x", padx=6)
        tk.Button(left, text="Delete Trip", bg=PALETTE["danger"], fg="white", command=delete_trip).pack(fill="x", padx=6, pady=6)
        tk.Button(left, text="Add Activity", bg=PALETTE["sidebar_btn"], fg="white", command=add_activity).pack(fill="x", padx=6)
        tk.Button(left, text="Remove Activity", bg=PALETTE["sidebar_btn"], fg="white", command=remove_activity).pack(fill="x", padx=6, pady=6)

        tk.Label(mid, text="Itinerary (selected trip)", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        activities_box = scrolledtext.ScrolledText(mid, width=80, height=20); activities_box.pack(padx=6, pady=6)

        def on_trip_select(evt):
            sel = trip_list.curselection()
            if not sel: 
                render_activities(None)
            else:
                render_activities(sel[0])
        trip_list.bind("<<ListboxSelect>>", on_trip_select)

        # Right: quick export of selected trip
        tk.Label(right, text="Export Selected Trip", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w", padx=6, pady=(0,6))
        def export_selected_trip():
            sel = trip_list.curselection()
            if not sel:
                messagebox.showwarning("No Trip", "Select a trip first.")
                return
            i = sel[0]
            p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON","*.json")])
            if not p: return
            try:
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(self.trips[i], f, ensure_ascii=False, indent=2)
                self.set_status("Exported trip.")
            except Exception as e:
                messagebox.showerror("Export error", str(e))
        tk.Button(right, text="Export Trip", bg=PALETTE["accent"], fg="white", command=export_selected_trip).pack(padx=6, pady=6)

    # -----------------------
    # PACKING CHECKLIST
    # -----------------------
    def show_packing(self):
        self._clear_content()
        tk.Label(self.content, text="Packing Checklist", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Lists", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        lists_box = tk.Listbox(left, width=36, height=18); lists_box.pack(padx=6, pady=6)
        for lst in self.packing:
            lists_box.insert("end", lst.get("list_name"))

        def add_list():
            name = simpledialog.askstring("New List", "List name:")
            if not name: return
            self.packing.insert(0, {"list_name": name, "items": []})
            lists_box.insert(0, name)
            save_json(FILES["packing"], self.packing)
            self.set_status("List added.")

        def delete_list():
            sel = lists_box.curselection()
            if not sel: return
            if messagebox.askyesno("Delete", f"Delete '{lists_box.get(sel[0])}'?"):
                self.packing.pop(sel[0]); lists_box.delete(sel[0])
                save_json(FILES["packing"], self.packing)
                render_items(None)
                self.set_status("List deleted.")

        tk.Button(left, text="Add List", bg=PALETTE["accent"], fg="white", command=add_list).pack(fill="x", padx=6)
        tk.Button(left, text="Delete List", bg=PALETTE["danger"], fg="white", command=delete_list).pack(fill="x", padx=6, pady=6)

        items_box = tk.Listbox(right, width=80, height=18)
        items_box.pack(padx=6, pady=6)

        def render_items(index):
            items_box.delete(0,"end")
            if index is None: return
            for it in self.packing[index]["items"]:
                items_box.insert("end", f"{'✓' if it.get('packed') else '○'} {it.get('name')}")

        def add_item():
            sel = lists_box.curselection()
            if not sel: return
            name = simpledialog.askstring("Item", "Item name:")
            if not name: return
            it = {"name": name, "packed": False}
            self.packing[sel[0]]["items"].insert(0, it)
            save_json(FILES["packing"], self.packing)
            render_items(sel[0])
            self.set_status("Item added.")

        def toggle_item():
            sel_l = lists_box.curselection()
            sel_i = items_box.curselection()
            if not sel_l or not sel_i: return
            i_list = sel_l[0]; i_item = sel_i[0]
            it = self.packing[i_list]["items"][i_item]
            it["packed"] = not it.get("packed", False)
            save_json(FILES["packing"], self.packing)
            render_items(i_list)

        def remove_item():
            sel_l = lists_box.curselection()
            sel_i = items_box.curselection()
            if not sel_l or not sel_i: return
            i_list = sel_l[0]; i_item = sel_i[0]
            self.packing[i_list]["items"].pop(i_item)
            save_json(FILES["packing"], self.packing)
            render_items(i_list)
            self.set_status("Item removed.")

        btnf = tk.Frame(right, bg=PALETTE["bg"]); btnf.pack(pady=6)
        tk.Button(btnf, text="Add Item", bg=PALETTE["accent"], fg="white", command=add_item).pack(side="left", padx=6)
        tk.Button(btnf, text="Toggle Packed", bg=PALETTE["sidebar_btn"], fg="white", command=toggle_item).pack(side="left", padx=6)
        tk.Button(btnf, text="Remove Item", bg=PALETTE["danger"], fg="white", command=remove_item).pack(side="left", padx=6)

        def on_list_select(evt):
            sel = lists_box.curselection()
            render_items(sel[0] if sel else None)
        lists_box.bind("<<ListboxSelect>>", on_list_select)

    # -----------------------
    # CURRENCY CONVERTER (manual rates)
    # -----------------------
    def show_currency(self):
        self._clear_content()
        tk.Label(self.content, text="Currency Converter (Manual Rates)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Saved Rates", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        rlist = tk.Listbox(left, width=36, height=18); rlist.pack(padx=6, pady=6)
        for r in self.rates:
            rlist.insert("end", f"1 {r.get('base')} = {r.get('rate')} {r.get('target')}")

        def add_rate():
            base = simpledialog.askstring("Base Currency", "e.g., USD:")
            if not base: return
            target = simpledialog.askstring("Target Currency", "e.g., EUR:")
            if not target: return
            try:
                rate = float(simpledialog.askstring("Rate", "How many TARGET per 1 BASE? e.g., 0.92"))
            except Exception:
                messagebox.showwarning("Invalid", "Rate must be a number.")
                return
            rec = {"base": base.upper(), "target": target.upper(), "rate": rate}
            self.rates.insert(0, rec)
            rlist.insert(0, f"1 {rec['base']} = {rec['rate']} {rec['target']}")
            save_json(FILES["rates"], self.rates)
            self.set_status("Rate saved.")

        def delete_rate():
            sel = rlist.curselection()
            if not sel: return
            self.rates.pop(sel[0]); rlist.delete(sel[0])
            save_json(FILES["rates"], self.rates)
            self.set_status("Rate deleted.")

        tk.Button(left, text="Add Rate", bg=PALETTE["accent"], fg="white", command=add_rate).pack(fill="x", padx=6)
        tk.Button(left, text="Delete Rate", bg=PALETTE["danger"], fg="white", command=delete_rate).pack(fill="x", padx=6, pady=6)

        # Right: converter
        tk.Label(right, text="Convert", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        base_var = tk.StringVar(value="USD")
        target_var = tk.StringVar(value="EUR")
        amount_var = tk.DoubleVar(value=100.0)
        res_label = tk.Label(right, text="Result: —", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],12,"bold"))
        res_label.pack(anchor="w", padx=6, pady=6)

        def convert():
            base = base_var.get().upper().strip()
            target = target_var.get().upper().strip()
            amount = amount_var.get()
            found = None
            for r in self.rates:
                if r["base"] == base and r["target"] == target:
                    found = r; break
            if not found:
                messagebox.showwarning("Rate not found", "Add the rate first on the left.")
                return
            result = amount * found["rate"]
            res_label.config(text=f"Result: {result:.2f} {target}")
            self.set_status("Converted.")

        row = tk.Frame(right, bg=PALETTE["bg"]); row.pack(anchor="w", pady=4)
        tk.Label(row, text="From:", bg=PALETTE["bg"]).pack(side="left")
        tk.Entry(row, width=7, textvariable=base_var).pack(side="left", padx=4)
        tk.Label(row, text="To:", bg=PALETTE["bg"]).pack(side="left")
        tk.Entry(row, width=7, textvariable=target_var).pack(side="left", padx=4)
        row2 = tk.Frame(right, bg=PALETTE["bg"]); row2.pack(anchor="w", pady=4)
        tk.Label(row2, text="Amount:", bg=PALETTE["bg"]).pack(side="left")
        tk.Entry(row2, width=10, textvariable=amount_var).pack(side="left", padx=4)
        tk.Button(right, text="Convert", bg=PALETTE["sidebar_btn"], fg="white", command=convert).pack(anchor="w", padx=6, pady=6)

    # -----------------------
    # WORLD CLOCK
    # -----------------------
    def show_world_clock(self):
        self._clear_content()
        tk.Label(self.content, text="World Clock (Manual Offsets)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Favorites", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        clist = tk.Listbox(left, width=36, height=18); clist.pack(padx=6, pady=6)
        for c in self.worldclock:
            clist.insert("end", f"{c.get('city')} (UTC{c.get('offset_hours'):+})")

        def add_city():
            city = simpledialog.askstring("City", "City name:")
            if not city: return
            try:
                offset = float(simpledialog.askstring("UTC offset hours", "e.g., -5, 0, 5.5"))
            except Exception:
                messagebox.showwarning("Invalid", "Offset must be a number (hours).")
                return
            rec = {"city": city, "offset_hours": offset}
            self.worldclock.insert(0, rec)
            clist.insert(0, f"{rec['city']} (UTC{offset:+})")
            save_json(FILES["worldclock"], self.worldclock)
            self.set_status("City added.")

        def delete_city():
            sel = clist.curselection()
            if not sel: return
            self.worldclock.pop(sel[0]); clist.delete(sel[0])
            save_json(FILES["worldclock"], self.worldclock)
            self.set_status("City removed.")
            render_times()

        tk.Button(left, text="Add City", bg=PALETTE["accent"], fg="white", command=add_city).pack(fill="x", padx=6)
        tk.Button(left, text="Delete City", bg=PALETTE["danger"], fg="white", command=delete_city).pack(fill="x", padx=6, pady=6)

        tk.Label(right, text="Current Times", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        times_box = scrolledtext.ScrolledText(right, width=80, height=18); times_box.pack(padx=6, pady=6)

        def render_times():
            times_box.delete("1.0","end")
            now_utc = datetime.datetime.utcnow()
            for c in self.worldclock:
                t = now_utc + timedelta(hours=float(c.get("offset_hours",0)))
                times_box.insert("end", f"{c.get('city')}: {t.strftime('%Y-%m-%d %H:%M:%S')} (UTC{c.get('offset_hours'):+})\n")
        render_times()

        def refresh_times():
            render_times()
            self.root.after(1000*5, refresh_times)  # refresh every 5s
        refresh_times()

    # -----------------------
    # LANGUAGE HELPER
    # -----------------------
    def _default_phrases(self):
        return {
            "English": {
                "Greetings": [
                    {"native": "Hello", "transliteration": "", "meaning": "General greeting"},
                    {"native": "Thank you", "transliteration": "", "meaning": "Expression of gratitude"},
                ],
                "Travel": [
                    {"native": "Where is the station?", "transliteration": "", "meaning": "Asking directions"},
                    {"native": "How much is this?", "transliteration": "", "meaning": "Price inquiry"},
                ],
                "Emergency": [
                    {"native": "I need help", "transliteration": "", "meaning": "Emergency assistance"},
                ],
            },
            "Spanish": {
                "Greetings": [
                    {"native": "Hola", "transliteration": "", "meaning": "Hello"},
                    {"native": "Gracias", "transliteration": "", "meaning": "Thank you"},
                ],
                "Travel": [
                    {"native": "¿Dónde está la estación?", "transliteration": "", "meaning": "Where is the station?"},
                    {"native": "¿Cuánto cuesta?", "transliteration": "", "meaning": "How much is it?"},
                ],
                "Emergency": [
                    {"native": "Necesito ayuda", "transliteration": "", "meaning": "I need help"},
                ],
            }
        }

    def show_language_helper(self):
        self._clear_content()
        tk.Label(self.content, text="Language Helper (Common Phrases)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        mid = tk.Frame(frame, bg=PALETTE["bg"]); mid.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"], width=360); right.pack(side="right", fill="y")

        # Languages list
        tk.Label(left, text="Languages", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        lang_list = tk.Listbox(left, width=28, height=18); lang_list.pack(padx=6, pady=6)
        for lang in self.phrases.keys():
            lang_list.insert("end", lang)

        def add_language():
            name = simpledialog.askstring("Language", "Language name:")
            if not name: return
            if name in self.phrases: 
                messagebox.showinfo("Exists", "Language already exists.")
                return
            self.phrases[name] = {"Greetings": [], "Travel": [], "Emergency": []}
            lang_list.insert("end", name)
            save_json(FILES["phrases"], self.phrases)
            self.set_status("Language added.")

        def delete_language():
            sel = lang_list.curselection()
            if not sel: return
            lang = lang_list.get(sel[0])
            if messagebox.askyesno("Delete", f"Delete '{lang}'?"):
                self.phrases.pop(lang, None)
                lang_list.delete(sel[0])
                save_json(FILES["phrases"], self.phrases)
                render_category(None)
                self.set_status("Language deleted.")

        tk.Button(left, text="Add Language", bg=PALETTE["accent"], fg="white", command=add_language).pack(fill="x", padx=6)
        tk.Button(left, text="Delete Language", bg=PALETTE["danger"], fg="white", command=delete_language).pack(fill="x", padx=6, pady=6)

        # Categories & phrases
        tk.Label(mid, text="Category", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        cat_var = tk.StringVar(value="Greetings")
        cat_menu = tk.OptionMenu(mid, cat_var, "Greetings", "Travel", "Emergency")
        cat_menu.pack(anchor="w", padx=6, pady=(0,6))
        phrase_box = scrolledtext.ScrolledText(mid, width=78, height=18); phrase_box.pack(padx=6, pady=6)

        def render_category(lang):
            phrase_box.delete("1.0","end")
            if lang is None: return
            cat = cat_var.get()
            items = self.phrases.get(lang, {}).get(cat, [])
            if not items:
                phrase_box.insert("end", "No phrases yet. Use Add Phrase.")
                return
            for p in items:
                phrase_box.insert("end", f"{p.get('native')}  ({p.get('transliteration','')})\n  - {p.get('meaning','')}\n\n")

        def on_change_category(*_):
            sel = lang_list.curselection()
            render_category(lang_list.get(sel[0]) if sel else None)
        cat_var.trace_add("write", on_change_category)

        def on_select_language(evt):
            sel = lang_list.curselection()
            render_category(lang_list.get(sel[0]) if sel else None)
        lang_list.bind("<<ListboxSelect>>", on_select_language)

        # Right side: add phrase
        tk.Label(right, text="Add Phrase", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w", padx=6)
        def add_phrase():
            sel = lang_list.curselection()
            if not sel:
                messagebox.showwarning("Select Language", "Choose a language on the left.")
                return
            lang = lang_list.get(sel[0])
            cat = cat_var.get()
            native = simpledialog.askstring("Phrase", "Native phrase:")
            if not native: return
            translit = simpledialog.askstring("Transliteration", "Transliteration (optional):", initialvalue="")
            meaning = simpledialog.askstring("Meaning", "Meaning/usage:", initialvalue="")
            ph = {"native": native, "transliteration": translit or "", "meaning": meaning or ""}
            self.phrases[lang][cat].insert(0, ph)
            save_json(FILES["phrases"], self.phrases)
            render_category(lang)
            self.set_status("Phrase added.")
        tk.Button(right, text="Add Phrase", bg=PALETTE["accent"], fg="white", command=add_phrase).pack(padx=6, pady=6)

    # -----------------------
    # EXPENSE SPLITTER
    # -----------------------
    def show_expense_splitter(self):
        self._clear_content()
        tk.Label(self.content, text="Expense Splitter (Group Trips)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Groups", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        glist = tk.Listbox(left, width=36, height=18); glist.pack(padx=6, pady=6)
        for g in self.expenses:
            glist.insert("end", g.get("group_name"))

        def add_group():
            name = simpledialog.askstring("Group name", "e.g., 'Murree 2025 for buddies':")
            if not name: return
            members = simpledialog.askstring("Members", "Comma-separated names (e.g., Fara,Heer,Hania):")
            mlist = [m.strip() for m in (members or "").split(",") if m.strip()]
            grp = {"group_name": name, "members": mlist, "expenses": []}
            self.expenses.insert(0, grp); glist.insert(0, name); save_json(FILES["expenses"], self.expenses)
            self.set_status("Group created.")

        def delete_group():
            sel = glist.curselection()
            if not sel: return
            self.expenses.pop(sel[0]); glist.delete(sel[0]); save_json(FILES["expenses"], self.expenses)
            render_group(None)
            self.set_status("Group deleted.")

        tk.Button(left, text="Add Group", bg=PALETTE["accent"], fg="white", command=add_group).pack(fill="x", padx=6)
        tk.Button(left, text="Delete Group", bg=PALETTE["danger"], fg="white", command=delete_group).pack(fill="x", padx=6, pady=6)

        # Right: expenses of selected group
        tk.Label(right, text="Expenses", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        exp_box = scrolledtext.ScrolledText(right, width=80, height=16); exp_box.pack(padx=6, pady=6)
        result_box = scrolledtext.ScrolledText(right, width=80, height=8); result_box.pack(padx=6, pady=(0,6))

        def render_group(index):
            exp_box.delete("1.0","end")
            result_box.delete("1.0","end")
            if index is None: return
            g = self.expenses[index]
            if not g.get("expenses"):
                exp_box.insert("end", "No expenses yet. Use Add Expense.")
            else:
                for e in g["expenses"]:
                    exp_box.insert("end", f"{e['desc']}: {e['amount']:.2f} paid by {e['paid_by']}, participants: {', '.join(e['participants'])}\n")

            # balances
            balances = {m: 0.0 for m in g.get("members", [])}
            for e in g.get("expenses", []):
                share = e["amount"] / max(1, len(e["participants"]))
                for p in e["participants"]:
                    balances[p] -= share
                balances[e["paid_by"]] += e["amount"]
            # show balances
            result_box.insert("end", "Balances (positive means others owe them):\n")
            for m, v in balances.items():
                result_box.insert("end", f"  {m}: {v:.2f}\n")

        def add_expense():
            sel = glist.curselection()
            if not sel: return
            i = sel[0]
            g = self.expenses[i]
            if not g.get("members"):
                messagebox.showwarning("No members", "Add group members first (recreate group).")
                return
            desc = simpledialog.askstring("Description", "e.g., Dinner:")
            if not desc: return
            try:
                amt = float(simpledialog.askstring("Amount", "e.g., 56.40"))
            except Exception:
                messagebox.showwarning("Invalid", "Amount must be a number.")
                return
            paid_by = simpledialog.askstring("Paid by", f"Who paid? ({', '.join(g['members'])})")
            if paid_by not in g["members"]:
                messagebox.showwarning("Invalid", "Payer must be one of the members.")
                return
            participants = simpledialog.askstring("Participants", "Comma-separated names (subset of members):")
            plist = [x.strip() for x in (participants or "").split(",") if x.strip()]
            for p in plist:
                if p not in g["members"]:
                    messagebox.showwarning("Invalid", f"Participant '{p}' not in members.")
                    return
            g["expenses"].insert(0, {"desc": desc, "amount": amt, "paid_by": paid_by, "participants": plist})
            save_json(FILES["expenses"], self.expenses)
            render_group(i)
            self.set_status("Expense added.")

        tk.Button(right, text="Add Expense", bg=PALETTE["accent"], fg="white", command=add_expense).pack(anchor="w", padx=6, pady=6)

        def on_select_group(evt):
            sel = glist.curselection()
            render_group(sel[0] if sel else None)
        glist.bind("<<ListboxSelect>>", on_select_group)

    # -----------------------
    # OFFLINE MAP NOTES
    # -----------------------
    def show_map_notes(self):
        self._clear_content()
        tk.Label(self.content, text="Offline Map Notes", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Places", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        plist = tk.Listbox(left, width=36, height=18); plist.pack(padx=6, pady=6)
        for m in self.mapnotes:
            plist.insert("end", f"{'✓' if m.get('visited') else '○'} {m.get('place')}")

        def add_place():
            place = simpledialog.askstring("Place name", "e.g., Faisal Masjid:")
            if not place: return
            coords = simpledialog.askstring("Coordinates", "Optional address:", initialvalue="")
            note = simpledialog.askstring("Note", "Short note:", initialvalue="")
            rec = {"place": place, "coords": coords or "", "note": note or "", "visited": False, "added": today_iso()}
            self.mapnotes.insert(0, rec)
            plist.insert(0, f"○ {place}")
            save_json(FILES["mapnotes"], self.mapnotes)
            self.set_status("Place added.")

        def toggle_visited():
            sel = plist.curselection()
            if not sel: return
            i = sel[0]
            self.mapnotes[i]["visited"] = not self.mapnotes[i].get("visited", False)
            save_json(FILES["mapnotes"], self.mapnotes)
            plist.delete(i)
            m = self.mapnotes[i]
            plist.insert(i, f"{'✓' if m.get('visited') else '○'} {m.get('place')}")
            self.set_status("Updated visited flag.")
            render_details(i)

        def remove_place():
            sel = plist.curselection()
            if not sel: return
            i = sel[0]
            if messagebox.askyesno("Delete", f"Delete '{self.mapnotes[i]['place']}'?"):
                self.mapnotes.pop(i)
                plist.delete(i)
                save_json(FILES["mapnotes"], self.mapnotes)
                render_details(None)
                self.set_status("Place removed.")

        tk.Button(left, text="Add Place", bg=PALETTE["accent"], fg="white", command=add_place).pack(fill="x", padx=6)
        tk.Button(left, text="Toggle Visited", bg=PALETTE["sidebar_btn"], fg="white", command=toggle_visited).pack(fill="x", padx=6, pady=6)
        tk.Button(left, text="Remove Place", bg=PALETTE["danger"], fg="white", command=remove_place).pack(fill="x", padx=6)

        # Right: details
        tk.Label(right, text="Details", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        detail = scrolledtext.ScrolledText(right, width=80, height=18); detail.pack(padx=6, pady=6)

        def render_details(index):
            detail.delete("1.0","end")
            if index is None: return
            m = self.mapnotes[index]
            detail.insert("end", f"Place: {m.get('place')}\n")
            detail.insert("end", f"Visited: {'Yes' if m.get('visited') else 'No'}\n")
            detail.insert("end", f"Coordinates/Address: {m.get('coords')}\n")
            detail.insert("end", f"Note:\n{m.get('note')}\n")

        def on_select_place(evt):
            sel = plist.curselection()
            render_details(sel[0] if sel else None)
        plist.bind("<<ListboxSelect>>", on_select_place)

    # -----------------------
    # TRAVEL DIARY
    # -----------------------
    def show_travel_diary(self):
        self._clear_content()
        tk.Label(self.content, text="Travel Diary (with Photos)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Entries", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        dlist = tk.Listbox(left, width=36, height=18); dlist.pack(padx=6, pady=6)
        for d in self.diary:
            dlist.insert("end", f"{d.get('date')} — {d.get('title')}")

        # Composer
        tk.Label(right, text="New Entry", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        date_e = tk.Entry(right); date_e.insert(0, today_iso()); date_e.pack(anchor="w", padx=6, pady=4)
        title_e = tk.Entry(right, width=50); title_e.insert(0, "Title"); title_e.pack(anchor="w", padx=6)
        text_box = scrolledtext.ScrolledText(right, width=80, height=12); text_box.pack(padx=6, pady=6)
        photos = []

        def add_photo():
            p = filedialog.askopenfilename(title="Pick photo file", filetypes=[("Images","*.png;*.jpg;*.jpeg;*.gif;*.bmp;*.webp;*.tif;*.tiff"),("All","*.*")])
            if not p: return
            photos.append(p)
            self.set_status(f"Photo added: {os.path.basename(p)}")
        tk.Button(right, text="Attach Photo", bg=PALETTE["sidebar_btn"], fg="white", command=add_photo).pack(anchor="w", padx=6)

        def save_entry():
            entry = {
                "date": date_e.get().strip() or today_iso(),
                "title": title_e.get().strip() or "Untitled",
                "text": text_box.get("1.0","end").strip(),
                "photos": photos[:],
                "ts": time.time()
            }
            self.diary.insert(0, entry)
            save_json(FILES["diary"], self.diary)
            dlist.insert(0, f"{entry['date']} — {entry['title']}")
            date_e.delete(0,"end"); date_e.insert(0, today_iso())
            title_e.delete(0,"end"); title_e.insert(0, "Title")
            text_box.delete("1.0","end"); photos.clear()
            self.set_status("Diary entry saved.")
        tk.Button(right, text="Save Entry", bg=PALETTE["accent"], fg="white", command=save_entry).pack(anchor="w", padx=6, pady=6)

        def view_entry():
            sel = dlist.curselection()
            if not sel: return
            d = self.diary[sel[0]]
            top = tk.Toplevel(self.root); top.title(d.get("title","Entry"))
            sc = scrolledtext.ScrolledText(top, width=80, height=20); sc.pack()
            sc.insert("end", f"{d.get('date')} — {d.get('title')}\n\n{d.get('text')}\n\nPhotos:\n")
            for p in d.get("photos", []):
                sc.insert("end", f"- {p}\n")

        def delete_entry():
            sel = dlist.curselection()
            if not sel: return
            if messagebox.askyesno("Delete", "Delete selected entry?"):
                self.diary.pop(sel[0]); dlist.delete(sel[0]); save_json(FILES["diary"], self.diary)
                self.set_status("Entry deleted.")

        tk.Button(left, text="View Entry", bg=PALETTE["sidebar_btn"], fg="white", command=view_entry).pack(fill="x", padx=6)
        tk.Button(left, text="Delete Entry", bg=PALETTE["danger"], fg="white", command=delete_entry).pack(fill="x", padx=6, pady=6)

    # -----------------------
    # Helpers
    # -----------------------
    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    # -----------------------
    # Run
    # -----------------------
def main():
    root = tk.Tk()
    app = TravelCompanionApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
