"""Daily Health Tracker - Python / NiceGUI

Install:  pip install "nicegui>=3.0"
Run:      python health_tracker.py
Open:     http://localhost:8080
"""
import json
import random
from datetime import datetime

from nicegui import ui

CSS = """
* { box-sizing: border-box; }
body { margin:0; padding:20px; font-family:Arial,sans-serif; background:#f5f8f6; color:#263b32; }
.nicegui-content { display:block; padding:0; }
.container { max-width:1100px; margin:auto; }
h-1, h-2, h-3 { display:block; }
.h1 { color:#174d3d; font-size:2em; font-weight:bold; line-height:1.3; margin:20px 0 5px; }
.h2 { color:#174d3d; font-size:1.5em; font-weight:bold; line-height:1.3; margin:0 0 16px; }
.h3 { color:#174d3d; font-size:1.17em; font-weight:bold; margin:14px 0 10px; }
.p { margin:12px 0; line-height:1.4; }
.subtitle { color:#718078; margin:0 0 25px; }
.card { background:white; padding:22px; border-radius:16px; box-shadow:0 4px 15px rgba(0,0,0,.05); margin-bottom:18px; }
.menu-grid, .dashboard { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:18px; }
.menu-card { cursor:pointer; border:1px solid #e6eee9; transition:.2s; min-height:145px; }
.menu-card:hover { transform:translateY(-3px); border-color:#75b99a; }
.menu-icon { font-size:32px; }
.btn { background:#174d3d; color:white; border-radius:9px; padding:9px 18px; margin-top:8px; font-size:14px; min-height:0; }
.btn:hover { background:#236b53; }
.back { background:#e5f2eb; color:#174d3d; margin-bottom:18px; }
.back:hover { color:white; }
.field { width:100%; margin:8px 0; }
.field .q-field__control { border-radius:9px; background:white; }
.progress { height:12px; background:#e8efeb; border-radius:20px; overflow:hidden; margin:13px 0; }
.progress-bar { height:100%; background:#43a876; border-radius:20px; transition:width .5s ease; }
.result { color:#527564; font-weight:bold; margin-top:12px; line-height:1.5; }
.tip { background:#e5f2eb; border-inline-start:5px solid #5b9b79; padding:18px; border-radius:12px; margin-bottom:18px; }
.sleep-row { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; }
.note { color:#718078; font-size:13px; line-height:1.5; margin-top:12px; }
.challenge { background:#f0f7f2; border-radius:12px; padding:15px; margin-top:12px; }
.divider { border-top:1px solid #e5eee8; margin:22px 0; }
@media (max-width:700px) { body { padding:12px; } .menu-grid, .dashboard { grid-template-columns:1fr; } }
"""

TIPS = [
    ("Remember to drink water regularly throughout the day.", "تذكر شرب الماء بانتظام خلال اليوم."),
    ("Taking short movement breaks can help you stay active.", "أخذ فترات قصيرة للحركة يساعدك على البقاء نشيطًا."),
    ("A regular sleep schedule can support your daily routine.", "الالتزام بجدول نوم منتظم يساعد في تنظيم يومك."),
    ("Take breaks from screens during long study sessions.", "خذ استراحات من الشاشات أثناء الدراسة لفترات طويلة."),
    ("Enjoy a variety of nutritious foods every day.", "احرص على تناول أطعمة متنوعة ومغذية كل يوم."),
]
STEPS_GOAL = 10000
WATER_GOAL = 8

ASK_PERMISSION = """async () => {
    emit("Notification" in window ? await Notification.requestPermission() : "unsupported");
}"""


def div(cls=""):
    return ui.element("div").classes(cls)


