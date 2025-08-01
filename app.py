import streamlit as st
import matplotlib.pyplot as plt
import numpy as np
import re
from matplotlib.colors import to_rgba

st.set_page_config(layout="wide")

# === Base Data ===

competencies = [
    "Hard Skills (H)", "Soft Skills (S)", "Business-Oriented (B)", "Proactivity (P)",
    "Result-Oriented (R)", "People Management (PM)", "Trading Expertise (T)", "English (E)"
]

level_mapping = {
    **{f"{prefix}{i}": i for prefix in ["H", "S", "B", "P", "R", "T", "E"] for i in range(7)},
    **{f"PM{i}": i for i in range(5)}
}

roles_from_doc = {
    "Engineer": {"Hard Skills": "H2", "Soft Skills": "S2", "Business-Oriented": "B2",
                 "Proactivity": "P2", "Result-Oriented": "R2", "Trading Expertise": "T1", "English": "E4"},
    "Senior Engineer": {"Hard Skills": "H3", "Soft Skills": "S3", "Business-Oriented": "B3",
                        "Proactivity": "P3", "Result-Oriented": "R3", "Trading Expertise": "T3", "English": "E5"},
    "Tech Lead": {"Hard Skills": "H4", "Soft Skills": "S3", "Business-Oriented": "B4",
                  "Proactivity": "P4", "Result-Oriented": "R4", "Trading Expertise": "T4", "English": "E5"},
    "Team Lead": {"Hard Skills": "H4", "Soft Skills": "S4", "Business-Oriented": "B4",
                  "Proactivity": "P4", "Result-Oriented": "R4", "People Management": "PM2", "Trading Expertise": "T4", "English": "E5"},
    "Solution Architect": {"Hard Skills": "H5", "Soft Skills": "S4", "Business-Oriented": "B5",
                           "Proactivity": "P5", "Result-Oriented": "R5", "Trading Expertise": "T5", "English": "E5"},
    "Engineering Manager": {"Hard Skills": "H4", "Soft Skills": "S5", "Business-Oriented": "B5",
                            "Proactivity": "P5", "Result-Oriented": "R5", "People Management": "PM3", "Trading Expertise": "T5", "English": "E5"}
}

# === Radar Chart Builder ===

def build_radar_chart(employee_name, employee_min, employee_max,
                      employee_not_regular_min=None, employee_not_regular_max=None,
                      reference_roles=None, roles_to_show=None, competencies_to_plot=None, not_evaluated=None):

    selected_competencies = [c for c in competencies if not competencies_to_plot or any(k in c for k in competencies_to_plot)]
    not_evaluated = not_evaluated or []

    num_vars = len(selected_competencies)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1]

    def convert_levels(data):
        values = []
        for comp in selected_competencies:
            key = comp.split(" (")[0].strip()
            values.append(level_mapping.get(data.get(key, "0"), 0))
        values.append(values[0])
        return values

    min_values = convert_levels(employee_min)
    max_values = convert_levels(employee_max)
    avg_values = [(min_values[i] + max_values[i]) / 2 for i in range(len(min_values))]

    not_regular_min_values = convert_levels(employee_not_regular_min or {})
    not_regular_max_values = convert_levels(employee_not_regular_max or {})

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_thetagrids(np.degrees(angles[:-1]), selected_competencies, fontsize=11)
    ax.set_ylim(0, 6)
    ax.set_yticks(range(0, 7))
    ax.set_yticklabels(["0", "1", "2", "3", "4", "5", "6 (Max)"])

    for idx, comp in enumerate(selected_competencies):
        if comp.split(" (")[0].strip() in not_evaluated:
            ax.fill_between([angles[idx], angles[idx + 1]], 0, 6, color="lightgrey", alpha=0.3)

    employee_color = "#FF5733"
    employee_color_non_regular = "#00FFFF"

    ax.fill(angles, max_values, color=to_rgba(employee_color, 0.15))
    ax.fill(angles, min_values, color="white")

    def plot_segments(values, label, style, color, show_dots=False):
        seg_angles, seg_values = [], []
        plotted = False

        for i, comp in enumerate(selected_competencies):
            cname = comp.split(" (")[0].strip()
            if cname not in not_evaluated:
                seg_angles.append(angles[i])
                seg_values.append(values[i])
            elif seg_angles:
                ax.plot(seg_angles, seg_values, linestyle=style, color=color, linewidth=2, label=label if not plotted else "")
                plotted = True
                seg_angles, seg_values = [], []

        if seg_angles:
            ax.plot(seg_angles, seg_values, linestyle=style, color=color, linewidth=2, label=label if not plotted else "")
            plotted = True

        # === Add closure if first and last are both valid ===
        first_name = selected_competencies[0].split(" (")[0].strip()
        last_name = selected_competencies[-1].split(" (")[0].strip()
        if first_name not in not_evaluated and last_name not in not_evaluated:
            ax.plot([angles[-2], angles[0]],
                    [values[-2], values[0]],
                    linestyle=style, color=color, linewidth=2, label=label if not plotted else "")

        # === Optional dots where min == max ===
        if show_dots:
            for i, val in enumerate(values[:-1]):
                if min_values[i] == max_values[i] and selected_competencies[i].split(" (")[0] not in not_evaluated:
                    ax.scatter(angles[i], val, color=color, s=60, zorder=5)


    plot_segments(min_values, f"{employee_name} min", 'dotted', employee_color, show_dots=True)
    plot_segments(max_values, f"{employee_name} max", 'dotted', employee_color)

    # === Draw segmented solid avg line with closure ===
    avg_segments = []
    segment_angles, segment_values = [], []

    for idx, comp in enumerate(selected_competencies):
        clean_name = comp.split(" (")[0].strip()
        if clean_name in not_evaluated:
            if segment_angles:
                avg_segments.append((segment_angles[:], segment_values[:]))
                segment_angles, segment_values = [], []
        else:
            segment_angles.append(angles[idx])
            segment_values.append(avg_values[idx])

    if segment_angles:
        avg_segments.append((segment_angles, segment_values))

    # Connect last to first if allowed
    first_comp = selected_competencies[0].split(" (")[0].strip()
    last_comp = selected_competencies[-1].split(" (")[0].strip()
    if first_comp not in not_evaluated and last_comp not in not_evaluated:
        avg_segments.append((
            [angles[-2], angles[0]],
            [avg_values[-2], avg_values[0]]
        ))

    for i, (a_seg, v_seg) in enumerate(avg_segments):
        ax.plot(a_seg, v_seg, linestyle='solid', color=employee_color, linewidth=3,
                label=f"{employee_name} avg" if i == 0 else "")

    if any(v != 0 for v in not_regular_min_values[:-1]):
        ax.scatter(angles, not_regular_min_values, s=50, color=employee_color_non_regular, marker="X",
                   label=f"{employee_name} non-reg min")
    if any(v != 0 for v in not_regular_max_values[:-1]):
        ax.scatter(angles, not_regular_max_values, s=50, color=employee_color_non_regular, marker="P",
                   label=f"{employee_name} non-reg max")

    role_colors = ["#7DCEA0", "#5DADE2", "#AF7AC5", "#F5B041", "#BB8FCE", "#48C9B0", "#E59866", "#73C6B6"]
    for i, role in enumerate(roles_to_show or []):
        role_data = reference_roles.get(role, {})
        values = convert_levels(role_data)
        color = role_colors[i % len(role_colors)]
        ax.plot(angles, values, linestyle="dashed", color=color, label=role)
        ax.fill(angles, values, alpha=0.05, color=color)

    plt.title(f"Radar Chart — {employee_name}", size=14, pad=20)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
    st.pyplot(fig)

