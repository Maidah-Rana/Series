#!/usr/bin/env python3
"""
Wellness & Mindfulness Hub (Mini-Suite)
- Single-file Tkinter app (standard library only).
- Saves data to ~/.wellness_hub/*.json
- Dark pink themed UI.
- Tabs/Tools:
  1) Guided Breathing Timer (routines + timer)
  2) Meditation & Yoga Routines (routines + history)
  3) Daily Gratitude Journal (3 items + history + export)
  4) Habit Tracker (weekly view)
  5) Sleep Log (duration calculator)
  6) Mood Tracker (emoji-based)
  7) Affirmations Generator (random + custom + history)
  8) Relaxing Sound Player (basic; uses winsound on Windows if available, otherwise visual simulation)

No external libraries. Pure Tkinter and stdlib.
"""

import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox, scrolledtext
import json, os, datetime, time, random, threading, sys

# -----------------------
# Config / Storage
# -----------------------
APP_DIR = os.path.join(os.path.expanduser("~"), ".wellness_hub")
os.makedirs(APP_DIR, exist_ok=True)

FILES = {
    "breathing": os.path.join(APP_DIR, "breathing.json"),
    "meditation": os.path.join(APP_DIR, "meditation.json"),
    "gratitude": os.path.join(APP_DIR, "gratitude.json"),
    "habits": os.path.join(APP_DIR, "habits.json"),
    "sleep": os.path.join(APP_DIR, "sleep.json"),
    "mood": os.path.join(APP_DIR, "mood.json"),
    "affirm": os.path.join(APP_DIR, "affirmations.json"),
    "sounds": os.path.join(APP_DIR, "sounds.json"),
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

def now_time():
    return datetime.datetime.now().strftime("%H:%M")

def parse_time_hhmm(s):
    try:
        h, m = s.split(":")
        return int(h), int(m)
    except Exception:
        return None

def duration_hours(start_hhmm, end_hhmm):
    try:
        sh, sm = [int(x) for x in start_hhmm.split(":")]
        eh, em = [int(x) for x in end_hhmm.split(":")]
        start = datetime.datetime(2000,1,1,sh,sm)
        end = datetime.datetime(2000,1,1,eh,em)
        if end < start:
            end += datetime.timedelta(days=1)
        diff = end - start
        return round(diff.total_seconds()/3600, 2)
    except Exception:
        return None

def week_dates(start_monday=True):
    today = datetime.date.today()
    weekday = today.weekday()  # Mon=0
    if start_monday:
        monday = today - datetime.timedelta(days=weekday)
    else:
        monday = today - datetime.timedelta(days=(weekday+1)%7)
    return [ (monday + datetime.timedelta(days=i)) for i in range(7) ]

# -----------------------
# Theme (Dark Pink)
# -----------------------
PALETTE = {
    "bg": "#FFE6F2",           # light blush
    "panel": "#FFFFFF",
    "sidebar": "#8B004B",      # dark magenta
    "sidebar_btn": "#A1005A",  # deep pink-ish
    "accent": "#C71585",       # deep pink
    "accent_dark": "#7A0754",  # darker raspberry
    "muted": "#7b6673",
    "danger": "#C04C6E",
    "font": ("Segoe UI", 10)
}

# winsound optional (Windows)
try:
    import winsound  # type: ignore
    HAS_WINSOUND = True
except Exception:
    HAS_WINSOUND = False

# -----------------------
# App
# -----------------------
class WellnessMindfulnessHub:
    def __init__(self, root):
        self.root = root
        root.title("Wellness & Mindfulness Hub")
        root.geometry("1200x800")
        root.configure(bg=PALETTE["bg"])
        root.option_add("*Font", PALETTE["font"])

        # Load persisted data
        self.breathing = load_json(FILES["breathing"], {
            "routines": [
                {"name": "Box Breathing", "inhale": 4, "hold": 4, "exhale": 4, "cycles": 4},
                {"name": "Calm 4-7-8", "inhale": 4, "hold": 7, "exhale": 8, "cycles": 4},
                {"name": "Relax 5-5-5", "inhale": 5, "hold": 5, "exhale": 5, "cycles": 6},
            ],
            "history": []  # {date, routine_name, cycles}
        })
        self.meditation = load_json(FILES["meditation"], {
            "routines": [
                {"name": "Mindful Breath (10m)", "minutes": 10, "steps": "Sit comfortably.\nFocus on breath.\nGently return when distracted."},
                {"name": "Body Scan (12m)", "minutes": 12, "steps": "Lie down.\nScan from toes to head.\nRelease tension as you go."},
                {"name": "Yoga Sun Salutation (15m)", "minutes": 15, "steps": "Mountain Pose\nForward Fold\nPlank\nCobra\nDown Dog\nRepeat slowly."},
            ],
            "history": []  # {date, name, minutes}
        })
        self.gratitude = load_json(FILES["gratitude"], [])  # list of {date, items:[...], note}
        self.habits = load_json(FILES["habits"], {
            "list": ["Drink Water", "Walk 15 min", "Read 10 min"],
            "checks": {}  # date_iso -> {habit: bool}
        })
        self.sleep = load_json(FILES["sleep"], [])  # list of {date, sleep:"HH:MM", wake:"HH:MM", hours}
        self.mood = load_json(FILES["mood"], [])    # list of {date, emoji, note}
        self.affirm = load_json(FILES["affirm"], {
            "built_in": [
                "I am present. I am calm.",
                "I choose progress over perfection.",
                "My breath anchors me to this moment.",
                "I am resilient and resourceful.",
                "I deserve rest and peace.",
                "Small steps create big change."
            ],
            "custom": [],
            "history": []  # {date, text}
        })
        self.sounds = load_json(FILES["sounds"], {
            "favorites": ["Rain 🌧", "Waves 🌊"],
            "last_played": None
        })

        # Internal state
        self._breath_running = False
        self._breath_state = None
        self._sound_thread = None
        self._sound_stop = threading.Event()

        self._build_ui()
        self.show_dashboard()

    # -----------------------
    # UI Shell (Sidebar + Toolbar)
    # -----------------------
    def _build_ui(self):
        # Sidebar
        sidebar = tk.Frame(self.root, bg=PALETTE["sidebar"], width=240)
        sidebar.pack(side="left", fill="y")

        logo = tk.Label(
            sidebar,
            text="WELLNESS &\nMINDFULNESS HUB",
            bg=PALETTE["sidebar"],
            fg="white",
            font=(PALETTE["font"][0], 14, "bold"),
            justify="left"
        )
        logo.pack(pady=18, anchor="w", padx=14)

        buttons = [
            ("Dashboard", self.show_dashboard),
            ("Guided Breathing", self.show_breathing),
            ("Meditation & Yoga", self.show_meditation),
            ("Gratitude Journal", self.show_gratitude),
            ("Habit Tracker", self.show_habits),
            ("Sleep Log", self.show_sleep),
            ("Mood Tracker", self.show_mood),
            ("Affirmations", self.show_affirmations),
            ("Relaxing Sounds", self.show_sounds),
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
        ok &= save_json(FILES["breathing"], self.breathing)
        ok &= save_json(FILES["meditation"], self.meditation)
        ok &= save_json(FILES["gratitude"], self.gratitude)
        ok &= save_json(FILES["habits"], self.habits)
        ok &= save_json(FILES["sleep"], self.sleep)
        ok &= save_json(FILES["mood"], self.mood)
        ok &= save_json(FILES["affirm"], self.affirm)
        ok &= save_json(FILES["sounds"], self.sounds)
        self.set_status("Saved data." if ok else "Save failed.")
        return ok

    def clear_all_confirm(self):
        if messagebox.askyesno("Clear All", "This will erase all locally stored data. Continue?"):
            for k in FILES.values():
                try:
                    if os.path.exists(k):
                        os.remove(k)
                except Exception:
                    pass
            # reset memory
            self.__init__(self.root)
            self.set_status("Cleared all data.")

    def export_data(self):
        p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON","*.json")])
        if not p: return
        data = {
            "breathing": self.breathing,
            "meditation": self.meditation,
            "gratitude": self.gratitude,
            "habits": self.habits,
            "sleep": self.sleep,
            "mood": self.mood,
            "affirm": self.affirm,
            "sounds": self.sounds,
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
            self.breathing = data.get("breathing", self.breathing)
            self.meditation = data.get("meditation", self.meditation)
            self.gratitude = data.get("gratitude", self.gratitude)
            self.habits = data.get("habits", self.habits)
            self.sleep = data.get("sleep", self.sleep)
            self.mood = data.get("mood", self.mood)
            self.affirm = data.get("affirm", self.affirm)
            self.sounds = data.get("sounds", self.sounds)
            self.set_status("Imported data.")
            self.show_dashboard()
        except Exception as e:
            messagebox.showerror("Import error", str(e))

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    # -----------------------
    # DASHBOARD
    # -----------------------
    def show_dashboard(self):
        self._clear_content()
        tk.Label(self.content, text="Wellness Dashboard", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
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

        c1 = card(cards, "Breath Sessions", str(len(self.breathing.get("history",[]))), "Completed routines")
        c2 = card(cards, "Meditations Done", str(len(self.meditation.get("history",[]))), "Session history")
        c3 = card(cards, "Gratitude Entries", str(len(self.gratitude)), "Daily reflections")
        c4 = card(cards, "Habits Tracked", str(len(self.habits.get("list",[]))), "Active habits")
        for c in (c1, c2, c3, c4):
            c.pack(side="left", padx=8, pady=6, ipadx=10, ipady=6)

        # Recent mood + sleep
        bottom = tk.Frame(self.content, bg=PALETTE["bg"])
        bottom.pack(fill="both", expand=True, pady=10)
        left = tk.Frame(bottom, bg=PALETTE["bg"])
        left.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(bottom, bg=PALETTE["bg"], width=360)
        right.pack(side="right", fill="y")

        tk.Label(left, text="Recent Gratitude", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 12, "bold")).pack(anchor="w")
        gbox = scrolledtext.ScrolledText(left, width=80, height=10); gbox.pack(padx=6, pady=6)
        if self.gratitude:
            for entry in self.gratitude[:5]:
                gbox.insert("end", f"{entry.get('date')} — {', '.join(entry.get('items', [])[:3])}\n")
        else:
            gbox.insert("end", "No entries yet. Add some in the Gratitude Journal.")

        tk.Label(right, text="Latest Mood & Sleep", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 12, "bold")).pack(anchor="w")
        rbox = scrolledtext.ScrolledText(right, width=44, height=12); rbox.pack(padx=6, pady=6)
        if self.mood:
            m = self.mood[0]
            rbox.insert("end", f"Mood: {m.get('emoji')} — {m.get('date')}\nNote: {m.get('note','')}\n\n")
        if self.sleep:
            s = self.sleep[0]
            rbox.insert("end", f"Sleep: {s.get('date')} {s.get('sleep')} → {s.get('wake')} ({s.get('hours','?')}h)\n")
        if not self.mood and not self.sleep:
            rbox.insert("end", "No mood or sleep logs yet.")

    # -----------------------
    # GUIDED BREATHING
    # -----------------------
    def show_breathing(self):
        self._clear_content()
        tk.Label(self.content, text="Guided Breathing Timer", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Routines", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        rlist = tk.Listbox(left, width=35, height=18); rlist.pack(padx=6, pady=6)
        for r in self.breathing["routines"]:
            rlist.insert("end", f"{r['name']} ({r['inhale']}-{r['hold']}-{r['exhale']} x{r['cycles']})")

        def add_routine():
            name = simpledialog.askstring("Routine", "Routine name:")
            if not name: return
            inhale = simpledialog.askinteger("Inhale", "Seconds to inhale:", initialvalue=4, minvalue=1, maxvalue=30) or 4
            hold = simpledialog.askinteger("Hold", "Seconds to hold:", initialvalue=4, minvalue=0, maxvalue=60) or 0
            exhale = simpledialog.askinteger("Exhale", "Seconds to exhale:", initialvalue=4, minvalue=1, maxvalue=60) or 4
            cycles = simpledialog.askinteger("Cycles", "Number of cycles:", initialvalue=4, minvalue=1, maxvalue=50) or 4
            rec = {"name": name, "inhale": inhale, "hold": hold, "exhale": exhale, "cycles": cycles}
            self.breathing["routines"].insert(0, rec)
            rlist.insert(0, f"{name} ({inhale}-{hold}-{exhale} x{cycles})".replace("]",""))
            save_json(FILES["breathing"], self.breathing)
            self.set_status("Routine added.")

        def delete_routine():
            sel = rlist.curselection()
            if not sel: return
            self.breathing["routines"].pop(sel[0]); rlist.delete(sel[0]); save_json(FILES["breathing"], self.breathing)
            self.set_status("Routine removed.")

        tk.Button(left, text="Add Routine", bg=PALETTE["accent"], fg="white", command=add_routine).pack(fill="x", padx=6)
        tk.Button(left, text="Delete Routine", bg=PALETTE["danger"], fg="white", command=delete_routine).pack(fill="x", padx=6, pady=6)

        # Right: Timer display
        display = tk.Frame(right, bg=PALETTE["panel"], bd=1, relief="solid"); display.pack(fill="both", expand=True, padx=6, pady=6)
        phase_var = tk.StringVar(value="Select a routine, then Start.")
        time_var = tk.StringVar(value="00")
        cycle_var = tk.StringVar(value="Cycles: 0/0")

        tk.Label(display, textvariable=phase_var, bg=PALETTE["panel"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 18, "bold")).pack(pady=(20,10))
        tk.Label(display, textvariable=time_var, bg=PALETTE["panel"], fg=PALETTE["accent"],
                 font=(PALETTE["font"][0], 36, "bold")).pack(pady=(0,10))
        tk.Label(display, textvariable=cycle_var, bg=PALETTE["panel"], fg=PALETTE["muted"]).pack()

        btnf = tk.Frame(right, bg=PALETTE["bg"]); btnf.pack()
        tk.Button(btnf, text="Start", bg=PALETTE["sidebar_btn"], fg="white",
                  command=lambda: self._start_breathing(rlist, phase_var, time_var, cycle_var)).pack(side="left", padx=6, pady=8)
        tk.Button(btnf, text="Stop", bg=PALETTE["danger"], fg="white",
                  command=self._stop_breathing).pack(side="left", padx=6, pady=8)

    def _start_breathing(self, rlist, phase_var, time_var, cycle_var):
        if self._breath_running:
            return
        sel = rlist.curselection()
        if not sel:
            messagebox.showwarning("Select", "Select a breathing routine.")
            return
        r = self.breathing["routines"][sel[0]]
        self._breath_running = True
        self._breath_state = {
            "inhale": r["inhale"], "hold": r["hold"], "exhale": r["exhale"],
            "cycles": r["cycles"], "current": 1, "phase": "inhale", "remaining": r["inhale"],
            "name": r["name"]
        }
        cycle_var.set(f"Cycles: 1/{r['cycles']}")
        phase_var.set("Inhale")
        time_var.set(str(r["inhale"]))
        self._tick_breath(phase_var, time_var, cycle_var)

    def _tick_breath(self, phase_var, time_var, cycle_var):
        if not self._breath_running or not self._breath_state:
            return
        st = self._breath_state
        if st["remaining"] <= 0:
            # move to next phase
            if st["phase"] == "inhale":
                if st["hold"] > 0:
                    st["phase"] = "hold"
                    st["remaining"] = st["hold"]
                    phase_var.set("Hold")
                else:
                    st["phase"] = "exhale"
                    st["remaining"] = st["exhale"]
                    phase_var.set("Exhale")
            elif st["phase"] == "hold":
                st["phase"] = "exhale"
                st["remaining"] = st["exhale"]
                phase_var.set("Exhale")
            elif st["phase"] == "exhale":
                # next cycle
                st["current"] += 1
                if st["current"] > st["cycles"]:
                    # done
                    self._breath_running = False
                    phase_var.set("Done. Great job!")
                    time_var.set("00")
                    # Save history
                    self.breathing["history"].insert(0, {
                        "date": today_iso(),
                        "routine_name": st["name"],
                        "cycles": st["cycles"]
                    })
                    save_json(FILES["breathing"], self.breathing)
                    self.set_status("Breathing session saved.")
                    return
                st["phase"] = "inhale"
                st["remaining"] = st["inhale"]
                cycle_var.set(f"Cycles: {st['current']}/{st['cycles']}")
                phase_var.set("Inhale")
        else:
            st["remaining"] -= 1
        time_var.set(f"{max(st['remaining'],0)}")
        # gentle beep at transitions (if possible)
        if st["remaining"] == 0 and HAS_WINSOUND and sys.platform.startswith("win"):
            try:
                winsound.Beep(880, 120)
            except Exception:
                pass
        self.root.after(1000, lambda: self._tick_breath(phase_var, time_var, cycle_var))

    def _stop_breathing(self):
        self._breath_running = False
        self._breath_state = None
        self.set_status("Breathing stopped.")

    # -----------------------
    # MEDITATION & YOGA
    # -----------------------
    def show_meditation(self):
        self._clear_content()
        tk.Label(self.content, text="Meditation & Yoga Routines", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Routines", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        rlist = tk.Listbox(left, width=36, height=18); rlist.pack(padx=6, pady=6)
        for r in self.meditation["routines"]:
            rlist.insert("end", f"{r['name']} ({r.get('minutes',0)}m)")

        def add_routine():
            name = simpledialog.askstring("Name", "Routine name:")
            if not name: return
            minutes = simpledialog.askinteger("Duration", "Minutes:", initialvalue=10, minvalue=1, maxvalue=180) or 10
            steps = simpledialog.askstring("Steps", "Steps (one per line):", initialvalue="Focus on breath") or "Focus on breath"
            rec = {"name": name, "minutes": minutes, "steps": steps}
            self.meditation["routines"].insert(0, rec); rlist.insert(0, f"{name} ({minutes}m)")
            save_json(FILES["meditation"], self.meditation)
            self.set_status("Routine added.")

        def delete_routine():
            sel = rlist.curselection()
            if not sel: return
            self.meditation["routines"].pop(sel[0]); rlist.delete(sel[0]); save_json(FILES["meditation"], self.meditation)
            steps_text.delete("1.0","end")
            self.set_status("Routine removed.")

        tk.Button(left, text="Add Routine", bg=PALETTE["accent"], fg="white", command=add_routine).pack(fill="x", padx=6)
        tk.Button(left, text="Delete", bg=PALETTE["danger"], fg="white", command=delete_routine).pack(fill="x", padx=6, pady=6)

        # Right: details, start session
        steps_text = scrolledtext.ScrolledText(right, width=90, height=14); steps_text.pack(padx=6, pady=6)
        timer_var = tk.StringVar(value="Timer: 00:00")
        tk.Label(right, textvariable=timer_var, bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 12, "bold")).pack(anchor="w", padx=6)

        btnf = tk.Frame(right, bg=PALETTE["bg"]); btnf.pack(anchor="w")
        tk.Button(btnf, text="Start Session", bg=PALETTE["sidebar_btn"], fg="white",
                  command=lambda: self._start_meditation(rlist, steps_text, timer_var)).pack(side="left", padx=6, pady=6)
        tk.Button(btnf, text="Stop", bg=PALETTE["danger"], fg="white",
                  command=lambda: timer_var.set("Timer: 00:00")).pack(side="left", padx=6, pady=6)

        def on_select(evt):
            sel = rlist.curselection()
            steps_text.delete("1.0","end")
            if not sel: return
            r = self.meditation["routines"][sel[0]]
            steps_text.insert("end", f"{r.get('name')}\n\n{r.get('steps')}")
        rlist.bind("<<ListboxSelect>>", on_select)

    def _start_meditation(self, rlist, steps_text, timer_var):
        sel = rlist.curselection()
        if not sel:
            messagebox.showwarning("Select", "Select a routine.")
            return
        r = self.meditation["routines"][sel[0]]
        total_seconds = int(r.get("minutes", 10)) * 60
        start_time = time.time()

        def tick():
            elapsed = int(time.time() - start_time)
            left = max(total_seconds - elapsed, 0)
            m, s = divmod(left, 60)
            timer_var.set(f"Timer: {m:02d}:{s:02d}")
            if left > 0:
                self.root.after(1000, tick)
            else:
                self.meditation["history"].insert(0, {"date": today_iso(), "name": r["name"], "minutes": r.get("minutes",0)})
                save_json(FILES["meditation"], self.meditation)
                messagebox.showinfo("Done", f"Session complete: {r['name']}")

        tick()

    # -----------------------
    # GRATITUDE JOURNAL
    # -----------------------
    def show_gratitude(self):
        self._clear_content()
        tk.Label(self.content, text="Daily Gratitude Journal", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Entries (History)", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        glist = tk.Listbox(left, width=36, height=18); glist.pack(padx=6, pady=6)
        for e in self.gratitude:
            glist.insert("end", f"{e.get('date')} — {', '.join(e.get('items',[])[:2])}")

        def delete_entry():
            sel = glist.curselection()
            if not sel: return
            self.gratitude.pop(sel[0]); glist.delete(sel[0]); save_json(FILES["gratitude"], self.gratitude)
            view.delete("1.0","end")
            self.set_status("Entry deleted.")
        tk.Button(left, text="Delete", bg=PALETTE["danger"], fg="white", command=delete_entry).pack(fill="x", padx=6)

        # Right: today's entry
        tk.Label(right, text=f"Date: {today_iso()}", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w", padx=6)
        fields = []
        for i in range(1,4):
            fr = tk.Frame(right, bg=PALETTE["bg"]); fr.pack(anchor="w")
            tk.Label(fr, text=f"{i}. ", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(side="left")
            e = tk.Entry(fr, width=70); e.pack(side="left", padx=6, pady=2)
            fields.append(e)
        note = scrolledtext.ScrolledText(right, width=90, height=6); note.pack(padx=6, pady=6)
        view = scrolledtext.ScrolledText(right, width=90, height=8); view.pack(padx=6, pady=6)

        def save_today():
            items = [x.get().strip() for x in fields if x.get().strip()]
            if not items:
                messagebox.showwarning("Empty", "Add at least one item.")
                return
            rec = {"date": today_iso(), "items": items, "note": note.get("1.0","end").strip()}
            self.gratitude.insert(0, rec); save_json(FILES["gratitude"], self.gratitude)
            glist.insert(0, f"{rec['date']} — {', '.join(rec['items'][:2])}")
            for x in fields: x.delete(0,"end")
            note.delete("1.0","end")
            self.set_status("Entry saved.")

        def export_selected():
            sel = glist.curselection()
            if not sel:
                messagebox.showwarning("Select", "Select an entry to export.")
                return
            e = self.gratitude[sel[0]]
            p = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text","*.txt")])
            if not p: return
            with open(p, "w", encoding="utf-8") as f:
                f.write(f"Date: {e.get('date')}\n")
                for i, it in enumerate(e.get("items",[]), start=1):
                    f.write(f"{i}. {it}\n")
                if e.get("note"):
                    f.write(f"\nNote:\n{e.get('note')}\n")
            self.set_status("Entry exported.")

        def on_select(evt):
            sel = glist.curselection()
            view.delete("1.0","end")
            if not sel: return
            e = self.gratitude[sel[0]]
            view.insert("end", f"Date: {e.get('date')}\n\n")
            for i, it in enumerate(e.get("items",[]), start=1):
                view.insert("end", f"{i}. {it}\n")
            if e.get("note"):
                view.insert("end", f"\nNote:\n{e.get('note')}\n")

        btnf = tk.Frame(right, bg=PALETTE["bg"]); btnf.pack(anchor="w")
        tk.Button(btnf, text="Save Today", bg=PALETTE["accent"], fg="white", command=save_today).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Export Selected", bg=PALETTE["sidebar_btn"], fg="white", command=export_selected).pack(side="left", padx=6, pady=4)

        glist.bind("<<ListboxSelect>>", on_select)

    # -----------------------
    # HABIT TRACKER
    # -----------------------
    def show_habits(self):
        self._clear_content()
        tk.Label(self.content, text="Habit Tracker (Weekly)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        # Habit list
        tk.Label(left, text="Habits", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        hlist = tk.Listbox(left, width=32, height=16); hlist.pack(padx=6, pady=6)
        for h in self.habits.get("list", []):
            hlist.insert("end", h)

        def add_habit():
            name = simpledialog.askstring("Habit", "Habit name:")
            if not name: return
            self.habits["list"].append(name)
            hlist.insert("end", name)
            save_json(FILES["habits"], self.habits)
            render_grid()
            self.set_status("Habit added.")

        def delete_habit():
            sel = hlist.curselection()
            if not sel: return
            name = hlist.get(sel[0])
            self.habits["list"].pop(sel[0])
            hlist.delete(sel[0])
            # remove checks of this habit
            for d, checks in list(self.habits["checks"].items()):
                if name in checks:
                    checks.pop(name, None)
            save_json(FILES["habits"], self.habits)
            render_grid()
            self.set_status("Habit removed.")

        tk.Button(left, text="Add Habit", bg=PALETTE["accent"], fg="white", command=add_habit).pack(fill="x", padx=6)
        tk.Button(left, text="Delete Habit", bg=PALETTE["danger"], fg="white", command=delete_habit).pack(fill="x", padx=6, pady=6)

        # Weekly grid
        gridf = tk.Frame(right, bg=PALETTE["panel"], bd=1, relief="solid"); gridf.pack(fill="both", expand=True, padx=6, pady=6)

        def render_grid():
            for w in gridf.winfo_children():
                w.destroy()
            days = week_dates()
            # headers
            tk.Label(gridf, text="Habit", bg=PALETTE["panel"], fg=PALETTE["muted"]).grid(row=0, column=0, sticky="w", padx=8, pady=6)
            for i, d in enumerate(days):
                tk.Label(gridf, text=d.strftime("%a\n%m/%d"), bg=PALETTE["panel"], fg=PALETTE["muted"]).grid(row=0, column=i+1, padx=6, pady=6)
            # rows
            checks_vars = {}
            for r, habit in enumerate(self.habits.get("list", []), start=1):
                tk.Label(gridf, text=habit, bg=PALETTE["panel"], fg=PALETTE["accent_dark"]).grid(row=r, column=0, sticky="w", padx=8, pady=4)
                for c, d in enumerate(days, start=1):
                    var = tk.IntVar(value=1 if self.habits["checks"].get(d.isoformat(), {}).get(habit, False) else 0)
                    cb = tk.Checkbutton(gridf, variable=var, bg=PALETTE["panel"],
                                        command=lambda v=var, date=d.isoformat(), hb=habit: self._toggle_habit(date, hb, v))
                    cb.grid(row=r, column=c, padx=6, pady=4)
                    checks_vars[(habit, d.isoformat())] = var

            # Progress
            done = 0; total = max(1, len(self.habits.get("list", []))*7)
            for k, v in self.habits["checks"].items():
                for hb, val in v.items():
                    if val:
                        done += 1
            percent = int(100 * done / total) if total else 0
            pbar = ttk.Progressbar(gridf, orient="horizontal", length=500, mode="determinate")
            pbar["value"] = percent
            pbar.grid(row=len(self.habits.get("list", []))+1, column=0, columnspan=8, sticky="w", padx=8, pady=10)
            tk.Label(gridf, text=f"Weekly Checks: {done}/{total} ({percent}%)", bg=PALETTE["panel"], fg=PALETTE["muted"]).grid(row=len(self.habits.get("list", []))+2, column=0, columnspan=8, sticky="w", padx=8)

        render_grid()

    def _toggle_habit(self, date_iso, habit, var):
        self.habits["checks"].setdefault(date_iso, {})
        self.habits["checks"][date_iso][habit] = bool(var.get())
        save_json(FILES["habits"], self.habits)

    # -----------------------
    # SLEEP LOG
    # -----------------------
    def show_sleep(self):
        self._clear_content()
        tk.Label(self.content, text="Sleep Log", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Entries", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        slist = tk.Listbox(left, width=42, height=18); slist.pack(padx=6, pady=6)
        for s in self.sleep:
            slist.insert("end", f"{s.get('date')} — {s.get('sleep')} → {s.get('wake')} ({s.get('hours','?')}h)")

        def delete_sleep():
            sel = slist.curselection()
            if not sel: return
            self.sleep.pop(sel[0]); slist.delete(sel[0]); save_json(FILES["sleep"], self.sleep)
            detail.delete("1.0","end")
            self.set_status("Entry deleted.")
        tk.Button(left, text="Delete", bg=PALETTE["danger"], fg="white", command=delete_sleep).pack(fill="x", padx=6)

        # Right: form
        form = tk.Frame(right, bg=PALETTE["bg"]); form.pack(anchor="w")
        def lbl(t): return tk.Label(form, text=t, bg=PALETTE["bg"], fg=PALETTE["muted"])
        lbl("Date (YYYY-MM-DD)").grid(row=0, column=0, sticky="w"); date_e = tk.Entry(form, width=18); date_e.grid(row=0, column=1, sticky="w", padx=6, pady=2); date_e.insert(0, today_iso())
        lbl("Sleep Time (HH:MM)").grid(row=1, column=0, sticky="w"); sleep_e = tk.Entry(form, width=18); sleep_e.grid(row=1, column=1, sticky="w", padx=6, pady=2); sleep_e.insert(0, "23:30")
        lbl("Wake Time (HH:MM)").grid(row=2, column=0, sticky="w"); wake_e = tk.Entry(form, width=18); wake_e.grid(row=2, column=1, sticky="w", padx=6, pady=2); wake_e.insert(0, "07:00")

        detail = scrolledtext.ScrolledText(right, width=90, height=12); detail.pack(padx=6, pady=6)

        def save_sleep():
            d = date_e.get().strip() or today_iso()
            st = sleep_e.get().strip()
            wt = wake_e.get().strip()
            hrs = duration_hours(st, wt)
            if hrs is None:
                messagebox.showwarning("Format", "Use HH:MM for times.")
                return
            rec = {"date": d, "sleep": st, "wake": wt, "hours": hrs}
            self.sleep.insert(0, rec); save_json(FILES["sleep"], self.sleep)
            slist.insert(0, f"{d} — {st} → {wt} ({hrs}h)")
            detail.delete("1.0","end")
            detail.insert("end", f"Saved entry:\nDate: {d}\nSleep: {st}\nWake: {wt}\nDuration: {hrs} hours\n")
            self.set_status("Sleep entry saved.")

        tk.Button(right, text="Save Entry", bg=PALETTE["accent"], fg="white", command=save_sleep).pack(anchor="w", padx=6, pady=4)

        def on_select(evt):
            sel = slist.curselection()
            detail.delete("1.0","end")
            if not sel: return
            s = self.sleep[sel[0]]
            detail.insert("end", f"Date: {s.get('date')}\nSleep: {s.get('sleep')}\nWake: {s.get('wake')}\nDuration: {s.get('hours')} hours\n")
        slist.bind("<<ListboxSelect>>", on_select)

    # -----------------------
    # MOOD TRACKER
    # -----------------------
    def show_mood(self):
        self._clear_content()
        tk.Label(self.content, text="Mood Tracker (Emoji-Based)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="History", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        mlist = tk.Listbox(left, width=36, height=18); mlist.pack(padx=6, pady=6)
        for m in self.mood:
            mlist.insert("end", f"{m.get('date')} — {m.get('emoji')}")

        def delete_mood():
            sel = mlist.curselection()
            if not sel: return
            self.mood.pop(sel[0]); mlist.delete(sel[0]); save_json(FILES["mood"], self.mood)
            note.delete("1.0","end")
            self.set_status("Mood entry deleted.")
        tk.Button(left, text="Delete", bg=PALETTE["danger"], fg="white", command=delete_mood).pack(fill="x", padx=6)

        # Right: chooser
        emojis = ["😀", "🙂", "😐", "😔", "😢", "😡", "😴", "😌", "🤗", "🫠"]
        sel_var = tk.StringVar(value="🙂")

        chooser = tk.Frame(right, bg=PALETTE["bg"]); chooser.pack(anchor="w", pady=4)
        tk.Label(chooser, text=f"Date: {today_iso()}", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        row = tk.Frame(chooser, bg=PALETTE["bg"]); row.pack(anchor="w", pady=4)
        for e in emojis:
            rb = tk.Radiobutton(row, text=e, value=e, variable=sel_var, bg=PALETTE["bg"])
            rb.pack(side="left", padx=4)

        note = scrolledtext.ScrolledText(right, width=90, height=10); note.pack(padx=6, pady=6)

        def save_mood():
            rec = {"date": today_iso(), "emoji": sel_var.get(), "note": note.get("1.0","end").strip()}
            self.mood.insert(0, rec); save_json(FILES["mood"], self.mood)
            mlist.insert(0, f"{rec['date']} — {rec['emoji']}")
            note.delete("1.0","end")
            self.set_status("Mood saved.")

        tk.Button(right, text="Save Mood", bg=PALETTE["accent"], fg="white", command=save_mood).pack(anchor="w", padx=6, pady=4)

        def on_select(evt):
            sel = mlist.curselection()
            note.delete("1.0","end")
            if not sel: return
            m = self.mood[sel[0]]
            note.insert("end", f"Note from {m.get('date')}: {m.get('note','')}")
        mlist.bind("<<ListboxSelect>>", on_select)

    # -----------------------
    # AFFIRMATIONS
    # -----------------------
    def show_affirmations(self):
        self._clear_content()
        tk.Label(self.content, text="Affirmations Generator", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="My Custom List", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        alist = tk.Listbox(left, width=38, height=16); alist.pack(padx=6, pady=6)
        for a in self.affirm.get("custom", []):
            alist.insert("end", a)

        def add_custom():
            txt = simpledialog.askstring("Affirmation", "Write your affirmation:")
            if not txt: return
            self.affirm["custom"].append(txt)
            alist.insert("end", txt)
            save_json(FILES["affirm"], self.affirm)
            self.set_status("Affirmation added.")

        def delete_custom():
            sel = alist.curselection()
            if not sel: return
            self.affirm["custom"].pop(sel[0]); alist.delete(sel[0]); save_json(FILES["affirm"], self.affirm)
            self.set_status("Affirmation removed.")

        tk.Button(left, text="Add", bg=PALETTE["accent"], fg="white", command=add_custom).pack(fill="x", padx=6)
        tk.Button(left, text="Delete", bg=PALETTE["danger"], fg="white", command=delete_custom).pack(fill="x", padx=6, pady=6)

        # Right: generator & history
        display = tk.Label(right, text="Click 'New' to get a random affirmation.", bg=PALETTE["panel"], fg=PALETTE["accent_dark"],
                           font=(PALETTE["font"][0], 12, "bold"), wraplength=800, justify="left")
        display.pack(fill="x", padx=6, pady=6)

        hist = scrolledtext.ScrolledText(right, width=90, height=10); hist.pack(padx=6, pady=6)
        if self.affirm.get("history"):
            for h in self.affirm["history"][:10]:
                hist.insert("end", f"{h.get('date')}: {h.get('text')}\n")

        def new_affirm():
            pool = self.affirm.get("built_in", []) + self.affirm.get("custom", [])
            if not pool:
                display.config(text="No affirmations yet. Add some on the left.")
                return
            txt = random.choice(pool)
            display.config(text=txt)

        def save_today():
            txt = display.cget("text").strip()
            if not txt:
                messagebox.showwarning("Empty", "Generate an affirmation first.")
                return
            rec = {"date": today_iso(), "text": txt}
            self.affirm["history"].insert(0, rec); save_json(FILES["affirm"], self.affirm)
            hist.insert("end", f"{rec['date']}: {rec['text']}\n")
            self.set_status("Affirmation saved to history.")

        btnf = tk.Frame(right, bg=PALETTE["bg"]); btnf.pack(anchor="w")
        tk.Button(btnf, text="New", bg=PALETTE["sidebar_btn"], fg="white", command=new_affirm).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Save to History", bg=PALETTE["accent"], fg="white", command=save_today).pack(side="left", padx=6, pady=4)

    # -----------------------
    # RELAXING SOUNDS
    # -----------------------
    def show_sounds(self):
        self._clear_content()
        tk.Label(self.content, text="Relaxing Sound Player (Basic)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Favorites", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        flist = tk.Listbox(left, width=30, height=12); flist.pack(padx=6, pady=6)
        for f in self.sounds.get("favorites", []):
            flist.insert("end", f)

        def add_favorite():
            name = simpledialog.askstring("Favorite Sound", "Label (e.g., Rain 🌧):", initialvalue="Rain 🌧")
            if not name: return
            self.sounds["favorites"].append(name)
            flist.insert("end", name)
            save_json(FILES["sounds"], self.sounds)
            self.set_status("Favorite added.")

        def delete_favorite():
            sel = flist.curselection()
            if not sel: return
            self.sounds["favorites"].pop(sel[0]); flist.delete(sel[0]); save_json(FILES["sounds"], self.sounds)
            self.set_status("Favorite removed.")

        tk.Button(left, text="Add", bg=PALETTE["accent"], fg="white", command=add_favorite).pack(fill="x", padx=6)
        tk.Button(left, text="Delete", bg=PALETTE["danger"], fg="white", command=delete_favorite).pack(fill="x", padx=6, pady=6)

        # Right: player
        status = tk.Label(right, text="No sound playing.", bg=PALETTE["panel"], fg=PALETTE["accent_dark"],
                          font=(PALETTE["font"][0], 12, "bold"))
        status.pack(fill="x", padx=6, pady=6)

        desc = scrolledtext.ScrolledText(right, width=90, height=12); desc.pack(padx=6, pady=6)
        desc.insert("end", "This is a minimal player using only the Python standard library.\n"
                           "- On Windows, it uses simple tones via winsound.Beep to simulate ambient patterns.\n"
                           "- On macOS/Linux (no winsound), it visually animates and rings the terminal bell occasionally.\n"
                           "Use Favorites on the left to store your preferred 'sound moods' labels.\n")

        btnf = tk.Frame(right, bg=PALETTE["bg"]); btnf.pack(anchor="w")
        tk.Button(btnf, text="Play Rain 🌧", bg=PALETTE["sidebar_btn"], fg="white",
                  command=lambda: self._play_sound_pattern("Rain 🌧", status)).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Play Waves 🌊", bg=PALETTE["sidebar_btn"], fg="white",
                  command=lambda: self._play_sound_pattern("Waves 🌊", status)).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Play Forest 🌲", bg=PALETTE["sidebar_btn"], fg="white",
                  command=lambda: self._play_sound_pattern("Forest 🌲", status)).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Stop", bg=PALETTE["danger"], fg="white",
                  command=lambda: self._stop_sound(status)).pack(side="left", padx=6, pady=4)

    def _play_sound_pattern(self, label, status_label):
        self._stop_sound(status_label, quiet=True)
        self.sounds["last_played"] = {"label": label, "date": today_iso()}
        save_json(FILES["sounds"], self.sounds)
        status_label.config(text=f"Playing: {label} (basic simulation)")
        self._sound_stop.clear()
        # start background thread (non-blocking)
        self._sound_thread = threading.Thread(target=self._sound_loop, args=(label, status_label), daemon=True)
        self._sound_thread.start()

    def _stop_sound(self, status_label, quiet=False):
        if self._sound_thread and self._sound_thread.is_alive():
            self._sound_stop.set()
            self._sound_thread.join(timeout=0.1)
        self._sound_thread = None
        if not quiet:
            status_label.config(text="No sound playing.")

    def _sound_loop(self, label, status_label):
        # Simple tone patterns if winsound available; otherwise flash status text periodically
        try:
            if HAS_WINSOUND and sys.platform.startswith("win"):
                while not self._sound_stop.is_set():
                    if label.startswith("Rain"):
                        # random soft drops
                        for _ in range(8):
                            if self._sound_stop.is_set(): break
                            f = random.randint(400, 700)
                            winsound.Beep(f, 80)
                            time.sleep(0.05)
                        time.sleep(0.3)
                    elif label.startswith("Waves"):
                        # sine-like rising/falling pattern
                        for f in list(range(300, 700, 40)) + list(range(700, 300, -40)):
                            if self._sound_stop.is_set(): break
                            winsound.Beep(f, 40)
                        time.sleep(0.2)
                    elif label.startswith("Forest"):
                        # occasional chirps
                        winsound.Beep(1200, 60)
                        time.sleep(0.4)
                        winsound.Beep(1400, 60)
                        time.sleep(1.2)
                    else:
                        winsound.Beep(600, 120)
                        time.sleep(0.3)
            else:
                # Visual simulation
                dots = ""
                while not self._sound_stop.is_set():
                    dots = (dots + " .")[-12:]
                    self._update_label(status_label, f"Playing: {label}{dots}")
                    self.root.bell()  # subtle bell
                    time.sleep(1.5)
        except Exception:
            pass

    def _update_label(self, lbl, text):
        try:
            lbl.after(0, lambda: lbl.config(text=text))
        except Exception:
            pass

    # -----------------------
    # Run-time helpers
    # -----------------------
    # None for now

# -----------------------
# Run
# -----------------------
def main():
    root = tk.Tk()

    # ttk style tweak to better match theme
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("TProgressbar", troughcolor="#ffeef7", background=PALETTE["accent"], thickness=18)

    app = WellnessMindfulnessHub(root)
    root.mainloop()

if __name__ == "__main__":
    main()
