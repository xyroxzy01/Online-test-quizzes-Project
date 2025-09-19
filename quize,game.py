# quiz_game.py
"""
Exam-style Quiz Game (Tkinter)
- Student selects any number of questions (1..N)
- Clean, numbered options, fullscreen support
- Add questions, high scores, review answers
- Fixed ttk/tk background issue
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json, random, time
from pathlib import Path

BASE = Path(__file__).parent
QUESTIONS_FILE = BASE / "questions.json"
HIGHSCORES_FILE = BASE / "highscores.json"

DEFAULT_TIMER = 20
DEFAULT_NUM = 10

# ---------------- helper I/O ----------------
def load_json(path, default):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def ensure_sample_questions():
    """Create a sample question bank if questions.json missing"""
    if QUESTIONS_FILE.exists():
        return
    sample = [
        {"question":"What is the capital of France?","options":["Berlin","Madrid","Paris","Rome"],"answer":"Paris"},
        {"question":"Which language is primarily used for iOS app development?","options":["Swift","Java","Kotlin","C#"],"answer":"Swift"},
        {"question":"Which data structure uses FIFO ordering?","options":["Stack","Queue","Tree","Graph"],"answer":"Queue"},
        {"question":"Which operator is used for exponentiation in Python?","options":["^","**","%","//"],"answer":"**"},
        {"question":"What is H2O commonly known as?","options":["Salt","Hydrogen","Water","Oxygen"],"answer":"Water"},
        {"question":"Which planet is known as the Red Planet?","options":["Earth","Mars","Jupiter","Venus"],"answer":"Mars"},
        {"question":"Which gas do plants absorb from the atmosphere?","options":["Oxygen","Carbon Dioxide","Nitrogen","Hydrogen"],"answer":"Carbon Dioxide"},
        {"question":"Who wrote 'Romeo and Juliet'?","options":["William Shakespeare","Charles Dickens","Leo Tolstoy","Mark Twain"],"answer":"William Shakespeare"},
        {"question":"Which element has chemical symbol 'O'?","options":["Gold","Oxygen","Silver","Iron"],"answer":"Oxygen"},
        {"question":"What is the square root of 144?","options":["10","11","12","13"],"answer":"12"},
        {"question":"Which continent is India part of?","options":["Africa","Asia","Europe","Australia"],"answer":"Asia"},
        {"question":"What is the process by which plants make food?","options":["Photosynthesis","Respiration","Digestion","Transpiration"],"answer":"Photosynthesis"},
        {"question":"Which instrument measures temperature?","options":["Barometer","Thermometer","Hygrometer","Anemometer"],"answer":"Thermometer"},
        {"question":"Which year did the first man land on the moon?","options":["1965","1969","1972","1959"],"answer":"1969"},
        {"question":"Which is the largest mammal?","options":["Elephant","Blue Whale","Giraffe","Hippopotamus"],"answer":"Blue Whale"},
        {"question":"What is the chemical formula for table salt?","options":["NaCl","KCl","H2O","CO2"],"answer":"NaCl"},
        {"question":"Which programming language is known for data science and ML?","options":["C","Java","Python","Assembly"],"answer":"Python"},
        {"question":"Who painted the Mona Lisa?","options":["Pablo Picasso","Leonardo da Vinci","Vincent Van Gogh","Michelangelo"],"answer":"Leonardo da Vinci"},
        {"question":"Which organ pumps blood through the body?","options":["Lungs","Brain","Heart","Liver"],"answer":"Heart"},
        {"question":"Which country has the Great Pyramid of Giza?","options":["Mexico","Peru","Egypt","India"],"answer":"Egypt"},
        {"question":"What is 7 * 8?","options":["54","56","58","60"],"answer":"56"},
        {"question":"Which device is used to listen to sound?","options":["Microphone","Speaker","Earphone","Antenna"],"answer":"Earphone"},
        {"question":"Which is the smallest prime number?","options":["0","1","2","3"],"answer":"2"},
        {"question":"What does CPU stand for in computers?","options":["Central Processing Unit","Computer Personal Unit","Central Program Unit","Control Processing Unit"],"answer":"Central Processing Unit"}
    ]
    save_json(QUESTIONS_FILE, sample)

# ---------------- App ----------------
class QuizApp:
    def __init__(self, root):
        self.root = root
        root.title("Student Test — Quiz Game")
        # Try fullscreen; allow toggle with Esc
        try:
            root.attributes("-fullscreen", True)
            self.fullscreen = True
        except Exception:
            self.fullscreen = False
            try:
                root.state("zoomed")
            except Exception:
                pass
        root.bind("<Escape>", self.toggle_fullscreen)

        ensure_sample_questions()
        self.questions = load_json(QUESTIONS_FILE, [])
        self.highscores = load_json(HIGHSCORES_FILE, [])

        # Settings variables
        self.num_questions = tk.IntVar(value=min(DEFAULT_NUM, max(1, len(self.questions))))
        self.timer_enabled = tk.BooleanVar(value=True)
        self.time_per_question = tk.IntVar(value=DEFAULT_TIMER)

        # Runtime state
        self.current_index = 0
        self.total_questions = 0
        self.score = 0
        self.selected = tk.StringVar()
        self.timer_id = None
        self.remaining = 0
        self.qorder = []
        self.user_answers = []  # list of dicts for review

        # Build UI
        self.build_layout()
        self.show_main_menu()

    def toggle_fullscreen(self, event=None):
        try:
            self.fullscreen = not getattr(self, "fullscreen", False)
            self.root.attributes("-fullscreen", self.fullscreen)
        except Exception:
            if self.root.state() == "zoomed":
                self.root.state("normal")
            else:
                self.root.state("zoomed")

    def build_layout(self):
        # Header
        header = ttk.Frame(self.root, padding=12)
        header.pack(fill="x")
        ttk.Label(header, text="Student Test — Take Your Quiz", font=("Helvetica", 20, "bold")).pack(side="left")
        ttk.Label(header, text="(Esc to toggle fullscreen)", font=("Helvetica", 9)).pack(side="right")

        # Content area
        self.content = ttk.Frame(self.root, padding=12)
        self.content.pack(fill="both", expand=True)

        # Footer: progress + status
        footer = ttk.Frame(self.root, padding=8)
        footer.pack(fill="x")
        self.progress = ttk.Progressbar(footer, orient="horizontal", mode="determinate")
        self.progress.pack(fill="x", padx=6, pady=4)
        self.status = ttk.Label(footer, text="Ready")
        self.status.pack(side="left")

        # Page frame (dynamic)
        self.page = ttk.Frame(self.content, padding=8)
        self.page.pack(fill="both", expand=True)

    def update_spin_max(self):
        total = max(1, len(self.questions))
        if hasattr(self, "spin_num"):
            try:
                self.spin_num.config(to=total)
            except Exception:
                pass
        if self.num_questions.get() > total:
            self.num_questions.set(total)
        self.progress["maximum"] = self.num_questions.get()

    # -------- Main Menu --------
    def show_main_menu(self):
        # Reload questions from disk so external edits reflect
        self.questions = load_json(QUESTIONS_FILE, self.questions)
        self.update_spin_max()

        # clear page
        for w in self.page.winfo_children():
            w.destroy()

        left = ttk.Frame(self.page, padding=8)
        left.pack(side="left", fill="both", expand=True)
        right = ttk.Frame(self.page, padding=8)
        right.pack(side="right", fill="y")

        ttk.Label(left, text="Welcome to the Student Test Portal", font=("Helvetica", 16)).pack(anchor="w", pady=6)
        info = (
            "Instructions:\n"
            "- Choose how many questions you want for this test (1 to available questions).\n"
            "- Timer is optional. If enabled, each question has a countdown.\n"
            "- Click 'Start Test' to begin. Use 'Next' to move forward.\n"
            "- Review answers and save your score at the end."
        )
        ttk.Label(left, text=info, wraplength=600).pack(anchor="w", pady=8)
        ttk.Label(left, text=f"Questions available in bank: {len(self.questions)}", font=("Helvetica", 11, "italic")).pack(anchor="w", pady=6)

        # Controls on right
        ttk.Label(right, text="Test Settings", font=("Helvetica", 14)).pack(pady=6)
        nf = ttk.Frame(right); nf.pack(pady=6)
        ttk.Label(nf, text="Questions per test:").grid(row=0, column=0, sticky="w")
        total = max(1, len(self.questions))
        self.spin_num = ttk.Spinbox(nf, from_=1, to=total, textvariable=self.num_questions, width=6)
        self.spin_num.grid(row=0, column=1, padx=6)

        tf = ttk.Frame(right); tf.pack(pady=6)
        ttk.Checkbutton(tf, text="Enable timer (per question)", variable=self.timer_enabled).grid(row=0, column=0, sticky="w")
        ttk.Label(tf, text="Seconds:").grid(row=1, column=0, sticky="w")
        ttk.Spinbox(tf, from_=5, to=300, textvariable=self.time_per_question, width=6).grid(row=1, column=1, padx=6)

        btns = ttk.Frame(right); btns.pack(pady=12)
        ttk.Button(btns, text="Start Test", command=self.start_test, width=16).pack(pady=4)
        ttk.Button(btns, text="Add Question", command=self.show_add_question, width=16).pack(pady=4)
        ttk.Button(btns, text="View High Scores", command=self.show_highscores, width=16).pack(pady=4)
        ttk.Button(btns, text="Exit", command=self.root.quit, width=16).pack(pady=4)

        self.progress["maximum"] = self.num_questions.get()
        self.progress["value"] = 0
        self.status.config(text="Ready")

    # -------- Start Test --------
    def start_test(self):
        # reload questions before starting
        self.questions = load_json(QUESTIONS_FILE, self.questions)
        if not self.questions:
            messagebox.showinfo("No questions", "No questions available. Please add questions first.")
            return
        requested = max(1, min(self.num_questions.get(), len(self.questions)))
        self.total_questions = requested
        self.qorder = random.sample(range(len(self.questions)), k=self.total_questions)
        self.current_index = 0
        self.score = 0
        self.user_answers = []
        self.progress["maximum"] = self.total_questions
        self.progress["value"] = 0
        self.show_question()

    # -------- Question UI --------
    def show_question(self):
        for w in self.page.winfo_children():
            w.destroy()
        idx = self.qorder[self.current_index]
        qrec = self.questions[idx]
        self.selected.set("")

        card = ttk.Frame(self.page, padding=14, relief="groove")
        # center card
        card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.85, relheight=0.75)

        top = ttk.Frame(card); top.pack(fill="x")
        ttk.Label(top, text=f"Question {self.current_index+1} of {self.total_questions}", font=("Helvetica", 12, "bold")).pack(side="left")
        self.timer_lbl = ttk.Label(top, text="", font=("Helvetica", 12)); self.timer_lbl.pack(side="right")

        # question text (use root bg to avoid ttk frame bg mismatch)
        qtext = tk.Text(card, height=4, wrap="word", font=("Helvetica", 13), bd=0)
        qtext.insert("1.0", qrec.get("question", ""))
        qtext.configure(state="disabled", bg=self.root.cget("bg"))
        qtext.pack(fill="x", pady=8)

        opts_frame = ttk.Frame(card); opts_frame.pack(fill="both", expand=True, pady=6)
        opts = list(qrec.get("options", [])); random.shuffle(opts)
        self.correct = qrec.get("answer")

        # numbered options
        for i, opt in enumerate(opts, start=1):
            txt = f"{i}. {opt}"
            r = ttk.Radiobutton(opts_frame, text=txt, variable=self.selected, value=opt)
            r.pack(fill="x", pady=6, padx=8, anchor="w")

        bottom = ttk.Frame(card); bottom.pack(fill="x", pady=8)
        ttk.Button(bottom, text="Next", command=self.on_next, width=14).pack(side="left", padx=6)
        ttk.Button(bottom, text="Skip", command=self.on_skip, width=10).pack(side="left", padx=6)
        ttk.Button(bottom, text="Quit Test", command=self.on_quit, width=12).pack(side="right", padx=6)

        self.progress["value"] = self.current_index
        self.status.config(text=f"Score: {self.score} | Answered: {len(self.user_answers)} / {self.total_questions}")

        if self.timer_enabled.get():
            self.remaining = self.time_per_question.get()
            self.update_timer()
            self.countdown()
        else:
            self.timer_lbl.config(text="")

    def update_timer(self):
        self.timer_lbl.config(text=f"Time left: {self.remaining}s")

    def countdown(self):
        self.update_timer()
        if self.remaining <= 0:
            # timed out -> record as skipped with timed_out flag
            self.record_answer(None, timed_out=True)
            self.root.after(200, self.advance)
            return
        self.remaining -= 1
        self.timer_id = self.root.after(1000, self.countdown)

    def record_answer(self, selected, timed_out=False):
        q = self.questions[self.qorder[self.current_index]]["question"]
        entry = {"question": q, "selected": selected, "correct": self.correct, "timed_out": timed_out}
        self.user_answers.append(entry)
        if selected is not None and selected == self.correct:
            self.score += 1

    def on_next(self):
        chosen = self.selected.get()
        if chosen == "":
            if not messagebox.askyesno("No selection", "You haven't selected an option. Skip this question?"):
                return
            self.record_answer(None)
        else:
            self.record_answer(chosen)
        self.advance()

    def on_skip(self):
        self.record_answer(None)
        self.advance()

    def advance(self):
        if self.timer_id:
            try:
                self.root.after_cancel(self.timer_id)
            except Exception:
                pass
            self.timer_id = None
        self.current_index += 1
        self.progress["value"] = self.current_index
        if self.current_index >= self.total_questions:
            self.show_results()
        else:
            self.show_question()

    def on_quit(self):
        if messagebox.askyesno("Quit", "Quit test and return to menu? Progress will be lost."):
            if self.timer_id:
                try:
                    self.root.after_cancel(self.timer_id)
                except Exception:
                    pass
                self.timer_id = None
            self.show_main_menu()

    # -------- Results & Review --------
    def show_results(self):
        for w in self.page.winfo_children():
            w.destroy()
        f = ttk.Frame(self.page, padding=12)
        f.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.7, relheight=0.6)
        ttk.Label(f, text="Test Results", font=("Helvetica", 16, "bold")).pack(pady=8)
        ttk.Label(f, text=f"Score: {self.score} / {self.total_questions}", font=("Helvetica", 14)).pack(pady=6)
        pct = int((self.score / self.total_questions) * 100) if self.total_questions else 0
        ttk.Label(f, text=f"Percentage: {pct}%", font=("Helvetica", 12)).pack(pady=6)

        b = ttk.Frame(f); b.pack(pady=12)
        ttk.Button(b, text="Save Score", command=self.save_score, width=14).pack(side="left", padx=6)
        ttk.Button(b, text="Review Answers", command=self.show_review, width=14).pack(side="left", padx=6)
        ttk.Button(b, text="Back to Menu", command=self.show_main_menu, width=14).pack(side="left", padx=6)

        self.status.config(text="Test completed")

    def save_score(self):
        name = simpledialog.askstring("Save Score", "Enter name to save score:")
        if name:
            rec = {"name": name, "score": self.score, "total": self.total_questions, "time": int(time.time())}
            self.highscores.append(rec)
            self.highscores = sorted(self.highscores, key=lambda x: (x["score"], x["time"]), reverse=True)[:50]
            save_json(HIGHSCORES_FILE, self.highscores)
            messagebox.showinfo("Saved", "Score saved to highscores.")

    def show_review(self):
        for w in self.page.winfo_children():
            w.destroy()
        frame = ttk.Frame(self.page, padding=8)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Review Answers", font=("Helvetica", 16, "bold")).pack(pady=8)

        canvas = tk.Canvas(frame)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set, height=420)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for i, entry in enumerate(self.user_answers, start=1):
            card = ttk.Frame(inner, padding=8, relief="ridge")
            card.pack(fill="x", pady=6, padx=6)
            ttk.Label(card, text=f"{i}. {entry['question']}", font=("Helvetica", 11, "bold"), wraplength=900).pack(anchor="w")
            sel = entry["selected"] if entry["selected"] is not None else "(No answer)"
            timed = " (timed out)" if entry.get("timed_out") else ""
            ttk.Label(card, text=f"Your answer: {sel}{timed}").pack(anchor="w", pady=2)
            ttk.Label(card, text=f"Correct answer: {entry['correct']}").pack(anchor="w", pady=2)
            if entry["selected"] == entry["correct"]:
                ttk.Label(card, text="Result: Correct", foreground="green").pack(anchor="w", pady=2)
            else:
                ttk.Label(card, text="Result: Incorrect", foreground="red").pack(anchor="w", pady=2)

        ttk.Button(frame, text="Back to Results", command=self.show_results).pack(pady=8)

    # -------- Highscores & Add question --------
    def show_highscores(self):
        for w in self.page.winfo_children():
            w.destroy()
        frame = ttk.Frame(self.page, padding=8)
        frame.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.6, relheight=0.6)
        ttk.Label(frame, text="High Scores", font=("Helvetica", 16, "bold")).pack(pady=8)

        cols = ("name", "score", "total")
        tree = ttk.Treeview(frame, columns=cols, show="headings", height=12)
        for c in cols:
            tree.heading(c, text=c.title())
        tree.column("name", width=220)
        tree.column("score", width=80)
        tree.column("total", width=80)
        tree.pack(pady=6)

        for rec in self.highscores:
            tree.insert("", "end", values=(rec.get("name"), rec.get("score"), rec.get("total")))

        btns = ttk.Frame(frame); btns.pack(pady=8)
        ttk.Button(btns, text="Clear Highscores", command=self.clear_highscores).pack(side="left", padx=6)
        ttk.Button(btns, text="Back", command=self.show_main_menu).pack(side="left", padx=6)

    def clear_highscores(self):
        if messagebox.askyesno("Confirm", "Clear highscores?"):
            self.highscores = []
            save_json(HIGHSCORES_FILE, self.highscores)
            self.show_highscores()

    def show_add_question(self):
        for w in self.page.winfo_children():
            w.destroy()
        frm = ttk.Frame(self.page, padding=8)
        frm.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.7, relheight=0.7)
        ttk.Label(frm, text="Add New Question", font=("Helvetica", 14, "bold")).pack(pady=6)
        ttk.Label(frm, text="Question:").pack(anchor="w", pady=4)
        qtxt = tk.Text(frm, height=4)
        qtxt.pack(fill="x", pady=4)

        opts = []
        for i in range(4):
            ttk.Label(frm, text=f"Option {i+1}:").pack(anchor="w", pady=2)
            e = ttk.Entry(frm)
            e.pack(fill="x", pady=2)
            opts.append(e)

        ttk.Label(frm, text="Correct option (exact match):").pack(anchor="w", pady=4)
        ans = ttk.Entry(frm)
        ans.pack(fill="x", pady=2)

        def add():
            q = qtxt.get("1.0", "end").strip()
            olist = [e.get().strip() for e in opts if e.get().strip()]
            a = ans.get().strip()
            if not q or len(olist) < 2 or not a:
                messagebox.showwarning("Invalid", "Provide question, at least 2 options, and the correct answer.")
                return
            if a not in olist:
                messagebox.showwarning("Invalid", "Correct answer must exactly match one of the options.")
                return
            current = load_json(QUESTIONS_FILE, [])
            current.append({"question": q, "options": olist, "answer": a})
            save_json(QUESTIONS_FILE, current)
            # update in-memory questions and spinbox max
            self.questions = current
            self.update_spin_max()
            messagebox.showinfo("Added", "Question added successfully.")
            self.show_main_menu()

        btns = ttk.Frame(frm); btns.pack(pady=8)
        ttk.Button(btns, text="Add Question", command=add, width=14).pack(side="left", padx=6)
        ttk.Button(btns, text="Back", command=self.show_main_menu, width=14).pack(side="left", padx=6)

# ---------------- run ----------------
def main():
    if not HIGHSCORES_FILE.exists():
        save_json(HIGHSCORES_FILE, [])
    root = tk.Tk()
    app = QuizApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
