#!/usr/bin/env python3
"""
Health & Fitness Planner (standalone)
- Single-file Tkinter app, standard library only.
- Saves data to ~/.health_planner/*.json
- Green-themed UI, multiple tabs: workouts, meals, calories, hydration,
  sleep, timer, BMI/stats, goals.
"""

import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox, scrolledtext
import json, os, datetime, time, threading
from math import floor

# -----------------------
# Config / Storage
# -----------------------
APP_DIR = os.path.join(os.path.expanduser("~"), ".health_planner")
os.makedirs(APP_DIR, exist_ok=True)

FILES = {
    "workouts": os.path.join(APP_DIR, "workouts.json"),
    "plans": os.path.join(APP_DIR, "plans.json"),
    "recipes": os.path.join(APP_DIR, "recipes.json"),
    "meals": os.path.join(APP_DIR, "meals.json"),
    "foods": os.path.join(APP_DIR, "foods.json"),
    "hydration": os.path.join(APP_DIR, "hydration.json"),
    "sleep": os.path.join(APP_DIR, "sleep.json"),
    "bmi": os.path.join(APP_DIR, "bmi.json"),
    "goals": os.path.join(APP_DIR, "goals.json"),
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
# Theme (green combo)
# -----------------------
PALETTE = {
    "bg": "#eaf6ee",           # light mint
    "panel": "#ffffff",
    "sidebar": "#0b3d2e",      # dark green
    "sidebar_btn": "#15503a",
    "accent": "#2e8b57",       # sea green
    "accent_dark": "#19663e",
    "muted": "#356a52",
    "danger": "#c94a3f",
    "font": ("Segoe UI", 10)
}

# -----------------------
# App
# -----------------------
class HealthPlannerApp:
    def __init__(self, root):
        self.root = root
        root.title("Health & Fitness Planner")
        root.geometry("1100x720")
        root.configure(bg=PALETTE["bg"])
        root.option_add("*Font", PALETTE["font"])

        # load data
        self.workouts = load_json(FILES["workouts"], [])
        self.plans = load_json(FILES["plans"], [])
        self.recipes = load_json(FILES["recipes"], [])
        self.meals = load_json(FILES["meals"], [])
        self.foods = load_json(FILES["foods"], [])
        self.hydration = load_json(FILES["hydration"], [])
        self.sleep = load_json(FILES["sleep"], [])
        self.bmi = load_json(FILES["bmi"], [])
        self.goals = load_json(FILES["goals"], [])

        # layout
        self._build_ui()
        self._refresh_dashboard()

        # timer state for meditation
        self.timer_running = False
        self.timer_remaining = 0
        self.timer_after_id = None

    def _build_ui(self):
        # sidebar
        sidebar = tk.Frame(self.root, bg=PALETTE["sidebar"], width=220)
        sidebar.pack(side="left", fill="y")

        logo = tk.Label(sidebar, text="HEALTH\nPLANNER", bg=PALETTE["sidebar"], fg="white",
                        font=(PALETTE["font"][0], 14, "bold"))
        logo.pack(pady=18)

        # buttons
        buttons = [
            ("Dashboard", self.show_dashboard),
            ("Workout Tracker", self.show_workouts_tab),
            ("Meal Planner", self.show_meals_tab),
            ("Calories", self.show_calories_tab),
            ("Hydration", self.show_hydration_tab),
            ("Sleep Tracker", self.show_sleep_tab),
            ("Yoga / Timer", self.show_timer_tab),
            ("BMI & Stats", self.show_bmi_tab),
            ("Goal Board", self.show_goals_tab),
            ("Export Data", self.export_data),
            ("Import Data", self.import_data),
            
        ]
        for txt, cmd in buttons:
            b = tk.Button(sidebar, text=txt, bg=PALETTE["sidebar_btn"], fg="white",
                          relief="flat", anchor="w", padx=12, pady=8, command=cmd)
            b.pack(fill="x", padx=12, pady=6)

        # main area
        self.main = tk.Frame(self.root, bg=PALETTE["bg"])
        self.main.pack(side="right", expand=True, fill="both")

        # toolbar
        toolbar = tk.Frame(self.main, bg=PALETTE["panel"], height=48)
        toolbar.pack(fill="x")
        self.status_label = tk.Label(toolbar, text="Ready", bg=PALETTE["panel"], fg=PALETTE["muted"])
        self.status_label.pack(side="left", padx=10)

        save_btn = tk.Button(toolbar, text="Save All", bg=PALETTE["accent"], fg="white", command=self.save_all)
        save_btn.pack(side="right", padx=8, pady=6)
        clear_btn = tk.Button(toolbar, text="Clear Data", bg=PALETTE["danger"], fg="white", command=self.clear_all_confirm)
        clear_btn.pack(side="right", padx=8, pady=6)

        # content frame (where pages render)
        self.content = tk.Frame(self.main, bg=PALETTE["bg"])
        self.content.pack(fill="both", expand=True, padx=12, pady=12)

    def set_status(self, text, timeout=4):
        self.status_label.config(text=text)
        if timeout:
            self.root.after(timeout*1000, lambda: self.status_label.config(text="Ready"))

    def save_all(self):
        ok = True
        ok &= save_json(FILES["workouts"], self.workouts)
        ok &= save_json(FILES["plans"], self.plans)
        ok &= save_json(FILES["recipes"], self.recipes)
        ok &= save_json(FILES["meals"], self.meals)
        ok &= save_json(FILES["foods"], self.foods)
        ok &= save_json(FILES["hydration"], self.hydration)
        ok &= save_json(FILES["sleep"], self.sleep)
        ok &= save_json(FILES["bmi"], self.bmi)
        ok &= save_json(FILES["goals"], self.goals)
        self.set_status("Saved data." if ok else "Save failed.")
        return ok

    def clear_all_confirm(self):
        if messagebox.askyesno("Clear All", "This will erase all locally stored health data. Continue?"):
            for k in FILES.values():
                try:
                    if os.path.exists(k):
                        os.remove(k)
                except Exception:
                    pass
            # reset in-memory
            self.workouts = []; self.plans = []; self.recipes = []; self.meals = []; self.foods = []
            self.hydration = []; self.sleep = []; self.bmi = []; self.goals = []
            self.set_status("Cleared all data.")
            self.show_dashboard()

    def export_data(self):
        p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON","*.json")])
        if not p: return
        data = {
            "workouts": self.workouts,
            "plans": self.plans,
            "recipes": self.recipes,
            "meals": self.meals,
            "foods": self.foods,
            "hydration": self.hydration,
            "sleep": self.sleep,
            "bmi": self.bmi,
            "goals": self.goals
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
            # basic merge/replace
            self.workouts = data.get("workouts", self.workouts)
            self.plans = data.get("plans", self.plans)
            self.recipes = data.get("recipes", self.recipes)
            self.meals = data.get("meals", self.meals)
            self.foods = data.get("foods", self.foods)
            self.hydration = data.get("hydration", self.hydration)
            self.sleep = data.get("sleep", self.sleep)
            self.bmi = data.get("bmi", self.bmi)
            self.goals = data.get("goals", self.goals)
            self.set_status("Imported data.")
            self.show_dashboard()
        except Exception as e:
            messagebox.showerror("Import error", str(e))

    # -----------------------
    # DASHBOARD
    # -----------------------
    def show_dashboard(self):
        self._clear_content()
        header = tk.Label(self.content, text="Health Dashboard", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0], 18, "bold"))
        header.pack(anchor="w", pady=(4,8))

        # top summary cards
        cards = tk.Frame(self.content, bg=PALETTE["bg"])
        cards.pack(fill="x")
        def card(frame, title, value, footer):
            f = tk.Frame(frame, bg=PALETTE["panel"], bd=1, relief="solid", padx=12, pady=8)
            tk.Label(f, text=title, bg=PALETTE["panel"], fg=PALETTE["muted"]).pack(anchor="w")
            tk.Label(f, text=value, bg=PALETTE["panel"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],14,"bold")).pack(anchor="w", pady=4)
            tk.Label(f, text=footer, bg=PALETTE["panel"], fg=PALETTE["muted"], font=(PALETTE["font"][0],9)).pack(anchor="w")
            return f

        last_workout = self.workouts[0]["date"] if self.workouts else "—"
        water_today = sum(h["ml"] for h in self.hydration if h["date"] == today_iso())
        sleep_records = [s["duration_minutes"] for s in self.sleep]
        avg_sleep_h = round(sum(sleep_records)/len(sleep_records)/60, 1) if sleep_records else "—"
        latest_bmi = self.bmi[0]["bmi"] if self.bmi else "—"

        c1 = card(cards, "Last Workout", last_workout, "Most recent logged workout")
        c2 = card(cards, "Water Today", f"{water_today} ml", "Hydration")
        c3 = card(cards, "Avg Sleep", f"{avg_sleep_h} h", "Average of logged sessions")
        c4 = card(cards, "Latest BMI", str(latest_bmi), "Most recent BMI record")

        c1.pack(side="left", padx=8, pady=6, ipadx=10, ipady=6)
        c2.pack(side="left", padx=8, pady=6, ipadx=10, ipady=6)
        c3.pack(side="left", padx=8, pady=6, ipadx=10, ipady=6)
        c4.pack(side="left", padx=8, pady=6, ipadx=10, ipady=6)

        # middle: recent items
        mid = tk.Frame(self.content, bg=PALETTE["bg"])
        mid.pack(fill="both", expand=True, pady=10)
        left = tk.Frame(mid, bg=PALETTE["bg"])
        left.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(mid, bg=PALETTE["bg"], width=340)
        right.pack(side="right", fill="y")

        tk.Label(left, text="Recent Workouts", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],12,"bold")).pack(anchor="w")
        wbox = scrolledtext.ScrolledText(left, width=80, height=8)
        wbox.pack(padx=6, pady=6)
        wbox.insert("end", "\n\n".join([f"{w['date']} — {w['plan']} — {len(w.get('exercises',[]))} exercises" for w in self.workouts[:8]]))

        tk.Label(right, text="Goals", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],12,"bold")).pack(anchor="w")
        gbox = scrolledtext.ScrolledText(right, width=40, height=12)
        gbox.pack(padx=6, pady=6)
        if self.goals:
            gbox.insert("end", "\n\n".join([f"[{g.get('status')}] {g.get('type')} → {g.get('target')} (current {g.get('current','—')})" for g in self.goals[:6]]))
        else:
            gbox.insert("end", "No goals yet. Add goals from the Goal Board.")

    # -----------------------
    # WORKOUTS
    # -----------------------
    def show_workouts_tab(self):
        self._clear_content()
        tk.Label(self.content, text="Workout Tracker", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],16,"bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"])
        frame.pack(fill="both", expand=True)

        left = tk.Frame(frame, bg=PALETTE["bg"])
        left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"])
        right.pack(side="right", expand=True, fill="both")

        # plans list
        tk.Label(left, text="Plans", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        plans_list = tk.Listbox(left, width=36, height=18)
        plans_list.pack(padx=6, pady=6)
        for p in self.plans: plans_list.insert("end", p.get("name"))

        def add_plan():
            name = simpledialog.askstring("Plan name", "Enter a plan name:")
            if not name: return
            exs = []
            while True:
                ex = simpledialog.askstring("Exercise", "Enter exercise name (Cancel to finish):")
                if not ex: break
                default_sets = simpledialog.askinteger("Default sets", "Default sets:", initialvalue=3)
                default_reps = simpledialog.askinteger("Default reps", "Default reps:", initialvalue=8)
                exs.append({"name": ex, "default_sets": default_sets or 3, "default_reps": default_reps or 8})
            self.plans.insert(0, {"name": name, "exercises": exs, "ts": today_iso()})
            plans_list.insert(0, name)
            save_json(FILES["plans"], self.plans)
            self.set_status("Plan added.")

        def delete_plan():
            sel = plans_list.curselection()
            if not sel: return
            i = sel[0]
            if messagebox.askyesno("Delete", f"Delete plan '{plans_list.get(i)}'?"):
                self.plans.pop(i); plans_list.delete(i); save_json(FILES["plans"], self.plans); self.set_status("Plan deleted.")

        tk.Button(left, text="Add Plan", bg=PALETTE["accent"], fg="white", command=add_plan).pack(fill="x", padx=6)
        tk.Button(left, text="Delete Plan", bg=PALETTE["danger"], fg="white", command=delete_plan).pack(fill="x", padx=6, pady=6)
        tk.Button(left, text="Use Plan (Log Workout)", bg=PALETTE["sidebar_btn"], fg="white", command=lambda: self._log_from_plan(plans_list)).pack(fill="x", padx=6)

        # right: workout history & add custom
        tk.Label(right, text="Workout History", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        history = tk.Listbox(right, width=80, height=18)
        history.pack(padx=6, pady=6)
        for w in self.workouts: history.insert("end", f"{w['date']} — {w['plan']} ({len(w.get('exercises',[]))} ex)")

        def add_custom():
            plan_name = simpledialog.askstring("Workout name", "Name this workout:")
            if not plan_name: return
            exercises = []
            while True:
                name = simpledialog.askstring("Exercise", "Exercise name (Cancel to finish):")
                if not name: break
                sets = simpledialog.askinteger("Sets", "Sets:", initialvalue=3)
                reps = simpledialog.askinteger("Reps", "Reps:", initialvalue=8)
                weight = simpledialog.askstring("Weight", "Weight (e.g., 20kg / bodyweight):", initialvalue="")
                exercises.append({"name": name, "sets": sets or 0, "reps": reps or 0, "weight": weight or ""})
            entry = {"plan": plan_name, "date": today_iso(), "exercises": exercises, "notes": "", "ts": time.time()}
            self.workouts.insert(0, entry)
            history.insert(0, f"{entry['date']} — {entry['plan']} ({len(exercises)} ex)")
            save_json(FILES["workouts"], self.workouts)
            self.set_status("Workout logged.")

        def view_workout():
            sel = history.curselection()
            if not sel: return
            i = sel[0]
            w = self.workouts[i]
            top = tk.Toplevel(self.root); top.title("Workout details")
            sc = scrolledtext.ScrolledText(top, width=80, height=20); sc.pack()
            content = json.dumps(w, indent=2, ensure_ascii=False)
            sc.insert("end", content)

        def delete_workout():
            sel = history.curselection()
            if not sel: return
            i = sel[0]
            if messagebox.askyesno("Delete", "Delete selected workout?"):
                self.workouts.pop(i); history.delete(i); save_json(FILES["workouts"], self.workouts); self.set_status("Workout deleted.")

        btnf = tk.Frame(right, bg=PALETTE["bg"])
        btnf.pack(pady=6)
        tk.Button(btnf, text="Add Custom Workout", bg=PALETTE["accent"], fg="white", command=add_custom).pack(side="left", padx=6)
        tk.Button(btnf, text="View Selected", bg=PALETTE["sidebar_btn"], fg="white", command=view_workout).pack(side="left", padx=6)
        tk.Button(btnf, text="Delete Selected", bg=PALETTE["danger"], fg="white", command=delete_workout).pack(side="left", padx=6)

    def _log_from_plan(self, plans_list):
        sel = plans_list.curselection()
        if not sel:
            messagebox.showwarning("Select plan", "Pick a plan from the left list first.")
            return
        plan = self.plans[sel[0]]
        top = tk.Toplevel(self.root); top.title(f"Log: {plan['name']}")
        tk.Label(top, text=f"Log workout — {plan['name']}", font=(PALETTE["font"][0],12,"bold")).pack(pady=6)
        entry_frames = []
        for ex in plan.get("exercises", []):
            fr = tk.Frame(top); fr.pack(anchor="w", pady=4, padx=6)
            tk.Label(fr, text=ex.get("name")).pack(side="left", padx=6)
            sets_var = tk.IntVar(value=ex.get("default_sets", 3))
            reps_var = tk.IntVar(value=ex.get("default_reps", 8))
            wt_var = tk.StringVar(value="")
            tk.Label(fr, text="Sets").pack(side="left"); tk.Entry(fr, width=4, textvariable=sets_var).pack(side="left", padx=4)
            tk.Label(fr, text="Reps").pack(side="left"); tk.Entry(fr, width=4, textvariable=reps_var).pack(side="left", padx=4)
            tk.Label(fr, text="Weight").pack(side="left"); tk.Entry(fr, width=8, textvariable=wt_var).pack(side="left", padx=4)
            entry_frames.append((ex.get("name"), sets_var, reps_var, wt_var))
        def save_log():
            exercises = []
            for name, sv, rv, wv in entry_frames:
                exercises.append({"name": name, "sets": sv.get(), "reps": rv.get(), "weight": wv.get()})
            entry = {"plan": plan.get("name"), "date": today_iso(), "exercises": exercises, "notes": "", "ts": time.time()}
            self.workouts.insert(0, entry)
            save_json(FILES["workouts"], self.workouts)
            top.destroy()
            self.set_status("Workout logged.")
            self.show_workouts_tab()
        tk.Button(top, text="Save Workout", bg=PALETTE["accent"], fg="white", command=save_log).pack(pady=8)

    # -----------------------
    # MEALS & RECIPES
    # -----------------------
    def show_meals_tab(self):
        self._clear_content()
        tk.Label(self.content, text="Meal Planner & Recipes", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],16,"bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        mid = tk.Frame(frame, bg=PALETTE["bg"]); mid.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"], width=320); right.pack(side="right", fill="y")

        # Recipes list
        tk.Label(left, text="Recipes", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        rlist = tk.Listbox(left, width=40, height=16)
        rlist.pack(padx=6, pady=6)
        for r in self.recipes: rlist.insert("end", r.get("name"))

        def add_recipe():
            name = simpledialog.askstring("Recipe name", "Name:")
            if not name: return
            ingredients = simpledialog.askstring("Ingredients", "Comma separated ingredients:")
            steps = simpledialog.askstring("Instructions", "Short instructions:")
            calories = simpledialog.askinteger("Calories", "Calories (kcal):", initialvalue=0)
            protein = simpledialog.askinteger("Protein (g)", "Protein (g):", initialvalue=0)
            carbs = simpledialog.askinteger("Carbs (g)", "Carbs (g):", initialvalue=0)
            fat = simpledialog.askinteger("Fat (g)", "Fat (g):", initialvalue=0)
            rec = {"name": name, "ingredients": ingredients or "", "instructions": steps or "", "calories": calories or 0, "protein": protein or 0, "carbs": carbs or 0, "fat": fat or 0, "ts": today_iso()}
            self.recipes.insert(0, rec); rlist.insert(0, name); save_json(FILES["recipes"], self.recipes); self.set_status("Recipe saved.")

        def view_recipe():
            sel = rlist.curselection()
            if not sel: return
            r = self.recipes[sel[0]]
            top = tk.Toplevel(self.root); top.title(r.get("name"))
            sc = scrolledtext.ScrolledText(top, width=70, height=20); sc.pack()
            sc.insert("end", f"Name: {r.get('name')}\n\nIngredients: {r.get('ingredients')}\n\nInstructions: {r.get('instructions')}\n\nCalories: {r.get('calories')} kcal\nProtein: {r.get('protein')} g\nCarbs: {r.get('carbs')} g\nFat: {r.get('fat')} g")

        tk.Button(left, text="Add Recipe", bg=PALETTE["accent"], fg="white", command=add_recipe).pack(fill="x", padx=6)
        tk.Button(left, text="View Recipe", bg=PALETTE["sidebar_btn"], fg="white", command=view_recipe).pack(fill="x", padx=6, pady=6)

        # Meal planner
        tk.Label(mid, text="Plan Meal", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        date_entry = tk.Entry(mid); date_entry.insert(0, today_iso()); date_entry.pack(anchor="w", padx=6, pady=4)
        meal_type = tk.StringVar(value="Lunch")
        tk.OptionMenu(mid, meal_type, "Breakfast", "Lunch", "Dinner", "Snack").pack(anchor="w", padx=6)
        tk.Label(mid, text="Select recipes (multi-select):", bg=PALETTE["bg"]).pack(anchor="w", padx=6, pady=(6,0))
        recipelist = tk.Listbox(mid, selectmode="multiple", width=60, height=8)
        recipelist.pack(padx=6, pady=6)
        for r in self.recipes: recipelist.insert("end", r.get("name"))

        def add_meal():
            date = date_entry.get().strip()
            mtype = meal_type.get()
            sel = [recipelist.get(i) for i in recipelist.curselection()]
            if not date or not sel:
                messagebox.showwarning("Missing", "Select a date and at least one recipe.")
                return
            chosen = [r for r in self.recipes if r["name"] in sel]
            total_kcal = sum(r.get("calories", 0) for r in chosen)
            entry = {"date": date, "meal_type": mtype, "recipes": chosen, "total_kcal": total_kcal, "ts": time.time()}
            self.meals.insert(0, entry)
            save_json(FILES["meals"], self.meals)
            self.set_status("Meal planned.")

        tk.Button(mid, text="Add Meal", bg=PALETTE["accent"], fg="white", command=add_meal).pack(pady=6)

        # Right: today's meals summary
        tk.Label(right, text="Today's Meals", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        tbox = scrolledtext.ScrolledText(right, width=40, height=18)
        tbox.pack(padx=6, pady=6)
        def render_todays():
            tbox.delete("1.0", "end")
            todays = [m for m in self.meals if m.get("date") == today_iso()]
            if not todays:
                tbox.insert("end", "No meals planned for today.")
                return
            total = 0
            for m in todays:
                total += m.get("total_kcal", 0)
                tbox.insert("end", f"{m.get('meal_type')}: {', '.join([r['name'] for r in m.get('recipes',[])])} — {m.get('total_kcal')} kcal\n\n")
            tbox.insert("end", f"Total today: {total} kcal")
        render_todays()

    # -----------------------
    # CALORIES & FOODS QUICK TRACKER
    # -----------------------
    def show_calories_tab(self):
        self._clear_content()
        tk.Label(self.content, text="Calorie & Nutrition Calculator", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],16,"bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Food database (add items)", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        flist = tk.Listbox(left, width=40, height=18)
        flist.pack(padx=6, pady=6)
        for f in self.foods: flist.insert("end", f"{f.get('name')} — {f.get('calories')} kcal")

        def add_food():
            name = simpledialog.askstring("Food name", "Name:")
            if not name: return
            kcal = simpledialog.askinteger("Calories", "Calories (per serving):", initialvalue=0)
            protein = simpledialog.askinteger("Protein (g)", "Protein (g):", initialvalue=0)
            carbs = simpledialog.askinteger("Carbs (g)", "Carbs (g):", initialvalue=0)
            fat = simpledialog.askinteger("Fat (g)", "Fat (g):", initialvalue=0)
            f = {"name": name, "calories": kcal or 0, "protein": protein or 0, "carbs": carbs or 0, "fat": fat or 0}
            self.foods.insert(0, f); flist.insert(0, f"{f['name']} — {f['calories']} kcal"); save_json(FILES["foods"], self.foods); self.set_status("Food added.")

        tk.Button(left, text="Add Food", bg=PALETTE["accent"], fg="white", command=add_food).pack(fill="x", padx=6)

        # Right: daily target and consumed items
        tk.Label(right, text="Daily Tracker", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        target_var = tk.IntVar(value=2000)
        tk.Label(right, text="Daily calorie target:", bg=PALETTE["bg"]).pack(anchor="w", padx=6)
        tk.Entry(right, textvariable=target_var).pack(anchor="w", padx=6)
        consumed = []

        consumed_box = scrolledtext.ScrolledText(right, width=60, height=12)
        consumed_box.pack(padx=6, pady=6)

        def add_consumed_food():
            sel = flist.curselection()
            if not sel:
                messagebox.showwarning("Select food", "Pick a food from the database.")
                return
            f = self.foods[sel[0]]
            servings = simpledialog.askfloat("Servings", "Number of servings:", initialvalue=1.0)
            if servings is None: return
            entry = {"name": f["name"], "kcal": f["calories"] * servings, "protein": f["protein"]*servings, "carbs": f["carbs"]*servings, "fat": f["fat"]*servings, "ts": time.time(), "date": today_iso()}
            consumed.append(entry)
            consumed_box.insert("end", f"{entry['name']} — {entry['kcal']} kcal\n")
            self.set_status("Added to consumed list.")

        def clear_consumed():
            consumed.clear(); consumed_box.delete("1.0","end"); self.set_status("Cleared consumed list.")

        def show_summary():
            total = sum(e["kcal"] for e in consumed)
            target = target_var.get()
            messagebox.showinfo("Summary", f"Consumed: {total} kcal\nTarget: {target} kcal\nRemaining: {target - total} kcal")
            self.set_status("Summary shown.")

        btnf = tk.Frame(right, bg=PALETTE["bg"])
        btnf.pack(pady=6)
        tk.Button(btnf, text="Add Selected Food", bg=PALETTE["accent"], fg="white", command=add_consumed_food).pack(side="left", padx=6)
        tk.Button(btnf, text="Clear", bg=PALETTE["danger"], fg="white", command=clear_consumed).pack(side="left", padx=6)
        tk.Button(btnf, text="Show Summary", bg=PALETTE["sidebar_btn"], fg="white", command=show_summary).pack(side="left", padx=6)

    # -----------------------
    # Hydration
    # -----------------------
    def show_hydration_tab(self):
        self._clear_content()
        tk.Label(self.content, text="Hydration Tracker", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],16,"bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"], width=320); right.pack(side="right", fill="y")

        tk.Label(left, text="Log water intake (ml)", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        entry = tk.Entry(left); entry.pack(anchor="w", padx=6, pady=4)
        def log_water():
            try:
                ml = int(entry.get())
            except Exception:
                messagebox.showwarning("Invalid", "Enter ml as integer.")
                return
            rec = {"date": today_iso(), "ml": ml, "ts": time.time()}
            self.hydration.insert(0, rec); save_json(FILES["hydration"], self.hydration); entry.delete(0,"end"); self.set_status("Logged water.")
            render_history()
        tk.Button(left, text="Log", bg=PALETTE["accent"], fg="white", command=log_water).pack(anchor="w", padx=6, pady=6)

        hist = scrolledtext.ScrolledText(left, width=80, height=18)
        hist.pack(padx=6, pady=6)

        def render_history():
            hist.delete("1.0","end")
            for h in self.hydration[:100]:
                hist.insert("end", f"{h['date']} — {h['ml']} ml @ {time.strftime('%H:%M:%S', time.localtime(h['ts']))}\n")
            # progress
            goal = 2000
            today_total = sum(h["ml"] for h in self.hydration if h["date"] == today_iso())
            perc = int(min(100, today_total / goal * 100)) if goal else 0
            prog_text = f"Today: {today_total} ml of {goal} ml ({perc}%)"
            progress_label.config(text=prog_text)
        render_history()
        progress_label = tk.Label(right, text="", bg=PALETTE["bg"], fg=PALETTE["muted"])
        progress_label.pack(pady=16)
        tk.Button(right, text="Set daily goal (default 2000 ml)", bg=PALETTE["sidebar_btn"], fg="white", command=lambda: messagebox.showinfo("Info","Daily goal is 2000 ml in this demo.")).pack(pady=4)

    # -----------------------
    # Sleep
    # -----------------------
    def show_sleep_tab(self):
        self._clear_content()
        tk.Label(self.content, text="Sleep Tracker", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],16,"bold")).pack(anchor="w", pady=(4,6))
        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left=tk.Frame(frame,bg=PALETTE["bg"]); left.pack(side="left", fill="both", expand=True, padx=(0,8))
        right=tk.Frame(frame,bg=PALETTE["bg"], width=320); right.pack(side="right", fill="y")
        tk.Label(left, text="Log sleep (ISO format: 2023-07-01 23:30)", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        start_e = tk.Entry(left); start_e.pack(anchor="w", padx=6, pady=4)
        end_e = tk.Entry(left); end_e.pack(anchor="w", padx=6, pady=4)
        def log_sleep():
            s = start_e.get().strip(); e = end_e.get().strip()
            try:
                sd = datetime.datetime.fromisoformat(s); ed = datetime.datetime.fromisoformat(e)
                dur = int((ed - sd).total_seconds() // 60)
            except Exception:
                messagebox.showwarning("Invalid", "Use ISO format: YYYY-MM-DD HH:MM")
                return
            rec = {"date": sd.date().isoformat(), "start": s, "end": e, "duration_minutes": dur, "ts": time.time()}
            self.sleep.insert(0, rec); save_json(FILES["sleep"], self.sleep); self.set_status("Sleep logged."); render_history()
        tk.Button(left, text="Log Sleep", bg=PALETTE["accent"], fg="white", command=log_sleep).pack(padx=6, pady=6)

        history = scrolledtext.ScrolledText(left, width=80, height=18); history.pack(padx=6, pady=6)
        avg_label = tk.Label(right, text="", bg=PALETTE["bg"], fg=PALETTE["muted"])
        avg_label.pack(pady=12)

        def render_history():
            history.delete("1.0","end")
            for s in self.sleep[:50]:
                history.insert("end", f"{s['date']} — {s['duration_minutes']/60:.2f} h ({s['start']} to {s['end']})\n")
            last = self.sleep[:7]
            if last:
                avg = sum(s['duration_minutes'] for s in last)/len(last)/60
                avg_label.config(text=f"Avg (last {len(last)}): {avg:.2f} hours")
            else:
                avg_label.config(text="No sleep records yet.")
        render_history()

    # -----------------------
    # Yoga / Meditation Timer
    # -----------------------
    def show_timer_tab(self):
        self._clear_content()
        tk.Label(self.content, text="Yoga & Meditation Timer", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],16,"bold")).pack(anchor="w", pady=(4,6))
        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        tk.Label(frame, text="Choose preset or enter custom minutes", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        presets_frame = tk.Frame(frame, bg=PALETTE["bg"]); presets_frame.pack(pady=6)
        preset_minutes = [5, 10, 15, 20, 30]
        for m in preset_minutes:
            tk.Button(presets_frame, text=f"{m} min", bg=PALETTE["accent"], fg="white", command=lambda mm=m: self._start_timer(mm*60)).pack(side="left", padx=6)
        custom_var = tk.IntVar(value=10)
        tk.Entry(frame, textvariable=custom_var, width=6).pack(anchor="w", padx=6)
        tk.Button(frame, text="Start Custom", bg=PALETTE["sidebar_btn"], fg="white", command=lambda: self._start_timer(custom_var.get()*60)).pack(pady=6)

        # display
        self.timer_label = tk.Label(frame, text="00:00", font=(PALETTE["font"][0], 36, "bold"), bg=PALETTE["panel"], width=8)
        self.timer_label.pack(pady=12)

        ctl = tk.Frame(frame, bg=PALETTE["bg"]); ctl.pack()
        tk.Button(ctl, text="Pause", bg="#e6a700", fg="white", command=self._pause_timer).pack(side="left", padx=6)
        tk.Button(ctl, text="Resume", bg=PALETTE["accent"], fg="white", command=self._resume_timer).pack(side="left", padx=6)
        tk.Button(ctl, text="Reset", bg=PALETTE["danger"], fg="white", command=self._reset_timer).pack(side="left", padx=6)

    def _start_timer(self, seconds):
        self._reset_timer()
        try:
            seconds = int(seconds)
        except Exception:
            messagebox.showwarning("Invalid", "Seconds must be integer")
            return
        if seconds <= 0:
            messagebox.showwarning("Invalid", "Choose >0 seconds")
            return
        self.timer_remaining = seconds
        self.timer_running = True
        self._tick_timer()
        self.set_status("Timer started.")

    def _tick_timer(self):
        if not self.timer_running:
            return
        mins = self.timer_remaining // 60
        secs = self.timer_remaining % 60
        self.timer_label.config(text=f"{mins:02d}:{secs:02d}")
        if self.timer_remaining <= 0:
            self.timer_running = False
            messagebox.showinfo("Timer", "Time's up!")
            self.set_status("Timer finished.")
            return
        self.timer_remaining -= 1
        self.timer_after_id = self.root.after(1000, self._tick_timer)

    def _pause_timer(self):
        if not self.timer_running: return
        self.timer_running = False
        if self.timer_after_id:
            self.root.after_cancel(self.timer_after_id)
            self.timer_after_id = None
        self.set_status("Timer paused.")

    def _resume_timer(self):
        if self.timer_running or self.timer_remaining <= 0: return
        self.timer_running = True
        self._tick_timer()
        self.set_status("Timer resumed.")

    def _reset_timer(self):
        self.timer_running = False
        if self.timer_after_id:
            self.root.after_cancel(self.timer_after_id)
            self.timer_after_id = None
        self.timer_remaining = 0
        self.timer_label.config(text="00:00")
        self.set_status("Timer reset.")

    # -----------------------
    # BMI & Stats
    # -----------------------
    def show_bmi_tab(self):
        self._clear_content()
        tk.Label(self.content, text="BMI & Health Stats", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],16,"bold")).pack(anchor="w", pady=(4,6))
        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"], width=320); right.pack(side="right", fill="y")

        tk.Label(left, text="Enter measurements", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        w_var = tk.DoubleVar(value=70.0)
        h_var = tk.DoubleVar(value=170.0)
        tk.Label(left, text="Weight (kg):", bg=PALETTE["bg"]).pack(anchor="w", padx=6)
        tk.Entry(left, textvariable=w_var).pack(anchor="w", padx=6)
        tk.Label(left, text="Height (cm):", bg=PALETTE["bg"]).pack(anchor="w", padx=6)
        tk.Entry(left, textvariable=h_var).pack(anchor="w", padx=6)

        result_label = tk.Label(left, text="BMI: —", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],12,"bold"))
        result_label.pack(pady=8)

        def calc_save():
            w = w_var.get(); hcm = h_var.get()
            if hcm <= 0:
                messagebox.showwarning("Invalid", "Height must be > 0")
                return
            bmi_val = w / ((hcm/100.0)**2)
            result_label.config(text=f"BMI: {bmi_val:.2f}")
            rec = {"date": today_iso(), "weight_kg": w, "height_cm": hcm, "bmi": round(bmi_val,2)}
            self.bmi.insert(0, rec); save_json(FILES["bmi"], self.bmi); self.set_status("BMI recorded.")
            self.show_bmi_tab()

        tk.Button(left, text="Calculate & Save BMI", bg=PALETTE["accent"], fg="white", command=calc_save).pack(pady=6)

        # right: history
        tk.Label(right, text="BMI History", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w", padx=6)
        bh = scrolledtext.ScrolledText(right, width=40, height=16); bh.pack(padx=6, pady=6)
        bh.delete("1.0","end")
        for r in self.bmi[:50]:
            bh.insert("end", f"{r['date']}: {r['weight_kg']}kg, {r['height_cm']}cm => BMI {r['bmi']}\n")

    # -----------------------
    # GOALS
    # -----------------------
    def show_goals_tab(self):
        self._clear_content()
        tk.Label(self.content, text="Goal Board", bg=PALETTE["bg"], fg=PALETTE["accent_dark"], font=(PALETTE["font"][0],16,"bold")).pack(anchor="w", pady=(4,6))
        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        listbox = tk.Listbox(frame, width=110, height=18); listbox.pack(padx=6, pady=6)
        def refresh():
            listbox.delete(0, "end")
            for g in self.goals:
                listbox.insert("end", f"[{g.get('status')}] {g.get('type')} -> {g.get('target')} (current: {g.get('current','—')})")
        refresh()

        def add_goal():
            gtype = simpledialog.askstring("Type", "Type (weight/strength/endurance):")
            if not gtype: return
            target = simpledialog.askstring("Target", "Target (e.g., 70kg or run 5km):")
            if not target: return
            rec = {"type": gtype, "target": target, "current": "", "status": "planned", "notes": "", "created": today_iso()}
            self.goals.insert(0, rec); save_json(FILES["goals"], self.goals); refresh(); self.set_status("Goal added.")

        def edit_goal():
            sel = listbox.curselection()
            if not sel: return
            i = sel[0]; g = self.goals[i]
            current = simpledialog.askstring("Current", "Current value:", initialvalue=g.get("current",""))
            status = simpledialog.askstring("Status", "planned/ongoing/done", initialvalue=g.get("status","planned"))
            notes = simpledialog.askstring("Notes", "Notes:", initialvalue=g.get("notes",""))
            g.update({"current": current or g.get("current",""), "status": status or g.get("status",""), "notes": notes or g.get("notes","")})
            save_json(FILES["goals"], self.goals); refresh(); self.set_status("Goal updated.")

        def remove_goal():
            sel = listbox.curselection()
            if not sel: return
            if messagebox.askyesno("Confirm", "Remove selected goal?"):
                self.goals.pop(sel[0]); save_json(FILES["goals"], self.goals); refresh(); self.set_status("Removed.")

        def motivate():
            quotes = [
                "Progress > Perfection.",
                "Do something today that your future self will thank you for.",
                "Small steps every day.",
                "Consistency builds habit.",
                "Rest when needed; keep moving forward."
            ]
            messagebox.showinfo("Motivation", quotes[floor(time.time()) % len(quotes)])

        btnf = tk.Frame(frame, bg=PALETTE["bg"]); btnf.pack(pady=6)
        tk.Button(btnf, text="Add Goal", bg=PALETTE["accent"], fg="white", command=add_goal).pack(side="left", padx=6)
        tk.Button(btnf, text="Edit Goal", bg=PALETTE["sidebar_btn"], fg="white", command=edit_goal).pack(side="left", padx=6)
        tk.Button(btnf, text="Remove Goal", bg=PALETTE["danger"], fg="white", command=remove_goal).pack(side="left", padx=6)
        tk.Button(btnf, text="Motivate Me", bg="#6A994E", fg="white", command=motivate).pack(side="left", padx=6)

    # -----------------------
    # Helpers
    # -----------------------
    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _refresh_dashboard(self):
        # update files existence if needed
        self.save_all()

    # -----------------------
    # run
    # -----------------------
def main():
    root = tk.Tk()
    app = HealthPlannerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
