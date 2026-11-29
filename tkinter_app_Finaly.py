# -*- coding: utf-8 -*-
"""
جعبه لایتنر - نسخه دسکتاپ پایتون (Tkinter)
داده‌ها در مسیر Z:\\MYLitner\\leitner_data.json ذخیره می‌شوند.
"""

import json
import os
import random
import time
import tkinter as tk
from tkinter import ttk, messagebox


# ----------------------- مسیر داده (قابل تنظیم) -----------------------
# مسیر مورد نظر کاربر روی ویندوز
CUSTOM_DATA_DIR = r"Z:\MYLitner"


def _get_data_dir():
    """
    مسیر ذخیره‌سازی داده‌ها را برمی‌گرداند.
    اول تلاش می‌کند پوشه Z:\\MYLitner را بسازد/استفاده کند؛
    اگر درایو Z: در دسترس نبود، به پوشه کاربر (~/LeitnerAppData) برمی‌گردد.
    """
    # ۱) تلاش برای مسیر دلخواه
    try:
        if not os.path.exists(CUSTOM_DATA_DIR):
            os.makedirs(CUSTOM_DATA_DIR)
        # تست دسترسی نوشتن
        test_file = os.path.join(CUSTOM_DATA_DIR, ".write_test")
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(test_file)
        return CUSTOM_DATA_DIR
    except Exception:
        pass  # اگر نشد، سراغ مسیر جایگزین می‌رویم

    # ۲) مسیر جایگزین: پوشه کاربر
    home = os.path.expanduser("~")
    data_dir = os.path.join(home, "LeitnerAppData")
    try:
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        return data_dir
    except Exception:
        return home


DATA_FILE = os.path.join(_get_data_dir(), "leitner_data.json")

INTERVALS = [1, 3, 7, 14, 30]  # روز
LABELS = ["هر ۱ روز", "هر ۳ روز", "هر ۷ روز", "هر ۱۴ روز", "هر ۳۰ روز"]
DAY_MS = 86400000

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(n):
    """تبدیل عدد به رقم فارسی"""
    return str(n).translate(FA_DIGITS)


def now_ms():
    return int(time.time() * 1000)


