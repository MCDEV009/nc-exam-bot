import random
from sympy import symbols, Eq, solve, diff, integrate, Rational, sin, cos, tan, pi, S, Interval, solve_univariate_inequality
from fractions import Fraction

x = symbols('x', real=True)

def gen_linear_eq():
    a, b, c = random.randint(2,9), random.randint(1,20), random.randint(1,50)
    sol = solve(Eq(a*x + b, c), x)[0]
    q = f"Tenglamani yeching: {a}x + {b} = {c}"
    return q, sol, [sol+1, sol-1, sol+2]

def gen_quadratic_roots():
    r1, r2 = random.randint(-9,9), random.randint(-9,9)
    b, c = -(r1+r2), r1*r2
    q = f"x^2 {'+' if b>=0 else ''}{b}x {'+' if c>=0 else ''}{c} = 0 tenglamaning kichik ildizini toping"
    correct = min(r1,r2)
    return q, correct, [max(r1,r2), correct+1, correct-1]

def gen_set_operations():
    a, b, both = random.randint(5,15), random.randint(5,15), random.randint(1,4)
    correct = a + b - both
    q = f"|A|={a}, |B|={b}, |A∩B|={both}. |A∪B| ni toping."
    return q, correct, [a+b, correct-1, correct+2]

def gen_probability():
    total = random.randint(10,20)
    fav = random.randint(2,total-1)
    correct = Fraction(fav, total)
    q = f"Qutida {total} ta shar, {fav} tasi qizil. Tasodifan olingan sharning qizil bo'lish ehtimoli?"
    return q, correct, [Fraction(fav+1,total), Fraction(fav,total+1), Fraction(total-fav,total)]

def gen_derivative():
    a, n = random.randint(2,9), random.randint(2,5)
    expr = a*x**n
    correct = diff(expr, x)
    q = f"f(x) = {expr} funksiyaning hosilasini toping"
    return q, correct, [a*(n-1)*x**n, a*n*x**(n-1)*2, a*n*x**n]

def gen_combinatorics():
    from math import comb
    n = random.randint(4,8)
    k = random.randint(2,n-1)
    correct = comb(n,k)
    q = f"{n} ta elementdan {k} tasini tanlash usullari sonini toping (C({n},{k}))"
    return q, correct, [correct+1, correct-2, comb(n,k-1) if k>1 else correct+5]

def gen_geometry_area():
    shape = random.choice(['circle','rectangle','triangle'])
    if shape=='circle':
        r = random.randint(2,15)
        q = f"Radiusi {r} bo'lgan doiraning yuzini toping (pi~3.14)"
        correct = round(3.14*r**2,2)
    elif shape=='rectangle':
        l,w = random.randint(2,15), random.randint(2,15)
        q = f"Tomonlari {l} va {w} bo'lgan to'rtburchak yuzini toping"
        correct = l*w
    else:
        b,h = random.randint(2,15), random.randint(2,15)
        q = f"Asosi {b}, balandligi {h} bo'lgan uchburchak yuzini toping"
        correct = 0.5*b*h
    return q, correct, [correct+1, correct-1, round(correct*1.1,2)]

def gen_trig_evaluate():
    from sympy import sin, cos, tan, pi, Rational
    pairs = [("sin(30)", sin(pi/6)), ("cos(60)", cos(pi/3)), ("tan(45)", tan(pi/4)),
             ("sin(90)", sin(pi/2)), ("cos(0)", cos(0)), ("sin(45)", sin(pi/4)),
             ("cos(30)", cos(pi/6)), ("tan(30)", tan(pi/6))]
    label, correct = random.choice(pairs)
    q = f"{label} ni hisoblang"
    raw = [correct + Rational(1,2), correct + Rational(1,4), correct - Rational(1,4)]
    distractors = []
    for d in raw:
        if d != correct and d not in distractors:
            distractors.append(d)
    i = 2
    while len(distractors) < 3:
        extra = correct + Rational(i,10)
        if extra != correct and extra not in distractors:
            distractors.append(extra)
        i += 1
    return q, correct, distractors

Y1_GENERATORS = [gen_linear_eq, gen_quadratic_roots, gen_set_operations, gen_probability,
                 gen_derivative, gen_combinatorics, gen_geometry_area, gen_trig_evaluate]

def gen_open_quadratic_vertex():
    b, c = random.randint(-8,8), random.randint(-10,10)
    expr = x**2 + b*x + c
    vx = Rational(-b, 2)
    vy = expr.subs(x, vx)
    parts = [
        f"a) f(x) = x^2 {'+' if b>=0 else ''}{b}x {'+' if c>=0 else ''}{c} funksiyaning minimal qiymatini toping",
        f"b) f(0) qiymatini toping"
    ]
    answers = [vy, c]
    return parts, answers

