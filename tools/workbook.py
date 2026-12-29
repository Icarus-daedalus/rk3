"""Generate the new descriptive geometry drawings. All lengths are model units.

Run python tools/workbook.py with numpy and scipy. Projection convention:
x points right, y towards the observer, z upwards. SVG ordinate is -z or y+offset.
"""

import itertools
import json
from math import acos, atan2, cos, hypot, pi, radians, sin, sqrt
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

site = Path(__file__).resolve().parents[1] / "site/data.js"
tasks = {
    t["id"]: t
    for t in json.loads(site.read_text().split(" = ", 1)[1].strip().rstrip(";"))
}


def V(*p):
    return np.array(p, dtype=float)


def norm(p):
    return float(np.linalg.norm(p))


def unit(p):
    return p / norm(p)


def fmt(x):
    return f"{x:.1f}".replace(".", ",")


def root(x):
    return sqrt(max(0, x))


def front(p):
    return V(p[0], -p[2])


def plan(p):
    return V(p[0], off + p[1])


views = [front, plan]


def start(n, letter, question, y=0):
    global obj, off, els, steps, coords, labels
    off = y
    els, steps, coords, labels = [], [], [], []
    key = f"t{n}-{letter}"
    obj = tasks[key] = {
        "id": key,
        "title": "Задача " + letter,
        "group": f"Билет {n}",
        "steps": steps,
        "els": els,
    }
    step(
        "Условие",
        f"<b>Билет {n}, задача {letter}.</b> "
        + question
        + "<br><i>Пропорции восстановлены по фотографии. Для построения используй точки и размеры на своём листе.</i>",
    )


def step(t, x):
    steps.append({"t": t, "x": x})


def add(s, c, t, end=None, **kw):
    e = dict(s=s, c=c, t=t, **kw)
    if end is not None:
        e["e"] = end
    if s and t == "p":
        e["h"] = 1
    els.append(e)


def path(s, c, points, end=None):
    points = list(points)
    if len(points) < 2:
        return
    coords.extend(points)
    add(s, c, "p", end, d="M" + " L".join(f"{x:.3f} {y:.3f}" for x, y in points))


def line(s, c, p, q, end=None):
    path(s, c, [p, q], end)


def circ(s, c, p, r, end=None, a=0, b=2 * pi):
    path(
        s,
        c,
        (
            p + r * V(cos(t), sin(t))
            for t in np.linspace(a, b, 1 + max(8, int(abs(b - a) * 21)))
        ),
        end,
    )


def label(s, p, v, end=None, c="lbl", size=3.45):
    coords.append(p)
    add(s, c, "t", end, x=round(float(p[0]), 2), y=round(float(p[1]), 2), v=v, z=size)


def point(s, p, v="", end=None, delta=(4, -3), color="kdot"):
    coords.append(p)
    add(s, color, "d", end, x=round(float(p[0]), 3), y=round(float(p[1]), 3))
    if v:
        q = p + V(*delta)
        for i in range(7):
            if all(
                norm(q - a) > 5.8 or s >= b or d >= (end or 99) for a, b, d in labels
            ):
                break
            q = p + V(5 * cos(i * 1.1), 5 * sin(i * 1.1) + 1)
        labels.append((q, end or 99, s))
        label(s, q, v, end)


def pair(s, p, v="", end=None, delta=(4, -3), color="kdot", connect=True):
    if connect:
        line(s, "cons", front(p), plan(p), end)
    for f, m in zip(views, ["″", "′"]):
        point(s, f(p), v + m if v else "", end, delta, color)


def both(s, c, p, q, end=None):
    for f in views:
        line(s, c, f(p), f(q), end)


def straight(s, c, p, d, length, name="", end=None):
    d = unit(d) * length
    for f, m in zip(views, ["″", "′"]):
        line(s, c, f(p - d), f(p + d), end)
        if name:
            label(s, f(p + d) + V(3, -2), name + m, end)


def axis(a, b):
    line(0, "thin", V(a, 0), V(b, 0))
    label(0, V(a - 4, 1), "x")


def crosshair(x, y, r):
    line(0, "axis", V(x - r - 4, y), V(x + r + 4, y))
    line(0, "axis", V(x, y - r - 4), V(x, y + r + 4))


def endtask(bottom=10):
    xy = np.array(coords)
    assert np.isfinite(xy).all()
    lo = xy.min(axis=0) - [10, 10]
    hi = xy.max(axis=0) + [10, bottom]
    obj["vb"] = np.round(np.r_[lo, hi - lo], 2).tolist()
    # Keep labels and point markers readable over the completed contours.
    els.sort(key=lambda e: {"p": 0, "d": 1, "t": 2}[e["t"]])
    assert all(0 <= e["s"] < e.get("e", len(steps)) <= len(steps) for e in els), obj[
        "id"
    ]
    print(obj["id"], len(steps), len(els), obj["vb"])


def triangle(p, q, s, end, sign=1, label_offset=(4, 1)):
    a, b = plan(p), plan(q)
    dx, dy = unit(b - a)
    v = sign * V(-dy, dx)
    c = b + abs(p[2] - q[2]) * v
    line(s, "tl", a, c, end)
    line(s, "auxs", b, c, end)
    label(s, (b + c) / 2 + V(*label_offset), "Δz", end, "alb", 3)
    assert abs(norm(c - a) - norm(q - p)) < 1e-6
    return c


