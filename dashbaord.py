import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import joblib, os, json, datetime, random

# ══════════════════════════════════════════════
#  COLOUR SYSTEM  —  Clinical White/Blue
# ══════════════════════════════════════════════
C = {
    "bg":        "#F0F4F8",
    "white":     "#FFFFFF",
    "sidebar":   "#0A2342",
    "sidebar2":  "#112D4E",
    "accent":    "#1565C0",
    "accent_lt": "#1976D2",
    "accent_bg": "#E3F0FF",
    "text":      "#0D1B2A",
    "muted":     "#5A6E85",
    "border":    "#D0DAE6",
    "critical":  "#C62828",
    "crit_bg":   "#FFEBEE",
    "medium":    "#E65100",
    "med_bg":    "#FFF3E0",
    "low":       "#1B5E20",
    "low_bg":    "#E8F5E9",
    "row_alt":   "#F7FAFD",
    "green":     "#2E7D32",
    "teal":      "#00695C",
}

SYMPTOM_KEYS = [
    "fever","cough","fatigue","headache","nausea","vomiting",
    "diarrhea","sore_throat","chest_pain","chills","body_pain","loss_of_appetite"
]

TREATMENTS = {
    "Malaria":   {"treatment":"Immediate antimalarial therapy",      "medication":"Artemisinin-based combination therapy (ACT)"},
    "Typhoid":   {"treatment":"Antibiotic treatment and hydration",  "medication":"Ciprofloxacin or Azithromycin"},
    "Flu":       {"treatment":"Rest and fluids",                     "medication":"Paracetamol and antiviral medication"},
    "Pneumonia": {"treatment":"Hospital evaluation and antibiotics", "medication":"Amoxicillin or Azithromycin"},
    "Healthy":   {"treatment":"No treatment needed",                 "medication":"None"},
}

PATIENTS_FILE = "patients.json"
ORDERS_FILE   = "orders.json"
ADMIN_FILE    = "admin_settings.json"
REG_FILE      = "registered_patients.json"
STAFF_FILE    = "staff.json"

def _load(f):
    return json.load(open(f)) if os.path.exists(f) else []

def _save(f, d):
    json.dump(d, open(f, "w"), indent=2)

def _load_dict(f):
    return json.load(open(f)) if os.path.exists(f) else {}

# ══════════════════════════════════════════════
#  MODEL
# ══════════════════════════════════════════════
def train_model():
    data = {
        "fever":            [1,1,1,1,0,0,1,0,1,0,1,1],
        "cough":            [1,1,0,1,1,0,1,0,1,0,1,1],
        "fatigue":          [1,1,1,1,0,0,1,0,1,0,1,1],
        "headache":         [1,1,1,0,0,0,1,0,1,0,1,1],
        "nausea":           [1,1,0,0,0,0,0,0,1,0,1,0],
        "vomiting":         [0,1,0,0,0,0,0,0,1,0,1,0],
        "diarrhea":         [0,1,0,0,0,0,0,0,1,0,1,0],
        "sore_throat":      [0,0,1,1,0,1,0,0,0,1,0,1],
        "chest_pain":       [0,0,0,1,0,0,1,0,0,0,1,1],
        "chills":           [1,1,0,1,0,0,1,0,1,0,1,1],
        "body_pain":        [1,1,1,1,0,0,1,0,1,0,1,1],
        "loss_of_appetite": [1,1,0,1,0,0,1,0,1,0,1,1],
        "disease": ["Malaria","Typhoid","Flu","Pneumonia","Healthy","Healthy",
                    "Malaria","Healthy","Typhoid","Healthy","Pneumonia","Flu"]
    }
    df = pd.DataFrame(data)
    m  = RandomForestClassifier(n_estimators=100, random_state=42)
    m.fit(df.drop("disease", axis=1), df["disease"])
    joblib.dump(m, "cdss_model.pkl")
    return m

MODEL = train_model()

def ai_predict(sym_dict):
    m     = joblib.load("cdss_model.pkl")
    df    = pd.DataFrame([sym_dict])
    pred  = m.predict(df)[0]
    proba = m.predict_proba(df)
    conf  = round(max(proba[0]) * 100, 2)
    risk  = "CRITICAL" if conf > 80 else ("MEDIUM" if conf > 50 else "LOW")
    return pred, conf, risk

# ══════════════════════════════════════════════
#  WIDGET HELPERS
# ══════════════════════════════════════════════
def make_treeview(parent, cols, widths, height=12):
    st = ttk.Style()
    st.theme_use("clam")
    st.configure("Clinic.Treeview",
                 background=C["white"], foreground=C["text"],
                 fieldbackground=C["white"], rowheight=30,
                 font=("Georgia", 10))
    st.configure("Clinic.Treeview.Heading",
                 background=C["accent"], foreground=C["white"],
                 font=("Georgia", 9, "bold"), relief="flat")
    st.map("Clinic.Treeview",
           background=[("selected", C["accent_bg"])],
           foreground=[("selected", C["accent"])])
    frame = tk.Frame(parent, bg=C["white"],
                     highlightbackground=C["border"], highlightthickness=1)
    tree  = ttk.Treeview(frame, columns=cols, show="headings",
                          style="Clinic.Treeview", height=height)
    for col, w in zip(cols, widths):
        tree.heading(col, text=col)
        tree.column(col, width=w, anchor="center", minwidth=30)
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    vsb.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True)
    return frame, tree

def mk_card(parent):
    return tk.Frame(parent, bg=C["white"],
                    highlightbackground=C["border"], highlightthickness=1)

