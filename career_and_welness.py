#!/usr/bin/env python3
"""
Career & Skill Builder (Mini-Suite)
- Single-file Tkinter app (standard library only).
- Saves data to ~/.career_builder/*.json
- Purple themed UI.
- Tabs/Tools:
  1) Resume Builder (templates)
  2) Cover Letter Generator (with history)
  3) Skill Tracker (checklist + progress bar)
  4) Mock Interview Q&A (save answers/history)
  5) Career Goal Planner (short/long-term)
  6) Job Application Tracker
  7) Daily Learning Challenge (random tasks + history)

No external libraries. Pure Tkinter and stdlib.
"""

import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox, scrolledtext
import json, os, datetime, random, time

# -----------------------
# Config / Storage
# -----------------------
APP_DIR = os.path.join(os.path.expanduser("~"), ".career_builder")
os.makedirs(APP_DIR, exist_ok=True)

FILES = {
    "resume": os.path.join(APP_DIR, "resume.json"),
    "letters": os.path.join(APP_DIR, "letters.json"),
    "skills": os.path.join(APP_DIR, "skills.json"),
    "interview": os.path.join(APP_DIR, "interview.json"),
    "goals": os.path.join(APP_DIR, "goals.json"),
    "jobs": os.path.join(APP_DIR, "jobs.json"),
    "challenges": os.path.join(APP_DIR, "challenges.json"),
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
# Theme (Purple)
# -----------------------
PALETTE = {
    "bg": "#f3e5f5",           # lavender
    "panel": "#ffffff",
    "sidebar": "#3b0066",      # deep purple
    "sidebar_btn": "#5c0aa3",  # rich purple
    "accent": "#6a0dad",       # royal purple
    "accent_dark": "#4b0b7a",  # darker purple
    "muted": "#6b5e7a",
    "danger": "#b35f89",
    "font": ("Segoe UI", 10)
}

# -----------------------
# App
# -----------------------
class CareerSkillBuilderApp:
    def __init__(self, root):
        self.root = root
        root.title("Career & Skill Builder")
        root.geometry("1200x780")
        root.configure(bg=PALETTE["bg"])
        root.option_add("*Font", PALETTE["font"])

        # Load persisted data
        self.resume_profiles = load_json(FILES["resume"], [])      # [{name,email,phone,summary,education,experience,skills,projects}]
        self.cover_letters = load_json(FILES["letters"], [])       # [{title,company,job_title,body,date}]
        self.skills = load_json(FILES["skills"], [])               # [{name,category,done}]
        self.interview = load_json(FILES["interview"], [])         # [{question,answer,date}]
        self.goals = load_json(FILES["goals"], [])                 # [{title,type,due,done,notes}]
        self.jobs = load_json(FILES["jobs"], [])                   # [{role,company,status,applied,notes,link}]
        self.challenges = load_json(FILES["challenges"], [])       # [{date,task,done}]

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
            text="CAREER &\nSKILL BUILDER",
            bg=PALETTE["sidebar"],
            fg="white",
            font=(PALETTE["font"][0], 14, "bold"),
            justify="left"
        )
        logo.pack(pady=18, anchor="w", padx=14)

        buttons = [
            ("Dashboard", self.show_dashboard),
            ("Resume Builder", self.show_resume_builder),
            ("Cover Letter", self.show_cover_letter),
            ("Skill Tracker", self.show_skill_tracker),
            ("Mock Interview", self.show_mock_interview),
            ("Goal Planner", self.show_goal_planner),
            ("Job Applications", self.show_job_tracker),
            ("Daily Challenge", self.show_daily_challenge),
            ("Export Data", self.export_data),
            ("Import Data", self.import_data),
           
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
        ok &= save_json(FILES["resume"], self.resume_profiles)
        ok &= save_json(FILES["letters"], self.cover_letters)
        ok &= save_json(FILES["skills"], self.skills)
        ok &= save_json(FILES["interview"], self.interview)
        ok &= save_json(FILES["goals"], self.goals)
        ok &= save_json(FILES["jobs"], self.jobs)
        ok &= save_json(FILES["challenges"], self.challenges)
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
            self.resume_profiles = []
            self.cover_letters = []
            self.skills = []
            self.interview = []
            self.goals = []
            self.jobs = []
            self.challenges = []
            self.set_status("Cleared all data.")
            self.show_dashboard()

    def export_data(self):
        p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON","*.json")])
        if not p: return
        data = {
            "resume": self.resume_profiles,
            "letters": self.cover_letters,
            "skills": self.skills,
            "interview": self.interview,
            "goals": self.goals,
            "jobs": self.jobs,
            "challenges": self.challenges,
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
            self.resume_profiles = data.get("resume", self.resume_profiles)
            self.cover_letters = data.get("letters", self.cover_letters)
            self.skills = data.get("skills", self.skills)
            self.interview = data.get("interview", self.interview)
            self.goals = data.get("goals", self.goals)
            self.jobs = data.get("jobs", self.jobs)
            self.challenges = data.get("challenges", self.challenges)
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
        tk.Label(self.content, text="Career Dashboard", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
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

        c1 = card(cards, "Resume Profiles", str(len(self.resume_profiles)), "Saved templates")
        c2 = card(cards, "Cover Letters", str(len(self.cover_letters)), "Drafts created")
        c3 = card(cards, "Tracked Skills", str(len(self.skills)), "Checklist items")
        c4 = card(cards, "Job Applications", str(len(self.jobs)), "Tracked roles")
        for c in (c1, c2, c3, c4):
            c.pack(side="left", padx=8, pady=6, ipadx=10, ipady=6)

        # Progress from skills
        progress = 0
        if self.skills:
            done = sum(1 for s in self.skills if s.get("done"))
            progress = int(100 * done / len(self.skills))

        prog_frame = tk.Frame(self.content, bg=PALETTE["bg"])
        prog_frame.pack(fill="x", pady=(10,6))
        tk.Label(prog_frame, text="Overall Skill Progress", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 12, "bold")).pack(anchor="w")
        pbar = ttk.Progressbar(prog_frame, orient="horizontal", length=400, mode="determinate")
        pbar["value"] = progress
        pbar.pack(anchor="w", padx=6, pady=6)
        tk.Label(prog_frame, text=f"{progress}%", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w", padx=6)

        # Recent items
        mid = tk.Frame(self.content, bg=PALETTE["bg"])
        mid.pack(fill="both", expand=True, pady=10)
        left = tk.Frame(mid, bg=PALETTE["bg"])
        left.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(mid, bg=PALETTE["bg"], width=360)
        right.pack(side="right", fill="y")

        tk.Label(left, text="Recent Interview Answers", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 12, "bold")).pack(anchor="w")
        wbox = scrolledtext.ScrolledText(left, width=80, height=10); wbox.pack(padx=6, pady=6)
        recent = []
        for item in self.interview[:6]:
            recent.append(f"{item.get('date')} — Q: {item.get('question')}\nA: {item.get('answer')[:120]}{'...' if len(item.get('answer',''))>120 else ''}")
        wbox.insert("end", "\n\n".join(recent) if recent else "No interview answers yet. Use Mock Interview tab.")

        tk.Label(right, text="Upcoming Goals", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 12, "bold")).pack(anchor="w")
        gbox = scrolledtext.ScrolledText(right, width=44, height=12); gbox.pack(padx=6, pady=6)
        due_sorted = sorted(self.goals, key=lambda g: g.get("due","9999-12-31"))[:8]
        if due_sorted:
            for g in due_sorted:
                gbox.insert("end", f"{'✓' if g.get('done') else '○'} {g.get('title')} — {g.get('due','—')} ({g.get('type','')})\n")
        else:
            gbox.insert("end", "No goals. Add some in Goal Planner.")

    # -----------------------
    # RESUME BUILDER
    # -----------------------
    def show_resume_builder(self):
        self._clear_content()
        tk.Label(self.content, text="Resume Builder (Templates)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        mid = tk.Frame(frame, bg=PALETTE["bg"]); mid.pack(side="left", fill="both", expand=True, padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"], width=360); right.pack(side="right", fill="y")

        # Profiles list (history)
        tk.Label(left, text="Profiles", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        plist = tk.Listbox(left, width=30, height=18); plist.pack(padx=6, pady=6)
        for p in self.resume_profiles:
            plist.insert("end", f"{p.get('name','Unnamed')} ({p.get('email','')})")

        def add_profile():
            name = simpledialog.askstring("Name", "Full name:")
            if not name: return
            email = simpledialog.askstring("Email", "Email:")
            phone = simpledialog.askstring("Phone", "Phone:")
            prof = {
                "name": name or "",
                "email": email or "",
                "phone": phone or "",
                "summary": "",
                "education": "",
                "experience": "",
                "skills": "",
                "projects": "",
                "created": today_iso()
            }
            self.resume_profiles.insert(0, prof)
            plist.insert(0, f"{prof['name']} ({prof['email']})")
            save_json(FILES["resume"], self.resume_profiles)
            self.set_status("Profile added.")

        def delete_profile():
            sel = plist.curselection()
            if not sel: return
            if messagebox.askyesno("Delete", "Delete selected profile?"):
                self.resume_profiles.pop(sel[0]); plist.delete(sel[0]); save_json(FILES["resume"], self.resume_profiles)
                clear_form()
                self.set_status("Profile deleted.")

        tk.Button(left, text="Add Profile", bg=PALETTE["accent"], fg="white", command=add_profile).pack(fill="x", padx=6)
        tk.Button(left, text="Delete Profile", bg=PALETTE["danger"], fg="white", command=delete_profile).pack(fill="x", padx=6, pady=6)

        # Form in middle
        form = tk.Frame(mid, bg=PALETTE["bg"]); form.pack(fill="both", expand=True)
        def lbl(t): return tk.Label(form, text=t, bg=PALETTE["bg"], fg=PALETTE["muted"])

        lbl("Name").grid(row=0, column=0, sticky="w"); name_e = tk.Entry(form, width=40); name_e.grid(row=0, column=1, sticky="w", padx=6, pady=2)
        lbl("Email").grid(row=1, column=0, sticky="w"); email_e = tk.Entry(form, width=40); email_e.grid(row=1, column=1, sticky="w", padx=6, pady=2)
        lbl("Phone").grid(row=2, column=0, sticky="w"); phone_e = tk.Entry(form, width=40); phone_e.grid(row=2, column=1, sticky="w", padx=6, pady=2)
        lbl("Summary").grid(row=3, column=0, sticky="nw"); summary_t = scrolledtext.ScrolledText(form, width=60, height=4); summary_t.grid(row=3, column=1, sticky="w", padx=6, pady=2)
        lbl("Education").grid(row=4, column=0, sticky="nw"); edu_t = scrolledtext.ScrolledText(form, width=60, height=4); edu_t.grid(row=4, column=1, sticky="w", padx=6, pady=2)
        lbl("Experience").grid(row=5, column=0, sticky="nw"); exp_t = scrolledtext.ScrolledText(form, width=60, height=6); exp_t.grid(row=5, column=1, sticky="w", padx=6, pady=2)
        lbl("Skills").grid(row=6, column=0, sticky="nw"); sk_t = scrolledtext.ScrolledText(form, width=60, height=4); sk_t.grid(row=6, column=1, sticky="w", padx=6, pady=2)
        lbl("Projects").grid(row=7, column=0, sticky="nw"); pr_t = scrolledtext.ScrolledText(form, width=60, height=4); pr_t.grid(row=7, column=1, sticky="w", padx=6, pady=2)

        def fill_form(p):
            name_e.delete(0,"end"); name_e.insert(0, p.get("name",""))
            email_e.delete(0,"end"); email_e.insert(0, p.get("email",""))
            phone_e.delete(0,"end"); phone_e.insert(0, p.get("phone",""))
            summary_t.delete("1.0","end"); summary_t.insert("end", p.get("summary",""))
            edu_t.delete("1.0","end"); edu_t.insert("end", p.get("education",""))
            exp_t.delete("1.0","end"); exp_t.insert("end", p.get("experience",""))
            sk_t.delete("1.0","end"); sk_t.insert("end", p.get("skills",""))
            pr_t.delete("1.0","end"); pr_t.insert("end", p.get("projects",""))

        def clear_form():
            fill_form({"name":"","email":"","phone":"","summary":"","education":"","experience":"","skills":"","projects":""})

        def on_select_profile(evt):
            sel = plist.curselection()
            if not sel: return
            p = self.resume_profiles[sel[0]]
            fill_form(p)
        plist.bind("<<ListboxSelect>>", on_select_profile)

        def save_profile_changes():
            sel = plist.curselection()
            if not sel:
                messagebox.showwarning("Select", "Select a profile first.")
                return
            i = sel[0]
            p = self.resume_profiles[i]
            p["name"] = name_e.get().strip()
            p["email"] = email_e.get().strip()
            p["phone"] = phone_e.get().strip()
            p["summary"] = summary_t.get("1.0","end").strip()
            p["education"] = edu_t.get("1.0","end").strip()
            p["experience"] = exp_t.get("1.0","end").strip()
            p["skills"] = sk_t.get("1.0","end").strip()
            p["projects"] = pr_t.get("1.0","end").strip()
            self.resume_profiles[i] = p
            save_json(FILES["resume"], self.resume_profiles)
            plist.delete(i); plist.insert(i, f"{p.get('name','')} ({p.get('email','')})")
            self.set_status("Profile updated.")

        tk.Button(mid, text="Save Changes", bg=PALETTE["accent"], fg="white", command=save_profile_changes).pack(anchor="w", pady=6)

        # Right: template preview/export
        tk.Label(right, text="Template Preview", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w", padx=6, pady=(0,6))
        template_var = tk.StringVar(value="Compact")
        tm = tk.OptionMenu(right, template_var, "Compact", "Detailed", "Sidebar")
        tm.pack(anchor="w", padx=6, pady=4)
        preview = scrolledtext.ScrolledText(right, width=44, height=22)
        preview.pack(padx=6, pady=6)

        def render_template():
            sel = plist.curselection()
            if not sel:
                preview.delete("1.0","end"); preview.insert("end", "Select a profile to preview.")
                return
            p = self.resume_profiles[sel[0]]
            tpl = template_var.get()
            if tpl == "Compact":
                text = (
                    f"{p.get('name')}\n{p.get('email')} | {p.get('phone')}\n\n"
                    f"SUMMARY\n{p.get('summary')}\n\n"
                    f"EXPERIENCE\n{p.get('experience')}\n\n"
                    f"EDUCATION\n{p.get('education')}\n\n"
                    f"SKILLS\n{p.get('skills')}\n"
                )
            elif tpl == "Detailed":
                text = (
                    f"{p.get('name')}\n{p.get('email')} | {p.get('phone')}\n\n"
                    f"Professional Summary:\n{p.get('summary')}\n\n"
                    f"Projects:\n{p.get('projects')}\n\n"
                    f"Experience:\n{p.get('experience')}\n\n"
                    f"Education:\n{p.get('education')}\n\n"
                    f"Skills:\n{p.get('skills')}\n"
                )
            else:  # Sidebar
                text = (
                    f"{p.get('name')}\n\nCONTACT\n{p.get('email')}\n{p.get('phone')}\n\n"
                    f"SUMMARY\n{p.get('summary')}\n\n"
                    f"SKILLS\n{p.get('skills')}\n\n"
                    f"EXPERIENCE\n{p.get('experience')}\n\n"
                    f"EDUCATION\n{p.get('education')}\n\n"
                    f"PROJECTS\n{p.get('projects')}\n"
                )
            preview.delete("1.0","end"); preview.insert("end", text)

        tk.Button(right, text="Refresh Preview", bg=PALETTE["sidebar_btn"], fg="white", command=render_template).pack(anchor="w", padx=6)
        def export_resume():
            render_template()
            p = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text","*.txt")])
            if not p: return
            try:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(preview.get("1.0","end"))
                self.set_status("Resume exported.")
            except Exception as e:
                messagebox.showerror("Export error", str(e))
        tk.Button(right, text="Export as .txt", bg=PALETTE["accent"], fg="white", command=export_resume).pack(anchor="w", padx=6, pady=6)

    # -----------------------
    # COVER LETTER GENERATOR
    # -----------------------
    def show_cover_letter(self):
        self._clear_content()
        tk.Label(self.content, text="Cover Letter Generator", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Letters (History)", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        llist = tk.Listbox(left, width=34, height=18); llist.pack(padx=6, pady=6)
        for l in self.cover_letters:
            llist.insert("end", f"{l.get('date')} — {l.get('job_title','')} at {l.get('company','')}")

        def delete_letter():
            sel = llist.curselection()
            if not sel: return
            if messagebox.askyesno("Delete", "Delete selected letter?"):
                self.cover_letters.pop(sel[0]); llist.delete(sel[0]); save_json(FILES["letters"], self.cover_letters)
                preview.delete("1.0","end")
                self.set_status("Letter deleted.")
        tk.Button(left, text="Delete Letter", bg=PALETTE["danger"], fg="white", command=delete_letter).pack(fill="x", padx=6)

        # Generator on right
        form = tk.Frame(right, bg=PALETTE["bg"]); form.pack(anchor="w")
        def lbl(t): return tk.Label(form, text=t, bg=PALETTE["bg"], fg=PALETTE["muted"])
        lbl("Your Name").grid(row=0, column=0, sticky="w"); name_e = tk.Entry(form, width=40); name_e.grid(row=0, column=1, sticky="w", padx=6, pady=2)
        lbl("Job Title").grid(row=1, column=0, sticky="w"); job_e = tk.Entry(form, width=40); job_e.grid(row=1, column=1, sticky="w", padx=6, pady=2)
        lbl("Company").grid(row=2, column=0, sticky="w"); comp_e = tk.Entry(form, width=40); comp_e.grid(row=2, column=1, sticky="w", padx=6, pady=2)
        lbl("Key Skills (comma)").grid(row=3, column=0, sticky="w"); skills_e = tk.Entry(form, width=40); skills_e.grid(row=3, column=1, sticky="w", padx=6, pady=2)
        lbl("Highlights (comma)").grid(row=4, column=0, sticky="w"); hi_e = tk.Entry(form, width=40); hi_e.grid(row=4, column=1, sticky="w", padx=6, pady=2)

        preview = scrolledtext.ScrolledText(right, width=90, height=20); preview.pack(padx=6, pady=8)

        def generate_letter():
            name = name_e.get().strip() or "Your Name"
            job = job_e.get().strip() or "Job Title"
            comp = comp_e.get().strip() or "Company"
            skills = [s.strip() for s in skills_e.get().split(",") if s.strip()]
            highlights = [h.strip() for h in hi_e.get().split(",") if h.strip()]

            skills_line = ", ".join(skills) if skills else "relevant skills"
            highlights_line = "; ".join(highlights) if highlights else "key achievements"

            body = (
                f"{today_iso()}\n\n"
                f"Dear Hiring Manager at {comp},\n\n"
                f"I am excited to apply for the {job} role at {comp}. With a strong background in {skills_line}, "
                f"I bring a track record of {highlights_line}. I am confident I can contribute to your team’s goals.\n\n"
                f"In my previous roles, I collaborated across teams, communicated clearly with stakeholders, and delivered on deadlines. "
                f"I would welcome the opportunity to discuss how my background aligns with {comp}'s needs.\n\n"
                f"Thank you for your time and consideration.\n\n"
                f"Sincerely,\n{name}\n"
            )
            preview.delete("1.0","end"); preview.insert("end", body)

        def save_letter():
            if not preview.get("1.0","end").strip():
                messagebox.showwarning("Empty", "Generate or write a letter first.")
                return
            rec = {
                "title": f"{job_e.get().strip()} at {comp_e.get().strip()}",
                "company": comp_e.get().strip(),
                "job_title": job_e.get().strip(),
                "body": preview.get("1.0","end"),
                "date": today_iso()
            }
            self.cover_letters.insert(0, rec); save_json(FILES["letters"], self.cover_letters)
            llist.insert(0, f"{rec['date']} — {rec['job_title']} at {rec['company']}")
            self.set_status("Letter saved.")

        def export_letter():
            if not preview.get("1.0","end").strip():
                messagebox.showwarning("Empty", "Nothing to export.")
                return
            p = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text","*.txt")])
            if not p: return
            try:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(preview.get("1.0","end"))
                self.set_status("Letter exported.")
            except Exception as e:
                messagebox.showerror("Export error", str(e))

        btnf = tk.Frame(right, bg=PALETTE["bg"]); btnf.pack(anchor="w")
        tk.Button(btnf, text="Generate", bg=PALETTE["sidebar_btn"], fg="white", command=generate_letter).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Save", bg=PALETTE["accent"], fg="white", command=save_letter).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Export .txt", bg=PALETTE["accent"], fg="white", command=export_letter).pack(side="left", padx=6, pady=4)

        def on_select_letter(evt):
            sel = llist.curselection()
            if not sel: return
            l = self.cover_letters[sel[0]]
            preview.delete("1.0","end"); preview.insert("end", l.get("body",""))
        llist.bind("<<ListboxSelect>>", on_select_letter)

    # -----------------------
    # SKILL TRACKER
    # -----------------------
    def show_skill_tracker(self):
        self._clear_content()
        tk.Label(self.content, text="Skill Tracker (Checklist + Progress)", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Skills", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        slist = tk.Listbox(left, width=34, height=18); slist.pack(padx=6, pady=6)
        for s in self.skills:
            slist.insert("end", f"{'✓' if s.get('done') else '○'} {s.get('name')} [{s.get('category','General')}]")

        def add_skill():
            name = simpledialog.askstring("Skill", "Skill name:")
            if not name: return
            cat = simpledialog.askstring("Category", "e.g., Programming, Soft, Tools:", initialvalue="General") or "General"
            rec = {"name": name, "category": cat, "done": False}
            self.skills.insert(0, rec)
            slist.insert(0, f"○ {name} [{cat}]")
            save_json(FILES["skills"], self.skills)
            update_progress()
            self.set_status("Skill added.")

        def toggle_skill():
            sel = slist.curselection()
            if not sel: return
            i = sel[0]
            self.skills[i]["done"] = not self.skills[i].get("done", False)
            save_json(FILES["skills"], self.skills)
            s = self.skills[i]
            slist.delete(i)
            slist.insert(i, f"{'✓' if s.get('done') else '○'} {s.get('name')} [{s.get('category','General')}]")
            update_progress()

        def delete_skill():
            sel = slist.curselection()
            if not sel: return
            self.skills.pop(sel[0]); slist.delete(sel[0]); save_json(FILES["skills"], self.skills)
            update_progress()
            self.set_status("Skill removed.")

        tk.Button(left, text="Add Skill", bg=PALETTE["accent"], fg="white", command=add_skill).pack(fill="x", padx=6)
        tk.Button(left, text="Toggle Done", bg=PALETTE["sidebar_btn"], fg="white", command=toggle_skill).pack(fill="x", padx=6, pady=6)
        tk.Button(left, text="Delete Skill", bg=PALETTE["danger"], fg="white", command=delete_skill).pack(fill="x", padx=6)

        # Right: details + progress
        tk.Label(right, text="Details & Progress", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        detail = scrolledtext.ScrolledText(right, width=90, height=16); detail.pack(padx=6, pady=6)

        pbar = ttk.Progressbar(right, orient="horizontal", length=500, mode="determinate")
        pbar.pack(anchor="w", padx=6, pady=(2,6))
        plabel = tk.Label(right, text="0%", bg=PALETTE["bg"], fg=PALETTE["muted"])
        plabel.pack(anchor="w", padx=6)

        def render_detail(index):
            detail.delete("1.0","end")
            if index is None:
                detail.insert("end", "Select a skill to view details.\nTip: Add categories to group skills.")
                return
            s = self.skills[index]
            detail.insert("end", f"Skill: {s.get('name')}\nCategory: {s.get('category','General')}\nStatus: {'Completed' if s.get('done') else 'In progress'}\n")

        def on_select_skill(evt):
            sel = slist.curselection()
            render_detail(sel[0] if sel else None)
        slist.bind("<<ListboxSelect>>", on_select_skill)

        def update_progress():
            if not self.skills:
                pbar["value"] = 0; plabel.config(text="0%"); return
            done = sum(1 for s in self.skills if s.get("done"))
            percent = int(100 * done / len(self.skills))
            pbar["value"] = percent
            plabel.config(text=f"{percent}%")

        update_progress()
        if self.skills: render_detail(0)

    # -----------------------
    # MOCK INTERVIEW
    # -----------------------
    def show_mock_interview(self):
        self._clear_content()
        tk.Label(self.content, text="Mock Interview Q&A", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        # History of Q&A
        tk.Label(left, text="Answers (History)", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        hlist = tk.Listbox(left, width=36, height=18); hlist.pack(padx=6, pady=6)
        for item in self.interview:
            hlist.insert("end", f"{item.get('date')} — {item.get('question')[:28]}")

        def delete_answer():
            sel = hlist.curselection()
            if not sel: return
            self.interview.pop(sel[0]); hlist.delete(sel[0]); save_json(FILES["interview"], self.interview)
            self.set_status("Answer removed.")
        tk.Button(left, text="Delete", bg=PALETTE["danger"], fg="white", command=delete_answer).pack(fill="x", padx=6)

        # Right: Question, answer field, generate
        question_bank = self._default_questions()
        q_var = tk.StringVar(value=random.choice(question_bank))

        qframe = tk.Frame(right, bg=PALETTE["bg"]); qframe.pack(fill="x")
        tk.Label(qframe, text="Question:", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        qlabel = tk.Label(qframe, textvariable=q_var, bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                          font=(PALETTE["font"][0], 12, "bold"), wraplength=800, justify="left")
        qlabel.pack(anchor="w", padx=6, pady=(0,6))

        answer_box = scrolledtext.ScrolledText(right, width=90, height=14); answer_box.pack(padx=6, pady=6)

        def next_question():
            q_var.set(random.choice(question_bank))
            answer_box.delete("1.0","end")

        def save_answer():
            ans = answer_box.get("1.0","end").strip()
            if not ans:
                messagebox.showwarning("Empty", "Write your answer first.")
                return
            rec = {"question": q_var.get(), "answer": ans, "date": today_iso()}
            self.interview.insert(0, rec); save_json(FILES["interview"], self.interview)
            hlist.insert(0, f"{rec['date']} — {rec['question'][:28]}")
            self.set_status("Answer saved.")

        btnf = tk.Frame(right, bg=PALETTE["bg"]); btnf.pack(anchor="w")
        tk.Button(btnf, text="Next Question", bg=PALETTE["sidebar_btn"], fg="white", command=next_question).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Save Answer", bg=PALETTE["accent"], fg="white", command=save_answer).pack(side="left", padx=6, pady=4)

        def on_select_history(evt):
            sel = hlist.curselection()
            if not sel: return
            item = self.interview[sel[0]]
            q_var.set(item.get("question",""))
            answer_box.delete("1.0","end"); answer_box.insert("end", item.get("answer",""))
        hlist.bind("<<ListboxSelect>>", on_select_history)

    def _default_questions(self):
        return [
            "Tell me about yourself.",
            "What are your strengths and weaknesses?",
            "Describe a challenging project and how you handled it.",
            "Why do you want to work at our company?",
            "How do you prioritize tasks when under tight deadlines?",
            "Explain a time you showed leadership.",
            "How do you handle conflict in a team?",
            "Describe your experience with Python.",
            "What is OOP and why is it useful?",
            "How do you keep your skills up to date?",
            "What are your career goals for the next 2–3 years?",
            "Tell me about a time you failed and what you learned.",
        ]

    # -----------------------
    # GOAL PLANNER
    # -----------------------
    def show_goal_planner(self):
        self._clear_content()
        tk.Label(self.content, text="Career Goal Planner", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Goals", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        glist = tk.Listbox(left, width=40, height=18); glist.pack(padx=6, pady=6)
        for g in self.goals:
            glist.insert("end", f"{'✓' if g.get('done') else '○'} {g.get('title')} — {g.get('type','')}, due {g.get('due','—')}")

        def add_goal():
            title = simpledialog.askstring("Goal", "Goal title:")
            if not title: return
            gtype = simpledialog.askstring("Type", "Short-term or Long-term?", initialvalue="Short-term") or "Short-term"
            due = simpledialog.askstring("Due date", "YYYY-MM-DD (optional):", initialvalue="")
            notes = simpledialog.askstring("Notes", "Notes (optional):", initialvalue="")
            rec = {"title": title, "type": gtype, "due": due or "", "done": False, "notes": notes or "", "created": today_iso()}
            self.goals.insert(0, rec); glist.insert(0, f"○ {title} — {gtype}, due {due or '—'}"); save_json(FILES["goals"], self.goals)
            self.set_status("Goal added.")

        def toggle_goal():
            sel = glist.curselection()
            if not sel: return
            i = sel[0]
            self.goals[i]["done"] = not self.goals[i].get("done", False)
            save_json(FILES["goals"], self.goals)
            g = self.goals[i]
            glist.delete(i); glist.insert(i, f"{'✓' if g.get('done') else '○'} {g.get('title')} — {g.get('type','')}, due {g.get('due','—')}")
            render_detail(i)

        def delete_goal():
            sel = glist.curselection()
            if not sel: return
            self.goals.pop(sel[0]); glist.delete(sel[0]); save_json(FILES["goals"], self.goals)
            render_detail(None)
            self.set_status("Goal removed.")

        tk.Button(left, text="Add Goal", bg=PALETTE["accent"], fg="white", command=add_goal).pack(fill="x", padx=6)
        tk.Button(left, text="Toggle Done", bg=PALETTE["sidebar_btn"], fg="white", command=toggle_goal).pack(fill="x", padx=6, pady=6)
        tk.Button(left, text="Delete Goal", bg=PALETTE["danger"], fg="white", command=delete_goal).pack(fill="x", padx=6)

        tk.Label(right, text="Goal Details", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        detail = scrolledtext.ScrolledText(right, width=90, height=18); detail.pack(padx=6, pady=6)

        def render_detail(index):
            detail.delete("1.0","end")
            if index is None: return
            g = self.goals[index]
            detail.insert("end", f"Title: {g.get('title')}\nType: {g.get('type')}\nDue: {g.get('due') or '—'}\nStatus: {'Done' if g.get('done') else 'Open'}\n\nNotes:\n{g.get('notes','')}\n")

        def on_select_goal(evt):
            sel = glist.curselection()
            render_detail(sel[0] if sel else None)
        glist.bind("<<ListboxSelect>>", on_select_goal)

    # -----------------------
    # JOB APPLICATION TRACKER
    # -----------------------
    def show_job_tracker(self):
        self._clear_content()
        tk.Label(self.content, text="Job Application Tracker", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        tk.Label(left, text="Applications", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        jlist = tk.Listbox(left, width=42, height=18); jlist.pack(padx=6, pady=6)
        for j in self.jobs:
            jlist.insert("end", f"{j.get('role','')} at {j.get('company','')} [{j.get('status','')}]")

        def add_job():
            role = simpledialog.askstring("Role", "Job title:")
            if not role: return
            comp = simpledialog.askstring("Company", "Company:")
            status = simpledialog.askstring("Status", "Applied/Interview/Offer/Rejected/Paused:", initialvalue="Applied") or "Applied"
            applied = simpledialog.askstring("Applied date", "YYYY-MM-DD (optional):", initialvalue=today_iso())
            link = simpledialog.askstring("Job link", "URL (optional):", initialvalue="")
            notes = simpledialog.askstring("Notes", "Notes (optional):", initialvalue="")
            rec = {"role": role, "company": comp or "", "status": status, "applied": applied or "", "notes": notes or "", "link": link or ""}
            self.jobs.insert(0, rec); jlist.insert(0, f"{role} at {comp or ''} [{status}]"); save_json(FILES["jobs"], self.jobs)
            self.set_status("Job added.")

        def delete_job():
            sel = jlist.curselection()
            if not sel: return
            self.jobs.pop(sel[0]); jlist.delete(sel[0]); save_json(FILES["jobs"], self.jobs)
            render_detail(None)
            self.set_status("Job removed.")

        def update_status():
            sel = jlist.curselection()
            if not sel: return
            i = sel[0]
            new_status = simpledialog.askstring("Update Status", "Applied/Interview/Offer/Rejected/Paused:", initialvalue=self.jobs[i].get("status","Applied"))
            if not new_status: return
            self.jobs[i]["status"] = new_status
            save_json(FILES["jobs"], self.jobs)
            j = self.jobs[i]
            jlist.delete(i); jlist.insert(i, f"{j.get('role','')} at {j.get('company','')} [{j.get('status','')}]")
            render_detail(i)
            self.set_status("Status updated.")

        tk.Button(left, text="Add Job", bg=PALETTE["accent"], fg="white", command=add_job).pack(fill="x", padx=6)
        tk.Button(left, text="Update Status", bg=PALETTE["sidebar_btn"], fg="white", command=update_status).pack(fill="x", padx=6, pady=6)
        tk.Button(left, text="Delete Job", bg=PALETTE["danger"], fg="white", command=delete_job).pack(fill="x", padx=6)

        tk.Label(right, text="Details", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        detail = scrolledtext.ScrolledText(right, width=90, height=18); detail.pack(padx=6, pady=6)

        def render_detail(index):
            detail.delete("1.0","end")
            if index is None: return
            j = self.jobs[index]
            detail.insert("end", f"Role: {j.get('role')}\nCompany: {j.get('company')}\nStatus: {j.get('status')}\nApplied: {j.get('applied')}\nLink: {j.get('link')}\n\nNotes:\n{j.get('notes')}\n")

        def on_select_job(evt):
            sel = jlist.curselection()
            render_detail(sel[0] if sel else None)
        jlist.bind("<<ListboxSelect>>", on_select_job)

    # -----------------------
    # DAILY LEARNING CHALLENGE
    # -----------------------
    def show_daily_challenge(self):
        self._clear_content()
        tk.Label(self.content, text="Daily Learning Challenge", bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                 font=(PALETTE["font"][0], 16, "bold")).pack(anchor="w", pady=(4,6))

        frame = tk.Frame(self.content, bg=PALETTE["bg"]); frame.pack(fill="both", expand=True)
        left = tk.Frame(frame, bg=PALETTE["bg"]); left.pack(side="left", fill="y", padx=(0,8))
        right = tk.Frame(frame, bg=PALETTE["bg"]); right.pack(side="right", expand=True, fill="both")

        # History
        tk.Label(left, text="Challenge History", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        clist = tk.Listbox(left, width=40, height=18); clist.pack(padx=6, pady=6)
        for c in self.challenges:
            clist.insert("end", f"{'✓' if c.get('done') else '○'} {c.get('date')} — {c.get('task')[:24]}")

        def delete_challenge():
            sel = clist.curselection()
            if not sel: return
            self.challenges.pop(sel[0]); clist.delete(sel[0]); save_json(FILES["challenges"], self.challenges)
            self.set_status("Challenge removed.")
        tk.Button(left, text="Delete", bg=PALETTE["danger"], fg="white", command=delete_challenge).pack(fill="x", padx=6)

        # Right: generator and actions
        tk.Label(right, text="Today's Challenge", bg=PALETTE["bg"], fg=PALETTE["muted"]).pack(anchor="w")
        task_var = tk.StringVar(value=self._suggest_task())
        task_label = tk.Label(right, textvariable=task_var, bg=PALETTE["bg"], fg=PALETTE["accent_dark"],
                              font=(PALETTE["font"][0], 12, "bold"), wraplength=800, justify="left")
        task_label.pack(anchor="w", padx=6, pady=(0,6))

        def new_task():
            task_var.set(self._suggest_task())

        def save_task(done=False):
            rec = {"date": today_iso(), "task": task_var.get(), "done": bool(done)}
            self.challenges.insert(0, rec); save_json(FILES["challenges"], self.challenges)
            clist.insert(0, f"{'✓' if done else '○'} {rec['date']} — {rec['task'][:24]}")
            self.set_status("Challenge saved.")

        btnf = tk.Frame(right, bg=PALETTE["bg"]); btnf.pack(anchor="w")
        tk.Button(btnf, text="New Suggestion", bg=PALETTE["sidebar_btn"], fg="white", command=new_task).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Save", bg=PALETTE["accent"], fg="white", command=lambda: save_task(False)).pack(side="left", padx=6, pady=4)
        tk.Button(btnf, text="Save as Done", bg=PALETTE["accent"], fg="white", command=lambda: save_task(True)).pack(side="left", padx=6, pady=4)

    def _suggest_task(self):
        ideas = [
            "Write a 200-word summary of a recent tech article.",
            "Practice 10 behavioral interview questions aloud.",
            "Solve one algorithm problem (timebox 30 minutes).",
            "Create a small portfolio project README.",
            "Update your LinkedIn headline and about section.",
            "Learn 5 keyboard shortcuts in your main IDE.",
            "Read a chapter on data structures.",
            "Sketch a 30-60-90 day plan for a role you want.",
            "Refactor one old snippet for clarity.",
            "Teach a concept to an imaginary junior dev.",
            "Memorize 5 STAR story bullets.",
            "Practice a whiteboard problem without code.",
        ]
        return random.choice(ideas)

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
    style.configure("TProgressbar", troughcolor="#efe3f5", background=PALETTE["accent"], thickness=18)

    app = CareerSkillBuilderApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