def poly(n):
    # For each case, P lies in the normal plane and U + t W is its intersected line.
    par = n in (16, 19, 24, 29, 30)
    fixed = n in (11, 17, 25, 27)
    diagonal = n in (8, 9, 23)
    # The drawings in 8А and 9А have opposite orientations.
    side = {8: -1, 9: 1}.get(n)
    rect = par or n in (15, 22, 26, 28)
    title = "квадрата" if n in (16, 29) else "прямоугольника"
    if par:
        question = f"Пересечь параллельные прямые a и b двумя другими прямыми так, чтобы точки пересечения стали вершинами {title} ABCD."
        if n not in (16, 29):
            question += " Большие стороны лежат на a и b. Отношение большей стороны к меньшей равно 1,25."
    elif n == 25:
        question = "Построить проекции равнобедренного треугольника ABC с вершиной A на прямой b и основанием BC на прямой a. Основание вдвое больше высоты AK. На чертеже задана точка K."
    elif fixed:
        question = (
            "Построить проекции равностороннего треугольника ABC с вершиной A на прямой a и основанием BC на прямой b."
            if n == 11
            else "Построить проекции прямоугольного равнобедренного треугольника ABC с вершиной A на прямой b и гипотенузой BC на прямой a."
        ) + " Точка K — середина BC."
    elif n == 26:
        question = "Построить проекции прямоугольника ABCD со стороной BC на прямой a. Сторона BC в 1,5 раза больше AB."
    elif n == 28:
        question = "Построить проекции квадрата ABCD со стороной BC на прямой a."
    elif rect:
        question = "Построить проекции прямоугольника ABCD со стороной BC на прямой a. BC в 1,25 раза больше AB."
    elif n == 8:
        question = "Построить проекции ромба ABCD с меньшей диагональю BD на прямой a. Длины диагоналей относятся как 3 ∶ 4."
    elif diagonal:
        question = "Построить проекции квадрата ABCD с диагональю BD на прямой a."
    else:
        question = "Построить проекции равностороннего треугольника ABC со стороной BC на прямой a."
    start(n, "А", question + " Решить без преобразования чертежа.")

    def given(p, q, name, frac=0.6):
        both(0, "vis", p, q)
        for f, m in zip(views, ["″", "′"]):
            v = f(p + frac * (q - p))
            dx = -8 * side if side else 5 if n == 29 else -5
            dy = -3 if f == front else -2 if n == 8 else 6
            label(0, v + V(dx, dy), name + m)
        for a in [p, q]:
            if abs(a[1] + a[2]) > 0.01:
                line(0, "cons", front(a), plan(a))

    base = "b" if n in (11, 24, 30) else "a"
    other = ("a" if base == "b" else "b") if fixed or par else base
    pp = "K" if fixed else "A"
    qq = "A" if fixed else "B" if rect else "O" if diagonal else "K"
    if fixed:
        sign = 1 if n == 11 else -1
        D = V(sign * 60, 90, 98)
        P = D * 0.5
        U = V(0, 90, 80 if n in (25, 27) else 78)
        W = V(-sign * 60, -31 if n in (25, 27) else -32, -44)
        given(V(0, 0, 0), D, base, 0.73)
        given(U, U + W, other, 0.32 if n in (25, 27) else 0.6)
    elif par:
        sign = 1 if n in (24, 30) else -1
        if n in (29, 30):
            D = V(sign, 1.1, 1)
            P, U = 50 * D, V(-sign * 70, 13, 0)
            given(V(0, 0, 0), 61 * D, base, 0.5)
            given(U, U + 80 * D, other, 0.56)
        else:
            D = V(sign, 1.08, 1)
            P, U = 48 * D, V(-sign * 66, 12, 0)
            given(V(0, 0, 0), 58 * D, base, 0.4)
            given(U, U + 77 * D, other, 0.43)
        W = D
    else:
        D, P = {
            8: (V(-59, 91, 102), V(30, 75, 61)),
            9: (V(59, 91, 101), V(-30, 76, 60)),
            15: (V(55, 81, 90), V(-40, 48, 31)),
            22: (V(55, 81, 90), V(-40, 48, 31)),
            21: (V(-60, 84, 97), V(30, 71, 57)),
            23: (V(-60, 90, 96), V(30, 75, 60)),
            26: (V(-60, 91, 101), V(45, 55, 36)),
            28: (V(59, 90, 100), V(-45, 56, 36)),
        }[n]
        U, W = V(0, 0, 0), D
        given(U, D, base, 0.8)
    axis(min(P[0], U[0], (U + W)[0], 0) - 19, max(P[0], U[0], (U + W)[0], 0) + 18)
    if n in (29, 30):
        line(0, "cons", front(P), plan(P))
        point(0, front(P), "A″", delta=(-5 * sign, -3), color="pdot")
        point(0, plan(P), "A′", delta=(5 * sign, -2), color="pdot")
    else:
        pair(0, P, pp, None, (-5, -2) if P[0] < 0 else (5, -2), "pdot")
    Q = U + W * (D @ (P - U)) / (D @ W)
    assert abs((Q - P) @ D) < 1e-6
    if n == 25:
        goal = "В равнобедренном треугольнике высота AK делит основание пополам. По условию BC = 2AK, поэтому <b>KB = KC = AK</b>. Чтобы найти A, пересечём b плоскостью Σ, проходящей через K перпендикулярно a."
    elif n == 27:
        goal = "В прямоугольном треугольнике медиана к гипотенузе равна её половине. Так как катеты равны, эта медиана служит и высотой. Значит, AK ⟂ a и AK = BK = CK. Найдём A на b в плоскости Σ через K, перпендикулярной a."
    elif n == 28:
        goal = "Из заданной вершины A опустим перпендикуляр AB на a. Он задаёт длину стороны квадрата. От B вдоль a можно отложить эту длину в любую из двух сторон."
    elif n in (29, 30):
        goal = f"По чертежу A лежит на {base}. Найдём B на {other}, проведя через A плоскость Σ перпендикулярно обеим параллельным прямым. Длина AB равна расстоянию между прямыми. " + (
            "У квадрата AD = AB." if n == 29 else "Большая сторона AD лежит на b и равна 1,25 AB."
        )
    elif fixed:
        goal = f"Высота AK проходит через середину K стороны BC. Проведём через K плоскость Σ перпендикулярно {base}. На пересечении с {other} получим A."
    elif n == 8:
        goal = "Диагонали ромба перпендикулярны и делятся в точке пересечения O пополам. Найдём O как основание перпендикуляра из A на a. Тогда AC = 2AO, а OB = OD = ¾ AO."
    elif diagonal:
        goal = "Диагонали квадрата пересекаются под прямым углом и делятся пополам. Основание перпендикуляра из A на a даст центр O. Тогда OA = OB = OC = OD."
    elif rect:
        goal = (
            f"Короткая сторона AB перпендикулярна {base}. Найдём B на {other} в плоскости, проходящей через A перпендикулярно {base}."
            if n != 16
            else "Сторона AB равна расстоянию между прямыми. Через A опустим перпендикуляр на b, затем отложим ту же длину вдоль a."
        )
    else:
        goal = "В равностороннем треугольнике высота AK делит сторону BC пополам. Найдём K как основание перпендикуляра из A на a."
    step(
        "План построения",
        goal
        + "<br>Прямой угол в пространстве обычно искажается на обеих проекциях. Для построения используем линии уровня и метод прямоугольного треугольника.",
    )
    for f in views:
        line(1, "aux", f(P), f(Q), 2)
    step(
        f"Плоскость Σ через {pp}",
        f"Проведи через {pp} горизонталь h и фронталь f. На плане <b>h′ ⟂ {base}′</b>, а h″ параллельна оси x. На виде спереди <b>f″ ⟂ {base}″</b>, а f′ параллельна x. По теореме о проекции прямого угла обе линии перпендикулярны {base}, значит, и их плоскость Σ перпендикулярна {base}.",
    )
    H = V(1, -D[0] / D[1], 0)
    F = V(1, 0, -D[0] / D[2])

    def meet(v):
        a, _b = np.linalg.solve(np.stack([v, -W], axis=1)[[0, 2]], (U - P)[[0, 2]])
        return P + v * a

    I, J = meet(H), meet(F)
    for d, T, name in [(H, I, "h"), (F, J, "f")]:
        u = unit(T - P) if norm(T - P) > 1e-6 else unit(d)
        tail = P - u * (19 if n >= 25 else 11)
        both(2, "aux", tail, T + u * 11, 4)
        for f, m in zip(views, ["″", "′"]):
            dy = 5 if side and name == "h" and f == front else -2
            label(2, f(tail) + V(0, dy), name + m, 4, "alb")
    step(
        f"{qq} = {other} ∩ Σ",
        f"Через {other} проведи фронтально-проецирующую плоскость Γ. Её проекция Γ″ совпадает с {other}″. Отметь 1″ и 2″ на пересечениях с h″ и f″. Перенеси их на h′ и f′. Тогда <b>{qq}′ = 1′2′ ∩ {other}′</b>. По линии связи найди {qq}″ на {other}″. При необходимости продолжи линии.",
    )
    for p, k in [(I, "1"), (J, "2")]:
        pair(3, p, k, 4, (-4, 4), "adot")
    u = unit(plan(J) - plan(I))
    left, _, right = sorted([plan(I), plan(J), plan(Q)], key=lambda p: p @ u)
    line(3, "auxs", left - u * 4, right + u * 4, 4)
    if side:
        line(3, "cons", front(Q), plan(Q))
        point(3, front(Q), "O″", delta=(7 * side, 5))
        point(3, plan(Q), "O′", delta=(7 * side, -1))
    elif n in (29, 30):
        line(3, "cons", front(Q), plan(Q))
        point(3, front(Q), "B″", delta=(-5 * sign, -3))
        point(3, plan(Q), "B′", delta=(-5 * sign, 6))
    else:
        pair(3, Q, qq, None, (-4, 5))
    A, K = (Q, P) if fixed else (P, Q)
    length = norm(P - Q)
    ab = "AB" if rect else "AO" if diagonal else "AK"
    step(
        f"Натуральная длина {ab}",
        f"Соедини проекции точек {pp} и {qq}. В точке {qq}′ восстанови перпендикуляр к {pp}′{qq}′. Отложи на нём разность высот Δz между {pp}″ и {qq}″. Гипотенуза полученного треугольника даёт <b>|{ab}| ≈ {fmt(length)}</b> в единицах схемы.",
    )
    both(4, "thin", P, Q)
    dz_offset, tip_offset = ((-7 * side, 4), (7 * side, 3)) if side else ((4, 1), (4, -3))
    if n in (25, 27):
        dz_offset, tip_offset = (7, 2), (-2, 6)
    elif n >= 25:
        sign = 1 if Q[0] > P[0] else -1
        dz_offset, tip_offset = (8 * sign, -4), (5 * sign, 6)
        if n == 26:
            tip_offset = (4, 7)
        if n == 29:
            dz_offset = (5, 6)
        if n == 30:
            dz_offset = (5, -1)
    q0 = triangle(P, Q, 4, 6, 1 if Q[0] > P[0] else -1, dz_offset)
    point(4, q0, qq + "₀", 6, tip_offset)
    if n == 8:
        factor = 0.75
        method = "Отношение полудиагоналей совпадает с отношением диагоналей. Раздели гипотенузу A′O₀ пополам, затем каждую половину ещё пополам. Отрезок от A′ до третьей отметки T равен ¾ AO. Это натуральная длина OB и OD."
    elif n in (11, 21):
        factor = 1 / sqrt(3)
        method = "Половина угла при A равна 30°. На натуральной длине AK построй в A угол 30° (половину угла равностороннего треугольника), в K — перпендикуляр к AK. Их лучи пересекутся в B₀. Получаем KB = KC = AK/√3."
    elif n == 26:
        factor = 1.5
        method = "Раздели отрезок A′B₀ пополам. На его продолжении за B₀ отложи ещё половину до T. Тогда A′T = 3AB/2. Эта длина нужна для сторон BC и AD."
    elif n in (15, 19, 22, 24, 30):
        factor = 1.25
        method = "Раздели натуральную длину AB на четыре равные части по теореме Фалеса. Прибавь к ней ещё одну такую часть. Получится 5/4 длины AB."
    elif diagonal:
        factor = 1
        method = "Диагонали квадрата равны, поэтому OB = OD = OA. Находим вторую вершину C отражением A относительно O."
    else:
        factor = 1
        method = {
            25: "Так как основание BC вдвое больше высоты, от K в обе стороны нужно отложить по одной высоте. Возьми циркулем длину K′A₀. Это и есть KB.",
            27: "Середина гипотенузы K служит центром описанной окружности. Возьми её радиус K′A₀ для обеих половин гипотенузы.",
            28: "Для квадрата BC = AB. Возьми циркулем длину гипотенузы A′B₀. Её нужно перенести на прямую a от точки B с учётом наклона прямой.",
            29: "На прямой a должна лежать сторона AD, равная расстоянию между a и b. Возьми циркулем длину A′B₀. Отрезок A′B′ на плане короче стороны квадрата.",
            16: "У квадрата AD = AB. Расстояние между прямыми уже найдено, оно задаёт и длину стороны на a.",
            17: "В прямоугольном треугольнике середина гипотенузы равноудалена от трёх вершин. Поэтому KB = KC = KA.",
        }[n]
    target = length * factor
    origin = A if par else K
    seg = "AD" if par else "BC" if rect else "OB" if diagonal else "KB"
    step(
        f"Как получить {seg}",
        method + f"<br>В этой модели <b>{seg} ≈ {fmt(target)}</b>.",
    )
    if n == 8:
        for i in range(1, 4):
            t = plan(A) + (q0 - plan(A)) * i / 4
            point(5, t, "T" if i == 3 else "", 6, (0, 7))
        line(5, "res", plan(A), t, 6)
        assert abs(norm(t - plan(A)) - target) < 1e-6
    elif factor < 1:
        a0, b0 = (q0, plan(P)) if fixed else (plan(P), q0)
        u = unit(b0 - a0)
        v = V(-u[1], u[0]) * target
        if (b0 + v)[1] < 0 or (b0 + v)[1] > 110:
            v = -v
        path(5, "tl", [a0, b0 + v, b0], 6)
        point(5, b0 + v, "B₀", 6)
    elif n == 26:
        t = plan(A) + factor * (q0 - plan(A))
        point(5, (plan(A) + q0) / 2, "", 6)
        point(5, t, "T", 6)
        line(5, "res", plan(A), t, 6)
        assert np.isclose(norm(t - plan(A)), target)
    elif factor > 1:
        for i in range(1, 6):
            point(5, plan(P) + (q0 - plan(P)) * i / 4, "", 6)
        line(5, "tl", q0, plan(P) + (q0 - plan(P)) * factor, 6)
    else:
        line(5, "res", plan(P), q0, 6)
    direction = unit(D) * (-1 if par else 1)
    B = origin + direction * target
    opposite = origin - direction * target
    if n >= 25:
        p, q = seg
        transfer = (
            f"На прямой {base} выбери M так, чтобы {p}M было длиннее {seg}. В M′ проведи перпендикуляр к {base}′ и отложи разность высот M и {p} до M₀."
            f"<br>На гипотенузе {p}′M₀ отложи от {p}′ длину {seg} до {q}₀. Из {q}₀ проведи параллель к M₀M′ до {base}′. Получишь {q}′. Перенеси её на {base}″ по линии связи."
        )
        if fixed:
            transfer += " Отрази B′ и B″ относительно K′ и K″, чтобы получить C′ и C″."
        else:
            transfer += f" Если выбрать другое направление от {p}, получится второе решение."
    elif side:
        transfer = (
            "На прямой a выбери точку M достаточно далеко от O. Если нужно, продолжи прямую. Построй натуральную длину O′M₀ по проекции O′M′ и разности высот M и O."
            "<br>На гипотенузе отложи от O′ найденную длину OB до B₀. Через B₀ проведи параллель к M′M₀ до пересечения с a′ в B′. Найди B″ на a″ по линии связи. Отрази B′ и B″ относительно O′ и O″, чтобы получить D′ и D″."
        )
    else:
        transfer = f"Возьми на {base} точку M со стороны искомой вершины. Для отрезка {seg[0]}M построй натуральную длину по Δz, как на предыдущем чертеже. От {seg[0]}′ вдоль гипотенузы отложи |{seg}|. Из полученной точки проведи параллель к катету Δz до {base}′. Это {seg[1]}′. Найди {seg[1]}″ по линии связи." + (
            " Вторую половину отложи симметрично относительно "
            + seg[0]
            + " на обеих проекциях."
            if not rect
            else " При другом выборе направления получится второе решение."
        )
    step(f"Перенос длины на {base}", transfer)
    scale = 1.24 if side or n >= 25 else 1.14
    if n in (29, 30):
        scale = norm(P) / target  # use the point where both views meet x
    M = origin + direction * target * scale
    if (side or n in (25, 26, 27, 28)) and norm(M) > norm(D):
        both(6, "thin", D, M, 7)
    sign = 1 if direction[0] < 0 else -1
    if n in (29, 30):
        point(6, plan(M), "M′ ≡ M″", 7, (-11 * sign, -3), "adot")
        sign *= -1
    else:
        pair(6, M, "M", 7, (6 * side, 1) if side else (-4, -2), "adot")
    m0 = triangle(origin, M, 6, 7, sign)
    cut = plan(origin) + (m0 - plan(origin)) / scale
    if side or n >= 25:
        point(6, m0, "M₀", 7, (0, 6), "adot")
        assert np.isclose(norm(cut - plan(origin)), target)
        assert np.allclose(plan(B) - cut, (plan(M) - m0) / scale)
    line(6, "aux", cut, plan(B), 7)
    point(6, cut, seg[1] + "₀", 7)
    if n in (29, 30):
        line(6, "cons", front(B), plan(B))
        point(6, front(B), "D″", delta=(-5 * D[0], -2))
        point(6, plan(B), "D′", delta=(6 * D[0], -2))
    else:
        pair(6, B, seg[1], delta=(6 * side, 1) if side else (4, -3))
    if not rect:
        pair(6, opposite, "D" if diagonal else "C", delta=(-7 * side, 1) if side else (4, -3))
    both(6, "thin" if diagonal else "res", origin if rect else opposite, B)
    if rect:
        last = B + Q - A if par else A + B - Q
        if n in (29, 30):
            line(7, "cons", front(last), plan(last))
            point(7, front(last), "C″", delta=(-5 * D[0], -3))
            point(7, plan(last), "C′", delta=(-5 * D[0], 6))
        else:
            pair(7, last, "C" if par else "D")
        shape = [A, Q, last, B, A] if par else [A, Q, B, last, A]
        finish = (
            (
                "Через D проведи параллель к AB до пересечения с "
                + other
                + ". Получишь C."
                if par
                else "Через A проведи параллель к BC, через C — параллель к AB. Их пересечение даёт D."
            )
            + f" На каждом виде обведи ABCD. Проверь, что AD = BC ≈ {fmt(target)}, AB = CD ≈ {fmt(length)}. Диагонали равны."
        )
        assert abs((Q - A) @ (last - Q if par else B - Q)) < 1e-6
        assert np.allclose([norm(q - p) for p, q in zip(shape, shape[1:])],
                           [length, target, length, target])
        assert np.isclose(norm(shape[0] - shape[2]), norm(shape[1] - shape[3]))
        if n in (28, 29):
            finish += " Все стороны равны, смежные стороны перпендикулярны. Получился квадрат."
    elif diagonal:
        C = 2 * K - A
        pair(7, C, "C", delta=(6 * side, 1) if side else (4, -3))
        shape = [A, B, C, opposite, A]
        assert np.allclose((B + opposite) / 2, K) and np.isclose(norm(B - opposite), factor * norm(A - C))
        assert np.allclose([norm(q - p) for p, q in zip(shape, shape[1:])], hypot(length, target))
        finish = "На продолжении A′O′ и A″O″ отложи O′C′ = A′O′ и O″C″ = A″O″. Соедини A, B, C, D. "
        if n == 8:
            finish += f"В пространстве BD ≈ {fmt(2 * target)}, AC ≈ {fmt(2 * length)}. Проверка даёт BD/AC = 3/4. Диагонали делятся пополам и перпендикулярны, значит, все четыре стороны равны."
        else:
            finish += f"В пространстве AC = BD ≈ {fmt(2 * length)}, а сторона равна AO·√2 ≈ {fmt(length * sqrt(2))}."
    else:
        shape = [A, B, opposite, A]
        finish = "Соедини A, B и C на каждом виде. " + (
            f"Катеты равны AK·√2 ≈ {fmt(length * sqrt(2))}. Гипотенуза BC = 2AK ≈ {fmt(2 * length)}. По обратной теореме Пифагора угол A прямой."
            if n in (17, 25, 27)
            else f"По теореме Пифагора AB = AC = √(AK² + KB²) = 2KB = BC ≈ {fmt(2 * target)}. Треугольник равносторонний."
        )
    if n in (25, 27):
        assert np.allclose((B + opposite) / 2, K)
        assert np.isclose((B - A) @ (opposite - A), 0)
        assert np.isclose(norm(B - opposite), 2 * length)
        if n == 25:
            finish = f"Соедини A, B и C на обоих видах. BC = 2AK ≈ {fmt(2 * length)}. Из равенства KB и KC и условия AK ⟂ BC следует AB = AC ≈ {fmt(length * sqrt(2))}. Получившийся треугольник также прямоугольный."
    step("Ответ и проверка", finish)
    for f in views:
        path(7, "res", map(f, shape))
    endtask()


for num in (8, 9, 11, 15, 16, 17, 19, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30):
    poly(num)