def mk_entry(parent, width=22):
    return tk.Entry(parent, font=("Georgia", 10), bg=C["bg"],
                    fg=C["text"], insertbackground=C["accent"],
                    relief="flat", bd=0, width=width,
                    highlightbackground=C["border"],
                    highlightthickness=1, highlightcolor=C["accent"])

def mk_btn(parent, text, cmd, color=None, fg=C["white"]):
    return tk.Button(parent, text=text,
                     font=("Georgia", 10, "bold"),
                     bg=color or C["accent"], fg=fg,
                     relief="flat", bd=0, padx=16, pady=7,
                     cursor="hand2", command=cmd,
                     activebackground=C["accent_lt"],
                     activeforeground=C["white"])

def sec_header(parent, text):
    f = tk.Frame(parent, bg=C["accent"], height=36)
    f.pack(fill="x")
    f.pack_propagate(False)
    tk.Label(f, text=text, font=("Georgia", 11, "bold"),
             bg=C["accent"], fg=C["white"], padx=16).pack(side="left", pady=6)

def scrollable_frame(parent):
    cv    = tk.Canvas(parent, bg=C["bg"], highlightthickness=0)
    sb    = ttk.Scrollbar(parent, orient="vertical", command=cv.yview)
    cv.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    cv.pack(fill="both", expand=True)
    inner = tk.Frame(cv, bg=C["bg"])
    win   = cv.create_window((0, 0), window=inner, anchor="nw")
    def _r(e): cv.itemconfig(win, width=e.width)
    def _s(e): cv.configure(scrollregion=cv.bbox("all"))
    cv.bind("<Configure>", _r)
    inner.bind("<Configure>", _s)
    return inner

def metric_card(parent, title, value, color=None):
    c = mk_card(parent)
    c.pack(side="left", expand=True, fill="x", padx=5, pady=4)
    tk.Label(c, text=str(value), font=("Georgia", 26, "bold"),
             bg=C["white"], fg=color or C["accent"]).pack(pady=(14, 2))
    tk.Label(c, text=title, font=("Georgia", 9),
             bg=C["white"], fg=C["muted"]).pack(pady=(0, 14))