# ----------------------- مدل داده -----------------------
class Store:
    def __init__(self):
        self.cards = []
        self.stats = {"right": 0, "wrong": 0}
        self.load()

    def load(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                self.cards = d.get("cards", [])
                self.stats = d.get("stats", {"right": 0, "wrong": 0})
            except Exception:
                pass

    def save(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump({"cards": self.cards, "stats": self.stats}, f,
                          ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("خطا در ذخیره", str(e))

    def due_cards(self):
        t = now_ms()
        return [c for c in self.cards if c["due"] <= t]


# ----------------------- اپلیکیشن -----------------------
class LeitnerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.store = Store()
        self.session = None  # dict: queue, idx, r, w
        self.reset_armed = False

        self.title("جعبه لایتنر")
        self.geometry("780x640")
        self.minsize(560, 500)
        self.configure(bg="#f7f7f8")

        self._build_ui()
        self.refresh_stats()
        self.render_idle()

    # ---------------- ساخت رابط ----------------
    def _build_ui(self):
        # سربرگ
        header = tk.Frame(self, bg="#f7f7f8")
        header.pack(fill="x", padx=16, pady=(16, 4))

        left = tk.Frame(header, bg="#f7f7f8")
        left.pack(side="right", anchor="e")
        tk.Label(left, text="جعبه لایتنر", font=("Tahoma", 16, "bold"),
                 bg="#f7f7f8", fg="#1a1a1a").pack(anchor="e")
        tk.Label(left, text="یادگیری تکراری با فاصلهٔ زمانی", font=("Tahoma", 9),
                 bg="#f7f7f8", fg="#777").pack(anchor="e")

        stats = tk.Frame(header, bg="#f7f7f8")
        stats.pack(side="left")
        self.lbl_total = self._stat_box(stats, "کارت")
        self.lbl_due = self._stat_box(stats, "معوقه")
        self.lbl_ret = self._stat_box(stats, "تسلط")

        # تب‌ها
        self.tabs = tk.Frame(self, bg="#f7f7f8")
        self.tabs.pack(fill="x", padx=16, pady=(8, 0))
        self.tab_buttons = {}
        for key, label in [("review", "مرور"), ("boxes", "جعبه‌ها"),
                           ("add", "کارت جدید"), ("manage", "مدیریت")]:
            b = tk.Button(self.tabs, text=label, relief="flat", bd=0,
                          bg="#f7f7f8", fg="#666", font=("Tahoma", 10),
                          padx=14, pady=8, cursor="hand2",
                          command=lambda k=key: self.switch_tab(k))
            b.pack(side="right")
            self.tab_buttons[key] = b
        tk.Frame(self, bg="#e0e0e0", height=1).pack(fill="x", padx=16)

        # محتوا
        self.content = tk.Frame(self, bg="#f7f7f8")
        self.content.pack(fill="both", expand=True, padx=16, pady=12)

        # چهار صفحه
        self.views = {}
        self.views["review"] = self._build_review()
        self.views["boxes"] = self._build_boxes()
        self.views["add"] = self._build_add()
        self.views["manage"] = self._build_manage()

        self.current_view = "review"
        self.switch_tab("review")

    def _stat_box(self, parent, label):
        f = tk.Frame(parent, bg="#f7f7f8", padx=8)
        f.pack(side="right")
        b = tk.Label(f, text="۰", font=("Tahoma", 14, "bold"),
                     bg="#f7f7f8", fg="#1a1a1a")
        b.pack()
        tk.Label(f, text=label, font=("Tahoma", 8),
                 bg="#f7f7f8", fg="#777").pack()
        return b

    # ---------------- صفحه مرور ----------------
    def _build_review(self):
        frame = tk.Frame(self.content, bg="#f7f7f8")

        self.review_idle = tk.Frame(frame, bg="#f7f7f8")
        self.review_idle.pack(fill="both", expand=True)

        self.review_run = tk.Frame(frame, bg="#f7f7f8")

        # پیشرفت
        self.prog_txt = tk.Label(self.review_run, text="", font=("Tahoma", 9),
                                 bg="#f7f7f8", fg="#888", anchor="e")
        self.prog_txt.pack(fill="x")
        self.prog_bar = ttk.Progressbar(self.review_run, mode="determinate")
        self.prog_bar.pack(fill="x", pady=(2, 12))

        # کارت
        self.card_frame = tk.Frame(self.review_run, bg="#ffffff",
                                   highlightbackground="#e0e0e0",
                                   highlightthickness=1, bd=0)
        self.card_frame.pack(fill="both", expand=True, pady=4)
        self.card_frame.configure(height=200)
        self.card_frame.pack_propagate(False)

        self.f_tag = tk.Label(self.card_frame, text="", font=("Tahoma", 9),
                              bg="#ffffff", fg="#888")
        self.f_tag.pack(pady=(16, 4))
        self.f_text = tk.Label(self.card_frame, text="", font=("Tahoma", 14),
                               bg="#ffffff", fg="#1a1a1a", wraplength=600,
                               justify="center")
        self.f_text.pack(expand=True, padx=20)
        self.f_hint = tk.Label(self.card_frame,
                               text="برای دیدن پاسخ دکمهٔ «نمایش پاسخ» را بزنید",
                               font=("Tahoma", 9), bg="#ffffff", fg="#888")
        self.f_hint.pack(pady=(4, 16))

        # دکمه نمایش پاسخ
        self.btn_show = tk.Button(self.review_run, text="نمایش پاسخ",
                                  font=("Tahoma", 10), bg="#1a1a1a", fg="#fff",
                                  relief="flat", padx=20, pady=6, cursor="hand2",
                                  command=self.show_answer)
        self.btn_show.pack(pady=8)

        # دکمه‌های پاسخ
        self.answer_row = tk.Frame(self.review_run, bg="#f7f7f8")
        self.btn_wrong = tk.Button(self.answer_row, text="نمی‌دانم · جعبه ۱",
                                   font=("Tahoma", 10), bg="#ffffff", fg="#c02626",
                                   relief="flat", padx=16, pady=6, cursor="hand2",
                                   highlightbackground="#e3b3b3", highlightthickness=1,
                                   command=self.answer_wrong)
        self.btn_wrong.pack(side="right", padx=4)
        self.btn_right = tk.Button(self.answer_row, text="بلدم · جعبه بعدی",
                                   font=("Tahoma", 10), bg="#1a1a1a", fg="#fff",
                                   relief="flat", padx=16, pady=6, cursor="hand2",
                                   command=self.answer_right)
        self.btn_right.pack(side="right", padx=4)

        tk.Button(self.review_run, text="پایان جلسه", font=("Tahoma", 9),
                  bg="#f7f7f8", fg="#555", relief="flat", cursor="hand2",
                  command=self.end_session).pack(pady=8)

        # پایان جلسه
        self.review_done = tk.Frame(frame, bg="#f7f7f8")
        self.done_label = tk.Label(self.review_done, text="", font=("Tahoma", 12),
                                   bg="#f7f7f8", fg="#1a1a1a")
        self.done_label.pack(pady=40)
        tk.Button(self.review_done, text="بازگشت", font=("Tahoma", 10),
                  bg="#1a1a1a", fg="#fff", relief="flat", padx=24, pady=6,
                  cursor="hand2", command=self.render_idle).pack()

        return frame

    # ---------------- صفحه جعبه‌ها ----------------
    def _build_boxes(self):
        frame = tk.Frame(self.content, bg="#f7f7f8")
        self.boxes_grid = tk.Frame(frame, bg="#f7f7f8")
        self.boxes_grid.pack(fill="x")
        self.box_buttons = []
        for i in range(1, 6):
            b = tk.Frame(self.boxes_grid, bg="#ffffff",
                         highlightbackground="#e0e0e0", highlightthickness=1,
                         cursor="hand2")
            b.grid(row=0, column=i - 1, padx=4, pady=4, sticky="nsew")
            self.boxes_grid.columnconfigure(i - 1, weight=1)
            num = tk.Label(b, text=fa(i), font=("Tahoma", 12, "bold"),
                           bg="#1a1a1a", fg="#fff", width=3)
            num.pack(pady=(10, 6))
            cnt = tk.Label(b, text="۰", font=("Tahoma", 14, "bold"),
                           bg="#ffffff", fg="#1a1a1a")
            cnt.pack()
            lbl = tk.Label(b, text=LABELS[i - 1], font=("Tahoma", 8),
                           bg="#ffffff", fg="#777")
            lbl.pack(pady=(0, 4))
            due = tk.Label(b, text="", font=("Tahoma", 8), bg="#ffffff", fg="#92600a")
            due.pack(pady=(0, 10))
            b.bind("<Button-1>", lambda e, n=i: self.show_box_cards(n))
            num.bind("<Button-1>", lambda e, n=i: self.show_box_cards(n))
            cnt.bind("<Button-1>", lambda e, n=i: self.show_box_cards(n))
            lbl.bind("<Button-1>", lambda e, n=i: self.show_box_cards(n))
            self.box_buttons.append((b, num, cnt, lbl, due))

        self.box_detail = tk.Frame(frame, bg="#f7f7f8")
        self.box_detail.pack(fill="both", expand=True, pady=(8, 0))
        self.box_list = tk.Frame(self.box_detail, bg="#f7f7f8")
        self.box_list.pack(fill="both", expand=True)
        self.box_list.pack_forget()
        return frame

    # ---------------- صفحه افزودن ----------------
    def _build_add(self):
        frame = tk.Frame(self.content, bg="#f7f7f8")
        panel = tk.Frame(frame, bg="#ffffff", highlightbackground="#e0e0e0",
                         highlightthickness=1)
        panel.pack(fill="x", pady=4)

        tk.Label(panel, text="روی کارت (پرسش)", font=("Tahoma", 9),
                 bg="#ffffff", fg="#666", anchor="e").pack(fill="x", padx=12, pady=(12, 2))
        self.in_front = tk.Text(panel, height=2, font=("Tahoma", 10), wrap="word")
        self.in_front.pack(fill="x", padx=12)

        tk.Label(panel, text="پشت کارت (پاسخ)", font=("Tahoma", 9),
                 bg="#ffffff", fg="#666", anchor="e").pack(fill="x", padx=12, pady=(8, 2))
        self.in_back = tk.Text(panel, height=2, font=("Tahoma", 10), wrap="word")
        self.in_back.pack(fill="x", padx=12)

        tk.Label(panel, text="برچسب (اختیاری)", font=("Tahoma", 9),
                 bg="#ffffff", fg="#666", anchor="e").pack(fill="x", padx=12, pady=(8, 2))
        self.in_tag = tk.Entry(panel, font=("Tahoma", 10))
        self.in_tag.pack(fill="x", padx=12)

        row = tk.Frame(panel, bg="#ffffff")
        row.pack(fill="x", padx=12, pady=12)
        tk.Button(row, text="افزودن کارت", font=("Tahoma", 10), bg="#1a1a1a",
                  fg="#fff", relief="flat", padx=20, pady=6, cursor="hand2",
                  command=self.add_card).pack(side="right")
        self.add_msg = tk.Label(row, text="", font=("Tahoma", 9),
                                bg="#ffffff", fg="#888")
        self.add_msg.pack(side="right", padx=12)

        # Ctrl+Enter برای افزودن
        for w in (self.in_front, self.in_back):
            w.bind("<Control-Return>", lambda e: self.add_card())
            w.bind("<Command-Return>", lambda e: self.add_card())
        return frame

    # ---------------- صفحه مدیریت ----------------
    def _build_manage(self):
        frame = tk.Frame(self.content, bg="#f7f7f8")
        top = tk.Frame(frame, bg="#f7f7f8")
        top.pack(fill="x", pady=(0, 8))
        self.man_count = tk.Label(top, text="", font=("Tahoma", 9),
                                  bg="#f7f7f8", fg="#888")
        self.man_count.pack(side="right")
        self.btn_reset = tk.Button(top, text="ریست کامل", font=("Tahoma", 9),
                                   bg="#ffffff", fg="#c02626", relief="flat",
                                   padx=12, pady=4, cursor="hand2",
                                   highlightbackground="#e3b3b3",
                                   highlightthickness=1,
                                   command=self.reset_all)
        self.btn_reset.pack(side="left")

        # اسکرول
        canvas = tk.Canvas(frame, bg="#f7f7f8", highlightthickness=0)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        self.man_inner = tk.Frame(canvas, bg="#f7f7f8")
        self.man_inner.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.man_inner, anchor="ne")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="right", fill="both", expand=True)
        scroll.pack(side="left", fill="y")
        return frame

    # ---------------- ناوبری ----------------
    def switch_tab(self, key):
        for k, b in self.tab_buttons.items():
            if k == key:
                b.configure(bg="#ffffff", fg="#1a1a1a", font=("Tahoma", 10, "bold"))
            else:
                b.configure(bg="#f7f7f8", fg="#666", font=("Tahoma", 10))
        for k, v in self.views.items():
            v.pack_forget()
        self.views[key].pack(fill="both", expand=True)
        self.current_view = key
        if key == "boxes":
            self.render_boxes()
        elif key == "manage":
            self.render_manage()
        elif key == "review" and not self.session:
            self.render_idle()

    # ---------------- آمار ----------------
    def refresh_stats(self):
        self.lbl_total.configure(text=fa(len(self.store.cards)))
        self.lbl_due.configure(text=fa(len(self.store.due_cards())))
        t = self.store.stats["right"] + self.store.stats["wrong"]
        if t:
            self.lbl_ret.configure(
                text=fa(round(self.store.stats["right"] / t * 100)) + "٪")
        else:
            self.lbl_ret.configure(text="—")

    # ---------------- صفحه مرور: idle ----------------
    def render_idle(self):
        self.session = None
        for w in self.review_idle.winfo_children():
            w.destroy()
        self.review_run.pack_forget()
        self.review_done.pack_forget()
        self.review_idle.pack(fill="both", expand=True)

        n = len(self.store.due_cards())
        if len(self.store.cards) == 0:
            msg = "هنوز کارتی ندارید"
            sub = "از تب «کارت جدید» شروع کنید، یا ۵ کارت نمونه بارگذاری کنید."
            btn_text, cb = "بارگذاری ۵ کارت نمونه", self.load_sample
        elif n == 0:
            msg = "کارت معوقه‌ای ندارید"
            sub = "همه‌چیز به‌روز است؛ برای مرور زودتر «مرور همه» را بزنید."
            btn_text, cb = "مرور همه (%s)" % fa(len(self.store.cards)), self.review_all
        else:
            msg = "%s کارت برای مرور آماده است" % fa(n)
            sub = "طبق برنامهٔ لایتنر نوبت تکرار آن‌ها رسیده."
            btn_text, cb = "شروع مرور (%s کارت)" % fa(n), self.start_due

        tk.Label(self.review_idle, text=msg, font=("Tahoma", 13, "bold"),
                 bg="#f7f7f8", fg="#1a1a1a").pack(pady=(40, 4))
        tk.Label(self.review_idle, text=sub, font=("Tahoma", 9),
                 bg="#f7f7f8", fg="#555").pack()
        tk.Button(self.review_idle, text=btn_text, font=("Tahoma", 10),
                  bg="#1a1a1a", fg="#fff", relief="flat", padx=24, pady=8,
                  cursor="hand2", command=cb).pack(pady=24)

    # ---------------- شروع جلسه ----------------
    def start_due(self):
        self.start_session(self.store.due_cards())

    def review_all(self):
        self.start_session(list(self.store.cards))

    def start_session(self, lst):
        if not lst:
            messagebox.showinfo("مرور", "کارتی برای مرور نیست.")
            return
        queue = lst[:]
        random.shuffle(queue)
        self.session = {"queue": queue, "idx": 0, "r": 0, "w": 0}
        self.review_idle.pack_forget()
        self.review_done.pack_forget()
        self.review_run.pack(fill="both", expand=True)
        self.next_card()

    def next_card(self):
        s = self.session
        if not s or s["idx"] >= len(s["queue"]):
            self.end_session()
            return
        c = s["queue"][s["idx"]]
        self.f_tag.configure(text=(c.get("tag", "") + " · " if c.get("tag") else "") +
                                  "جعبه " + fa(c["box"]))
        self.f_text.configure(text=c["front"])
        self.btn_show.pack(pady=8)
        self.answer_row.pack_forget()
        total = len(s["queue"])
        self.prog_txt.configure(text="کارت %s از %s" % (fa(s["idx"] + 1), fa(total)))
        self.prog_bar["value"] = s["idx"] / total * 100

    def show_answer(self):
        if not self.session:
            return
        c = self.session["queue"][self.session["idx"]]
        self.f_text.configure(text=c["back"])
        self.f_tag.configure(text="پاسخ")
        self.btn_show.pack_forget()
        self.answer_row.pack(pady=4)

    def answer_right(self):
        s = self.session
        if not s:
            return
        c = s["queue"][s["idx"]]
        c["box"] = min(5, c["box"] + 1)
        c["due"] = now_ms() + INTERVALS[c["box"] - 1] * DAY_MS
        self.store.stats["right"] += 1
        s["r"] += 1
        s["idx"] += 1
        self.store.save()
        self.refresh_stats()
        self.next_card()

    def answer_wrong(self):
        s = self.session
        if not s:
            return
        c = s["queue"][s["idx"]]
        c["box"] = 1
        c["due"] = now_ms() + INTERVALS[0] * DAY_MS
        self.store.stats["wrong"] += 1
        s["w"] += 1
        s["idx"] += 1
        self.store.save()
        self.refresh_stats()
        self.next_card()

    def end_session(self):
        s = self.session
        self.review_run.pack_forget()
        self.session = None
        self.refresh_stats()
        if s and (s["r"] + s["w"]) > 0:
            self.done_label.configure(
                text="%s پاسخ درست · %s پاسخ نادرست" % (fa(s["r"]), fa(s["w"])))
            self.review_done.pack(fill="both", expand=True)
        else:
            self.render_idle()

    # ---------------- نمونه ----------------
    def load_sample(self):
        t = now_ms()
        samples = [
            ("apple", "سیب", "انگلیسی"),
            ("book", "کتاب", "انگلیسی"),
            ("water", "آب", "انگلیسی"),
            ("سازندهٔ جعبه لایتنر کیست؟", "سباستین لایتنر، روش‌نامه‌نویس آلمانی", "تاریخچه"),
            ("اصل تکرار با فاصله چیست؟", "بازبینی مطالب در فاصله‌های رو به رشد", "روش"),
        ]
        for i, (f, b, tag) in enumerate(samples):
            self.store.cards.append({
                "id": "c%d_%d" % (t, i),
                "front": f, "back": b, "tag": tag,
                "box": 1, "due": t - i * DAY_MS // 2, "created": t
            })
        self.store.save()
        self.refresh_stats()
        self.render_idle()

    # ---------------- جعبه‌ها ----------------
    def render_boxes(self):
        t = now_ms()
        for i in range(1, 6):
            bc = [c for c in self.store.cards if c["box"] == i]
            bd = len([c for c in bc if c["due"] <= t])
            b, num, cnt, lbl, due = self.box_buttons[i - 1]
            cnt.configure(text=fa(len(bc)))
            due.configure(text=(fa(bd) + " معوق") if bd else "")

    def show_box_cards(self, box_no):
        for w in self.box_list.winfo_children():
            w.destroy()
        lst = [c for c in self.store.cards if c["box"] == box_no]
        if not lst:
            tk.Label(self.box_list, text="کارتی در این جعبه نیست.",
                     font=("Tahoma", 9), bg="#f7f7f8", fg="#888").pack(pady=12)
        else:
            for c in lst:
                row = tk.Frame(self.box_list, bg="#ffffff",
                               highlightbackground="#eee", highlightthickness=1)
                row.pack(fill="x", pady=2)
                tk.Button(row, text="حذف", font=("Tahoma", 8), bg="#ffffff",
                          fg="#c02626", relief="flat", cursor="hand2",
                          command=lambda cid=c["id"]: self.delete_card(cid)).pack(side="left", padx=4)
                tk.Label(row, text=c["front"], font=("Tahoma", 10), bg="#ffffff",
                         fg="#1a1a1a", anchor="e").pack(side="right", fill="x",
                                                        expand=True, padx=8, pady=4)
        self.box_list.pack(fill="both", expand=True)

    # ---------------- مدیریت ----------------
    def render_manage(self):
        for w in self.man_inner.winfo_children():
            w.destroy()
        self.man_count.configure(text=fa(len(self.store.cards)) + " کارت")
        if not self.store.cards:
            tk.Label(self.man_inner, text="لیست خالی است", font=("Tahoma", 10),
                     bg="#f7f7f8", fg="#555").pack(pady=20)
            return
        ordered = sorted(self.store.cards, key=lambda c: (c["box"], c["due"]))
        for c in ordered:
            row = tk.Frame(self.man_inner, bg="#ffffff",
                           highlightbackground="#eee", highlightthickness=1)
            row.pack(fill="x", pady=1)
            tk.Button(row, text="حذف", font=("Tahoma", 8), bg="#ffffff",
                      fg="#c02626", relief="flat", cursor="hand2",
                      command=lambda cid=c["id"]: self.delete_card(cid)).pack(side="left", padx=4)
            tk.Label(row, text=c["front"], font=("Tahoma", 10), bg="#ffffff",
                     fg="#1a1a1a", anchor="e").pack(side="right", fill="x",
                                                    expand=True, padx=8, pady=4)
            tk.Label(row, text="جعبه " + fa(c["box"]), font=("Tahoma", 8),
                     bg="#efefef", fg="#666", padx=6).pack(side="right", padx=6)

    def delete_card(self, cid):
        self.store.cards = [c for c in self.store.cards if c["id"] != cid]
        self.store.save()
        self.refresh_stats()
        self.render_boxes()
        self.render_manage()

    def reset_all(self):
        if not self.reset_armed:
            self.reset_armed = True
            self.btn_reset.configure(text="مطمئنید؟ دوباره بزنید")
            self.after(2500, self._disarm_reset)
            return
        self.store.cards = []
        self.store.stats = {"right": 0, "wrong": 0}
        self.store.save()
        self.reset_armed = False
        self.btn_reset.configure(text="ریست کامل")
        self.refresh_stats()
        self.render_idle()
        self.render_boxes()
        self.render_manage()

    def _disarm_reset(self):
        self.reset_armed = False
        self.btn_reset.configure(text="ریست کامل")

    # ---------------- افزودن کارت ----------------
    def add_card(self):
        f = self.in_front.get("1.0", "end").strip()
        b = self.in_back.get("1.0", "end").strip()
        tag = self.in_tag.get().strip()
        if not f or not b:
            self.add_msg.configure(text="هر دو طرف کارت لازم است", fg="#c02626")
            return
        self.store.cards.append({
            "id": "c%d_%s" % (now_ms(), random.randint(1000, 9999)),
            "front": f, "back": b, "tag": tag,
            "box": 1, "due": now_ms(), "created": now_ms()
        })
        self.store.save()
        self.in_front.delete("1.0", "end")
        self.in_back.delete("1.0", "end")
        self.in_tag.delete(0, "end")
        self.add_msg.configure(text="کارت اضافه شد", fg="#2a7a2a")
        self.in_front.focus_set()
        self.refresh_stats()
        self.render_boxes()


if __name__ == "__main__":
    app = LeitnerApp()
    app.mainloop()