# Surfaces shared by the tangent-plane and intersection problems.
def outline_circle(center, r, hidden=()):
    """Draw the plan outline, splitting it at the limits of any obscured arcs."""
    if not hidden:
        circ(0, "vis", center, r)
        return
    for i, (a, b) in enumerate(hidden):
        next_a = hidden[i+1][0] if i+1 < len(hidden) else hidden[0][0] + 2*pi
        circ(0, "hid", center, r, None, a, b)
        circ(0, "vis", center, r, None, b, next_a)


def vertical_cone(x, r, h, hidden=(), covered=None):
    if covered is None:
        path(0, "vis", [V(x - r, 0), V(x, -h), V(x + r, 0)])
    else:
        z0, z1 = covered
        p = V(x + r*(1-z0/h), -z0)
        q = V(x + r*(1-z1/h), -z1)
        path(0, "vis", [V(x - r, 0), V(x, -h), q])
        line(0, "hid", q, p)
        line(0, "vis", p, V(x + r, 0))
    line(0, "axis", V(x, 4), V(x, -h - 4))
    outline_circle(V(x, off), r, hidden)
    crosshair(x, off, r)


def ring(R, r, quarter):
    theta = pi / 2 if quarter else pi
    for radius, c in [(R + r, "vis"), (R - r, "vis"), (R, "axis")]:
        circ(0, c, V(0, 0), radius, None, -theta, 0)
    if quarter:
        line(0, "vis", V(0, -R - r), V(0, -R + r))
    line(0, "axis", V(0, 3), V(0, -R - r - 4))
    for sign in [1] if quarter else [1, -1]:
        p = V(sign * R, off)
        circ(0, "vis", p, r, None, -pi / 2, pi / 2) if sign == 1 else circ(
            0, "vis", p, r, None, pi / 2, 3 * pi / 2
        )
        circ(0, "hid", p, r, None, pi / 2, 3 * pi / 2) if sign == 1 else circ(
            0, "hid", p, r, None, -pi / 2, pi / 2
        )
        line(0, "axis", p - V(0, r + 4), p + V(0, r + 4))
    left = 0 if quarter else -R
    for y in [off - r, off + r]:
        line(0, "vis", V(left, y), V(R, y))
    if quarter:
        line(0, "vis", V(0, off - r), V(0, off + r))
    line(0, "axis", V(left - (4 if quarter else r + 4), off), V(R + r + 4, off))


def sphere(n, hidden=None):
    x, y, z, r = {
        22: (0, 0, 0, 56),
        24: (22, 0, 40, 40),
        25: (24, 0, 0, hypot(29, 35)),
        28: (0, 0, 0, 50),
        30: (22.5, 0, 40, 40),
    }[n]
    circ(0, "vis", V(x, -z), r, None, -pi if z == 0 else -2 * pi, 0)
    if z == 0:
        line(0, "axis", V(x, 4), V(x, -r - 4))
    else:
        crosshair(x, -z, r)
    outline_circle(V(x, y + off), r, hidden(x, r) if hidden else ())
    crosshair(x, y + off, r)
    return V(x, y, z), r


def slant():
    for x, z in [(0, 14), (34, 84)]:
        line(0, "vis", V(x - 37, -z), V(x + 37, -z))
        crosshair(x, off, 37)
    circ(0, "vis", V(34, off), 37)
    circ(0, "vis", V(0, off), 37, None, pi / 2, 3 * pi / 2)
    circ(0, "hid", V(0, off), 37, None, -pi / 2, pi / 2)
    for x in [-37, 37]:
        line(0, "vis", V(x, -14), V(x + 34, -84))
        line(0, "vis", V(0, off + x), V(34, off + x))
    line(0, "axis", V(-2, -10), V(36, -88))
    return V(34, 0, 70)


offsets = {8: 58, 15: 59, 16: 55, 17: 55, 19: 69, 21: 53, 22: 64, 23: 58, 24: 62,
           25: 64, 26: 53, 27: 54, 28: 61, 29: 61, 30: 63}


def tangent(n):
    cone = n in (15, 17, 27)
    ball = n in (22, 24, 25, 28, 30)
    name = "конуса" if cone else "сферы" if ball else "цилиндра" if n == 19 else "тора"
    start(
        n,
        "Б",
        f"Дать определения касательной плоскости и нормали. Описать алгоритм построения и построить их проекции для поверхности {name} в точке A.",
        offsets[n],
    )
    extents = {16: (-15, 108), 21: (-15, 108), 25: (-38, 81),
               26: (-15, 106), 27: (-56, 56), 28: (-62, 62), 30: (-42, 75)}
    axis(*extents.get(n, (-86, 83)))
    step(
        "Касательная плоскость и нормаль",
        "В регулярной точке A касательные к кривым на поверхности образуют <b>касательную плоскость τ</b>. Её задают две пересекающиеся в A касательные разных направлений. <b>Нормаль n</b> проходит через A перпендикулярно τ. Найдём вторую проекцию A, затем зададим плоскость и проверим перпендикулярность.",
    )
    if cone:
        r, h = 40, {15: 86, 17: 104, 27: 85}[n]
        vertical_cone(0, r, h)
        S = V(0, 0, h)
        if n in (15, 27):
            x, y = (-19, 14) if n == 15 else (-24, 12)
            A = V(x, y, h * (1 - hypot(x, y) / r))
            step(
                "От A′ к высоте точки",
                "Точка A′ задаёт расстояние от оси. Начерти через A′ окружность с центром S′. Перенеси её левую крайнюю точку на левую очерковую образующую. Горизонталь этого уровня пересечёт линию связи из A′ в A″.",
            )
        else:
            A = V(19, root((r * (1 - 15 / h)) ** 2 - 19**2), 15)
            step(
                "Окружность уровня A",
                "Точка A″ лежит в очерке вертикального конуса. Через A″ проведи горизонталь до правой очерковой образующей. Сними радиус сечения от оси и проведи окружность на плане. На линии связи возьми ближнюю точку A′, ниже оси симметрии плана. Если задана дальняя сторона, построение зеркально.",
            )
        d = norm(A[:2])
        M = V(d * np.sign(A[0]), 0, A[2])
        pair(0, S, "S", None, (-5, -1), "pdot", False)
        pair(2, M, "M", 6 if n == 27 else 5)
        line(2, "aux", front(M), front(A), 5)
        circ(2, "aux", plan(S), d, 5)
        u = V(-A[1], A[0], 0)
        v = S - A
        step(
            "Касательная h к параллели",
            "Радиус параллели на плане направлен от S′ к A′. Через A′ проведи h′ перпендикулярно этому радиусу. Фронтальная проекция h″ горизонтальна и проходит через A″.",
        )
        both(3, "thin", S, A, 4)
        straight(3, "res", A, u, 26, "h")
        G = S + (A - S) * r / d
        step(
            "Вторая прямая плоскости",
            "Касательная плоскость конуса содержит всю образующую SA. Продолжи S′A′ до основания в G′. Найди G″ на оси x. Образующая SG и горизонталь h задают τ.",
        )
        pair(4, G, "G", None, (5, 4))
        both(4, "res", S, G)
        N = V(0, 0, A[2] - d * r / h)
        step(
            "Нормаль к конусу",
            "В осевом сечении через M проведи перпендикуляр к очерковой образующей до оси в N″. При возвращении точки M на место A точка N остаётся на оси. На плане N′ совпадает с S′. Соедини A и N на обоих видах.",
        )
        line(5, "aux", front(M), front(N), 6)
        point(5, front(N), "N″", None, (-5, 4))
        normal = A - N
        both(5, "tl", N, A + unit(normal) * 11)
        if n == 27:
            label(5, front(A + unit(normal) * 11) + V(-4, 4), "n″")
            label(5, plan(A + unit(normal) * 11) + V(-5, 6), "n′")
        answer = "Плоскость τ проходит через h и SG. Нормаль AN перпендикулярна обеим этим прямым."
    elif n == 19:
        g = slant()
        F = V(-root(37**2 - 20**2), 20, 14)
        A = F + g * ((-19 - F[0]) / 34)
        step(
            "Образующая через A",
            "Образующие параллельны фронтальной плоскости. Через A′ проведи параллель к оси цилиндра на плане. Слева на нижней окружности получишь F′. Перенеси F′ на нижнее основание в F″. Через F″ проведи g″ параллельно оси до линии связи из A′.",
        )
        pair(2, F, "F", None, (-4, 5))
        both(2, "aux", F, F + g, 4)
        u = V(-F[1], F[0], 0)
        v = g
        step(
            "Касательная в основании",
            "В F′ проведи касательную t′ к окружности нижнего основания перпендикулярно O′F′. На виде спереди t″ совпадает с уровнем основания. Перенеси касательную параллельно самой себе в A.",
        )
        pair(3, V(0, 0, 14), "O", 5)
        line(3, "thin", V(0, off), plan(F), 5)
        straight(3, "auxs", F, u, 16, "t", 5)
        straight(3, "res", A, u, 24, "h")
        step(
            "Плоскость через образующую",
            "Проведи g через A параллельно оси. Плоскость τ задают g и h. При движении вдоль образующей касательная плоскость цилиндра остаётся одной и той же.",
        )
        both(4, "res", F, F + g)
        step(
            "Нормаль в точке A",
            "Так как h — горизонталь, проведи <b>n′ ⟂ h′</b>. Образующая g параллельна π₂, поэтому <b>n″ ⟂ g″</b>. Обе проекции нормали проходят через одноимённые проекции A.",
        )
        normal = np.cross(u, v)
        straight(5, "tl", A, normal, 30, "n")
        answer = "τ = (g, h). Проекция n′ параллельна O′F′, а n″ перпендикулярна фронтальной проекции оси наклонного цилиндра."
    else:
        if ball:
            O, r = sphere(n)
            if n == 28:
                x, y = -30, 20.5
                rad = hypot(x, y)
                z = root(r**2 - rad**2)
                A = V(x, y, z)
                step(
                    "От A′ к параллели сферы",
                    "Через заданную A′ проведи окружность с центром O′. Перенеси её левую крайнюю точку M′ на полукруг очерка сферы. Из M″ проведи горизонталь до линии связи из A′. Получишь A″. На чертеже показана только верхняя полусфера.",
                )
                pair(2, V(-rad, 0, z), "M", 5, (-5, -2))
            else:
                x, z = {22: (-43, 20), 24: (39, 59), 25: (50, 18), 30: (39.5, 59)}[n]
                rad = root(r * r - (z - O[2]) ** 2)
                A = V(x, root(rad**2 - (x - O[0]) ** 2), z)
                step(
                    "Параллель сферы через A",
                    "Проведи через A″ горизонталь до очерка сферы. От оси до очерка измерь радиус параллели. На плане проведи эту окружность с центром O′. Из двух пересечений с линией связи выбери ближнее, ниже O′. Для дальней точки решение зеркально.",
                )
                if n in (25, 30):
                    point(2, V(x, off - A[1]), "", 3, color="adot")
                    line(2, "cons", front(A), V(x, off - A[1]), 3)
            pair(1, O, "O", None, (-4, -3), "pdot")
            line(2, "aux", V(O[0] - rad, -z), V(O[0] + rad, -z), 5)
            circ(2, "aux", plan(O), rad, 5)
            step(
                "Нормаль — радиус сферы",
                "Нормаль к сфере проходит через её центр O. Проведи O′A′ и O″A″ и продолжи обе прямые за точку A.",
            )
        else:
            R, r = {23: (44, 27), 26: (60, 36), 29: (45, 27)}.get(n, (60, 38))
            ring(R, r, n not in (23, 29))
            x, z = {16: (11, 76), 21: (21, 81), 23: (49, 33), 26: (19, 70), 29: (49, 34)}[n]
            q = hypot(x, z)
            A = V(x, root(r * r - (q - R) ** 2), z)
            O = V(x * R / q, 0, z * R / q)
            step(
                "Центр меридиана",
                "Ось вращения перпендикулярна π₂. Через центр дуг на оси x и A″ проведи луч. Он пересекает осевую дугу тора в O″ — центре окружности сечения трубки. O′ лежит на оси симметрии плана. Радиус трубки r равен половине разности внешнего и внутреннего радиусов тора.",
            )
            pair(2, O, "O", None, (-5, 4), "pdot")
            line(2, "aux", V(0, 0), front(A) * (R + r) / q, 5)
            step(
                "Глубина и нормаль",
                "Сечение трубки проецируется на луч отрезком. На свободном месте построй прямоугольный треугольник с гипотенузой r и катетом O″A″. Второй катет — глубина от оси симметрии плана. Отложи её вниз на линии связи A″, получишь ближнюю A′. Для дальней точки откладывай вверх. Нормаль n проходит через центр трубки O.",
            )
            if n == 26:
                P = V(71, -94)
            elif n == 29:
                P = V(-67, -86)
            else:
                P = V(-46 if n != 23 else -66, -91 if n == 23 else -74)
            Q = P + V(q - R, 0)
            T = Q + V(0, A[1])
            path(3, "auxs", [P, Q, T], 5)
            line(3, "tl", T, P, 5)
            label(3, (P + T) / 2 + V(-4, 3), "r", 5)
            label(3, (Q + T) / 2 + V(6, 0), "Δy", 5, "alb")
            line(3, "aux", plan(A), V(x, off), 5)
        normal = A - O
        assert abs(norm(normal) - r) < 1e-6
        both(3, "tl", O - unit(normal) * 7, A + unit(normal) * 11)
        label(3, front(A + unit(normal) * 11) + V(4, 0), "n″")
        label(3, plan(A + unit(normal) * 11) + V(4, 0), "n′")
        u = V(-normal[1], normal[0], 0)
        v = V(-normal[2], 0, normal[0])
        step(
            "Фронталь f",
            "Проведи f″ через A″ перпендикулярно n″. На плане f′ проходит через A′ параллельно x. Это фронталь касательной плоскости."
            + (" Она касается круговой параллели тора." if not ball else ""),
        )
        straight(4, "res", A, -v if n == 26 else v, 24, "f")
        step(
            "Горизонталь h",
            "Через A′ проведи h′ под прямым углом к n′. На виде спереди h″ проходит через A″ параллельно x. Обе построенные линии уровня проходят через A и перпендикулярны нормали.",
        )
        straight(5, "res", A, u, 25, "h")
        answer = "Касательная плоскость τ задана пересекающимися прямыми h и f. Нормаль n = OA. Проверь h′ ⟂ n′ и f″ ⟂ n″."
    given = plan if n in (15, 19, 27, 28) else front
    point(0, given(A), "A′" if given == plan else "A″", None, (-5, -3), "pdot")
    s = 3 if not ball and not cone and n != 19 else 2
    line(s, "cons", front(A), plan(A))
    point(
        s,
        front(A) if given == plan else plan(A),
        "A″" if given == plan else "A′",
        None,
        (5, 4),
    )
    assert abs(unit(normal) @ unit(u)) < 1e-7 and abs(unit(normal) @ unit(v)) < 1e-7
    step(
        "Ответ",
        answer
        + " На произвольной проекции угол между нормалью и наклонной касательной может отличаться от 90°.",
    )
    endtask()


