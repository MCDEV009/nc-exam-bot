"""
Rasch model (1PL IRT) checker for the NC exam generator.

Takes a response matrix: rows = students, columns = questions, values = 0/1 (wrong/correct)
Estimates:
  - theta[s] = ability of student s
  - b[i]     = difficulty of question i

Model: P(correct | theta, b) = 1 / (1 + exp(-(theta - b)))

Fitting via simple Joint Maximum Likelihood Estimation (JMLE) using
iterative Newton-Raphson updates (no external IRT library needed).
"""

import numpy as np


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


def fit_rasch(responses, n_iter=50, lr=0.1):
    """
    responses: 2D numpy array (n_students x n_items), values 0/1
    Returns: theta (n_students,), b (n_items,)
    """
    n_students, n_items = responses.shape

    # init
    theta = np.zeros(n_students)
    b = np.zeros(n_items)

    for _ in range(n_iter):
        # P[s,i] = P(correct) given current theta, b
        P = sigmoid(theta[:, None] - b[None, :])

        # gradient for theta: sum over items of (response - P)
        grad_theta = (responses - P).sum(axis=1)
        # gradient for b: sum over students of (P - response)  (note sign flip)
        grad_b = (P - responses).sum(axis=0)

        theta += lr * grad_theta
        b += lr * grad_b
        b = np.clip(b, -4, 4)  # avoid divergence for items everyone gets right/wrong

        # anchor the scale: fix mean difficulty to 0 (Rasch models are only
        # identified up to an additive constant)
        b -= b.mean()
        theta -= 0  # keep theta as-is, scale anchored via b

    return theta, b


def difficulty_label(b_value):
    """Map a Rasch difficulty parameter to a human label."""
    if b_value < -1.0:
        return "Juda oson (Very easy)"
    elif b_value < -0.3:
        return "Oson (Easy)"
    elif b_value < 0.3:
        return "O'rtacha (Medium)"
    elif b_value < 1.0:
        return "Qiyin (Hard)"
    else:
        return "Juda qiyin (Very hard)"


def ability_label(theta_value):
    if theta_value < -1.0:
        return "C darajasidan past"
    elif theta_value < 0:
        return "C / C+"
    elif theta_value < 1.0:
        return "B / B+"
    else:
        return "A / A+"


def check_questions(questions, responses):
    """
    questions: list of question dicts (must have 'question' key for labeling)
    responses: 2D numpy array (n_students x n_items)
    Returns: list of dicts with question text, difficulty estimate, label
    """
    theta, b = fit_rasch(responses)

    results = []
    for i, q in enumerate(questions):
        # observed proportion correct, for sanity check
        p_correct = responses[:, i].mean()
        results.append({
            "question": q.get("question") or " / ".join(q.get("parts", [])),
            "difficulty_b": round(float(b[i]), 2),
            "label": difficulty_label(b[i]),
            "observed_p_correct": round(float(p_correct), 2),
        })

    student_results = []
    for s in range(responses.shape[0]):
        student_results.append({
            "student": s + 1,
            "theta": round(float(theta[s]), 2),
            "level": ability_label(theta[s]),
            "raw_score": int(responses[s].sum()),
        })

    return results, student_results


# ---------------- DEMO ----------------
if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")
    from exam import generate_mock_exam
    import random

    random.seed(42)
    np.random.seed(42)

    exam = generate_mock_exam(35, 10)
    mc_questions = [q for q in exam if q['type'] == 'Y-1']
    n_items = len(mc_questions)

    # Simulate 30 students with varying ability, each answering all MC questions
    n_students = 30
    true_theta = np.random.normal(0, 1, n_students)

    # "true" difficulty just for simulation purposes (random)
    true_b = np.random.normal(0, 1, n_items)

    P = sigmoid(true_theta[:, None] - true_b[None, :])
    responses = (np.random.rand(n_students, n_items) < P).astype(int)

    item_results, student_results = check_questions(mc_questions, responses)

    print("=== SAVOLLAR QIYINLIK DARAJASI (Rasch model) ===\n")
    for r in sorted(item_results, key=lambda x: x['difficulty_b']):
        print(f"[b={r['difficulty_b']:+.2f}] {r['label']:20s} "
              f"(to'g'ri javob ulushi: {r['observed_p_correct']:.2f}) -- {r['question']}")

    print("\n=== TALABGORLAR QOBILIYAT BAHOSI (theta) ===\n")
    for s in sorted(student_results, key=lambda x: -x['theta'])[:10]:
        print(f"Talabgor {s['student']:2d}: theta={s['theta']:+.2f} "
              f"({s['level']}) -- to'g'ri javoblar: {s['raw_score']}/{n_items}")
