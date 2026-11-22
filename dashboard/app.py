from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ---------------------------------------------------------------------
# Federated Healthcare AI — Readmission Research Dashboard
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="Federated Healthcare AI | Readmission",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

# Neutral research-oriented palette. Charts use consistent semantic colors.
NAVY = "#102A43"
TEAL = "#087E8B"
CYAN = "#22A6B3"
SLATE = "#627D98"
PALE = "#F3F7FA"
BORDER = "#D9E2EC"
GREEN = "#23856D"
AMBER = "#C58A22"
RED = "#C65353"

st.markdown(
    f"""
    <style>
      :root {{ color-scheme: light; }}
      .stApp {{ background: {PALE}; color: {NAVY}; }}
      [data-testid="stHeader"] {{ background: rgba(243,247,250,.92); }}
      [data-testid="stSidebar"] {{
        background: {NAVY};
        border-right: 1px solid #243F56;
      }}
      [data-testid="stSidebar"] * {{ color: #F0F6FA !important; }}
      [data-testid="stSidebar"] [data-testid="stRadio"] label {{
        padding: 7px 9px; border-radius: 8px;
      }}
      .brand-kicker {{
        color: #9FB3C8; text-transform: uppercase;
        letter-spacing: .12em; font-size: .70rem; font-weight: 700;
      }}
      .hero {{
        background: linear-gradient(115deg, {NAVY} 0%, #14566A 100%);
        padding: clamp(22px, 4vw, 36px);
        border-radius: 18px; margin: 4px 0 24px 0;
        box-shadow: 0 8px 24px rgba(16,42,67,.10);
      }}
      .hero h1 {{ color: white !important; margin: 0 0 8px 0; font-size: clamp(1.6rem, 3vw, 2.35rem); }}
      .hero p {{ color: #D8EEF1 !important; margin: 0; font-size: 1rem; }}
      .hero-meta {{ color: #B7D7DE; margin-top: 16px; font-size: .82rem; }}
      .section-note {{ color: {SLATE}; font-size: .88rem; }}
      .eyebrow {{ color: {TEAL}; text-transform: uppercase; letter-spacing: .10em; font-weight: 700; font-size: .72rem; }}
      div[data-testid="stMetric"] {{
        background: white; border: 1px solid {BORDER};
        border-radius: 13px; padding: 15px 17px;
        box-shadow: 0 2px 8px rgba(16,42,67,.035);
      }}
      div[data-testid="stMetricLabel"] {{ color: {SLATE}; }}
      div[data-testid="stMetricValue"] {{ color: {NAVY}; }}
      div[data-testid="stDataFrame"] {{
        border: 1px solid {BORDER}; border-radius: 12px; overflow: hidden;
      }}
      .status-strip {{
        padding: 11px 14px; background: white;
        border: 1px solid {BORDER}; border-left: 4px solid {TEAL};
        border-radius: 9px; margin: 8px 0 18px 0;
      }}
      .privacy-card {{
        padding: 17px; background: white; border: 1px solid {BORDER};
        border-radius: 13px; height: 100%;
      }}
      .privacy-card h4 {{ margin: 0 0 7px 0; color: {NAVY}; }}
      .privacy-card p {{ margin: 0; color: {SLATE}; font-size: .9rem; }}
      footer {{ visibility: hidden; }}
      @media (max-width: 760px) {{
        .hero {{ border-radius: 12px; }}
      }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------ DATA ---------------------------------
def load_json(filename: str) -> Any | None:
    path = RESULTS / filename
    if not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None


def load_csv(filename: str) -> pd.DataFrame:
    path = RESULTS / filename
    if not path.is_file() or path.stat().st_size == 0:
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except (OSError, pd.errors.ParserError, UnicodeDecodeError, ValueError):
        return pd.DataFrame()


def first_existing(*filenames: str) -> tuple[pd.DataFrame, str | None]:
    for filename in filenames:
        frame = load_csv(filename)
        if not frame.empty:
            return frame, filename
    return pd.DataFrame(), None


def as_number(value: Any) -> float | None:
    try:
        number = float(value)
        return number if pd.notna(number) else None
    except (TypeError, ValueError):
        return None


def fmt_metric(value: Any, percent: bool = True) -> str:
    number = as_number(value)
    if number is None:
        return "—"
    # Metric JSON from this project stores rates on a 0–1 scale.
    return f"{number * 100:.2f}%" if percent else f"{number:.3f}"


def safe_plot(fig: go.Figure, height: int = 390) -> None:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=18, r=18, t=55, b=18),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="Arial, sans-serif", color=NAVY),
        title_font=dict(size=16, color=NAVY),
        legend_title_font=dict(size=11),
        hoverlabel=dict(bgcolor="white"),
    )
    st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False})


def normalize_confusion(frame: pd.DataFrame) -> pd.DataFrame | None:
    if frame.empty:
        return None
    first = frame.columns[0]
    if {"Predicted 0", "Predicted 1"}.issubset(frame.columns):
        values = frame[["Predicted 0", "Predicted 1"]].apply(
            pd.to_numeric, errors="coerce"
        )
        values.index = frame[first].astype(str)
        values.columns = ["Predicted 0", "Predicted 1"]
        return values
    if frame.shape == (2, 2):
        values = frame.apply(pd.to_numeric, errors="coerce")
        values.index = ["Actual 0", "Actual 1"]
        values.columns = ["Predicted 0", "Predicted 1"]
        return values
    return None


def canonical_comparison(frame: pd.DataFrame) -> pd.DataFrame:
    """Map known naming variants to display names without changing values."""
    if frame.empty:
        return frame
    aliases = {
        "model": "Model",
        "accuracy": "Accuracy",
        "precision": "Precision",
        "recall": "Recall",
        "f1": "F1-score",
        "f1_score": "F1-score",
        "f1-score": "F1-score",
        "roc_auc": "ROC-AUC",
        "roc-auc": "ROC-AUC",
        "pr_auc": "PR-AUC",
        "pr-auc": "PR-AUC",
        "precision_at_050": "Precision",
        "recall_at_050": "Recall",
        "f1_at_050": "F1-score",
        "best_threshold": "Best threshold",
        "selected_threshold": "Selected threshold",
        "best_precision": "Best precision",
        "best_recall": "Best recall",
        "best_f1": "Best F1-score",
    }
    rename = {}
    for column in frame.columns:
        key = str(column).strip().lower()
        if key in aliases and aliases[key] not in frame.columns:
            rename[column] = aliases[key]
    return frame.rename(columns=rename)


metrics = load_json("readmission_test_metrics.json")
comparison_raw, comparison_file = first_existing("model_comparison.csv")
comparison = canonical_comparison(comparison_raw)
confusion_raw, confusion_file = first_existing(
    "readmission_test_confusion_matrix.csv",
    "random_forest_confusion_matrix.csv",
)
confusion = normalize_confusion(confusion_raw)
shap_importance, shap_file = first_existing(
    "shap_feature_importance.csv",
    "random_forest_feature_importance.csv",
)
predictions, predictions_file = first_existing(
    "random_forest_test_predictions.csv",
    "readmission_test_predictions.csv",
)

prediction_columns = {"actual", "predicted", "readmission_probability"}
if not prediction_columns.issubset(predictions.columns):
    predictions = pd.DataFrame()
else:
    predictions = predictions.copy()
    for column in prediction_columns:
        predictions[column] = pd.to_numeric(
            predictions[column], errors="coerce"
        )
    predictions = predictions.dropna(subset=list(prediction_columns))
    predictions = predictions[
        predictions["actual"].isin([0, 1])
        & predictions["predicted"].isin([0, 1])
    ]

if not shap_importance.empty and {
    "feature", "mean_abs_shap"
}.issubset(shap_importance.columns):
    shap_importance = shap_importance.copy()
    shap_importance["mean_abs_shap"] = pd.to_numeric(
        shap_importance["mean_abs_shap"], errors="coerce"
    )
    shap_importance = shap_importance.dropna(
        subset=["feature", "mean_abs_shap"]
    )

# ----------------------------- SIDEBAR -------------------------------
with st.sidebar:
    st.markdown('<div class="brand-kicker">Research workspace</div>', unsafe_allow_html=True)
    st.title("🏥 HealthAI")
    st.caption("Federated Healthcare Privacy")
    st.divider()
    page = st.radio(
        "PROJECT NAVIGATION",
        [
            "Overview",
            "Model Performance",
            "Confusion Matrix",
            "Error Analysis",
            "Explainability",
            "Privacy & Methodology",
        ],
        label_visibility="visible",
    )
    st.divider()
    st.caption("READMISSION PREDICTION")
    st.caption("Academic research prototype")
    st.caption(f"Results: {RESULTS.name}/")
    st.markdown(
        '<div style="color:#9FB3C8;font-size:.75rem;margin-top:18px;">'
        'Interpretation aid only · Not a clinical system</div>',
        unsafe_allow_html=True,
    )

# ------------------------------- HEADER -------------------------------
st.markdown(
    """
    <div class="hero">
      <div class="brand-kicker">Federated learning · Model evaluation · Explainable AI</div>
      <h1>Healthcare Readmission Intelligence</h1>
      <p>Research dashboard for evaluating readmission prediction performance,
      inspecting model errors, and reviewing feature contributions.</p>
      <div class="hero-meta">Federated Healthcare Privacy project&nbsp;&nbsp; • &nbsp;&nbsp;Readmission task</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Data availability strip
available_count = sum([
    bool(metrics),
    not comparison.empty,
    confusion is not None,
    not predictions.empty,
    not shap_importance.empty,
])
st.markdown(
    f'<div class="status-strip"><b>Results availability:</b> '
    f'{available_count}/5 result groups loaded from <code>{RESULTS}</code>. '
    'Unavailable files are shown as missing rather than replaced with sample data.</div>',
    unsafe_allow_html=True,
)


# ------------------------------ OVERVIEW ------------------------------
if page == "Overview":
    st.markdown('<div class="eyebrow">At a glance</div>', unsafe_allow_html=True)
    st.header("Readmission model overview")
    st.markdown(
        '<p class="section-note">Saved Random Forest test metrics and supporting evaluation artifacts.</p>',
        unsafe_allow_html=True,
    )

    if isinstance(metrics, dict) and metrics:
        metric_rows = [
            ("Accuracy", "accuracy"),
            ("Precision", "precision"),
            ("Recall", "recall"),
            ("F1-score", "f1_score"),
            ("ROC-AUC", "roc_auc"),
            ("PR-AUC", "pr_auc"),
        ]
        cols = st.columns(3)
        for index, (label, key) in enumerate(metric_rows):
            cols[index % 3].metric(label, fmt_metric(metrics.get(key)))
        threshold = metrics.get("threshold")
        st.caption(
            f"Decision threshold: {as_number(threshold):.4f}"
            if as_number(threshold) is not None
            else "Decision threshold: not present in the metrics file."
        )
    else:
        st.warning("`readmission_test_metrics.json` is missing or could not be parsed.")

    left, right = st.columns([1.15, 1])
    with left:
        st.subheader("Model comparison")
        if not comparison.empty:
            st.dataframe(comparison, use_container_width=True, hide_index=True)
            st.caption(f"Source: `{comparison_file}` · values shown as stored.")
        else:
            st.info("No model comparison CSV was found.")
    with right:
        st.subheader("Confusion matrix snapshot")
        if confusion is not None:
            fig = px.imshow(
                confusion,
                text_auto=True,
                aspect="auto",
                color_continuous_scale=[[0, "#E7F2F4"], [1, TEAL]],
                labels={"x": "Predicted class", "y": "Actual class", "color": "Count"},
            )
            safe_plot(fig, 330)
            st.caption("Rows are actual labels; columns are predicted labels.")
        else:
            st.info("Readmission confusion matrix is not available.")

    st.subheader("Interpretation")
    st.info(
        "Readmission is treated as the positive class (label 1) in the saved "
        "prediction outputs. In an imbalanced classification task, accuracy "
        "alone can hide missed readmissions; review precision, recall, PR-AUC, "
        "and the false-negative count together."
    )


# -------------------------- MODEL PERFORMANCE ------------------------
elif page == "Model Performance":
    st.markdown('<div class="eyebrow">Evaluation</div>', unsafe_allow_html=True)
    st.header("Model performance comparison")
    if comparison.empty:
        st.warning("`model_comparison.csv` is missing or does not contain readable rows.")
    else:
        st.dataframe(comparison, use_container_width=True, hide_index=True)
        candidates = [
            name for name in [
                "Accuracy", "Precision", "Recall", "F1-score",
                "ROC-AUC", "PR-AUC", "Best precision", "Best recall",
                "Best F1-score",
            ]
            if name in comparison.columns
        ]
        numeric_candidates = []
        for name in candidates:
            converted = pd.to_numeric(comparison[name], errors="coerce")
            if converted.notna().any():
                numeric_candidates.append(name)
        if numeric_candidates:
            selected = st.multiselect(
                "Metrics to visualize",
                numeric_candidates,
                default=numeric_candidates[: min(5, len(numeric_candidates))],
            )
            if selected:
                chart = comparison[["Model"] + selected].melt(
                    id_vars="Model",
                    var_name="Metric",
                    value_name="Stored value",
                )
                chart["Stored value"] = pd.to_numeric(
                    chart["Stored value"], errors="coerce"
                )
                chart = chart.dropna(subset=["Stored value"])
                fig = px.bar(
                    chart,
                    x="Metric",
                    y="Stored value",
                    color="Model",
                    barmode="group",
                    text_auto=".3f",
                    color_discrete_sequence=[TEAL, "#8AA6B8", GREEN, AMBER],
                    labels={"Stored value": "Value (original CSV scale)"},
                )
                safe_plot(fig, 440)
                st.caption(
                    "The chart uses the values and scale stored in the comparison CSV; "
                    "no percentage conversion or recalculation is applied."
                )
        else:
            st.info("No recognized numeric performance columns were found.")

        extra_columns = [
            col for col in comparison.columns
            if col not in {
                "Model", "Accuracy", "Precision", "Recall", "F1-score",
                "ROC-AUC", "PR-AUC",
            }
        ]
        if extra_columns:
            with st.expander("Additional saved evaluation fields"):
                st.dataframe(
                    comparison[["Model"] + extra_columns],
                    use_container_width=True,
                    hide_index=True,
                )


# --------------------------- CONFUSION MATRIX -------------------------
elif page == "Confusion Matrix":
    st.markdown('<div class="eyebrow">Classification outcomes</div>', unsafe_allow_html=True)
    st.header("Random Forest test confusion matrix")
    if confusion is None:
        st.warning(
            "The readmission confusion matrix is unavailable or has an unsupported format."
        )
    else:
        cm = confusion.apply(pd.to_numeric, errors="coerce")
        if cm.shape == (2, 2) and cm.notna().all().all():
            tn, fp = cm.iloc[0, 0], cm.iloc[0, 1]
            fn, tp = cm.iloc[1, 0], cm.iloc[1, 1]
            fig = px.imshow(
                cm,
                text_auto=".0f",
                aspect="auto",
                color_continuous_scale=[[0, "#F0F5F7"], [1, TEAL]],
                labels={"x": "Predicted label", "y": "Actual label", "color": "Patients"},
                x=["Predicted 0 · No readmission", "Predicted 1 · Readmission"],
                y=["Actual 0 · No readmission", "Actual 1 · Readmission"],
            )
            safe_plot(fig, 420)
            cols = st.columns(4)
            cols[0].metric("True negatives", f"{int(tn):,}")
            cols[1].metric("False positives", f"{int(fp):,}")
            cols[2].metric("False negatives", f"{int(fn):,}")
            cols[3].metric("True positives", f"{int(tp):,}")
            st.caption(
                f"Source: `{confusion_file}`. Matrix counts are displayed directly from the saved result."
            )
        else:
            st.error("The loaded confusion matrix contains invalid or non-numeric values.")


# ----------------------------- ERROR ANALYSIS -------------------------
elif page == "Error Analysis":
    st.markdown('<div class="eyebrow">Prediction diagnostics</div>', unsafe_allow_html=True)
    st.header("Prediction error analysis")
    if predictions.empty:
        st.warning(
            "Prediction-level results are unavailable. Expected columns: "
            "`actual`, `predicted`, and `readmission_probability`."
        )
    else:
        data = predictions.copy()
        data["Outcome"] = "Unclassified"
        data.loc[(data.actual == 1) & (data.predicted == 1), "Outcome"] = "True positive"
        data.loc[(data.actual == 0) & (data.predicted == 0), "Outcome"] = "True negative"
        data.loc[(data.actual == 0) & (data.predicted == 1), "Outcome"] = "False positive"
        data.loc[(data.actual == 1) & (data.predicted == 0), "Outcome"] = "False negative"

        counts = (
            data["Outcome"].value_counts()
            .reindex(
                ["True positive", "True negative", "False positive", "False negative"],
                fill_value=0,
            )
            .rename_axis("Outcome")
            .reset_index(name="Prediction count")
        )
        errors = data[data.actual != data.predicted]
        c1, c2, c3 = st.columns(3)
        c1.metric("Predictions analyzed", f"{len(data):,}")
        c2.metric("Incorrect predictions", f"{len(errors):,}")
        c3.metric(
            "Error share",
            f"{len(errors) / len(data) * 100:.2f}%" if len(data) else "—",
        )

        left, right = st.columns(2)
        with left:
            fig = px.bar(
                counts,
                x="Outcome",
                y="Prediction count",
                color="Outcome",
                text="Prediction count",
                color_discrete_map={
                    "True positive": GREEN,
                    "True negative": TEAL,
                    "False positive": AMBER,
                    "False negative": RED,
                },
            )
            fig.update_layout(showlegend=False)
            safe_plot(fig, 390)
        with right:
            fig = px.histogram(
                data,
                x="readmission_probability",
                color="Outcome",
                nbins=30,
                barmode="overlay",
                opacity=.72,
                color_discrete_map={
                    "True positive": GREEN,
                    "True negative": TEAL,
                    "False positive": AMBER,
                    "False negative": RED,
                },
                labels={"readmission_probability": "Predicted readmission probability"},
            )
            safe_plot(fig, 390)

        st.subheader("Inspect prediction outcomes")
        options = ["True positive", "True negative", "False positive", "False negative"]
        selected_outcomes = st.multiselect(
            "Show outcomes",
            options,
            default=["False positive", "False negative"],
        )
        filtered = data[data["Outcome"].isin(selected_outcomes)]
        st.dataframe(
            filtered[["actual", "predicted", "readmission_probability", "Outcome"]].head(500),
            use_container_width=True,
            hide_index=True,
        )
        st.caption(
            f"Source: `{predictions_file}` · maximum 500 rows shown. "
            "This file contains no patient identifier column in the displayed view."
        )


# ----------------------------- EXPLAINABILITY -------------------------
elif page == "Explainability":
    st.markdown('<div class="eyebrow">Model interpretation</div>', unsafe_allow_html=True)
    st.header("Global SHAP feature importance")
    if shap_importance.empty or not {
        "feature", "mean_abs_shap"
    }.issubset(shap_importance.columns):
        st.warning(
            "SHAP importance is unavailable. Expected `feature` and `mean_abs_shap` columns."
        )
    else:
        max_features = len(shap_importance)
        top_n = st.slider(
            "Number of features to display",
            min_value=1,
            max_value=max_features,
            value=min(15, max_features),
        )
        top = shap_importance.nlargest(top_n, "mean_abs_shap").sort_values(
            "mean_abs_shap"
        )
        fig = px.bar(
            top,
            x="mean_abs_shap",
            y="feature",
            orientation="h",
            text="mean_abs_shap",
            color="mean_abs_shap",
            color_continuous_scale=["#D8E9EC", TEAL, NAVY],
            labels={
                "mean_abs_shap": "Mean absolute SHAP value",
                "feature": "Model feature",
            },
        )
        fig.update_traces(texttemplate="%{text:.4f}", textposition="outside")
        safe_plot(fig, max(430, top_n * 27))
        st.dataframe(
            shap_importance.nlargest(top_n, "mean_abs_shap"),
            use_container_width=True,
            hide_index=True,
        )
        st.info(
            "Mean absolute SHAP values summarize the magnitude of each feature's "
            "contribution across the analyzed samples. This global ranking does "
            "not show the direction of effect for an individual prediction and "
            "does not establish causation."
        )
        st.caption(f"Source: `{shap_file}`.")


# ------------------------ PRIVACY & METHODOLOGY -----------------------
elif page == "Privacy & Methodology":
    st.markdown('<div class="eyebrow">Responsible research</div>', unsafe_allow_html=True)
    st.header("Privacy, methodology & limitations")
    st.markdown("### Federated learning context")
    st.write(
        "Federated learning allows participating clients to train locally and "
        "share model updates for aggregation rather than routinely transferring "
        "raw training rows to a central coordinator. This can reduce direct raw-data "
        "centralization, but it does not by itself guarantee privacy."
    )
    a, b = st.columns(2)
    with a:
        st.markdown(
            f"""
            <div class="privacy-card">
              <h4>What the approach can support</h4>
              <p>Local training at participating clients and aggregation of model
              updates, as implemented by the project workflow.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with b:
        st.markdown(
            f"""
            <div class="privacy-card">
              <h4>What must not be assumed</h4>
              <p>Federated learning alone does not prove differential privacy,
              secure aggregation, or immunity to model-update leakage.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.markdown("### Evaluation interpretation")
    st.write(
        "- Label 1 is treated as the readmission-positive class in the saved prediction outputs.\n"
        "- Precision and recall should be interpreted together, especially when classes are imbalanced.\n"
        "- Threshold-dependent metrics depend on the selected decision threshold.\n"
        "- Model comparison values are shown on their original CSV scale.\n"
        "- SHAP global importance is descriptive, not causal."
    )
    st.warning(
        "This is an academic research prototype. It is not validated for clinical "
        "deployment, diagnosis, treatment decisions, or patient-level care."
    )
    st.markdown("### Result-file audit")
    expected_files = [
        "readmission_test_metrics.json",
        "model_comparison.csv",
        "readmission_test_confusion_matrix.csv",
        "random_forest_test_predictions.csv",
        "shap_feature_importance.csv",
    ]
    audit = pd.DataFrame(
        {
            "Result file": expected_files,
            "Status": [
                "Available" if (RESULTS / name).is_file() else "Missing"
                for name in expected_files
            ],
        }
    )
    st.dataframe(audit, use_container_width=True, hide_index=True)
    st.caption(f"Resolved results directory: `{RESULTS}`")


# ------------------------------- FOOTER --------------------------------
st.divider()
st.caption(
    "Federated Healthcare AI · Readmission research dashboard · "
    "Educational prototype only — not for clinical decision-making"
)