for num in (15, 16, 17, 19, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30):
    tangent(num)


def curve(s, view, points, visible, end=None):
    """Split a projected curve at changes of visibility."""
    points = list(points)
    i = 0
    for j in range(1, len(points)):
        if j == len(points) - 1 or visible(points[i]) != visible(points[j]):
            path(
                s,
                "res" if visible(points[i]) else "resh",
                map(view, points[i : j + 1]),
                end,
            )
            i = j


def supports(s, p, k, end=None):
    pair(s, p, k, end, (-5, -3) if p[0] < -32 and k == "1" else (4, -3))


def spindle_and_cone(n):
    """Common views for 8Б, 8В and 15В. The two axes have the same depth."""
    height = 87.5 if n == 8 else 86
    distance = 34
    vertical_cone(-distance, 40, height)
    # Distance of the meridian circle centre from the torus axis.
    # Its radius is d + 40 and the top of the arc is at z = 99.
    d = ((99 - 40) ** 2 - 40**2) / 80

    def a(z):
        return 40 * (1 - z / height)

    def b(z):
        return root((d + 40) ** 2 - (z - 40) ** 2) - d

    for sign in (-1, 1):
        path(0, "vis", [V(sign * b(z), -z) for z in np.linspace(0, 99, 160)])
    line(0, "axis", V(0, -103), V(0, 4))
    line(0, "axis", V(-45, -40), V(45, -40))
    circ(0, "vis", V(0, off), 40)
    circ(0, "hid", V(0, off), b(0))
    crosshair(0, off, 40)
    return distance, height, d, a, b


def tangent_eight():
    start(
        8, "Б",
        "Дать определения касательной плоскости и нормали к поверхности. Описать алгоритм построения. Построить проекции касательной плоскости и нормали к поверхности тора в точке A, принадлежащей этой поверхности.",
        offsets[8],
    )
    steps[0]["x"] = steps[0]["x"].split("<br>")[0] + (
        "<br><i>В условии указан тор, но A″ находится за его очерком. На схеме сохранена исходная отметка. Ниже разобраны проверка и два возможных уточнения условия.</i>"
    )
    axis(-86, 55)
    D, H, d, a, b = spindle_and_cone(8)
    x, z = -48, 18.5
    given = V(x, -z)
    point(0, given, "A″", None, (-6, 6), "pdot")
    tor, cone = V(0, 0, z), V(-D, 0, z)
    assert abs(x) > b(z) and abs(x + D) < a(z)

    step(
        "Что нужно построить",
        "В регулярной точке поверхности <b>касательная плоскость τ</b> содержит касательные ко всем гладким кривым поверхности, проходящим через эту точку. <b>Нормаль n</b> проходит через точку перпендикулярно τ.<br>Сначала проверь принадлежность точки поверхности и найди вторую проекцию. Затем построй две пересекающиеся касательные или найди нормаль и задай плоскость двумя прямыми, перпендикулярными ей.",
    )
    line(1, "auxs", V(-72, -z), V(49, -z), 3)
    step(
        "Проверка точки A″",
        f"Горизонтальная плоскость на уровне A″ пересекает тор по окружности радиуса {fmt(b(z))} в единицах схемы. Расстояние от A″ до оси тора равно {fmt(abs(x))} и больше этого радиуса. На плане линия связи из A″ проходит левее всей окружности.<br><b>На торе нет точки с такой проекцией A″.</b> Поэтому записанное условие не имеет решения. Рассмотрим два возможных уточнения.",
    )
    line(2, "res", given, V(-b(z), -z), 3)
    point(2, V(-b(z), -z), "L″", 3, (5, -4))
    point(2, plan(tor), "O′", 3, (4, 6))
    circ(2, "aux", plan(tor), b(z), 3)
    line(2, "cons", given, V(x, off + 43), 3)

    # Conditional interpretation 1: the point as marked, on the cone.
    step(
        "Если имелся в виду конус",
        "Сохраним A″ и проверим конус. На высоте A″ измерь расстояние от оси конуса до очерковой образующей. Этим радиусом проведи окружность с центром S′ на плане. Линия связи из A″ пересекает её дважды. На схеме выбрана ближняя точка A′, ниже линии центров. Для дальней точки построение зеркально.",
    )
    S = V(-D, 0, H)
    A = V(x, root(a(z) ** 2 - (x + D) ** 2), z)
    pair(3, S, "S", 5, (-5, -3), "pdot", False)
    M = V(-D - a(z), 0, z)
    both(3, "auxs", cone, M, 5)
    line(3, "cons", front(M), plan(M), 5)
    circ(3, "aux", plan(cone), a(z), 5)
    line(3, "cons", given, plan(A), 5)
    point(3, plan(A), "A′", 5, (-6, 5))
    point(3, V(x, off - A[1]), "", 4, color="adot")
    step(
        "Конус в точке A",
        "Проведи образующую SA и касательную h к параллели. На плане h′ ⟂ S′A′, а h″ проходит через A″ параллельно x. Это две прямые плоскости τ.<br>Отметь M″ на левой очерковой образующей на высоте A″. Проведи из M″ перпендикуляр к этой образующей до оси конуса в K″. При повороте M в A точка K остаётся на оси, K′ совпадает с S′. <b>Нормаль к конусу — AK.</b>",
    )
    K = V(-D, 0, z - a(z) * 40 / H)
    h = V(-A[1], A[0] + D, 0)
    assert abs((A - K) @ h) < 1e-6 and abs((A - K) @ (S - A)) < 1e-6
    point(4, front(M), "M″", 5, (-6, 6))
    point(4, front(K), "K″", 5, (9, -2))
    line(4, "aux", front(M), front(K), 5)
    both(4, "res", S, A, 5)
    straight(4, "res", A, h, 22, "h", 5)
    both(4, "tl", K, A + unit(A - K) * 12, 5)

    # Conditional interpretation 2: the stated surface, with a separate example P.
    step(
        "Пример для тора в точке P",
        "Сохраним тор. Для примера выберем <b>другую точку P″</b> на той же горизонтали, внутри очерка тора. Правая граница параллели — M″. На плане из центра O′ проведи окружность радиуса O″M″. На линии связи из P″ выбери ближнюю точку P′. Точка M′ лежит на правом конце диаметра.",
    )
    P = V(20, root(b(z) ** 2 - 20**2), z)
    M = V(b(z), 0, z)
    point(5, front(tor), "O″", 7, (4, 6))
    point(5, plan(tor), "O′", 6, (-5, -3))
    pair(5, M, "M", 7, (5, -3), "adot")
    pair(5, P, "P", None, (5, 6))
    both(5, "auxs", tor, M, 7)
    circ(5, "aux", plan(tor), b(z), 8)
    step(
        "Нормаль к тору",
        "Центр C″ правой дуги очерка найди на горизонтали экватора с помощью серединного перпендикуляра к хорде этой дуги. Проведи радиус C″M″ до пересечения с осью тора в N″. При повороте меридиана из M в P точка N остаётся на оси. На плане N′ совпадает с O′. <b>Прямые N′P′ и N″P″ задают нормаль n.</b>",
    )
    C = V(-d, 0, 40)
    N = C + (M - C) * d / (d + b(z))
    assert abs(N[0]) < 1e-6 and abs(norm(M - C) - (40 + d)) < 1e-6
    normal = P - N
    point(6, front(C), "C″", 7, (-4, -4))
    line(6, "aux", front(C), front(M), 7)
    pair(6, N, "N", None, (-6, -3), connect=False)
    end = P + unit(normal) * 12
    both(6, "tl", N - unit(normal) * 8, end)
    label(6, front(N) + V(6, -2), "n″")
    label(6, plan(end) + V(4, 2), "n′")
    step(
        "Плоскость через P",
        "Проведи горизонталь h через P. На плане h′ перпендикулярна N′P′ и касается окружности параллели. На виде спереди h″ параллельна x.<br>Через P″ проведи фронталь f″ перпендикулярно N″P″, а через P′ проведи f′ параллельно x. Обе прямые лежат в плоскости, перпендикулярной нормали.",
    )
    h = V(normal[1], -normal[0], 0)
    f = V(-normal[2], 0, normal[0])
    assert abs(normal @ h) < 1e-6 and abs(normal @ f) < 1e-6
    assert norm(np.cross(h, f)) > 1e-6
    straight(7, "res", P, h, 23, "h")
    straight(7, "res", P, f, 23, "f")
    step(
        "Ответ и проверка",
        "<b>Для A″ с листа построение на торе невозможно.</b> Линия связи не пересекает параллель тора. Если в условии подразумевался конус, решение для A дано на шаге 5.<br>На итоговом чертеже показан пример для тора в точке P. Плоскость τ задана прямыми h и f, нормаль — PN. Проверка даёт h′ ⟂ n′ и f″ ⟂ n″.",
    )
    endtask()


tangent_eight()


