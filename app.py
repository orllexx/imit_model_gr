import math
import random
import matplotlib.pyplot as plt
import streamlit as st

# Настройка страницы (широкий формат для красивого графика)
st.set_page_config(page_title="Симуляция распространения практики", layout="wide")

SKEPTIC, CURIOUS, PRACTITIONER = 0, 1, 2


def logistic(x):
    return 1 / (1 + math.exp(-x))


# Кэшируем симуляцию, чтобы график не пересчитывался зря, если параметры не менялись
@st.cache_data
def simulate(
    population=500,
    steps=60,
    average_degree=8,
    seed=42,
    crisis_start=20,
    crisis_end=28,
):
    rng = random.Random(seed)

    # Случайная сеть социальных контактов
    neighbors = [[] for _ in range(population)]
    edge_probability = average_degree / (population - 1)

    for i in range(population):
        for j in range(i + 1, population):
            if rng.random() < edge_probability:
                neighbors[i].append(j)
                neighbors[j].append(i)

    # Индивидуальные характеристики
    openness = [rng.random() for _ in range(population)]
    skepticism = [rng.random() for _ in range(population)]
    stress = [rng.random() for _ in range(population)]
    cost_sensitivity = [rng.random() for _ in range(population)]

    # Начальное распределение состояний
    states = [SKEPTIC] * population
    for i in rng.sample(range(population), max(1, population // 100)):
        states[i] = PRACTITIONER
    for i in rng.sample(
        [i for i in range(population) if states[i] == SKEPTIC],
        population // 12,
    ):
        states[i] = CURIOUS

    history = []

    for t in range(steps):
        crisis = crisis_start <= t < crisis_end
        media = 0.08 + (0.45 if crisis else 0.0)
        crisis_stress = 0.18 if crisis else 0.0

        new_states = states.copy()

        for i, state in enumerate(states):
            contacts = neighbors[i]
            if contacts:
                practitioner_share = sum(
                    states[j] == PRACTITIONER for j in contacts
                ) / len(contacts)
            else:
                practitioner_share = 0.0

            current_stress = min(1.0, stress[i] + crisis_stress)

            if state == SKEPTIC:
                probability = logistic(
                    -4.0 + 2.2 * practitioner_share + 1.5 * media
                    + 1.2 * current_stress + 1.2 * openness[i] - 2.0 * skepticism[i]
                )
                if rng.random() < probability:
                    new_states[i] = CURIOUS

            elif state == CURIOUS:
                start_probability = logistic(
                    -3.1 + 3.0 * practitioner_share + 1.4 * media
                    + 1.0 * current_stress + openness[i] - 1.4 * skepticism[i]
                    - 1.5 * cost_sensitivity[i]
                )
                return_probability = (
                    0.04 + 0.10 * skepticism[i] + 0.08 * (1 - practitioner_share)
                )

                draw = rng.random()
                if draw < start_probability:
                    new_states[i] = PRACTITIONER
                elif draw < start_probability + return_probability:
                    new_states[i] = SKEPTIC

            else:  # PRACTITIONER
                leave_probability = (
                    0.02 + 0.10 * cost_sensitivity[i] + 0.05 * (1 - practitioner_share)
                )
                if rng.random() < leave_probability:
                    new_states[i] = CURIOUS

        states = new_states
        history.append({
            "skeptics": states.count(SKEPTIC),
            "curious": states.count(CURIOUS),
            "practitioners": states.count(PRACTITIONER),
        })

    return history


# --- ИНТЕРФЕЙС STREAMLIT ---
st.title("Симуляция распространения практики в социальной сети")

# Боковая панель для ввода параметров (заменяет get_user_params)
with st.sidebar:
    st.header("Параметры модели")
    population = st.number_input("Размер популяции", min_value=50, max_value=5000, value=500, step=50)
    steps = st.number_input("Количество шагов симуляции", min_value=10, max_value=500, value=60, step=5)
    average_degree = st.number_input("Среднее число контактов у агента", min_value=1, max_value=100, value=8, step=1)
    seed = st.number_input("Seed генератора (воспроизводимость)", min_value=0, max_value=999999, value=42, step=1)
    
    st.subheader("Период кризиса")
    crisis_start = st.number_input("Начало кризиса (шаг)", min_value=0, max_value=int(steps) - 1, value=min(20, int(steps) - 1), step=1)
    crisis_end = st.number_input("Конец кризиса (шаг)", min_value=1, max_value=int(steps), value=min(28, int(steps)), step=1)

# Валидация параметров кризиса
if crisis_end <= crisis_start:
    st.warning("⚠ Конец кризиса должен быть позже начала. Значение скорректировано автоматически.")
    crisis_end = min(int(steps), int(crisis_start) + 8)

# Запуск симуляции
results = simulate(
    population=int(population),
    steps=int(steps),
    average_degree=int(average_degree),
    seed=int(seed),
    crisis_start=int(crisis_start),
    crisis_end=int(crisis_end),
)

# Подготовка данных для графика
time_steps = range(len(results))
skeptics = [row['skeptics'] for row in results]
curious = [row['curious'] for row in results]
practitioners = [row['practitioners'] for row in results]

# Вывод краткой сводки итогов на последнем шаге
col1, col2, col3 = st.columns(3)
col1.metric("Скептики (финал)", skeptics[-1], f"{skeptics[-1] - skeptics[0]:+d}")
col2.metric("Интересуются (финал)", curious[-1], f"{curious[-1] - curious[0]:+d}")
col3.metric("Практикуют (финал)", practitioners[-1], f"{practitioners[-1] - practitioners[0]:+d}")

# Построение графика
fig, ax = plt.subplots(figsize=(12, 6))

ax.plot(time_steps, skeptics, label='Скептики', color='gray', linewidth=2.5)
ax.plot(time_steps, curious, label='Интересуются', color='orange', linewidth=2.5)
ax.plot(time_steps, practitioners, label='Практикуют', color='green', linewidth=2.5)

# Зона кризиса
ax.axvspan(crisis_start, crisis_end, color='red', alpha=0.15, label='Период кризиса')
ax.axvline(x=crisis_start, color='red', linestyle='--', linewidth=1.5, alpha=0.8)
ax.axvline(x=crisis_end, color='red', linestyle='--', linewidth=1.5, alpha=0.8)

mid_crisis = (crisis_start + crisis_end) / 2
ax.text(
    mid_crisis, population * 0.92,
    'КРИЗИС\n(↑ Медиа, ↑ Стресс)',
    ha='center', va='center', color='darkred', fontweight='bold', fontsize=11,
    bbox=dict(facecolor='white', alpha=0.8, edgecolor='red', boxstyle='round,pad=0.5')
)

ax.set_title('Динамика распространения практики в социальной сети', fontsize=15, fontweight='bold')
ax.set_xlabel('Шаг времени', fontsize=12)
ax.set_ylabel('Количество агентов', fontsize=12)
ax.legend(loc='upper right', framealpha=0.9)
ax.grid(True, linestyle=':', alpha=0.7)
ax.set_xlim(0, steps - 1)
ax.set_ylim(0, population * 1.05)

plt.tight_layout()

# Отрисовка в браузере
st.pyplot(fig)