def gen_open_integral():
    a, n = random.randint(1,9), random.randint(1,4)
    expr = a*x**n
    result = integrate(expr, x)
    lo, hi = sorted([random.randint(0,2), random.randint(3,6)])
    definite = integrate(expr, (x, lo, hi))
    parts = [
        f"a) Integral {expr} dx ni hisoblang (C ni yozmang)",
        f"b) Integral {lo} dan {hi} gacha {expr} dx ni hisoblang"
    ]
    answers = [result, definite]
    return parts, answers

def gen_open_linear_system():
    y = symbols('y')
    a1,b1,c1 = random.randint(1,5), random.randint(1,5), random.randint(1,20)
    a2,b2,c2 = random.randint(1,5), random.randint(1,5), random.randint(1,20)
    sol = solve([Eq(a1*x+b1*y,c1), Eq(a2*x+b2*y,c2)], [x,y])
    parts = [
        f"a) {a1}x + {b1}y = {c1}, {a2}x + {b2}y = {c2} tizimni yeching. x qiymatini toping",
        f"b) Topilgan x va y orqali x+y ni hisoblang"
    ]
    if sol:
        xv, yv = sol[x], sol[y]
        answers = [xv, xv+yv]
    else:
        answers = ["yechim yo'q","-"]
    return parts, answers

def gen_open_trig_inequality():
    func = random.choice(['sin','cos','tan'])
    cmp = random.choice(['>','<'])
    val = random.choice([S(1)/2, -S(1)/2, S(0)])

    if func == 'sin':
        expr = sin(x)
    elif func == 'cos':
        expr = cos(x)
    else:
        expr = tan(x)

    ineq = expr > val if cmp == '>' else expr < val
    domain = Interval(0, 2*pi)
    sol = solve_univariate_inequality(ineq, x, relational=False, domain=domain)

    parts = [
        f"{func}(x) {cmp} {val} tengsizlikni [0, 2π] oraliqda yeching"
    ]
    answers = [sol]
    return parts, answers

O_GENERATORS = [gen_open_quadratic_vertex, gen_open_integral, gen_open_linear_system, gen_open_trig_inequality]

def create_y1_question(generator):
    question, correct, distractors = generator()
    options = [correct] + distractors[:3]

    # Generic de-duplication: nudge any duplicate values until all 4 are distinct
    def nudge(val, i):
        try:
            return val + (i+1)  # works for int, Fraction, sympy expressions
        except TypeError:
            return val  # fallback, shouldn't happen for our value types

    seen = set()
    for i in range(len(options)):
        tries = 0
        while True:
            key = str(options[i])
            if key not in seen or i == 0:  # never alter the correct answer (index 0)
                seen.add(key)
                break
            options[i] = nudge(options[i], tries)
            tries += 1
            if tries > 20:
                break
        seen.add(str(options[i]))

    random.shuffle(options)
    correct_letter = chr(65 + options.index(correct))
    return {'type':'Y-1','question':question,'options':dict(zip(['A','B','C','D'],options)),
            'correct_letter':correct_letter,'correct_value':correct}

def generate_mock_exam(n_mc=35, n_open=10):
    test = []
    seen = set()
    attempts = 0
    while len([t for t in test if t['type']=='Y-1']) < n_mc:
        gen = random.choice(Y1_GENERATORS)
        q = create_y1_question(gen)
        if q['question'] not in seen:
            seen.add(q['question'])
            test.append(q)
        attempts += 1
        if attempts > 2000:
            break
    for _ in range(n_open):
        gen = random.choice(O_GENERATORS)
        parts, answers = gen()
        test.append({'type':'O','parts':parts,'answers':answers})
    return test

# ---- TEST RUN ----
random.seed(1)
exam = generate_mock_exam(35, 10)
mc = [t for t in exam if t['type']=='Y-1']
op = [t for t in exam if t['type']=='O']
print("Total:", len(exam), "MC:", len(mc), "Open:", len(op))

issues = 0
for q in mc:
    opts = list(q['options'].values())
    # check duplicates
    if len(opts) != len(set(opts)):
        issues += 1
    if opts.count(q['correct_value']) != 1:
        issues += 1
print("Issues found:", issues)

for q in mc[:6]:
    print(q['question'], "|", q['options'], "-> correct:", q['correct_letter'])

print("---OPEN SAMPLES---")
for o in op[:4]:
    print(o['parts'], "=>", o['answers'])