def levels(n):
    what = {8: "тора и конуса", 15: "тора и конуса", 22: "тора и сферы", 24: "сферы и конуса", 30: "сферы и конуса"}[n]
    start(
        n,
        "В",
        f"Использование вспомогательных плоскостей при построении линии пересечения поверхностей. Указать область применения способа и построить проекции линии пересечения {what}.",
        offsets[n],
    )
    axis(-86, 78)
    if n in (8, 15):
        D, _, _, a, b = spindle_and_cone(n)
        z0, z1 = 0, brentq(lambda z: a(z) + b(z) - D, 60, 85)
        origin = V(-D, 0, 0)
        switch = 40
        limits = "Начни с плоскости основания z = 0. На плане окружность основания конуса и окружность нижнего среза тора дают две разные точки. Их фронтальные проекции совпадают на оси x. Верхняя точка — пересечение правой образующей конуса с левой дугой тора. Здесь окружности сечения касаются снаружи."
        check = "На уровне экватора тора его радиус максимален. Отметь обе точки сечения именно здесь. Ниже этого уровня их закрывает верхняя часть тора, выше обе поверхности открыты сверху."
        final = "В пространстве линия идёт от одной точки основания через верхнюю точку к другой точке основания. На плане две ветви симметричны относительно линии центров. Концы на основании между собой не соединяй."
    elif n == 22:
        sphere(n)
        d = 41.25
        a = lambda z: root(56**2 - z * z)
        b = lambda z: root((40 + d) ** 2 - z * z) - d
        for sign in (-1, 1):
            path(0, "vis", [V(sign * b(z), -z) for z in np.linspace(0, 70, 160)])
        line(0, "axis", V(0, -75), V(0, 2))
        circ(0, "vis", V(0, off + 27), 40)
        crosshair(0, off + 27, 40)
        D = 27
        z0, z1 = 0, brentq(lambda z: a(z) + b(z) - D, 53, 56)
        origin = V(0, 0, 0)
        limits = "Центры на плане лежат на одной вертикальной линии. Начни с двух пересечений окружностей основания при z = 0. Для верхней точки сечения касаются внешним образом. Радиусы в сумме равны расстоянию между центрами. Точка лежит между ними на плане, а спереди — на оси симметрии выше пересечений очерков."
        check = "Видимость спереди меняется, когда горизонтальная проекция попадает на поперечный диаметр сечения тора. Тогда глубина равна глубине его оси. На виде спереди это точки касания линии пересечения с очерком тора. Для уточнения пересекай сферу с фронтальной плоскостью через ось тора."
        final = "Слева и справа на основании находятся две разные точки. Кривая проходит через них и верхнюю точку на оси. Её проекция спереди сначала расширяется, затем сужается. Простые пересечения очерков сферы и тора не дают общих точек, так как их оси находятся на разной глубине."
    else:
        center, _ = sphere(n)
        radius, height = (48, 98) if n == 24 else (47, 97.5)
        D = center[0]
        origin = V(0, 0, 0)
        a = lambda z: radius * (1 - z / height)
        b = lambda z: root(40**2 - (z - 40) ** 2)
        z0 = brentq(lambda z: a(z) - b(z) - D, 0, 15)
        z1 = brentq(lambda z: a(z) + b(z) - D, 70, 80)
        if n == 30:
            angle = acos((radius**2 + D**2 - 40**2) / (2 * radius * D))
            vertical_cone(0, radius, height, [(-angle, angle)], (z0, z1))
        else:
            vertical_cone(0, radius, height)
        switch = 40
        limits = "Оси лежат в общей фронтальной плоскости. Две точки на правой очерковой образующей конуса и окружности сферы дают нижнюю и верхнюю границы. Перенеси их на линию центров плана. Внизу сечения касаются внутренним образом, вверху — внешним."
        check = "На высоте центра сферы проведи плоскость её экватора. Сечение сферы теперь самое большое. Пересечения с параллелью конуса дают на плане две точки смены видимости. Выше экватора ветви видны сверху, ниже их закрывает сфера."
        final = "Получается замкнутая пространственная кривая. На плане она состоит из двух зеркальных ветвей, соединённых в нижней и верхней точках. Спереди обе половины накладываются друг на друга."

    def u(z):
        return (a(z) ** 2 - b(z) ** 2 + D * D) / (2 * D)

    if n == 22:
        switch = brentq(lambda z: u(z) - D, 30, 45)

    def at(z, sign):
        h = u(z)
        v = sign * root(a(z) ** 2 - h * h)
        p = origin + (V(v, h, z) if n == 22 else V(h, v, z))
        assert abs(norm(p[:2] - origin[:2]) - a(z)) < 1e-5
        assert (
            abs(norm(p[:2] - ([0, D] if n == 22 else [origin[0] + D, 0])) - b(z)) < 1e-5
        )
        return p

    def mark_pair(s, z, left, right, end):
        p, q = at(z, 1), at(z, -1)
        if n in (8, 30):
            # One front elevation, two distinct positions in plan.
            assert np.allclose(front(p), front(q)) and not np.allclose(plan(p), plan(q))
            line(s, "cons", front(p), plan(p), end)
            point(s, front(p), f"{left}″ ≡ {right}″", end, (-12, -3))
            point(s, plan(p), left + "′", end, (5, 6))
            point(s, plan(q), right + "′", end, (5, -3))
        else:
            supports(s, p, left, end)
            supports(s, q, right, end)

    def section(s, z, end):
        for center, radius in [
            (origin[0:2], a(z)),
            (V(0, D) if n == 22 else V(origin[0] + D, 0), b(z)),
        ]:
            circ(s, "aux", center + V(0, off), radius, end)
        line(s, "auxs", V(-80, -z), V(72, -z), end)
        label(s, V(-84, -z + 1), "α″", end, "alb")

    step(
        "Почему выбираем горизонтальные плоскости",
        "Вспомогательные плоскости удобны, когда они рассекают обе поверхности по простым линиям. Здесь горизонтальная плоскость α даёт две окружности. На π₁ они показаны без искажения. Каждая их общая точка на высоте α принадлежит обеим поверхностям.",
    )
    section(1, z0 + (z1 - z0) * 0.35, 2)
    if n == 8:
        limits += " На плане верхняя точка 2′ лежит между центрами сечений. Через неё проходят обе ветви."
        check += " На плане точкам 5′ и 6′ соответствуют общие точки окружности экватора и сечения конуса."
        final += " Спереди ближняя и дальняя ветви совпадают. На плане участок над экватором виден, обе дуги от экватора до основания скрыты."
        for z in (z0, z1):
            circ(2, "aux", V(-D, off), a(z), 3)
            circ(2, "aux", V(0, off), b(z), 3)
    if n == 30:
        limits += " Внизу радиус сечения конуса равен сумме расстояния между осями и радиуса сечения сферы. Вверху сумма радиусов равна расстоянию между осями."
        for z in (z0, z1):
            circ(2, "aux", V(0, off), a(z), 3)
            circ(2, "aux", V(D, off), b(z), 3)
    step("Границы построения", limits)
    for i, z in enumerate([z0, z1]):
        p = at(z, 1)
        if norm(p - at(z, -1)) > 0.1:
            mark_pair(2, z, "1", "1а", 7)
        else:
            supports(2, p, str(i + 1), 7)
        line(2, "aux", V(-75, -z), V(70, -z), 3)
    step(
        "Сечения на одном уровне",
        "Проведи α″ параллельно x между крайними высотами. Для каждой поверхности измерь по горизонтали расстояние от её оси до очерка. Это радиус соответствующего сечения. На плане начерти окружности из проекций осей, сохраняя расстояние между их центрами.",
    )
    z = z0 + 0.35 * (z1 - z0)
    section(3, z, 5)
    step(
        "Две общие точки",
        "Отметь на плане пересечения окружностей 3′ и 4′. По вертикальным линиям связи перенеси их на α″. "
        + (
            "Получатся две точки на одинаковой высоте по разные стороны оси."
            if n == 22
            else "Обе точки имеют одну абсциссу, поэтому на фронтальном виде совпадают."
        ),
    )
    mark_pair(4, z, "3", "4", 5)
    step("Смена видимости", check)
    section(5, switch, 6)
    mark_pair(5, switch, "5", "6", 7)
    step(
        "Промежуточные точки",
        "Повтори построение на нескольких уровнях. Участки около касаний уточни дополнительными сечениями. Точки одной ветви соединяй последовательно по высоте. "
        + (
            "Спереди видимая часть расположена ближе к зрителю, чем оси обеих поверхностей. Сверху видны обе ветви, так как радиусы обоих сечений убывают с высотой."
            if n == 22
            else "На фронтальном виде показывай сплошную проекцию ближней ветви. На плане штриховой линией выдели участок ниже экватора."
        ),
    )
    for t in [0.08, 0.22, 0.48, 0.64, 0.82, 0.94]:
        z = z0 + t * (z1 - z0)
        if n in (8, 30):
            # The two points already share their front view. Keep the
            # projectors for the reference levels to avoid masking the dots.
            point(6, front(at(z, 1)), "", 7)
            for i in [1, -1]:
                point(6, plan(at(z, i)), "", 7)
        else:
            for i in [1, -1]:
                pair(6, at(z, i), "", 7)
    step("Линия пересечения", final)
    for i in [1, -1]:
        pts = [
            at(z0 + (z1 - z0) * (1 - cos(t)) / 2, i) for t in np.linspace(0, pi, 321)
        ]
        if i == 1 or n == 22:
            curve(7, front, pts, lambda p: n != 22 or p[2] <= switch)
        curve(7, plan, pts, lambda p: n == 22 or p[2] >= switch)
    endtask()


for num in [8, 15, 22, 24, 30]:
    levels(num)


def cylinder_ring():
    start(
        16,
        "В",
        "Одна из поверхностей занимает проецирующее положение. Описать алгоритм и построить линию пересечения тора и цилиндра.",
        55,
    )
    R, r = 60, 38
    axis(-11, 106)
    ring(R, r, True)
    cx = root(R**2 - r**2)
    C = V(cx, -r)
    circ(0, "vis", C, r)
    crosshair(cx, -r, r)
    path(
        0,
        "vis",
        [
            V(cx + x, off + y)
            for x, y in [(-r, -44), (r, -44), (r, 44), (-r, 44), (-r, -44)]
        ],
    )
    line(0, "axis", V(cx, off - 48), V(cx, off + 48))
    phi = atan2(r, cx)

    def at(t, i):
        x, z = cx + r * cos(t), r + r * sin(t)
        q = hypot(x, z)
        y = i * root(r * r - (q - R) ** 2)
        assert abs((q - R) ** 2 + y * y - r * r) < 1e-6
        return V(x, y, z)

    step(
        "Какая проекция уже известна",
        "Образующие цилиндра перпендикулярны π₂. Вся боковая поверхность проецируется в окружность. На ней оставляем точки, попавшие в полосу между двумя дугами тора. Здесь окружность целиком в этой полосе и касается обеих границ.",
    )
    circ(1, "res", C, r, 2)
    step(
        "Касания очерков",
        "Соедини центр дуг тора с центром окружности цилиндра. Эта прямая проходит через точки касания с внешней и внутренней дугами. В обеих точках глубина совпадает с глубиной средней плоскости тора. На плане точки 1′ и 2′ лежат на оси симметрии.",
    )
    line(2, "aux", V(0, 0), front(at(phi, 1)), 4)
    for j in [0, 1]:
        supports(2, at(phi + j * pi, 1), str(j + 1))
    step(
        "Меридиональное сечение",
        "Возьми точку P″ на окружности цилиндра. Проведи луч из центра тора через P″. Отметь его встречу со средней дугой радиуса R. Отрезок от этой дуги до P″ даёт отклонение от центра круглого сечения трубки. Перенеси его на правый торцевой круг плана от центра вдоль горизонтального диаметра.",
    )
    p = at(pi / 2, 1)
    q = norm(front(p))
    line(3, "aux", V(0, 0), front(p) * (R + r) / q, 5)
    point(3, front(p), "P″", 5)
    point(3, front(p) * R / q, "M″", 5)
    line(3, "auxs", V(R, off), V(q, off), 5)
    step(
        "Пара точек на плане",
        "Через отметку проведи вертикаль до пересечения с торцевой окружностью. Из этих двух точек проведи горизонтали до линии связи из P″. Получатся P′ и симметричная ей точка. Алгебраическая проверка для расстояния ρ от центра дуг до P″ даёт Δy² = r² − (ρ − R)².",
    )
    line(4, "auxs", V(q, off - p[1]), V(q, off + p[1]), 5)
    for i in [1, -1]:
        t = at(pi / 2, i)
        line(4, "aux", V(q, off + t[1]), plan(t), 5)
        pair(4, t, "", 5)
    step(
        "Границы видимости сверху",
        "Отметь левую и правую точки окружности цилиндра. Здесь меняются его верхняя и нижняя половины. Отметь также пересечения со средней дугой тора. На плане они лежат на двух крайних горизонталях трубки. Видна та часть линии, которая принадлежит верхним половинам сразу обеих поверхностей.",
    )
    # |C + r·u| = R with |C| = R gives cos(t - phi) = -r/(2R).
    angle = np.arccos(-r / (2 * R))
    for t in (0, pi, phi + angle, phi - angle):
        if t not in (0, pi):
            assert abs(norm(front(at(t, 1))) - R) < 1e-6
        for i in (1, -1):
            pair(5, at(t, i), "", 7)
    step(
        "Построение ветвей",
        "Набери точки по обе стороны от каждой точки касания. Обходи окружность цилиндра последовательно. В касании глубина становится нулевой относительно средней плоскости, и ветви пересекаются. Продолжая гладкую кривую через такую точку, переходи на другую сторону оси плана.",
    )
    for j in range(12):
        for i in (1, -1):
            pair(6, at(pi * j / 6, i), "", 7)
    step(
        "Ответ",
        "На виде спереди линия совпадает с окружностью цилиндра. На плане ветви симметричны относительно горизонтальной оси. Сплошной линией выделены части выше оси цилиндра снаружи средней дуги тора. Остальные части показаны штрихами.",
    )
    circ(7, "res", C, r)
    for i in (1, -1):
        for j in [0, 1]:
            pts = [at(t, i) for t in np.linspace(phi + j * pi, phi + (j + 1) * pi, 301)]
            curve(7, plan, pts, lambda p: p[2] >= r and norm(front(p)) >= R)
    endtask()


def prism():
    start(
        21,
        "В",
        "Одна из поверхностей занимает проецирующее положение. Описать алгоритм и построить проекции линии пересечения тора с гранями призмы.",
        53,
    )
    R, r = 60, 38
    axis(-12, 108)
    ring(R, r, True)
    d = root(r * r - 26**2)
    A, B, C = V(34, -d), V(86, -d), V(60, r)

    def at(p):
        x, y = p
        q = R + root(r * r - y * y)
        z = root(q * q - x * x)
        assert abs((hypot(x, z) - R) ** 2 + y * y - r * r) < 1e-6
        return V(x, y, z)

    tri = [A, B, C, A]
    path(0, "vis", [p + V(0, off) for p in tri])
    for p in tri[:3]:
        line(0, "vis", V(p[0], 0), V(p[0], -99))
    line(0, "vis", V(34, -99), V(86, -99))
    step(
        "От плана к виду спереди",
        "Боковые рёбра призмы перпендикулярны π₁. Каждая боковая грань проецируется на сторону треугольника. Сначала отметь на плане рёбра L′, M′, N′ слева, справа и внизу. Затем для каждой точки стороны найди высоту на торе.",
    )
    for p, k in zip(tri, "LMN"):
        point(1, p + V(0, off), k + "′", 7, (-4, -2))
    step(
        "Дуга постоянной глубины",
        "Проведи через L′M′ фронтальную плоскость. Она рассекает тор по дугам с центром в начале координат на оси x. На плане горизонталь L′M′ пересекает торцевую окружность в самих L′ и M′. Их абсциссы — внутренний и внешний радиусы сечения. На отрезке LM работает внешняя дуга.",
    )
    circ(2, "aux", V(0, 0), 86, 4, -pi / 2, 0)
    circ(2, "aux", V(0, 0), 34, 4, -pi / 2, 0)
    line(2, "auxs", plan(at(A)), plan(at(B)), 4)
    step(
        "Опорные точки на рёбрах",
        "Внешняя дуга пересекает левое ребро выше основания в точке 1, правое — на оси x в точке 2. В N′ расстояние от оси трубки равно её радиусу. Сечение сжимается до дуги радиуса R, а N″ оказывается на оси x в точке 3. Внутренняя дуга в L′ даёт также отдельное касание в основании.",
    )
    for p, k in zip(tri, "123"):
        supports(3, at(p), k)
    point(3, V(34, 0), "T″", 7, (-4, -2))
    step(
        "Точки наклонных сторон",
        "Выбери горизонтальную линию на плане между осью и N′. Отметь её пересечения с L′N′ и M′N′. Правое пересечение с торцевой окружностью задаёт радиус внешней дуги. Построй эту дугу на π₂ и перенеси на неё обе точки по линиям связи.",
    )
    t = 0.62
    y = (A * (1 - t) + C * t)[1]
    q = R + root(r * r - y * y)
    line(4, "auxs", V(4, off + y), V(102, off + y), 5)
    circ(4, "aux", V(0, 0), q, 5, -pi / 2, 0)
    for p in [A, B]:
        pair(4, at(p * (1 - t) + C * t), "", 5)
    step(
        "Переход через очерк",
        "Проведи на плане горизонтальную ось тора. Она пересекает обе наклонные стороны. На виде спереди этим точкам соответствуют точки внешней дуги тора. Здесь меняется видимость. Выше оси плана точки лежат на дальней стороне, ниже — на ближней.",
    )
    for p in [A, B]:
        pair(5, at((p * r + C * d) / (r + d)), "", 7)
    step(
        "По одной линии для каждой грани",
        "Построй ещё несколько параллельных сечений. На каждом ребре меняется плоскость грани, поэтому соединяй точки каждой грани отдельно. Не сглаживай переход через ребро. Проекция задней грани LM на π₂ закрыта призмой.",
    )
    for p, b in itertools.pairwise(tri):
        for t in [0.14, 0.33, 0.57, 0.8, 0.95]:
            pair(6, at(p * (1 - t) + b * t), "", 7)
    step(
        "Ответ",
        "На плане проекция проходит по трём сторонам треугольника. На виде спереди две ветви на наклонных в плане гранях сходятся в точке 3 на оси x. Дуга задней грани соединяет 1 и 2. Точка T — отдельный контакт на нижней границе тора, через неё дополнительную ветвь не проводи.",
    )
    for p, b in itertools.pairwise(tri):
        pts = [
            at(p * (1 - t) + b * t) for t in (1 - np.cos(np.linspace(0, pi, 321))) / 2
        ]
        curve(7, front, pts, lambda p: p[1] >= 0)
        line(7, "res", plan(at(p)), plan(at(b)))
    point(7, V(34, 0), "T″", None, (-4, -2))
    endtask()


