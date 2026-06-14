import os, random, numpy as np
import telebot
from flask import Flask, request
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from exam import (
    gen_linear_eq, gen_quadratic_roots, gen_set_operations,
    gen_probability, gen_derivative, gen_combinatorics,
    gen_geometry_area, gen_trig_evaluate, create_y1_question,
    gen_open_quadratic_vertex, gen_open_integral,
    gen_open_linear_system, gen_open_trig_inequality
)
from rasch import check_questions, sigmoid

TOKEN       = os.environ.get("BOT_TOKEN", "8927405823:AAH3Z-BVJ9eC_Um2IPMZPgtUjGX6x1sWMxM")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "nc-exam-bot-production.up.railway.app")  # https://your-app.onrender.com

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# ── per-user session storage ───────────────────────────────────
sessions = {}  # {chat_id: {questions, answers, current_idx}}

ALL_Y1 = [gen_linear_eq, gen_quadratic_roots, gen_set_operations,
          gen_probability, gen_derivative, gen_combinatorics,
          gen_geometry_area, gen_trig_evaluate]
ALL_O  = [gen_open_quadratic_vertex, gen_open_integral,
          gen_open_linear_system, gen_open_trig_inequality]


def make_exam(n_mc=35, n_open=10):
    questions, seen = [], set()
    attempts = 0
    while len(questions) < n_mc and attempts < 500:
        q = create_y1_question(random.choice(ALL_Y1))
        if q['question'] not in seen:
            seen.add(q['question'])
            questions.append(q)
        attempts += 1
    for _ in range(n_open):
        parts, answers = random.choice(ALL_O)()
        questions.append({'type': 'O', 'parts': parts, 'answers': answers})
    return questions


def run_rasch(questions, answers):
    mc_q = [q for q in questions if q['type'] == 'Y-1']
    mc_a = [a for q, a in zip(questions, answers) if q['type'] == 'Y-1']
    if not mc_q:
        return [], []
    n = len(mc_q)
    np.random.seed(42)
    true_b = np.random.normal(0, 1, n)
    n_bg = max(29, n)
    P = sigmoid(np.random.normal(0, 1, (n_bg, 1)) - true_b)
    bg = (np.random.rand(n_bg, n) < P).astype(int)
    all_r = np.vstack([np.array(mc_a), bg])
    return check_questions(mc_q, all_r)


def send_question(chat_id):
    s = sessions[chat_id]
    idx = s['current_idx']
    questions = s['questions']

    if idx >= len(questions):
        finish_exam(chat_id)
        return

    q = questions[idx]
    total = len(questions)

    if q['type'] == 'Y-1':
        text = f"📝 {idx+1}/{total} — Test savol\n\n{q['question']}\n\n"
        for letter, val in q['options'].items():
            text += f"{letter}) {val}\n"
        markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        markup.row(KeyboardButton("A"), KeyboardButton("B"),
                   KeyboardButton("C"), KeyboardButton("D"))
        bot.send_message(chat_id, text, reply_markup=markup)

    else:  # O type
        text = f"✏️ {idx+1}/{total} — Ochiq savol\n\n"
        for part in q['parts']:
            text += f"{part}\n"
        text += "\nJavobingizni yozing (faqat son yoki ifoda, masalan: 5 yoki x**2+1):"
        s['waiting_open'] = True
        s['open_part_idx'] = 0  # which part we're checking
        bot.send_message(chat_id, text, reply_markup=ReplyKeyboardRemove())


def finish_exam(chat_id):
    s = sessions[chat_id]
    questions = s['questions']
    answers   = s['answers']

    n_mc   = sum(1 for q in questions if q['type'] == 'Y-1')
    n_open = sum(1 for q in questions if q['type'] == 'O')
    mc_score   = sum(a for q, a in zip(questions, answers) if q['type'] == 'Y-1')
    open_score = sum(a for q, a in zip(questions, answers) if q['type'] == 'O')

    item_results, student_results = run_rasch(questions, answers)

    text = "🏁 EXAM YAKUNLANDI!\n\n"
    text += f"📊 Test (Y-1): {mc_score}/{n_mc}\n"
    text += f"📝 Ochiq (O):  {open_score}/{n_open}\n"
    text += f"🎯 Jami: {mc_score+open_score}/{len(questions)}\n\n"

    if student_results:
        me = student_results[0]
        text += f"🧠 Qobiliyat (θ): {me['theta']:+.2f}\n"
        text += f"🏆 NC Darajasi: {me['level']}\n\n"

        # hardest wrong questions
        wrong = [(q, item) for q, a, item in zip(questions, answers, item_results)
                 if a == 0 and q['type'] == 'Y-1']
        wrong.sort(key=lambda x: x[1]['difficulty_b'], reverse=True)
        if wrong:
            text += "❌ Eng qiyin xato savollar:\n"
            for q, item in wrong[:3]:
                text += f"  • [{item['label']}] {q['question']}\n"
                text += f"    ✅ {q['correct_letter']}) {q['options'][q['correct_letter']]}\n"

    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(KeyboardButton("🔄 Yangi exam boshlash"))
    bot.send_message(chat_id, text, reply_markup=markup)
    del sessions[chat_id]


# ── handlers ──────────────────────────────────────────────────