# === Streamlit UI ===

st.title("Employee Competency Radar Chart")

employee_name = st.text_input("Employee Name", value="John Doe")

roles_to_compare = st.multiselect("Reference Roles to Show", options=list(roles_from_doc.keys()),
                                  default=["Engineer", "Team Lead"])

competencies_to_show = st.multiselect("Competencies to Show", options=[c.split(" (")[0] for c in competencies])

not_evaluated = st.multiselect("Not Evaluated Competencies", options=[c.split(" (")[0] for c in competencies])

# === Competency Input Block ===

st.subheader("Enter Employee Competency Min/Max Levels")

employee_min = {}
employee_max = {}
employee_nonreg_min = {}
employee_nonreg_max = {}

for comp in competencies:
    clean_name = comp.split(" (")[0]
    prefix_match = re.search(r"\((.*?)\)", comp)
    prefix = prefix_match.group(1) if prefix_match else ""

    if clean_name in not_evaluated:
        continue

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        min_val = st.selectbox(
            f"{clean_name} — Min", [f"{prefix}{i}" for i in range(7)], key=f"{clean_name}_min"
        )
    with col2:
        max_val = st.selectbox(
            f"{clean_name} — Max", [f"{prefix}{i}" for i in range(7)], key=f"{clean_name}_max"
        )
    with col3:
        nonreg_min_val = st.selectbox(
            f"{clean_name} — Non-Reg Min", [f"{prefix}{i}" for i in range(7)], key=f"{clean_name}_nr_min"
        )
    with col4:
        nonreg_max_val = st.selectbox(
            f"{clean_name} — Non-Reg Max", [f"{prefix}{i}" for i in range(7)], key=f"{clean_name}_nr_max"
        )

    employee_min[clean_name] = min_val
    employee_max[clean_name] = max_val
    employee_nonreg_min[clean_name] = nonreg_min_val
    employee_nonreg_max[clean_name] = nonreg_max_val

# === Chart Build Trigger ===

if st.button("Build Radar Chart"):
    build_radar_chart(
        employee_name=employee_name,
        employee_min=employee_min,
        employee_max=employee_max,
        employee_not_regular_min=employee_nonreg_min,
        employee_not_regular_max=employee_nonreg_max,
        reference_roles=roles_from_doc,
        roles_to_show=roles_to_compare,
        competencies_to_plot=competencies_to_show,
        not_evaluated=not_evaluated
    )