cylinder_ring()
prism()


def horizontal_cone(left, apex, h):
    r = h
    path(0, "vis", [V(left, 0), V(left, -2 * h), V(apex, -h), V(left, 0)])
    path(0, "vis", [V(left, off + r), V(left, off - r), V(apex, off), V(left, off + r)])
    for y in [-h, off]:
        line(0, "axis", V(left - 4, y), V(apex + 4, y))


def monge():
    start(
        17,
        "В",
        "Частные случаи пересечения поверхностей второго порядка. Сформулировать теорему Монжа и построить проекции линии пересечения двух конусов вращения.",
        56,
    )
    axis(-63, 62)
    h = 44
    r = 60 * 40 / hypot(40, 104)
    k = brentq(lambda k: (h - 40 * k) / hypot(1, k) - r, 0, 1)
    a = h / k - 40
    vertical_cone(0, 40, 104)
    horizontal_cone(-40, a, h)
    O = V(0, 0, h)
    for f in views:
        circ(0, "thin", f(O), r)
    step(
        "Теорема Монжа",
        "Если две различные поверхности второго порядка описаны около одной сферы, то линия их пересечения распадается на две плоские кривые второго порядка. Плоскости этих кривых проходят через прямую, соединяющую общие точки касания. В данном случае получаются два эллипса.",
    )
    pair(1, O, "O", 3)
    step(
        "Проверка общей сферы",
        "Центр O находится на пересечении осей. На фронтальной проекции опусти из O″ перпендикуляры к очерковым образующим обоих конусов. Их длины одинаковы и равны радиусу показанной окружности. Оси лежат в общей фронтальной плоскости, поэтому это истинные расстояния.",
    )
    for d, s in [(V(40, 104), V(0, -104)), (V(-1, k), V(a, -h))]:
        M = s + d * ((front(O) - s) @ d) / (d @ d)
        assert abs(norm(front(O) - M) - r) < 1e-6
        line(2, "auxs", front(O), M, 4)
        point(2, M, "", 4)
    step(
        "Четыре точки очерков",
        "В общей плоскости осей отметь четыре пересечения образующих. Слева внизу — 1, слева вверху — 2, справа вверху — 3 и справа внизу — 4. Все они имеют глубину центра O. Перенеси их на горизонтальную ось плана.",
    )
    corners = []
    for j, l in [(-1, -1), (-1, 1), (1, 1), (1, -1)]:
        x = (104 - h - l * k * a) / (j * 2.6 - l * k)
        corners.append(V(x, 0, 104 - j * 2.6 * x))
        supports(3, corners[-1], str(len(corners)))
    diagonals = [(corners[0], corners[2]), (corners[1], corners[3])]
    step(
        "Две плоскости эллипсов",
        "Соедини <b>1″ с 3″</b> и <b>2″ с 4″</b>. Это диагонали четырёхугольника, образованного очерками. Плоскости сечений перпендикулярны π₂, поэтому на фронтальном виде каждый эллипс выглядит отрезком. В месте скрещивания отрезков совпадают проекции двух разных пространственных точек.",
    )
    for p, q in diagonals:
        line(4, "res", front(p), front(q))

    def at(p, q, t, i):
        x, _, z = p + (q - p) * t
        y = root((40 * (1 - z / 104)) ** 2 - x * x)
        assert abs(y * y + (z - h) ** 2 - (k * (a - x)) ** 2) < 1e-6
        return V(x, i * y, z)

    step(
        "Восстановление глубины",
        "Возьми точку на первом отрезке. Проведи горизонталь до очерка вертикального конуса. Полученный радиус отложи на плане от центра основания. Линия связи из выбранной точки пересекает параллель в двух симметричных точках эллипса.",
    )
    p, q = diagonals[0]
    z = at(p, q, 0.52, 1)[2]
    rho = 40 * (1 - z / 104)
    line(5, "aux", V(-rho, -z), V(rho, -z), 6)
    circ(5, "aux", plan(O), rho, 6)
    for i in [-1, 1]:
        pair(5, at(p, q, 0.52, i), "", 6)
    step(
        "Смена видимости",
        "Повтори сечения для обоих отрезков. Через ось горизонтального конуса проведи уровень z = zₒ. На плане точки этого уровня лежат на очерковых образующих горизонтального конуса. Выше уровня линия видна сверху, ниже её перекрывает верхняя половина горизонтального конуса.",
    )
    for p, q in diagonals:
        for i in [-1, 1]:
            for t in [0.14, 0.35, 0.55, 0.72, 0.92, (h - p[2]) / (q[2] - p[2])]:
                pair(6, at(p, q, t, i), "", 7)
    step(
        "Ответ",
        "На π₂ видны два отрезка, на π₁ — два эллипса. Сохрани принадлежность точек каждому эллипсу при их пересечении. Сплошная часть каждого эллипса соответствует точкам выше оси горизонтального конуса.",
    )
    for p, q in diagonals:
        for i in [-1, 1]:
            curve(
                7,
                plan,
                [at(p, q, t, i) for t in (1 - np.cos(np.linspace(0, pi, 201))) / 2],
                lambda p: p[2] >= h,
            )
    endtask()


def piercing():
    start(
        19,
        "В",
        "Описать алгоритм пересечения линии с поверхностью. Найти проекции точек пересечения прямой a с наклонной цилиндрической поверхностью.",
        69,
    )
    axis(-66, 80)
    g = slant()
    a = lambda x: V(x, 15 - x, 43 + 0.56 * x)
    both(0, "thin", a(-54), a(63), 7)
    for view, m in zip(views, ["″", "′"]):
        label(0, view(a(-50)) + V(-5, -1), "a" + m)
    step(
        "Плоскость через прямую",
        "Через a проведём плоскость Σ, параллельную образующим цилиндра. Она пересечёт цилиндр по прямым. Точки встречи этих прямых с a и дадут ответ. Две образующие соответствуют секущей плоскости, одна — касательной, ни одной — плоскости вне цилиндра.",
    )
    P = a(8)
    both(1, "aux", P - 0.5 * g, P + 0.45 * g, 3)
    pair(1, P, "P", 4)
    step(
        "След на нижнем основании",
        "Продли a″ до уровня нижнего основания, получишь U″. По линии связи найди U′ на a′. Через P на a проведи прямую параллельно образующим. Аналогично найди её пересечение V с плоскостью основания. Обе точки могут лежать вне круга основания.",
    )
    U = a((14 - 43) / 0.56)
    W = P - g * ((P[2] - 14) / 70)
    for p, k in [(U, "U"), (W, "V")]:
        pair(2, p, k, 5)
    both(2, "aux", P, W, 4)
    line(2, "auxs", front(U), front(W), 4)
    step(
        "Две точки на окружности",
        "Прямая U′V′ является следом Σ на плоскости нижнего основания. Продли её до двух пересечений с окружностью радиуса основания. Обозначь их F′ и G′. Найди F″ и G″ на нижнем основании.",
    )
    D = W - U
    roots = sorted(
        np.roots([D[:2] @ D[:2], 2 * (U[:2] @ D[:2]), U[:2] @ U[:2] - 37**2])
    )
    line(3, "auxs", plan(U), plan(U + D * (roots[-1] + 0.15)), 6)
    bases = [U + D * t for t in roots]
    for p, k in zip(bases, "FG"):
        pair(3, p, k, 6)
    step(
        "Сечение цилиндра",
        "Через F и G проведи на обоих видах прямые параллельно оси цилиндра. Проверь, что используешь соответствующие концы одной образующей. Эти две прямые и составляют сечение боковой поверхности.",
    )
    for p in bases:
        both(4, "auxs", p, p + g, 7)
    step(
        "Точки входа и выхода",
        "Пересеки a′ с каждой образующей на плане. Из полученных K′ и L′ проведи линии связи до a″. Проверь, что K″ и L″ попали на соответствующие образующие и находятся между основаниями.",
    )
    hits = [a(15 - p[1]) for p in bases]
    for p, q, k in zip(hits, bases, "KL"):
        assert norm(np.cross(p - q, g)) < 1e-6 and 14 < p[2] < 84
        pair(5, p, k)
    step(
        "Видимость прямой",
        "На виде спереди сравни глубину точек прямой и передней образующей цилиндра с одинаковыми x и z. На плане сравни высоты прямой и верхней точки цилиндра на той же линии проецирования. Участок между K и L проходит внутри тела.",
    )
    both(6, "resh", *hits, 7)
    step(
        "Ответ",
        "Две точки пересечения — K и L. При движении слева направо прямая входит через ближнюю сторону в K и выходит через дальнюю в L. Штрихами показаны внутренний отрезок и внешние части, закрытые цилиндром на данном виде.",
    )

    def vf(p):
        x, y, z = p
        u = x - 34 * (z - 14) / 70
        return not (14 <= z <= 84 and abs(u) <= 37 and y < root(37**2 - u * u))

    def vp(p):
        x, y, z = p
        u = root(37**2 - y * y)
        return not (
            abs(y) <= 37 and -u <= x <= 34 + u and z < min(84, 14 + (x + u) * 70 / 34)
        )

    for f, test in zip(views, [vf, vp]):
        curve(7, f, [a(x) for x in np.linspace(-54, 63, 450)], test)
    endtask()


monge()
piercing()