# ══════════════════════════════════════════════
#  MAIN APPLICATION
# ══════════════════════════════════════════════
class CDSS(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AI Clinical Decision Support System")
        self.geometry("1360x820")
        self.minsize(1100, 700)
        self.configure(bg=C["bg"])
        self._build_shell()

    def _build_shell(self):
        # ── Sidebar ──────────────────────────────
        sb = tk.Frame(self, bg=C["sidebar"], width=232)
        sb.pack(side="left", fill="y")
        sb.pack_propagate(False)

        logo_f = tk.Frame(sb, bg=C["sidebar2"], height=84)
        logo_f.pack(fill="x")
        logo_f.pack_propagate(False)
        tk.Label(logo_f, text="⚕  CDSS", font=("Georgia", 16, "bold"),
                 bg=C["sidebar2"], fg=C["white"]).pack(pady=(16, 2))
        tk.Label(logo_f, text="Clinical Decision Support",
                 font=("Georgia", 8), bg=C["sidebar2"], fg="#8BAAC8").pack()

        tk.Frame(sb, bg="#1E3A5F", height=1).pack(fill="x", pady=6)

        self.pages    = {}
        self.nav_btns = {}
        nav_items = [
            ("👤  Patient History", "Patient History"),
            ("🧠  Clinical AI",     "Clinical AI"),
            ("📋  Orders",          "Orders"),
            ("📝  Registration",    "Registration"),
            ("⚙   Admin",          "Admin"),
            ("📊  Reports",         "Reports"),
        ]
        for label_text, page_id in nav_items:
            b = tk.Button(sb, text=label_text,
                          font=("Georgia", 10), anchor="w",
                          bg=C["sidebar"], fg="#CBD8E8",
                          activebackground=C["accent"],
                          activeforeground=C["white"],
                          relief="flat", bd=0, padx=20, pady=11,
                          cursor="hand2",
                          command=lambda p=page_id: self.show_page(p))
            b.pack(fill="x")
            self.nav_btns[page_id] = b

        tk.Label(sb, text="v2.0  |  AI-Powered",
                 font=("Georgia", 8), bg=C["sidebar"],
                 fg="#4A6A8A").pack(side="bottom", pady=12)

        # ── Right area ────────────────────────────
        right = tk.Frame(self, bg=C["bg"])
        right.pack(fill="both", expand=True)

        topbar = tk.Frame(right, bg=C["white"], height=54,
                          highlightbackground=C["border"], highlightthickness=1)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)
        self.top_title = tk.Label(topbar, text="Patient History",
                                  font=("Georgia", 14, "bold"),
                                  bg=C["white"], fg=C["accent"])
        self.top_title.pack(side="left", padx=24, pady=14)
        self.clock_lbl = tk.Label(topbar, font=("Georgia", 9),
                                  bg=C["white"], fg=C["muted"])
        self.clock_lbl.pack(side="right", padx=24)
        self._tick()

        self.container = tk.Frame(right, bg=C["bg"])
        self.container.pack(fill="both", expand=True)

        self._build_history()
        self._build_clinical_ai()
        self._build_orders()
        self._build_registration()
        self._build_admin()
        self._build_reports()

        self.show_page("Patient History")

    def _tick(self):
        self.clock_lbl.config(
            text=datetime.datetime.now().strftime("%A, %d %B %Y   %H:%M:%S"))
        self.after(1000, self._tick)

    def show_page(self, name):
        self.top_title.config(text=name)
        for n, f in self.pages.items():
            f.pack_forget()
        self.pages[name].pack(fill="both", expand=True)
        for n, b in self.nav_btns.items():
            b.config(bg=C["accent"] if n == name else C["sidebar"],
                     fg=C["white"]  if n == name else "#CBD8E8")

    # ══════════════════════════════════════════
    #  PAGE 1 ─ PATIENT HISTORY
    # ══════════════════════════════════════════
    def _build_history(self):
        p = tk.Frame(self.container, bg=C["bg"])
        self.pages["Patient History"] = p

        # Search bar
        sf = tk.Frame(p, bg=C["bg"])
        sf.pack(fill="x", padx=24, pady=(16, 8))
        tk.Label(sf, text="Search:", font=("Georgia", 10),
                 bg=C["bg"], fg=C["muted"]).pack(side="left", padx=(0, 6))
        self.hist_search = mk_entry(sf, width=28)
        self.hist_search.pack(side="left", ipady=5, padx=(0, 8))
        mk_btn(sf, "Search",   self._search_history).pack(side="left")
        mk_btn(sf, "Show All", self._refresh_history,
               color=C["muted"]).pack(side="left", padx=6)
        mk_btn(sf, "Delete Selected", self._delete_history,
               color=C["critical"]).pack(side="right")

        cols   = ("ID","Name","Age","Gender","Disease","Confidence","Risk","Treatment","Date")
        widths = [70, 130, 50, 80, 110, 100, 90, 200, 140]
        tf, self.hist_tree = make_treeview(p, cols, widths, height=18)
        tf.pack(fill="both", expand=True, padx=24, pady=(0, 16))
        self._refresh_history()

    def _refresh_history(self, records=None):
        for r in self.hist_tree.get_children():
            self.hist_tree.delete(r)
        data = records or _load(PATIENTS_FILE)
        for i, pt in enumerate(reversed(data)):
            tag = "alt" if i % 2 else ""
            self.hist_tree.insert("", "end", tag=tag, values=(
                pt.get("id","—"), pt.get("name","—"), pt.get("age","—"),
                pt.get("gender","—"), pt.get("disease","—"),
                str(pt.get("confidence","—")) + "%",
                pt.get("risk","—"), pt.get("treatment","—"),
                pt.get("date","—")))
        self.hist_tree.tag_configure("alt", background=C["row_alt"])

    def _search_history(self):
        q    = self.hist_search.get().strip().lower()
        data = [p for p in _load(PATIENTS_FILE)
                if q in p.get("name","").lower()
                or q in p.get("disease","").lower()
                or q in p.get("id","").lower()]
        self._refresh_history(data)

    def _delete_history(self):
        sel = self.hist_tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Select a row to delete.")
            return
        pid  = self.hist_tree.item(sel[0])["values"][0]
        data = [p for p in _load(PATIENTS_FILE) if p.get("id") != pid]
        _save(PATIENTS_FILE, data)
        self._refresh_history()
        self._refresh_reports()

    # ══════════════════════════════════════════
    #  PAGE 2 ─ CLINICAL AI
    # ══════════════════════════════════════════
    def _build_clinical_ai(self):
        p = tk.Frame(self.container, bg=C["bg"])
        self.pages["Clinical AI"] = p
        inner = scrollable_frame(p)

        # Patient info
        sec_header(inner, "Patient Information")
        pf = mk_card(inner)
        pf.pack(fill="x", padx=24, pady=(0, 12))
        g  = tk.Frame(pf, bg=C["white"])
        g.pack(fill="x", padx=16, pady=14)

        self.ai_fields = {}
        field_defs = [
            ("Patient Name*", "ai_name", 20, 0, 0),
            ("Age*",          "ai_age",   8, 0, 2),
            ("Patient ID",    "ai_pid",  12, 2, 0),
            ("Doctor",        "ai_doc",  18, 2, 2),
        ]
        for lbl_t, key, w, row, col in field_defs:
            tk.Label(g, text=lbl_t, font=("Georgia", 9),
                     bg=C["white"], fg=C["muted"]).grid(
                     row=row, column=col, sticky="w", padx=(0, 24), pady=(4, 0))
            e = mk_entry(g, width=w)
            e.grid(row=row+1, column=col, padx=(0, 24),
                   pady=(0, 8), ipady=5, sticky="ew")
            self.ai_fields[key] = e

        tk.Label(g, text="Gender", font=("Georgia", 9),
                 bg=C["white"], fg=C["muted"]).grid(row=0, column=4, sticky="w")
        self.ai_gender = ttk.Combobox(g, values=["Male","Female","Other"],
                                      width=10, state="readonly")
        self.ai_gender.set("Male")
        self.ai_gender.grid(row=1, column=4, ipady=4, pady=(0, 8))
        for c in range(5):
            g.columnconfigure(c, weight=1)

        # Symptoms
        sec_header(inner, "Presenting Symptoms  (tick all that apply)")
        sf2 = mk_card(inner)
        sf2.pack(fill="x", padx=24, pady=(0, 12))
        sym_g = tk.Frame(sf2, bg=C["white"])
        sym_g.pack(fill="x", padx=16, pady=12)

        self.ai_syms = {}
        sym_labels = [s.replace("_", " ").title() for s in SYMPTOM_KEYS]
        for i, (key, lbl_t) in enumerate(zip(SYMPTOM_KEYS, sym_labels)):
            v  = tk.IntVar()
            self.ai_syms[key] = v
            r, c = divmod(i, 4)
            tk.Checkbutton(sym_g, text=lbl_t, variable=v,
                           font=("Georgia", 10),
                           bg=C["white"], fg=C["text"],
                           selectcolor=C["accent_bg"],
                           activebackground=C["white"],
                           relief="flat", bd=0,
                           padx=10, pady=6, cursor="hand2").grid(
                           row=r, column=c, padx=4, pady=2, sticky="w")
        for c in range(4):
            sym_g.columnconfigure(c, weight=1)

        # Notes
        sec_header(inner, "Clinical Notes")
        nf = mk_card(inner)
        nf.pack(fill="x", padx=24, pady=(0, 12))
        self.ai_notes = tk.Text(nf, font=("Georgia", 10), bg=C["bg"],
                                fg=C["text"], insertbackground=C["accent"],
                                relief="flat", bd=0, height=3,
                                highlightbackground=C["border"],
                                highlightthickness=1)
        self.ai_notes.pack(fill="x", padx=16, pady=12, ipady=4)

        bf = tk.Frame(inner, bg=C["bg"])
        bf.pack(fill="x", padx=24, pady=8)
        mk_btn(bf, "  Run AI Diagnosis  ", self._run_ai).pack(side="left")
        mk_btn(bf, "  Clear  ", self._clear_ai,
               color=C["muted"]).pack(side="left", padx=8)

        # Result
        self.ai_result_card = mk_card(inner)
        self.ai_result_card.pack(fill="x", padx=24, pady=(4, 24))
        self.ai_result_lbl = tk.Label(
            self.ai_result_card,
            text="Complete the form and click  Run AI Diagnosis.",
            font=("Georgia", 10), bg=C["white"], fg=C["muted"],
            wraplength=800, justify="left", padx=20, pady=16)
        self.ai_result_lbl.pack(anchor="w")

    def _run_ai(self):
        sdict   = {k: v.get() for k, v in self.ai_syms.items()}
        disease, conf, risk = ai_predict(sdict)
        t     = TREATMENTS[disease]
        name  = self.ai_fields["ai_name"].get().strip() or "Unknown"
        pid   = self.ai_fields["ai_pid"].get().strip()  or f"P{random.randint(1000,9999)}"
        doc   = self.ai_fields["ai_doc"].get().strip()  or "—"
        age   = self.ai_fields["ai_age"].get().strip()  or "—"
        risk_col = {"CRITICAL": C["critical"],
                    "MEDIUM":   C["medium"],
                    "LOW":      C["green"]}.get(risk, C["accent"])
        txt = (
            f"Patient:     {name}   (ID: {pid})\n"
            f"Age/Gender:  {age} / {self.ai_gender.get()}   |   Doctor: {doc}\n\n"
            f"AI Diagnosis:     {disease}\n"
            f"Confidence:       {conf}%\n"
            f"Risk Level:       {risk}\n\n"
            f"Treatment:        {t['treatment']}\n"
            f"Medication:       {t['medication']}"
        )
        self.ai_result_lbl.config(text=txt, fg=risk_col,
                                  font=("Georgia", 10, "bold"))
        record = {
            "id": pid, "name": name, "age": age,
            "gender": self.ai_gender.get(), "doctor": doc,
            "disease": disease, "confidence": conf, "risk": risk,
            "treatment": t["treatment"], "medication": t["medication"],
            "notes": self.ai_notes.get("1.0", "end").strip(),
            "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        pts = _load(PATIENTS_FILE)
        pts.append(record)
        _save(PATIENTS_FILE, pts)
        self._refresh_history()
        self._refresh_reports()

    def _clear_ai(self):
        for v in self.ai_syms.values():
            v.set(0)
        for e in self.ai_fields.values():
            e.delete(0, "end")
        self.ai_notes.delete("1.0", "end")
        self.ai_result_lbl.config(
            text="Complete the form and click  Run AI Diagnosis.",
            fg=C["muted"], font=("Georgia", 10))

    # ══════════════════════════════════════════
    #  PAGE 3 ─ ORDERS
    # ══════════════════════════════════════════
    def _build_orders(self):
        p = tk.Frame(self.container, bg=C["bg"])
        self.pages["Orders"] = p

        sec_header(p, "New Clinical Order")
        frm = mk_card(p)
        frm.pack(fill="x", padx=24, pady=(0, 14))
        g   = tk.Frame(frm, bg=C["white"])
        g.pack(fill="x", padx=16, pady=14)

        self.ord_fields = {}
        ord_defs = [
            ("Patient ID",   "ord_pid",  14, 0, 0),
            ("Patient Name", "ord_name", 20, 0, 2),
            ("Doctor",       "ord_doc",  18, 2, 0),
            ("Date",         "ord_date", 14, 2, 2),
        ]
        for lbl_t, key, w, row, col in ord_defs:
            tk.Label(g, text=lbl_t, font=("Georgia", 9),
                     bg=C["white"], fg=C["muted"]).grid(
                     row=row, column=col, sticky="w", padx=(0, 20), pady=(4, 0))
            e = mk_entry(g, width=w)
            e.grid(row=row+1, column=col, padx=(0, 20),
                   pady=(0, 8), ipady=5, sticky="ew")
            self.ord_fields[key] = e
        self.ord_fields["ord_date"].insert(0, datetime.date.today().isoformat())

        tk.Label(g, text="Order Type", font=("Georgia", 9),
                 bg=C["white"], fg=C["muted"]).grid(row=0, column=4, sticky="w")
        self.ord_type = ttk.Combobox(g, width=18, state="readonly",
            values=["Blood Test","Urine Test","X-Ray","CT Scan",
                    "MRI","Ultrasound","ECG","Medication","Other"])
        self.ord_type.set("Blood Test")
        self.ord_type.grid(row=1, column=4, ipady=4, pady=(0, 8))

        tk.Label(g, text="Priority", font=("Georgia", 9),
                 bg=C["white"], fg=C["muted"]).grid(row=2, column=4, sticky="w")
        self.ord_priority = ttk.Combobox(g, width=18, state="readonly",
                                         values=["Routine","Urgent","STAT"])
        self.ord_priority.set("Routine")
        self.ord_priority.grid(row=3, column=4, ipady=4, pady=(0, 8))

        tk.Label(g, text="Notes", font=("Georgia", 9),
                 bg=C["white"], fg=C["muted"]).grid(
                 row=4, column=0, sticky="w", columnspan=5, pady=(4, 0))
        self.ord_notes = tk.Text(g, font=("Georgia", 10), bg=C["bg"],
                                 fg=C["text"], insertbackground=C["accent"],
                                 relief="flat", bd=0, height=2,
                                 highlightbackground=C["border"],
                                 highlightthickness=1)
        self.ord_notes.grid(row=5, column=0, columnspan=5,
                            sticky="ew", pady=(0, 6), ipady=4)
        for c in range(5):
            g.columnconfigure(c, weight=1)

        bf = tk.Frame(frm, bg=C["white"])
        bf.pack(fill="x", padx=16, pady=(0, 14))
        mk_btn(bf, "  Submit Order  ", self._submit_order).pack(side="left")
        mk_btn(bf, "  Clear  ", self._clear_order,
               color=C["muted"]).pack(side="left", padx=8)

        sec_header(p, "Order Queue")
        cols   = ("Order ID","Patient","Doctor","Type","Priority","Date","Status","Notes")
        widths = [90, 130, 120, 120, 90, 110, 90, 180]
        tf, self.ord_tree = make_treeview(p, cols, widths, height=10)
        tf.pack(fill="both", expand=True, padx=24, pady=(0, 8))

        bf2 = tk.Frame(p, bg=C["bg"])
        bf2.pack(fill="x", padx=24, pady=(4, 12))
        mk_btn(bf2, "Mark Complete", self._complete_order,
               color=C["green"]).pack(side="left")
        mk_btn(bf2, "Delete",        self._delete_order,
               color=C["critical"]).pack(side="left", padx=8)
        self._refresh_orders()

    def _submit_order(self):
        name = self.ord_fields["ord_name"].get().strip()
        if not name:
            messagebox.showwarning("Missing", "Patient name is required.")
            return
        o = {
            "id":       f"ORD{random.randint(10000,99999)}",
            "patient":  name,
            "pid":      self.ord_fields["ord_pid"].get().strip(),
            "doctor":   self.ord_fields["ord_doc"].get().strip() or "—",
            "type":     self.ord_type.get(),
            "priority": self.ord_priority.get(),
            "date":     self.ord_fields["ord_date"].get().strip(),
            "status":   "Pending",
            "notes":    self.ord_notes.get("1.0", "end").strip(),
        }
        data = _load(ORDERS_FILE)
        data.append(o)
        _save(ORDERS_FILE, data)
        self._clear_order()
        self._refresh_orders()
        messagebox.showinfo("Order Submitted", "Order placed successfully.")

    def _clear_order(self):
        for e in self.ord_fields.values():
            e.delete(0, "end")
        self.ord_notes.delete("1.0", "end")
        self.ord_fields["ord_date"].insert(0, datetime.date.today().isoformat())

    def _refresh_orders(self):
        for r in self.ord_tree.get_children():
            self.ord_tree.delete(r)
        for i, o in enumerate(reversed(_load(ORDERS_FILE))):
            tag = "alt" if i % 2 else ""
            self.ord_tree.insert("", "end", tag=tag, values=(
                o.get("id","—"), o.get("patient","—"), o.get("doctor","—"),
                o.get("type","—"), o.get("priority","—"), o.get("date","—"),
                o.get("status","—"), o.get("notes","")[:50]))
        self.ord_tree.tag_configure("alt", background=C["row_alt"])

    def _complete_order(self):
        sel = self.ord_tree.selection()
        if not sel:
            return
        oid  = self.ord_tree.item(sel[0])["values"][0]
        data = _load(ORDERS_FILE)
        for o in data:
            if o.get("id") == oid:
                o["status"] = "Completed"
        _save(ORDERS_FILE, data)
        self._refresh_orders()

    def _delete_order(self):
        sel = self.ord_tree.selection()
        if not sel:
            return
        oid  = self.ord_tree.item(sel[0])["values"][0]
        data = [o for o in _load(ORDERS_FILE) if o.get("id") != oid]
        _save(ORDERS_FILE, data)
        self._refresh_orders()

    # ══════════════════════════════════════════
    #  PAGE 4 ─ REGISTRATION
    # ══════════════════════════════════════════
    def _build_registration(self):
        p = tk.Frame(self.container, bg=C["bg"])
        self.pages["Registration"] = p
        inner = scrollable_frame(p)

        sec_header(inner, "New Patient Registration")
        frm = mk_card(inner)
        frm.pack(fill="x", padx=24, pady=(0, 14))
        g   = tk.Frame(frm, bg=C["white"])
        g.pack(fill="x", padx=16, pady=14)

        self.reg_fields = {}
        reg_defs = [
            ("Full Name*",          "reg_name",  22, 0, 0),
            ("Date of Birth",       "reg_dob",   14, 0, 2),
            ("National ID",         "reg_nid",   16, 0, 4),
            ("Phone Number",        "reg_phone", 16, 2, 0),
            ("Email Address",       "reg_email", 22, 2, 2),
            ("Address",             "reg_addr",  26, 4, 0),
            ("Emergency Contact",   "reg_emg",   22, 4, 2),
            ("Insurance / NHIF No", "reg_ins",   18, 4, 4),
        ]
        for lbl_t, key, w, row, col in reg_defs:
            tk.Label(g, text=lbl_t, font=("Georgia", 9),
                     bg=C["white"], fg=C["muted"]).grid(
                     row=row, column=col, sticky="w", padx=(0, 20), pady=(4, 0))
            e = mk_entry(g, width=w)
            e.grid(row=row+1, column=col, padx=(0, 20),
                   pady=(0, 8), ipady=5, sticky="ew")
            self.reg_fields[key] = e

        combos = [
            ("Gender",     "reg_gender", ["Male","Female","Other"],                     2, 4),
            ("Blood Group","reg_blood",  ["A+","A-","B+","B-","O+","O-","AB+","AB-"],   6, 0),
            ("Status",     "reg_status", ["Outpatient","Inpatient","Emergency"],         6, 2),
        ]
        for lbl_t, key, vals, row, col in combos:
            tk.Label(g, text=lbl_t, font=("Georgia", 9),
                     bg=C["white"], fg=C["muted"]).grid(
                     row=row, column=col, sticky="w", padx=(0, 20), pady=(4, 0))
            cb = ttk.Combobox(g, values=vals, width=12, state="readonly")
            cb.set(vals[0])
            cb.grid(row=row+1, column=col, ipady=4,
                    pady=(0, 8), padx=(0, 20))
            self.reg_fields[key] = cb

        for c in range(6):
            g.columnconfigure(c, weight=1)

        bf = tk.Frame(frm, bg=C["white"])
        bf.pack(fill="x", padx=16, pady=(0, 14))
        mk_btn(bf, "  Register Patient  ", self._register_patient).pack(side="left")
        mk_btn(bf, "  Clear  ", self._clear_registration,
               color=C["muted"]).pack(side="left", padx=8)

        sec_header(inner, "Registered Patients")
        cols   = ("Reg ID","Name","DOB","Gender","Phone","Blood","Status","Registered")
        widths = [90, 150, 100, 80, 120, 70, 110, 140]
        tf, self.reg_tree = make_treeview(inner, cols, widths, height=9)
        tf.pack(fill="x", padx=24, pady=(0, 20))
        self._refresh_registration()

    def _register_patient(self):
        name = self.reg_fields["reg_name"].get().strip()
        if not name:
            messagebox.showwarning("Missing", "Full name is required.")
            return
        rec = {
            "id":         f"REG{random.randint(10000,99999)}",
            "name":       name,
            "dob":        self.reg_fields["reg_dob"].get().strip(),
            "nid":        self.reg_fields["reg_nid"].get().strip(),
            "phone":      self.reg_fields["reg_phone"].get().strip(),
            "email":      self.reg_fields["reg_email"].get().strip(),
            "address":    self.reg_fields["reg_addr"].get().strip(),
            "emergency":  self.reg_fields["reg_emg"].get().strip(),
            "insurance":  self.reg_fields["reg_ins"].get().strip(),
            "gender":     self.reg_fields["reg_gender"].get(),
            "blood":      self.reg_fields["reg_blood"].get(),
            "status":     self.reg_fields["reg_status"].get(),
            "registered": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        data = _load(REG_FILE)
        data.append(rec)
        _save(REG_FILE, data)
        self._clear_registration()
        self._refresh_registration()
        messagebox.showinfo("Registered",
                            f"Patient registered!\nID: {rec['id']}")

    def _clear_registration(self):
        for f in self.reg_fields.values():
            if isinstance(f, tk.Entry):
                f.delete(0, "end")

    def _refresh_registration(self):
        for r in self.reg_tree.get_children():
            self.reg_tree.delete(r)
        for i, pt in enumerate(reversed(_load(REG_FILE))):
            tag = "alt" if i % 2 else ""
            self.reg_tree.insert("", "end", tag=tag, values=(
                pt.get("id","—"), pt.get("name","—"), pt.get("dob","—"),
                pt.get("gender","—"), pt.get("phone","—"), pt.get("blood","—"),
                pt.get("status","—"), pt.get("registered","—")))
        self.reg_tree.tag_configure("alt", background=C["row_alt"])

    # ══════════════════════════════════════════
    #  PAGE 5 ─ ADMIN
    # ══════════════════════════════════════════
    def _build_admin(self):
        p = tk.Frame(self.container, bg=C["bg"])
        self.pages["Admin"] = p
        inner = scrollable_frame(p)

        sec_header(inner, "System Overview")
        self.adm_stats_row = tk.Frame(inner, bg=C["bg"])
        self.adm_stats_row.pack(fill="x", padx=24, pady=(0, 16))
        self._refresh_admin_stats()

        sec_header(inner, "Staff / User Management")
        sf = mk_card(inner)
        sf.pack(fill="x", padx=24, pady=(0, 12))
        sg = tk.Frame(sf, bg=C["white"])
        sg.pack(fill="x", padx=16, pady=14)

        self.adm_sfields = {}
        staff_defs = [
            ("Full Name", "adm_sname", 18, 0, 0),
            ("Username",  "adm_user",  14, 0, 2),
            ("Email",     "adm_email", 20, 0, 4),
        ]
        for lbl_t, key, w, row, col in staff_defs:
            tk.Label(sg, text=lbl_t, font=("Georgia", 9),
                     bg=C["white"], fg=C["muted"]).grid(
                     row=row, column=col, sticky="w", padx=(0, 16), pady=(2, 0))
            e = mk_entry(sg, width=w)
            e.grid(row=row+1, column=col, padx=(0, 16),
                   pady=(0, 8), ipady=5, sticky="ew")
            self.adm_sfields[key] = e

        tk.Label(sg, text="Role", font=("Georgia", 9),
                 bg=C["white"], fg=C["muted"]).grid(row=0, column=6, sticky="w")
        self.adm_role = ttk.Combobox(sg, width=14, state="readonly",
            values=["Doctor","Nurse","Admin","Lab Tech","Receptionist"])
        self.adm_role.set("Doctor")
        self.adm_role.grid(row=1, column=6, ipady=4, pady=(0, 8))
        for c in range(7):
            sg.columnconfigure(c, weight=1)

        sbf = tk.Frame(sf, bg=C["white"])
        sbf.pack(fill="x", padx=16, pady=(0, 14))
        mk_btn(sbf, "  Add Staff  ", self._add_staff).pack(side="left")

        cols   = ("Name","Username","Email","Role","Date Added")
        widths = [160, 120, 200, 120, 130]
        tf, self.adm_tree = make_treeview(inner, cols, widths, height=7)
        tf.pack(fill="x", padx=24, pady=(0, 8))

        bf = tk.Frame(inner, bg=C["bg"])
        bf.pack(fill="x", padx=24, pady=(4, 12))
        mk_btn(bf, "Remove Staff", self._remove_staff,
               color=C["critical"]).pack(side="left")

        # System settings
        sec_header(inner, "System Settings")
        set_frm = mk_card(inner)
        set_frm.pack(fill="x", padx=24, pady=(0, 24))
        sg2 = tk.Frame(set_frm, bg=C["white"])
        sg2.pack(fill="x", padx=16, pady=14)

        self.adm_settings = {}
        saved = _load_dict(ADMIN_FILE)
        settings_defs = [
            ("Hospital Name",    "hosp_name",  28, 0, 0),
            ("Hospital Address", "hosp_addr",  28, 0, 2),
            ("Contact Phone",    "hosp_phone", 18, 2, 0),
            ("System Version",   "sys_ver",    12, 2, 2),
        ]
        for lbl_t, key, w, row, col in settings_defs:
            tk.Label(sg2, text=lbl_t, font=("Georgia", 9),
                     bg=C["white"], fg=C["muted"]).grid(
                     row=row, column=col, sticky="w", padx=(0, 24), pady=(4, 0))
            e = mk_entry(sg2, width=w)
            e.insert(0, saved.get(key, ""))
            e.grid(row=row+1, column=col, padx=(0, 24),
                   pady=(0, 8), ipady=5, sticky="ew")
            self.adm_settings[key] = e
        for c in range(4):
            sg2.columnconfigure(c, weight=1)

        sbf2 = tk.Frame(set_frm, bg=C["white"])
        sbf2.pack(fill="x", padx=16, pady=(0, 14))
        mk_btn(sbf2, "  Save Settings  ", self._save_admin_settings).pack(side="left")

        self._refresh_staff()

    def _refresh_admin_stats(self):
        for w in self.adm_stats_row.winfo_children():
            w.destroy()
        metric_card(self.adm_stats_row, "Diagnoses",         len(_load(PATIENTS_FILE)))
        metric_card(self.adm_stats_row, "Orders",            len(_load(ORDERS_FILE)),         color=C["teal"])
        metric_card(self.adm_stats_row, "Registered Patients",len(_load(REG_FILE)),           color=C["green"])
        metric_card(self.adm_stats_row, "Staff Members",     len(_load(STAFF_FILE)),          color=C["muted"])

    def _add_staff(self):
        name = self.adm_sfields["adm_sname"].get().strip()
        if not name:
            messagebox.showwarning("Missing", "Name is required.")
            return
        rec = {
            "name":  name,
            "user":  self.adm_sfields["adm_user"].get().strip(),
            "email": self.adm_sfields["adm_email"].get().strip(),
            "role":  self.adm_role.get(),
            "added": datetime.date.today().isoformat(),
        }
        data = _load(STAFF_FILE)
        data.append(rec)
        _save(STAFF_FILE, data)
        for e in self.adm_sfields.values():
            e.delete(0, "end")
        self._refresh_staff()
        self._refresh_admin_stats()

    def _remove_staff(self):
        sel = self.adm_tree.selection()
        if not sel:
            return
        uname = self.adm_tree.item(sel[0])["values"][1]
        data  = [s for s in _load(STAFF_FILE) if s.get("user") != uname]
        _save(STAFF_FILE, data)
        self._refresh_staff()
        self._refresh_admin_stats()

    def _refresh_staff(self):
        for r in self.adm_tree.get_children():
            self.adm_tree.delete(r)
        for i, s in enumerate(_load(STAFF_FILE)):
            tag = "alt" if i % 2 else ""
            self.adm_tree.insert("", "end", tag=tag, values=(
                s.get("name","—"), s.get("user","—"), s.get("email","—"),
                s.get("role","—"), s.get("added","—")))
        self.adm_tree.tag_configure("alt", background=C["row_alt"])

    def _save_admin_settings(self):
        data = {k: e.get().strip() for k, e in self.adm_settings.items()}
        _save(ADMIN_FILE, data)
        messagebox.showinfo("Saved", "System settings saved successfully.")

    # ══════════════════════════════════════════
    #  PAGE 6 ─ REPORTS
    # ══════════════════════════════════════════
    def _build_reports(self):
        p = tk.Frame(self.container, bg=C["bg"])
        self.pages["Reports"] = p
        self.rep_container = p
        self.rep_scroll_inner = None
        self._refresh_reports()

    def _refresh_reports(self):
        if self.rep_scroll_inner:
            self.rep_scroll_inner.destroy()
        for w in self.rep_container.winfo_children():
            w.destroy()

        inner = scrollable_frame(self.rep_container)
        self.rep_scroll_inner = inner

        patients = _load(PATIENTS_FILE)
        orders   = _load(ORDERS_FILE)
        regs     = _load(REG_FILE)

        # Summary metrics
        sec_header(inner, "Executive Summary")
        row1 = tk.Frame(inner, bg=C["bg"])
        row1.pack(fill="x", padx=24, pady=(0, 16))
        risks = {"CRITICAL": 0, "MEDIUM": 0, "LOW": 0}
        for pt in patients:
            r = pt.get("risk", "LOW")
            risks[r] = risks.get(r, 0) + 1

        metric_card(row1, "Total Diagnoses",   len(patients))
        metric_card(row1, "Critical Cases",    risks["CRITICAL"], color=C["critical"])
        metric_card(row1, "Medium Risk",       risks["MEDIUM"],   color=C["medium"])
        metric_card(row1, "Low / Healthy",     risks["LOW"],      color=C["green"])
        metric_card(row1, "Total Orders",      len(orders),       color=C["teal"])
        metric_card(row1, "Registered",        len(regs),         color=C["muted"])

        # Disease bar chart
        sec_header(inner, "Disease Breakdown")
        chart = mk_card(inner)
        chart.pack(fill="x", padx=24, pady=(0, 14))
        counts = {}
        for pt in patients:
            d = pt.get("disease", "Unknown")
            counts[d] = counts.get(d, 0) + 1

        bar_cols = [C["accent"], C["teal"], C["green"], C["medium"], C["critical"]]
        if counts:
            max_c = max(counts.values())
            for i, (dis, cnt) in enumerate(sorted(counts.items(), key=lambda x: -x[1])):
                row = tk.Frame(chart, bg=C["white"])
                row.pack(fill="x", padx=16, pady=5)
                tk.Label(row, text=dis, font=("Georgia", 10),
                         bg=C["white"], fg=C["text"],
                         width=14, anchor="w").pack(side="left")
                bg_bar = tk.Frame(row, bg=C["bg"], height=18)
                bg_bar.pack(side="left", fill="x", expand=True, padx=8)
                bg_bar.pack_propagate(False)
                pct = int((cnt / max_c) * 100)
                tk.Frame(bg_bar, bg=bar_cols[i % len(bar_cols)],
                         height=18).place(relwidth=pct / 100, relheight=1)
                tk.Label(row, text=f"{cnt} case{'s' if cnt != 1 else ''}",
                         font=("Georgia", 9, "bold"),
                         bg=C["white"], fg=C["muted"], width=10).pack(side="left")
        else:
            tk.Label(chart, text="No diagnosis data yet.",
                     font=("Georgia", 10), bg=C["white"],
                     fg=C["muted"], pady=14).pack()

        # Orders by type
        sec_header(inner, "Orders by Type")
        oc = mk_card(inner)
        oc.pack(fill="x", padx=24, pady=(0, 14))
        ord_counts = {}
        for o in orders:
            t = o.get("type", "Other")
            ord_counts[t] = ord_counts.get(t, 0) + 1

        if ord_counts:
            max_o = max(ord_counts.values())
            for i, (ot, cnt) in enumerate(sorted(ord_counts.items(), key=lambda x: -x[1])):
                row = tk.Frame(oc, bg=C["white"])
                row.pack(fill="x", padx=16, pady=4)
                tk.Label(row, text=ot, font=("Georgia", 10),
                         bg=C["white"], fg=C["text"],
                         width=18, anchor="w").pack(side="left")
                bg_b = tk.Frame(row, bg=C["bg"], height=14)
                bg_b.pack(side="left", fill="x", expand=True, padx=8)
                bg_b.pack_propagate(False)
                pct = int((cnt / max_o) * 100)
                tk.Frame(bg_b, bg=C["teal"],
                         height=14).place(relwidth=pct / 100, relheight=1)
                tk.Label(row, text=str(cnt), font=("Georgia", 9, "bold"),
                         bg=C["white"], fg=C["muted"], width=5).pack(side="left")
        else:
            tk.Label(oc, text="No orders yet.", font=("Georgia", 10),
                     bg=C["white"], fg=C["muted"], pady=12).pack()

        # Recent diagnoses
        sec_header(inner, "Recent Diagnoses  (last 10)")
        cols   = ("Patient","Disease","Confidence","Risk","Treatment","Date")
        widths = [150, 120, 100, 90, 220, 140]
        tf, rtree = make_treeview(inner, cols, widths, height=8)
        tf.pack(fill="x", padx=24, pady=(0, 12))
        for i, pt in enumerate(reversed(patients[-10:])):
            tag = "alt" if i % 2 else ""
            rtree.insert("", "end", tag=tag, values=(
                pt.get("name","—"), pt.get("disease","—"),
                str(pt.get("confidence","—")) + "%",
                pt.get("risk","—"), pt.get("treatment","—"),
                pt.get("date","—")))
        rtree.tag_configure("alt", background=C["row_alt"])

        mk_btn(inner, "  Refresh Report  ",
               self._refresh_reports).pack(anchor="w", padx=24, pady=(4, 24))


# ══════════════════════════════════════════════
if __name__ == "__main__":
    app = CDSS()
    app.mainloop()