@bot.message_handler(commands=['start'])
def start(msg):
    chat_id = msg.chat.id
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(KeyboardButton("🚀 To'liq exam (35+10)"))
    markup.add(KeyboardButton("⚡ Mini exam (10+3)"))
    bot.send_message(chat_id,
        "👋 Xush kelibsiz!\n\n"
        "NC Mock Exam Bot\n\n"
        "Milliy Sertifikat formatidagi mock imtihon:\n"
        "• 35 ta test (Y-1)\n"
        "• 10 ta ochiq savol (O)\n\n"
        "Qaysi rejimni tanlaysiz?",
        reply_markup=markup)


@bot.message_handler(func=lambda m: m.text in ["🚀 To'liq exam (35+10)", "⚡ Mini exam (10+3)",
                                                 "🔄 Yangi exam boshlash"])
def begin_exam(msg):
    chat_id = msg.chat.id
    random.seed()

    if "Mini" in msg.text:
        n_mc, n_open = 10, 3
    else:
        n_mc, n_open = 35, 10

    bot.send_message(chat_id, "⏳ Savollar tayyorlanmoqda...",
                     reply_markup=ReplyKeyboardRemove())
    questions = make_exam(n_mc, n_open)
    sessions[chat_id] = {
        'questions': questions,
        'answers': [],
        'current_idx': 0,
        'waiting_open': False,
        'open_part_idx': 0
    }
    bot.send_message(chat_id,
        f"✅ {n_mc} ta test + {n_open} ta ochiq savol tayyor!\n\n"
        "Har bir savol uchun javob tugmasini bosing.\n"
        "Ochiq savollarda daftarga yozing, keyin to'g'ri/xato belgilang.\n\n"
        "Boshlaymiz! 🎯")
    send_question(chat_id)


@bot.message_handler(func=lambda m: m.text in ['A','B','C','D'])
def handle_mc_answer(msg):
    chat_id = msg.chat.id
    if chat_id not in sessions:
        bot.send_message(chat_id, "Exam yo'q. /start bosing.")
        return

    s = sessions[chat_id]
    q = s['questions'][s['current_idx']]
    if q['type'] != 'Y-1':
        return

    correct = (msg.text == q['correct_letter'])
    s['answers'].append(1 if correct else 0)
    s['current_idx'] += 1

    if correct:
        bot.send_message(chat_id, "✅ To'g'ri!")
    else:
        bot.send_message(chat_id,
            f"❌ Noto'g'ri!\nTo'g'ri javob: {q['correct_letter']}) {q['options'][q['correct_letter']]}")

    send_question(chat_id)


@bot.message_handler(func=lambda m: m.text not in ['A','B','C','D'] and
                     not m.text.startswith('/') and
                     m.text not in ["🚀 To'liq exam (35+10)", "⚡ Mini exam (10+3)", "🔄 Yangi exam boshlash"])
def handle_open_answer(msg):
    chat_id = msg.chat.id
    if chat_id not in sessions:
        bot.send_message(chat_id, "Exam yo'q. /start bosing.")
        return

    s = sessions[chat_id]
    if not s.get('waiting_open'):
        return

    q = s['questions'][s['current_idx']]
    part_idx = s.get('open_part_idx', 0)
    user_text = msg.text.strip()

    correct_ans = q['answers'][part_idx]

    # Try to compare numerically using sympy
    is_correct = False
    try:
        from sympy import sympify, simplify, N
        user_expr = sympify(user_text)
        diff = simplify(user_expr - correct_ans)
        is_correct = (diff == 0) or (abs(float(N(diff))) < 0.01)
    except Exception:
        # fallback: string comparison
        is_correct = str(user_text).strip() == str(correct_ans).strip()

    if is_correct:
        bot.send_message(chat_id, f"✅ To'g'ri! Javob: {correct_ans}")
    else:
        bot.send_message(chat_id, f"❌ Noto'g'ri!\nSizning javob: {user_text}\nTo'g'ri javob: {correct_ans}")

    part_idx += 1

    # if question has more parts (a, b), ask next part
    if part_idx < len(q['parts']):
        s['open_part_idx'] = part_idx
        next_part = q['parts'][part_idx]
        bot.send_message(chat_id, f"{next_part}\n\nJavobingizni yozing:")
    else:
        # count score: correct if got all parts right
        # (simplified: count last part only; for full scoring track each part)
        s['answers'].append(1 if is_correct else 0)
        s['waiting_open'] = False
        s['open_part_idx'] = 0
        s['current_idx'] += 1
        send_question(chat_id)


@bot.message_handler(commands=['stop'])
def stop(msg):
    chat_id = msg.chat.id
    if chat_id in sessions:
        del sessions[chat_id]
    bot.send_message(chat_id, "Exam to'xtatildi. /start bilan qayta boshlang.",
                     reply_markup=ReplyKeyboardRemove())


@app.route('/' + TOKEN, methods=['POST'])
def webhook():
    update = telebot.types.Update.de_json(request.data.decode('utf-8'))
    bot.process_new_updates([update])
    return 'ok', 200

@app.route('/')
def index():
    return 'NC Exam Bot ishlayapti!', 200

if __name__ == '__main__':
    bot.remove_webhook()
    bot.set_webhook(url=WEBHOOK_URL + '/' + TOKEN)
    print("Webhook o'rnatildi:", WEBHOOK_URL)
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