def eccentric(n):
    start(
        n,
        "В",
        "Объяснить способ вспомогательных сфер с переменным центром и область его применения. Построить проекции линии пересечения тора и конуса вращения.",
        offsets[n],
    )
    R, r = (44, 27) if n == 23 else (45, 27)
    H = R
    L = root((R + r) ** 2 - H**2)
    k = H / (L + R + r)
    axis(-83, 82)
    ring(R, r, False)
    horizontal_cone(-R - r, L, H)
    S = V(L, 0, H)
    pair(0, S, "S", None, (4, -3), "pdot", False)

    # A meridian with direction (cos(t),sin(t)) has tube centre R*u.
    # Eliminate y² from both surface equations for the distance q along that ray.
    def at(t, i):
        c, s = cos(t), sin(t)
        a = (1 + k * k) * c * c
        b = 2 * (H * s - R - k * k * L * c)
        d = (k * L) ** 2 - H**2 - r * r + R * R
        q = (-b + root(b * b - 4 * a * d)) / (2 * a)
        p = V(q * c, i * root(r * r - (q - R) ** 2), q * s)
        assert abs((p[2] - H) ** 2 + p[1] ** 2 - (k * (L - p[0])) ** 2) < 1e-5
        assert abs((norm(front(p)) - R) ** 2 + p[1] ** 2 - r * r) < 1e-5
        return p

    alpha = brentq(
        lambda t: (R + r) * sin(t) - H - k * (L - (R + r) * cos(t)), pi / 2, pi
    )
    step(
        "Когда применим способ",
        "Одна поверхность должна содержать семейство окружностей. Здесь это меридианы тора. Центр сферы, проходящей через такую окружность, ищем на оси вращения конуса. Тогда сечение конуса сферой тоже состоит из окружностей. Общая плоскость симметрии параллельна π₂, поэтому на виде спереди эти окружности видны как отрезки.",
    )
    for deg in [110, 135, 160]:
        v = V(cos(radians(deg)), -sin(radians(deg)))
        line(1, "aux", v * (R - r), v * (R + r), 2)
    step(
        "Общие точки очерков",
        "В общей фронтальной плоскости симметрии найди пересечения внешней дуги тора с образующими конуса. Точка 1 — слева у основания, 2 — на верхней образующей. Они ограничивают основную ветвь на π₂. Вершина S на схеме также лежит на внешней дуге. Проверь это совпадение на своём листе отдельно.",
    )
    for j, t in enumerate([pi, alpha]):
        supports(2, at(t, 1), str(j + 1))
    t = radians(120)
    u = V(cos(t), -sin(t))
    M = R * u
    O = V((R - H * sin(t)) / cos(t), -H)
    radius = hypot(norm(O - M), r)
    step(
        "Меридиан тора",
        "Из центра дуг проведи наклонный луч через левую часть тора. Между внутренней и внешней дугами получишь проекцию меридиана. Точка M″ на средней дуге — центр его окружности. Восстанови в M″ перпендикуляр к лучу до пересечения с осью конуса в O″.",
    )
    line(3, "aux", V(0, 0), u * (R + r), 6)
    line(3, "auxs", M, O, 6)
    point(3, M, "M″", 6, (-5, 5))
    point(3, O, "O″", 6, (4, -3))
    step(
        "Сфера с центром O",
        "Проведи из O″ окружность через конец диаметра выбранного меридиана. Оба конца лежат на этой окружности. В пространстве вся окружность меридиана принадлежит сфере. Найди пересечения очерка сферы с очерковыми образующими конуса. Соедини парные точки по вертикали. Это проекции круговых сечений конуса.",
    )
    circ(4, "aux", O, radius, 6)
    for x in np.roots(
        [1 + k * k, -2 * (O[0] + k * k * L), O[0] ** 2 + (k * L) ** 2 - radius**2]
    ):
        if -R - r <= x <= L:
            line(4, "auxs", V(x, -H + k * (L - x)), V(x, -H - k * (L - x)), 6)
    step(
        "Общая пара точек",
        "Выбери вертикальный отрезок, пересекающий диаметр меридиана в его пределах. В точке пересечения P″ совпадают две проекции. Для плана возьми радиус сечения конуса, равный половине длины вертикального отрезка. Из него как из гипотенузы и отклонения P″ от оси конуса как катета найди глубину. Отложи её на линии связи в обе стороны от оси плана.",
    )
    for i in [-1, 1]:
        p = at(t, i)
        assert abs(norm(front(p) - O) ** 2 + p[1] ** 2 - radius**2) < 1e-6
        if n == 29 and i == -1:
            point(5, plan(p), "P₁′", 6)
        else:
            pair(5, p, "P" if i == 1 else "", 6)
    visibility = "Повтори построение для других меридианов. При каждом новом наклоне меняются центр сферы и её радиус. В плане видны точки на верхней части конуса, которые одновременно лежат на внешней части тора. На виде спереди ближняя и дальняя ветви совпадают."
    if n == 29:
        visibility += "<br>Где кривая пересекает ось конуса на виде спереди, отметь V″. На плане линия связи попадает на обе очерковые образующие конуса. От 2′ до V′ и V₁′ ветви видны, оттуда до 1′ скрыты конусом."
        boundary = brentq(lambda angle: at(angle, 1)[2] - H, alpha, radians(120))
        p, q = at(boundary, 1), at(boundary, -1)
        assert norm(front(p)) > R and np.isclose(p[1], k * (L - p[0]))
        line(6, "cons", front(p), plan(p), 7)
        point(6, front(p), "V″", 7, (6, -2))
        point(6, plan(p), "V′", 7, (5, 6))
        point(6, plan(q), "V₁′", 7, (5, -3))
    step("Другие центры и видимость", visibility)
    for deg in [105, 109, 115, 126, 133, 141, 150, 160, 169, 177]:
        for i in [1, -1]:
            pair(6, at(radians(deg), i), "", 7, connect=n != 29)
    step(
        "Ответ",
        "Спереди соедини точки 1 и 2 плавной дугой через найденные промежуточные точки. На плане две симметричные ветви образуют замкнутую кривую. В принятой модели вершина S лежит на внешнем контуре тора и является отдельной общей точкой. Не соединяй её с основной кривой.",
    )
    for i in [1, -1]:
        pts = [
            at(alpha + (pi - alpha) * (1 - cos(t)) / 2, i)
            for t in np.linspace(0, pi, 420)
        ]
        if i == 1:
            curve(7, front, pts, lambda p: True)
        if n == 29:
            for a, b, style in [(alpha, boundary, "res"), (boundary, pi, "resh")]:
                pts = [at(a + (b-a)*(1-cos(t))/2, i) for t in np.linspace(0, pi, 211)]
                path(7, style, map(plan, pts))
        else:
            curve(7, plan, pts, lambda p: p[2] >= H and norm(front(p)) >= R)
    pair(7, S, "", None, connect=False)
    endtask(bottom=24)


eccentric(23)
eccentric(29)


def concentric():
    start(
        25, "В",
        "Описать способ вспомогательных сфер с постоянным центром и область его применения. Построить проекции линии пересечения тора и сферы.",
        offsets[25],
    )
    axis(-63, 76)
    # The spindle has a horizontal axis and a circular profile. Its right pole
    # is also on the given hemisphere. x is measured from the widest section.
    w, h, r = 53, 35, 34
    d = (w*w - r*r) / (2*r)

    def tube(x):
        return root((r + d)**2 - x*x) - d

    # The hemisphere rim lies beneath the spindle up to the two crossings.
    def hidden_rim(cx, radius):
        rim = brentq(lambda x: (x-cx)**2 + tube(x)**2 - radius**2, -w, 0)
        angle = atan2(tube(rim), rim - cx)
        return [(angle, 2*pi-angle)]

    C, R = sphere(25, hidden_rim)
    O = V(C[0], 0, h)

    def radius(x):
        return hypot(x - O[0], tube(x))

    def level(q):
        return (R*R + h*h - q*q) / (2*h)

    def depth2(x):
        return tube(x)**2 - (level(radius(x)) - h)**2

    def at(x, sign):
        p = V(x, sign * root(depth2(x)), level(radius(x)))
        assert np.isclose(norm(p - C), R) and p[2] >= 0
        assert np.isclose(hypot(p[1], p[2] - h), tube(x))
        return p

    for sign in (-1, 1):
        for y in (-h, off):
            path(0, "vis", (V(x, y + sign*tube(x)) for x in np.linspace(-w, w, 221)))
    line(0, "axis", V(-w-5, -h), V(w+5, -h))
    line(0, "axis", V(0, -h-r-4), V(0, 4))
    line(0, "axis", V(0, off-r-4), V(0, off+r+4))
    # Nearest point of the meridian circle to O. The auxiliary sphere
    # touching it gives the top level and separates the two sets of cuts.
    peak = O[0] * (d+r) / hypot(O[0], d)
    left = brentq(depth2, -30, -10)
    switch = brentq(lambda x: radius(x) - (w - O[0]), 10, peak)
    assert np.isclose(depth2(w), 0) and np.isclose(level(radius(switch)), h)

    def section(s, q, xs, end):
        z = level(q)
        half = root(R**2 - z*z)
        circ(s, "aux", front(O), q, end)
        line(s, "auxs", V(C[0] - half, -z), V(C[0] + half, -z), end)
        for x in xs:
            assert np.isclose(radius(x), q)
            a, b = V(x, -h-tube(x)), V(x, -h+tube(x))
            line(s, "auxs", a, b, end)
            for u in (a, b):
                point(s, u, "", end, color="adot")

    def twins(s, x, name, end):
        a, b = at(x, 1), at(x, -1)
        point(s, front(a), name + "″", end, (-4, -4))
        line(s, "cons", front(a), plan(a), end)
        point(s, plan(a), name + "′", end, (4, 5))
        point(s, plan(b), name + "₁′", end, (3, -3))

    step(
        "Почему центр остаётся на месте",
        "Метод подходит для поверхностей вращения с пересекающимися осями. Здесь плоскость осей параллельна π₂. Через центр C сферы выбери вертикальную ось. Она пересекает горизонтальную ось тора в O. Каждая сфера с центром O соосна обеим поверхностям и рассекает их по окружностям. На виде спереди эти окружности видны как отрезки.",
    )
    point(1, front(C), "C″", 8, (4, 5))
    point(1, front(O), "O″", 8, (-5, -4))
    point(1, plan(O), "O′ ≡ C′", 8, (0, 6))
    line(1, "auxs", front(C), V(C[0], -72), 2)
    line(1, "auxs", V(-w, -h), V(w, -h), 2)
    step(
        "Общие точки очерков",
        "В общей плоскости симметрии наметь два пересечения. Точка 1″ лежит на нижней дуге тора слева, точка 2″ совпадает с его правым концом. Обе точки имеют нулевую глубину относительно оси симметрии. Перенеси их на эту ось на плане.",
    )
    pair(2, at(left, 1), "1", 8, (-5, -3))
    pair(2, at(w, 1), "2", 8, (5, -3))
    step(
        "Сечения одной вспомогательной сферой",
        "Из O″ проведи окружность, пересекающую оба очерка. Две засечки на сфере соедини горизонтально. Верхнюю и нижнюю засечки на торе соедини вертикально. В пересечении этих отрезков получишь P″. Здесь совпадают проекции двух пространственных точек.",
    )
    x = brentq(lambda t: radius(t) - 40, left, peak)
    section(3, 40, [x], 5)
    point(3, front(at(x, 1)), "P″", 4, (-5, -3))
    step(
        "Перенос пары точек на план",
        "Радиус горизонтального сечения исходной сферы равен половине горизонтальной хорды. Начерти этим радиусом окружность с центром C′. Линия связи из P″ пересечёт её в P′ и P₁′. Обе точки лежат и на круговом сечении тора.",
    )
    circ(4, "aux", plan(C), root(R**2 - at(x, 1)[2]**2), 5)
    twins(4, x, "P", 5)
    step(
        "Два сечения тора",
        "Уменьши радиус вспомогательной сферы. Если на каждой дуге тора появилось по две засечки, проведи две вертикальные хорды. Проверь пересечение каждой из них с горизонтальной хордой сферы. Здесь получаются две пары точек на одном уровне. При переносе на план используй одну окружность с центром C′.",
    )
    xs = [brentq(lambda t: radius(t) - 26, a, b) for a, b in [(left, peak), (peak, w)]]
    section(5, 26, xs, 6)
    circ(5, "aux", plan(C), root(R**2 - level(26)**2), 6)
    for x, name in zip(xs, ("K", "L")):
        twins(5, x, name, 6)
    step(
        "Высшие точки и видимость",
        "Наименьшая рабочая сфера касается дуг тора. Для её построения найди центр дуги по серединным перпендикулярам двух хорд и соедини с O″. Из O″ проведи окружность до ближайшей точки касания. Найди горизонтальную хорду сечения исходной сферы. Её пересечение с вертикальным диаметром сечения тора даёт H″. На плане ему соответствуют две точки.<br>Граница видимости сверху проходит на высоте оси тора. Сечение заданной сферы на этом уровне пересекает очерк тора на плане в точках V′ и V₁′ и проходит через 2′.",
    )
    section(6, radius(peak), [peak], 7)
    twins(6, peak, "H", 7)
    circ(6, "aux", plan(C), radius(switch), 7)
    twins(6, switch, "V", 7)
    step(
        "Порядок соединения",
        "Повтори построение для нескольких радиусов. Соединяй точки по их положению слева направо. От 1 высота растёт до уровня H, затем немного убывает к точке 2. На плане проведи две симметричные ветви, которые сходятся только в 1′ и 2′.",
    )
    for x in [-20.5, -18, -13, -5, 4, 14, switch, 33, peak, 47, 51]:
        point(7, front(at(x, 1)), "", 8)
        for sign in (-1, 1):
            point(7, plan(at(x, sign)), "", 8)
    step(
        "Линия пересечения",
        "На фронтальном виде обе ветви совпадают, ближняя видна целиком. На плане со стороны точки 1 кривая лежит под верхней половиной тора. До пересечений с очерком тора её показывают штрихами. Дальше до точки 2 обе ветви видны сверху.",
    )
    for sign in (-1, 1):
        for a, b, style in [(left, switch, "resh"), (switch, w, "res")]:
            pts = [at(a + (b-a)*(1-cos(t))/2, sign) for t in np.linspace(0, pi, 151)]
            if sign == 1:
                path(8, "res", map(front, pts))
            path(8, style, map(plan, pts))
    endtask()