@ui.page("/")
def index():
    # State is kept separately for every open tab.
    s = {
        "lang": "en", "page": "menu", "tip": random.randrange(len(TIPS)),
        "steps_in": None, "water_in": None, "screen_in": None,
        "steps": None, "water": None, "screen": None,
        "bed_h": 10, "bed_m": 0, "bed_p": "PM",
        "wake_h": 7, "wake_m": 0, "wake_p": "AM",
        "bed": None, "wake": None,
        "notify": False, "notify_status": None, "sent": set(),
        "name": "", "feedback": "", "feedback_sent": False,
    }
    ui.add_css(CSS)

    def t(en, ar):
        return ar if s["lang"] == "ar" else en

    def text(value, cls="p"):
        return ui.label(value).classes(cls)

    def button(label, on_click=None, cls="btn"):
        return ui.button(label, on_click=on_click, color=None).classes(cls).props("no-caps unelevated")

    def go(page):
        s["page"] = page
        view.refresh()
        ui.run_javascript("window.scrollTo(0, 0)")

    def set_language(e):
        s["lang"] = e.value
        ui.query("body").props(f'dir={"rtl" if e.value == "ar" else "ltr"}')
        view.refresh()

    def bar(percent):
        with div("progress"):
            div("progress-bar").style(f"width:{percent}%")

    def warn(en, ar):
        ui.notify(t(en, ar), type="warning", position="top")

    # ---------- actions ----------
    def save_steps():
        v = s["steps_in"]
        if v is None or v < 0 or v != int(v):
            return warn("Enter a valid non-negative whole number.", "أدخل عددًا صحيحًا غير سالب.")
        s["steps"] = int(v)
        view.refresh()

    def save_water():
        v = s["water_in"]
        if v is None or v < 0:
            return warn("Enter a valid number of cups.", "أدخل عددًا صحيحًا من الأكواب.")
        s["water"] = v
        view.refresh()

    def save_screen():
        v = s["screen_in"]
        if v is None or not 0 <= v <= 24:
            return warn("Enter a number between 0 and 24.", "أدخل عددًا بين 0 و24 ساعة.")
        s["screen"] = v
        view.refresh()

    def minutes_of(prefix):
        hour = s[f"{prefix}_h"] % 12 + (12 if s[f"{prefix}_p"] == "PM" else 0)
        return hour * 60 + s[f"{prefix}_m"]

    def save_sleep():
        bed, wake = minutes_of("bed"), minutes_of("wake")
        if bed == wake:
            return warn("Choose different bedtime and wake-up times.", "اختر وقتين مختلفين للنوم والاستيقاظ.")
        s["bed"], s["wake"] = bed, wake
        view.refresh()

    def on_permission(e):
        if e.args == "granted":
            s["notify"], s["notify_status"] = True, None
        elif e.args == "unsupported":
            s["notify_status"] = ("Your browser does not support notifications.", "متصفحك لا يدعم الإشعارات.")
        else:
            s["notify_status"] = ("Notification permission was not granted.", "لم يتم السماح بالإشعارات.")
        view.refresh()

    def check_reminders():
        if not s["notify"] or s["bed"] is None:
            return
        now = datetime.now()
        current = now.hour * 60 + now.minute
        reminders = [
            ("bed", t("Bedtime Reminder", "تذكير بوقت النوم"),
             t("It is your scheduled bedtime. Get ready for sleep!", "حان وقت النوم الذي حددته. استعد للنوم!")),
            ("wake", t("Wake-up Reminder", "تذكير بوقت الاستيقاظ"),
             t("Good morning! It is your scheduled wake-up time.", "صباح الخير! حان وقت الاستيقاظ الذي حددته.")),
        ]
        for key, title, body in reminders:
            mark = (key, now.date(), current)
            if s[key] == current and mark not in s["sent"]:
                s["sent"].add(mark)
                ui.run_javascript(f"new Notification({json.dumps(title)}, {{body: {json.dumps(body)}}})")

    def send_feedback():
        if not s["feedback"].strip():
            return warn("Please write your feedback first.", "يرجى كتابة ملاحظاتك أولًا.")
        s.update(feedback="", name="", feedback_sent=True)
        view.refresh()

    # ---------- pages ----------
    def menu():
        with div("card"):
            text(t("🏠 MAIN MENU", "🏠 القائمة الرئيسية"), "h2")
            text(t("Choose a section to get started.", "اختر القسم الذي تريد الدخول إليه."))
        items = [
            ("dashboard", "📊", t("Dashboard", "لوحة التحكم"),
             t("Track your daily health progress.", "تابع تقدمك الصحي اليومي.")),
            ("settings", "⚙️", t("Settings", "الإعدادات"),
             t("Manage language and notifications.", "تحكم في اللغة والإشعارات.")),
            ("tips", "💡", t("Daily Health Tips", "النصائح الصحية اليومية"),
             t("Discover healthy daily tips.", "اكتشف نصائح صحية يومية.")),
            ("feedback", "💬", t("Feedback", "الملاحظات والاقتراحات"),
             t("Share your ideas and suggestions.", "شاركنا أفكارك واقتراحاتك.")),
        ]
        with div("menu-grid"):
            for page, icon, title, desc in items:
                with div("card menu-card").on("click", lambda _, p=page: go(p)):
                    text(icon, "menu-icon")
                    text(title, "h2")
                    text(desc)

    def number(key, hint, step=1):
        ui.number(placeholder=hint, min=0, step=step).classes("field").props("outlined dense").bind_value(s, key)

    def time_picker(prefix):
        with div("sleep-row"):
            for part, label, options in (
                ("h", t("Hour", "الساعة"), list(range(1, 13))),
                ("m", t("Minutes", "الدقائق"), {m: f"{m:02d}" for m in range(60)}),
                ("p", "AM / PM", ["AM", "PM"]),
            ):
                ui.select(options, label=label).classes("field").props("outlined dense").bind_value(s, f"{prefix}_{part}")

    def dashboard():
        text(t("📊 Health Dashboard", "📊 لوحة الصحة"), "h2")
        with div("tip"):
            text(t("💡 Daily Health Tip", "💡 نصيحة اليوم"), "h3")
            text(t(*TIPS[s["tip"]]))
        with div("dashboard"):
            with div("card"):
                text(t("👟 Daily Steps", "👟 الخطوات اليومية"), "h2")
                text(t("Daily goal: 10,000 steps", "الهدف اليومي: 10,000 خطوة"))
                number("steps_in", t("Enter your steps", "أدخل عدد خطواتك"))
                button(t("Save Steps", "حفظ الخطوات"), save_steps)
                steps = s["steps"]
                percent = min((steps or 0) / STEPS_GOAL * 100, 100)
                bar(percent)
                if steps is not None:
                    left = max(STEPS_GOAL - steps, 0)
                    text(f'{steps:,} {t("steps", "خطوة")} — {percent:.0f}%', "result")
                    text(t(f"You need {left:,} more steps to reach your goal!",
                           f"تحتاج إلى {left:,} خطوة إضافية للوصول إلى هدفك!") if left else
                         t("🎉 Congratulations! You reached your daily goal!",
                           "🎉 أحسنت! لقد وصلت إلى هدفك اليومي!"), "result")
            with div("card"):
                text(t("💧 Water Intake", "💧 شرب الماء"), "h2")
                text(t("Daily goal: 8 cups", "الهدف اليومي: 8 أكواب"))
                number("water_in", t("Enter cups of water", "أدخل عدد أكواب الماء"), 0.5)
                button(t("Save Water", "حفظ كمية الماء"), save_water)
                water = s["water"]
                percent = min((water or 0) / WATER_GOAL * 100, 100)
                bar(percent)
                if water is not None:
                    text(f'{water:g} {t("cups", "أكواب")} — {percent:.0f}%', "result")
            with div("card"):
                text(t("📱 Screen Time", "📱 وقت الشاشة"), "h2")
                text(t("Track your daily screen time in hours.", "تابع وقت استخدام الشاشة بالساعات."))
                number("screen_in", t("Enter hours", "أدخل عدد الساعات"), 0.5)
                button(t("Save Screen Time", "حفظ وقت الشاشة"), save_screen)
                screen = s["screen"]
                bar((screen or 0) / 24 * 100)
                if screen is not None:
                    text(f'{screen:g} {t("hours recorded.", "ساعة مسجلة.")}', "result")
            with div("card"):
                text(t("🌙 Sleep Tracker", "🌙 متتبع النوم"), "h2")
                text(t("Choose your bedtime and wake-up time.", "اختر وقت النوم ووقت الاستيقاظ."))
                text(t("Bedtime", "وقت النوم"), "h3")
                time_picker("bed")
                text(t("Wake-up Time", "وقت الاستيقاظ"), "h3")
                time_picker("wake")
                button(t("Calculate Sleep", "احسب مدة النوم"), save_sleep)
                if s["bed"] is not None:
                    h, m = divmod((s["wake"] - s["bed"]) % 1440, 60)
                    text(t(f"Your sleep duration is {h} hours and {m} minutes.",
                           f"مدة نومك هي {h} ساعات و {m} دقيقة."), "result")
        with div("card"):
            text(t("🌱 Healthy Challenge", "🌱 التحدي الصحي"), "h2")
            for title, desc in (
                (t("💧 Hydration Goal", "💧 هدف شرب الماء"),
                 t("Remember to take regular water breaks.", "تذكر أخذ استراحات منتظمة لشرب الماء.")),
                (t("🚶 Daily Movement", "🚶 الحركة اليومية"),
                 t("Take short movement breaks during the day.", "خذ فترات قصيرة للحركة خلال اليوم.")),
            ):
                with div("challenge"):
                    text(title, "h3")
                    text(desc)

    def settings():
        with div("card"):
            text(t("⚙️ Settings", "⚙️ الإعدادات"), "h2")
            text(t("🌐 Language Settings", "🌐 إعدادات اللغة"), "h3")
            text(t("Choose your preferred language.", "اختر اللغة التي تفضلها."))
            ui.select({"en": "English", "ar": "العربية"}, value=s["lang"],
                      on_change=set_language).classes("field").props("outlined dense")
            div("divider")
            text(t("🔔 Notification Settings", "🔔 إعدادات الإشعارات"), "h3")
            text(t("Enable reminders for your saved sleep schedule.", "فعّل التذكيرات حسب جدول النوم الذي حفظته."))
            button(t("Enable Notifications", "تفعيل الإشعارات")).on("click", on_permission, js_handler=ASK_PERMISSION)
            if s["notify"]:
                text(t("✓ Your reminders have been scheduled.", "✓ تم جدولة التذكيرات بنجاح.") if s["bed"] is not None else
                     t("Notifications enabled. Save your sleep schedule next.",
                       "تم تفعيل الإشعارات. احفظ جدول النوم أولًا."), "result")
            elif s["notify_status"]:
                text(t(*s["notify_status"]), "result")
            text(t("Keep the webpage open for scheduled reminders. Notifications are not guaranteed when the page or browser is closed.",
                   "اترك صفحة الموقع مفتوحة حتى تعمل التذكيرات. لا يمكن ضمان وصول الإشعارات عند إغلاق الصفحة أو المتصفح."), "note")

    def tips():
        with div("card"):
            text(t("💡 Daily Health Tips", "💡 النصائح الصحية اليومية"), "h2")
            with div("tip"):
                text(t("Today's Tip", "نصيحة اليوم"), "h3")
                text(t(*TIPS[s["tip"]]))

            def new_tip():
                s["tip"] = random.choice([i for i in range(len(TIPS)) if i != s["tip"]])
                view.refresh()

            button(t("Show Another Tip", "اعرض نصيحة أخرى"), new_tip)
            div("divider")
            text(t("More Healthy Habits", "عادات صحية أخرى"), "h3")
            for en, ar in (
                ("💧 Drink water regularly during the day.", "💧 اشرب الماء بانتظام خلال اليوم."),
                ("🚶 Take breaks to move your body.", "🚶 خذ استراحات لتحريك جسمك."),
                ("🌙 Try to follow a regular sleep schedule.", "🌙 حاول الالتزام بجدول نوم منتظم."),
                ("📱 Take breaks from screens.", "📱 خذ استراحات من الشاشات."),
            ):
                with div("challenge"):
                    text(t(en, ar))

    def feedback():
        with div("card"):
            text(t("💬 Feedback", "💬 الملاحظات والاقتراحات"), "h2")
            text(t("We would love to hear your ideas and suggestions.", "يسعدنا معرفة أفكارك واقتراحاتك."))
            text(t("Your Name (Optional)", "اسمك (اختياري)"))
            ui.input(placeholder=t("Enter your name", "أدخل اسمك")).classes("field").props("outlined dense").bind_value(s, "name")
            text(t("Your Feedback", "ملاحظاتك"))
            ui.textarea(placeholder=t("Write your feedback here...", "اكتب ملاحظاتك هنا...")).classes("field").props("outlined").bind_value(s, "feedback")
            button(t("Submit Feedback", "إرسال الملاحظات"), send_feedback)
            if s["feedback_sent"]:
                text(t("Thank you! Your feedback has been recorded on this page.",
                       "شكرًا لك! تم تسجيل تأكيد ملاحظاتك على هذه الصفحة."), "result")
            text(t("This demo shows a confirmation on the page. A connected database or service is needed to store and receive feedback.",
                   "هذا الإصدار يعرض تأكيدًا على الصفحة فقط. نحتاج إلى قاعدة بيانات أو خدمة متصلة لحفظ الملاحظات واستلامها."), "note")

    pages = {"menu": menu, "dashboard": dashboard, "settings": settings, "tips": tips, "feedback": feedback}

    @ui.refreshable
    def view():
        text("🌿 Daily Health Tracker", "h1")
        text(t("Your daily healthy habits in one place.", "عاداتك الصحية اليومية في مكان واحد."), "subtitle")
        if s["page"] != "menu":
            button(t("← Main Menu", "→ القائمة الرئيسية"), lambda: go("menu"), "btn back")
        pages[s["page"]]()

    with div("container"):
        view()
    ui.timer(10, check_reminders)


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(title="Daily Health Tracker", favicon="🌿", port=8080, reload=False, dark=False)