def line_torus():
    start(
        26, "В",
        "Описать алгоритм построения точек пересечения линии с поверхностью. Построить проекции точек пересечения прямой a с поверхностью тора.",
        offsets[26],
    )
    R, r = 60, 36
    axis(-9, 103)
    ring(R, r, True)
    angle = radians(49.5)
    u = V(cos(angle), 0, sin(angle))
    center = R * u
    y0, slope = 43, -0.765

    def at(t):
        return u*t + V(0, y0 + slope*t, 0)

    def eq(t):
        return (t-R)**2 + (y0 + slope*t)**2 - r*r

    low, high = brentq(eq, R-r, R), brentq(eq, R, R+r)
    t0, t1 = -8, 118
    both(0, "thin", at(t0), at(t1), 7)
    label(0, front(at(t1)) + V(-7, 0), "a″")
    label(0, plan(at(t1)) + V(-6, 0), "a′")
    step(
        "Плоскость через прямую",
        "Через прямую проводят вспомогательную плоскость, строят её сечение с поверхностью и находят пересечения прямой с этим сечением. Здесь a″ проходит через центр дуг T″. Фронтально-проецирующая плоскость Γ с проекцией Γ″ = a″ содержит ось тора и вырезает окружность меридиана на показанной четверти тора.",
    )
    point(1, V(0, 0), "T″", 7, (5, 5))
    line(1, "aux", front(at(t0)), front(at(t1)), 2)
    step(
        "Диаметр меридиана",
        "Отметь на a″ крайние точки M″ и N″ на внутреннем и внешнем очерках. C″ на средней дуге — середина диаметра M″N″. На плане перенеси все три точки на ось симметрии. Проекция окружности меридиана имеет форму эллипса с центром C′.",
    )
    for j, name in ((-1, "M"), (0, "C"), (1, "N")):
        pair(2, center + j*r*u, name, 6, (-5, -2))
    both(2, "auxs", center - r*u, center + r*u, 6)
    step(
        "Как получить эллипс",
        "Полуось вдоль M′N′ равна C′N′. Перпендикулярно ей отложи от C′ в обе стороны радиус трубки r = C″N″. Эта ось проецируется без сокращения.<br>Для промежуточной точки выбери D″ на диаметре. Из прямоугольного треугольника с гипотенузой r и катетом C″D″ найди глубину. Отложи её на линии связи в обе стороны от оси плана.",
    )
    line(3, "auxs", plan(center)-V(0,r), plan(center)+V(0,r), 5)
    for j in (-1, 1):
        point(3, plan(center)+V(0,j*r), "", 5)
    D = center + 0.6*r*u
    point(3, front(D), "D″", 4, (5, 4))
    line(3, "cons", front(D), plan(D)+V(0,0.8*r), 4)
    for j in (-1, 1):
        point(3, plan(D)+V(0,j*0.8*r), "", 4)
    step(
        "Пересечения на плане",
        "Проведи плавный эллипс через построенные точки. Обе линии, a и окружность меридиана, лежат в одной плоскости Γ. Поэтому пересечения a′ с эллипсом дают действительные точки входа 1′ и выхода 2′.",
    )
    path(4, "auxs", [plan(center + r*cos(t)*u) + V(0, r*sin(t)) for t in np.linspace(0, 2*pi, 181)], 7)
    for t, name in [(low, "1"), (high, "2")]:
        p = at(t)
        assert np.isclose(norm(p-center), r)
        point(4, plan(p), name+"′", delta=(5, 5))
        line(5, "cons", front(p), plan(p))
        point(5, front(p), name+"″", delta=(5, 2))
    step(
        "Возвращение на a″",
        "Перенеси 1′ и 2′ по линиям связи на a″. Получишь 1″ и 2″. Точки M″ и N″ ограничивают проекцию меридиана. Сами они не дают точек входа и выхода прямой.",
    )
    step(
        "Видимость прямой",
        "Спереди точка 1 лежит на ближней половине трубки, точка 2 — на дальней. За 1″ прямая скрыта вплоть до внешней дуги. На плане прямая сначала уходит под верхний край трубки, затем входит в неё в 1 и появляется в 2 на внешней стороне.",
    )
    edge = (r - y0) / slope
    assert 0 < edge < low < R < high < R+r and at(edge)[0] < R
    line(6, "res", front(at(low)), front(at(high)), 7)
    line(6, "res", plan(at(low)), plan(at(high)), 7)
    step(
        "Ответ и проверка",
        "Искомые точки — 1 и 2. Обе принадлежат прямой a и одному меридиану тора. Для проверки расстояние от центра C до каждой из них в пространстве должно равняться радиусу трубки. На каждом виде скрытый участок прямой показан штрихами.",
    )
    for view, a, b in [(front, low, R+r), (plan, edge, high)]:
        for i, j, style in [(t0, a, "res"), (a, b, "resh"), (b, t1, "res")]:
            line(7, style, view(at(i)), view(at(j)))
    endtask()


def cone_cylinder():
    start(
        27, "В",
        "Описать алгоритм построения линии пересечения поверхностей, одна из которых занимает проецирующее положение. Построить проекции линии пересечения цилиндрической и конической поверхностей вращения.",
        offsets[27],
    )
    R, height, c, r = 40, 85, 8, 26
    axis(-54, 53)
    circ(0, "vis", V(c, -r), r)
    crosshair(c, -r, r)
    for x in (c-r, c+r):
        line(0, "vis", V(x, off-47), V(x, off+47))
    for y in (off-47, off+47):
        line(0, "vis", V(c-r, y), V(c+r, y))
    line(0, "axis", V(c, off-51), V(c, off+51))

    def radius(z):
        return R*(1-z/height)

    def limit(t):
        return c + r*cos(t) - radius(r*(1+sin(t)))

    first = brentq(limit, 0, pi/2)
    last = brentq(limit, 1.5*pi, 2*pi)
    a, b = acos((c+r)/R), acos((c-r)/R)
    covered = (r*(1+sin(last)), r*(1+sin(first)))
    vertical_cone(0, R, height, [(-b, -a), (a, b)], covered)

    def at(t, sign):
        x, z = c + r*cos(t), r*(1+sin(t))
        y = sign * root(radius(z)**2 - x*x)
        assert np.isclose(hypot(x-c, z-r), r) and np.isclose(hypot(x, y), radius(z))
        return V(x, y, z)

    def section(s, t, name):
        p, q = at(t, 1), at(t, -1)
        z = p[2]
        line(s, "auxs", V(-44, -z), V(44, -z), s+1)
        circ(s, "aux", V(0, off), radius(z), s+1)
        point(s, front(p), name+"″", s+1, (-6, -2))
        line(s, "cons", front(p), plan(p), s+1)
        point(s, plan(p), name+"′", s+1, (4, 5))
        point(s, plan(q), name+"₁′", s+1, (4, -3))

    step(
        "Какая проекция уже известна",
        "Ось цилиндра перпендикулярна π₂. Спереди все его образующие проецируются в точки окружности. Оставь часть окружности внутри очерка конуса. На другой проекции точки восстанавливают по принадлежности конусу. Сначала найди границы, затем экстремумы и точки смены видимости.",
    )
    circ(1, "res", V(c, -r), r, 7, -last, -first)
    step(
        "Два конца дуги",
        "Отметь 1″ и 2″ на правой очерковой образующей конуса. Перенеси их на горизонтальную ось плана через центр основания. Обе точки лежат в главном меридиане. Между ними нужна длинная дуга через левую часть окружности. Дуга справа выходит за конус.",
    )
    pair(2, at(first, 1), "1", 7, (6, -3))
    pair(2, at(last, 1), "2", 7, (6, 4))
    step(
        "Высший уровень",
        "Через верхнюю точку 3″ окружности цилиндра проведи горизонтальную плоскость. Измерь от оси конуса до его образующей радиус параллели. На плане начерти её из центра основания. Линия связи из 3″ даёт две точки, симметричные относительно горизонтального диаметра.",
    )
    section(3, pi/2, "3")
    step(
        "Низший уровень",
        "Нижняя точка 4″ окружности лежит на оси x. На этом уровне параллель конуса совпадает с основанием. Получи 4′ и 4₁′ на его окружности. Это две разные пространственные точки.",
    )
    section(4, 1.5*pi, "4")
    step(
        "Граница видимости сверху",
        "На высоте оси цилиндра с конусом пересекается только левая образующая цилиндра. Перенеси 5″ на параллель конуса. Точки 5′ и 5₁′ лежат на левой границе цилиндра в плане. Выше уровня оси цилиндра обе поверхности видны сверху, ниже цилиндр закрывает кривую.",
    )
    section(5, pi, "5")
    step(
        "Промежуточные точки",
        "Выбери ещё несколько точек по дуге от 1″ через 3″, 5″ и 4″ к 2″. Для каждой повтори построение параллели. На плане соединяй точки одной половины в порядке обхода дуги. Ближняя и дальняя половины сходятся в 1′ и 2′.",
    )
    for deg in (74, 80, 90, 110, 135, 155, 180, 206, 230, 250, 270, 287, 310, 326, 335, 338):
        t = radians(deg)
        point(6, front(at(t, 1)), "", 7)
        for sign in (-1, 1):
            point(6, plan(at(t, sign)), "", 7)
    step(
        "Линия пересечения",
        "Спереди две ветви накладываются на одну дугу окружности. На плане получается замкнутая кривая. От 1′ до точек на левой образующей проведи обе ветви сплошной линией. Дальше до 2′ продолжи их штрихами. Две крайние точки у основания касаются его окружности.",
    )
    circ(7, "res", V(c, -r), r, None, -last, -first)
    for sign in (-1, 1):
        for a, b, style in [(first, pi, "res"), (pi, last, "resh")]:
            pts = [at(a+(b-a)*(1-cos(t))/2, sign) for t in np.linspace(0, pi, 201)]
            path(7, style, map(plan, pts))
    endtask()


def hemisphere_cylinder():
    start(
        28, "В",
        "Описать построение линии пересечения поверхностей, одна из которых занимает проецирующее положение. Построить проекции линии пересечения сферы с цилиндрической поверхностью.",
        offsets[28],
    )
    axis(-60, 60)
    O, R = sphere(28)
    C, r = V(10.5, 14, 0), 32.5
    assert np.isclose(norm(C)+r, R)
    circ(0, "vis", plan(C), r)
    crosshair(C[0], off+C[1], r)
    path(0, "vis", [V(C[0]-r, 0), V(C[0]-r, -61), V(C[0]+r, -61), V(C[0]+r, 0)])
    line(0, "axis", V(C[0], 4), V(C[0], -65))

    def at(t):
        x, y = C[:2] + r*V(cos(t), sin(t))
        p = V(x, y, root(R*R - x*x - y*y))
        assert np.isclose(norm(p), R) and np.isclose(norm(p[:2]-C[:2]), r)
        return p

    def section(s, p):
        d = root(R**2 - p[1]**2)
        line(s, "auxs", V(-d, off+p[1]), V(d, off+p[1]), s+1)
        circ(s, "aux", V(0, 0), d, s+1, -pi, 0)

    step(
        "Начни с плана",
        "Образующие цилиндра перпендикулярны π₁. Его боковая поверхность проецируется в окружность. Часть этой окружности внутри очерка второй поверхности даёт план линии пересечения. Здесь подходит вся окружность. Высоту каждой точки найдём по верхней полусфере.",
    )
    circ(1, "res", plan(C), r, 2)
    point(1, plan(O), "O′", 7, (-5, -3))
    point(1, plan(C), "C′", 7, (5, 4))
    point(1, front(O), "O″", 7, (-5, 5))
    step(
        "Сечение фронтальной плоскостью",
        "Выбери точку P′ на окружности цилиндра. Проведи через неё хорду большого круга параллельно x. Это след фронтальной плоскости. Половина хорды даёт радиус сечения сферы. Из O″ проведи верхнюю полуокружность этим радиусом и найди P″ на линии связи из P′.",
    )
    P = at(radians(146))
    section(2, P)
    pair(2, P, "P", 3, (-5, -3))
    step(
        "Высшая и низшая точки",
        "Прямая центров O′C′ пересекает окружность цилиндра в двух точках. Ближайшая к O′ точка 1′ даёт наибольшую высоту. Построй её фронтальным сечением. В точке 2′ окружности на листе касаются изнутри. Здесь высота равна нулю, 2″ лежит на x.",
    )
    low = atan2(C[1], C[0])
    line(3, "aux", plan(at(low+pi)), plan(at(low)), 4)
    section(3, at(low+pi))
    pair(3, at(low+pi), "1", 7, (-5, -3))
    pair(3, at(low), "2", 7, (5, 5))
    step(
        "Точки на очерке сферы",
        "Пересеки окружность цилиндра с горизонтальным диаметром большого круга через O′. Обе точки лежат в главном меридиане сферы. Перенеси их прямо на очерк полусферы. В этих точках фронтальная проекция кривой касается очерка сферы.",
    )
    t0 = atan2(C[1], root(r*r-C[1]**2))
    line(4, "auxs", V(-R, off), V(R, off), 5)
    for t, name in [(pi + t0, "3"), (2*pi - t0, "4")]:
        pair(4, at(t), name, 5)
    step(
        "На границах цилиндра",
        "Крайние левая и правая точки 5′ и 6′ на плане находятся на глубине C′. Одно фронтальное сечение даёт обе высоты. Проекции 5″ и 6″ лежат на очерковых образующих цилиндра. Здесь меняется видимость на виде спереди.",
    )
    section(5, at(0))
    pair(5, at(pi), "5", 7, (-5, -3))
    pair(5, at(0), "6", 7)
    step(
        "Какая часть видна",
        "Восстанови ещё несколько точек. Спереди видна часть, принадлежащая одновременно ближним половинам цилиндра и сферы. На плане она расположена ниже горизонтального диаметра цилиндра. Кривая проходит от 5 через низшую точку 2 к 6. Другая часть проходит через высшую точку 1 и скрыта цилиндром.",
    )
    circ(6, "res", plan(C), r, 7, 0, pi)
    for t in np.linspace(0, 2*pi, 20, endpoint=False):
        for view in views:
            point(6, view(at(t)), "", 7)
    step(
        "Линия пересечения",
        "Сверху видна полная окружность. Спереди построй сплошную и штриховую части в порядке обхода окружности. В нижней точке 2″ две части видимой линии сходятся под углом из-за касания на уровне основания. Сохрани этот угол.",
    )
    circ(7, "res", plan(C), r)
    for a, b, style in [(pi, 2*pi, "resh"), (0, low, "res"), (low, pi, "res")]:
        path(7, style, (front(at(t)) for t in np.linspace(a, b, 181)))
    endtask()


concentric()
line_torus()
cone_cylinder()
hemisphere_cylinder()


tasks["t11-Б"]["steps"][0]["x"] = (
    tasks["t11-Б"]["steps"][0]["x"]
    .split("<br>")[0]
    .replace("поверхности тора", "поверхности конуса")
    + "<br><i>На общем чертеже точка A″ расположена на усечённом конусе выше очерка тора. Тор используется в задаче В.</i>"
)
ordered = sorted(tasks.values(), key=lambda t: (int(t["id"][1:-2]), t["id"][-1]))
assert len(ordered) == 90
site.write_text(
    "const TASKS = [\n"
    + ",\n".join(
        json.dumps(t, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        for t in ordered
    )
    + "\n];\n"
)
