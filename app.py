import html
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from agent import check_risk, lessons, record_outcome

st.set_page_config(page_title="PreFlightAI", page_icon="🛫", layout="wide")

CUSTOM_CSS = """
<style>
.block-container {
    max-width: 1120px;
    padding-top: 1.75rem;
    padding-bottom: 2.5rem;
}
.pf-header {
    background: radial-gradient(circle at top right, rgba(56, 189, 248, 0.12), transparent 45%),
                linear-gradient(135deg, #111827 0%, #0F172A 100%);
    border: 1px solid #1E293B;
    border-left: 4px solid #38BDF8;
    border-radius: 12px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 0.9rem;
}
.pf-header-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    flex-wrap: wrap;
}
.pf-title {
    margin: 0;
    font-size: 1.85rem;
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.02em;
}
.pf-tagline {
    margin: 0.25rem 0 0 0;
    color: #38BDF8;
    font-size: 0.95rem;
    font-weight: 500;
}
.pf-intro-desc {
    margin: 0.75rem 0 0 0;
    color: #CBD5E1;
    font-size: 0.92rem;
    line-height: 1.55;
    max-width: 78ch;
}
.pf-pill {
    background: rgba(56, 189, 248, 0.12);
    color: #38BDF8;
    border: 1px solid rgba(56, 189, 248, 0.3);
    border-radius: 999px;
    padding: 0.3rem 0.85rem;
    font-size: 0.78rem;
    font-weight: 600;
}
.pf-steps {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem;
    margin-bottom: 1.25rem;
}
@media (max-width: 768px) {
    .pf-steps {
        grid-template-columns: 1fr;
    }
}
.pf-step {
    background-color: #111827;
    border: 1px solid #1E293B;
    border-radius: 10px;
    padding: 0.85rem 1rem;
}
.pf-step-title {
    font-size: 0.84rem;
    font-weight: 700;
    color: #F1F5F9;
    margin-bottom: 0.25rem;
}
.pf-step-num {
    color: #38BDF8;
    margin-right: 0.35rem;
}
.pf-step-text {
    font-size: 0.82rem;
    color: #94A3B8;
    line-height: 1.45;
    margin: 0;
}
.pf-card {
    background-color: #111827;
    border: 1px solid #1E293B;
    border-radius: 10px;
    padding: 1.15rem 1.25rem;
    margin-top: 0.75rem;
    margin-bottom: 0.75rem;
}
.pf-card-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.75rem;
    margin-bottom: 0.9rem;
    padding-bottom: 0.7rem;
    border-bottom: 1px solid #1E293B;
    flex-wrap: wrap;
}
.pf-card-title {
    font-size: 1rem;
    font-weight: 600;
    color: #F1F5F9;
}
.pf-badge {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.03em;
    text-transform: uppercase;
}
.pf-badge-low {
    background: rgba(16, 185, 129, 0.15);
    color: #34D399;
    border: 1px solid rgba(16, 185, 129, 0.4);
}
.pf-badge-medium {
    background: rgba(245, 158, 11, 0.15);
    color: #FBBF24;
    border: 1px solid rgba(245, 158, 11, 0.4);
}
.pf-badge-high {
    background: rgba(239, 68, 68, 0.15);
    color: #F87171;
    border: 1px solid rgba(239, 68, 68, 0.4);
}
.pf-badge-unknown {
    background: rgba(148, 163, 184, 0.15);
    color: #CBD5E1;
    border: 1px solid rgba(148, 163, 184, 0.35);
}
.pf-label {
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #94A3B8;
    margin: 0.75rem 0 0.4rem 0;
}
.pf-reasons {
    margin: 0 0 0.75rem 0;
    padding-left: 1.2rem;
    color: #E2E8F0;
    line-height: 1.55;
}
.pf-reasons li {
    margin-bottom: 0.3rem;
}
.pf-fix {
    background: rgba(56, 189, 248, 0.08);
    border: 1px solid rgba(56, 189, 248, 0.25);
    border-radius: 8px;
    padding: 0.75rem 0.9rem;
    color: #E2E8F0;
    line-height: 1.5;
}
.pf-kpi {
    background-color: #111827;
    border: 1px solid #1E293B;
    border-radius: 10px;
    padding: 0.95rem 1.1rem;
}
.pf-kpi-label {
    font-size: 0.78rem;
    color: #94A3B8;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
.pf-kpi-value {
    font-size: 1.65rem;
    font-weight: 700;
    color: #F8FAFC;
    margin-top: 0.2rem;
}
</style>
"""


def risk_badge_html(risk: str) -> str:
    label = (risk or "Unknown").strip()
    css_map = {
        "low": "pf-badge-low",
        "medium": "pf-badge-medium",
        "high": "pf-badge-high",
    }
    badge_cls = css_map.get(label.lower(), "pf-badge-unknown")
    return f'<span class="pf-badge {badge_cls}">Risk: {html.escape(label)}</span>'


def render_result_card(result: dict, title: str | None = None) -> None:
    risk = result.get("risk", "Unknown")
    reasons = result.get("reasons") or []
    fix = result.get("fix") or "No suggested fix provided."
    memories = result.get("recalled_memories") or []

    header_title = html.escape(title) if title else "Pre-Flight Risk Assessment"
    reasons_html = (
        "".join(f"<li>{html.escape(str(r))}</li>" for r in reasons)
        if reasons
        else "<li>No specific risk factors identified.</li>"
    )

    card_html = f"""
    <div class="pf-card">
        <div class="pf-card-top">
            <span class="pf-card-title">{header_title}</span>
            {risk_badge_html(str(risk))}
        </div>
        <div class="pf-label">Reasons</div>
        <ul class="pf-reasons">{reasons_html}</ul>
        <div class="pf-label">Suggested Fix</div>
        <div class="pf-fix">{html.escape(str(fix))}</div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)

    if memories:
        with st.expander(f"Recalled memories ({len(memories)})"):
            for item in memories:
                st.markdown(f"- {item}")


def load_deploys() -> list[dict]:
    data_path = Path("data/deploys.json")
    if not data_path.exists():
        return []
    with data_path.open(encoding="utf-8") as f:
        return json.load(f)


st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.markdown(
    """
    <div class="pf-header">
        <div class="pf-header-top">
            <div>
                <h1 class="pf-title">🛫 PreFlightAI</h1>
                <p class="pf-tagline">Remembers every failed deploy, so you don't repeat it.</p>
            </div>
            <span class="pf-pill">Pre-Deploy Risk Gate · Hindsight Memory</span>
        </div>
        <p class="pf-intro-desc">
            Run a pre-flight safety check before shipping changes to production. PreFlightAI queries
            Hindsight incident memory for similar past failures—like lock-heavy migrations, connection
            pool exhaustion, OOM kills, and missing env vars—to score risk and recommend fixes early.
        </p>
    </div>
    <div class="pf-steps">
        <div class="pf-step">
            <div class="pf-step-title"><span class="pf-step-num">01</span>Inspect &amp; Compare</div>
            <p class="pf-step-text">Score a planned change or upload a migration/config, and compare Memory OFF vs ON.</p>
        </div>
        <div class="pf-step">
            <div class="pf-step-title"><span class="pf-step-num">02</span>Catch Past Pitfalls</div>
            <p class="pf-step-text">Surface matching historical incidents, root causes, and concrete remediation steps.</p>
        </div>
        <div class="pf-step">
            <div class="pf-step-title"><span class="pf-step-num">03</span>Record &amp; Learn</div>
            <p class="pf-step-text">Log deployment outcomes and synthesize recurring failure patterns across services.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_check, tab_compare, tab_file, tab_record, tab_dashboard = st.tabs(
    [
        "Risk Check",
        "OFF vs ON Compare",
        "File Review",
        "Record Outcome",
        "Dashboard & Lessons",
    ]
)

with tab_check:
    use_memory = st.toggle("Hindsight memory", value=True, key="risk_use_memory")
    change = st.text_area(
        "Planned change",
        height=130,
        key="risk_change",
        placeholder="e.g., Scale payments workers from 10 to 30 pods or add a NOT NULL column to orders...",
    )
    if st.button("Check risk", type="primary"):
        if not change.strip():
            st.warning("Enter a planned change before checking risk.")
        else:
            try:
                with st.spinner("Checking deployment risk..."):
                    result = check_risk(change, use_memory)
                render_result_card(
                    result,
                    title="Memory ON" if use_memory else "Memory OFF",
                )
            except Exception as e:
                st.error(f"Check failed: {e}")

with tab_compare:
    st.caption("Run the same planned change with Hindsight memory OFF vs ON side by side.")
    compare_change = st.text_area(
        "Planned change to compare",
        height=120,
        key="compare_change",
        placeholder="e.g., Create composite index on ledger_entries without CONCURRENTLY...",
    )
    if st.button("Compare OFF vs ON", type="primary"):
        if not compare_change.strip():
            st.warning("Enter a planned change to compare.")
        else:
            try:
                with st.spinner("Running OFF vs ON comparison..."):
                    off_result = check_risk(compare_change, use_memory=False)
                    on_result = check_risk(compare_change, use_memory=True)
                col_off, col_on = st.columns(2, gap="medium")
                with col_off:
                    render_result_card(off_result, title="Hindsight Memory: OFF")
                with col_on:
                    render_result_card(on_result, title="Hindsight Memory: ON")
            except Exception as e:
                st.error(f"Comparison failed: {e}")

with tab_file:
    st.caption("Upload a migration, config, script, or diff to check it against past deployment incidents.")
    file_use_memory = st.toggle("Hindsight memory", value=True, key="file_use_memory")
    uploaded_file = st.file_uploader(
        "Deployment file",
        type=["sql", "yaml", "yml", "json", "py", "tf", "sh", "md", "txt", "diff", "patch"],
    )
    file_context = st.text_input(
        "Optional context (service, target environment, notes)",
        key="file_context",
        placeholder="e.g., Production payments service migration",
    )

    if uploaded_file is not None:
        raw_text = uploaded_file.getvalue().decode("utf-8", errors="replace")
        with st.expander(f"File preview: {uploaded_file.name}", expanded=False):
            st.code(raw_text[:6000])

        if st.button("Review file", type="primary"):
            if not raw_text.strip():
                st.warning("Uploaded file is empty.")
            else:
                snippet = raw_text[:6000]
                truncated_note = " (truncated to first 6000 chars)" if len(raw_text) > 6000 else ""
                prompt_text = f"File: {uploaded_file.name}{truncated_note}"
                if file_context.strip():
                    prompt_text += f"\nContext: {file_context.strip()}"
                prompt_text += f"\n\nContents:\n{snippet}"
                try:
                    with st.spinner(f"Reviewing {uploaded_file.name}..."):
                        result = check_risk(prompt_text, file_use_memory)
                    render_result_card(result, title=f"File Review: {uploaded_file.name}")
                except Exception as e:
                    st.error(f"File review failed: {e}")

with tab_record:
    st.caption("Log a deployment outcome so Hindsight memory learns for future pre-flight checks.")
    with st.container(border=True):
        outcome_change = st.text_area(
            "Planned change",
            height=110,
            key="outcome_change",
            placeholder="Describe the change that was deployed...",
        )
        success = st.radio("Result", ["Succeeded", "Failed"], horizontal=True) == "Succeeded"
        notes = st.text_input(
            "Notes",
            key="outcome_notes",
            placeholder="Root cause, error log snippet, or fix applied...",
        )
        if st.button("Save to memory", type="primary"):
            if not outcome_change.strip():
                st.warning("Enter the deployed change before saving.")
            else:
                try:
                    with st.spinner("Saving outcome to Hindsight memory..."):
                        record_outcome(outcome_change, success, notes)
                    st.success("Saved to Hindsight memory.")
                except Exception as e:
                    st.error(f"Save failed: {e}")

with tab_dashboard:
    st.subheader("Deployment Overview")
    try:
        deploys = load_deploys()
    except Exception as e:
        deploys = []
        st.error(f"Could not load deployment history: {e}")

    if deploys:
        df = pd.DataFrame(deploys)
        total = len(df)
        failed = int((df["outcome"] == "failed").sum())
        succeeded = int((df["outcome"] == "success").sum())
        fail_rate = (failed / total * 100) if total else 0.0

        k1, k2, k3, k4 = st.columns(4, gap="medium")
        k1.markdown(
            f'<div class="pf-kpi"><div class="pf-kpi-label">Total Deploys</div><div class="pf-kpi-value">{total}</div></div>',
            unsafe_allow_html=True,
        )
        k2.markdown(
            f'<div class="pf-kpi"><div class="pf-kpi-label">Succeeded</div><div class="pf-kpi-value" style="color:#34D399;">{succeeded}</div></div>',
            unsafe_allow_html=True,
        )
        k3.markdown(
            f'<div class="pf-kpi"><div class="pf-kpi-label">Failed</div><div class="pf-kpi-value" style="color:#F87171;">{failed}</div></div>',
            unsafe_allow_html=True,
        )
        k4.markdown(
            f'<div class="pf-kpi"><div class="pf-kpi-label">Failure Rate</div><div class="pf-kpi-value" style="color:#FBBF24;">{fail_rate:.1f}%</div></div>',
            unsafe_allow_html=True,
        )

        st.write("")
        chart_col, list_col = st.columns([1, 1.35], gap="large")
        with chart_col:
            with st.container(border=True):
                st.markdown("**Outcomes by Service**")
                by_service = (
                    df.groupby(["service", "outcome"])
                    .size()
                    .unstack(fill_value=0)
                    .reindex(columns=["success", "failed"], fill_value=0)
                )
                st.bar_chart(by_service, color=["#10B981", "#EF4444"])

        with list_col:
            with st.container(border=True):
                st.markdown("**Deployment History**")
                f1, f2 = st.columns(2)
                services = ["All"] + sorted(df["service"].dropna().unique().tolist())
                sel_service = f1.selectbox("Service", services, key="dash_service")
                sel_outcome = f2.selectbox("Outcome", ["All", "failed", "success"], key="dash_outcome")

                filtered = df.copy()
                if sel_service != "All":
                    filtered = filtered[filtered["service"] == sel_service]
                if sel_outcome != "All":
                    filtered = filtered[filtered["outcome"] == sel_outcome]

                st.dataframe(
                    filtered[["date", "service", "outcome", "change"]].sort_values("date", ascending=False),
                    width="stretch",
                    hide_index=True,
                    height=265,
                )
    else:
        st.info("No local deployment history found in data/deploys.json.")

    st.divider()
    st.subheader("Lessons Learned")
    st.caption("Synthesize recurring failure patterns and prevention guidelines from Hindsight memory.")
    if st.button("Show lessons learned", type="primary"):
        try:
            with st.spinner("Reflecting on deployment history..."):
                summary = lessons()
            with st.container(border=True):
                st.markdown(summary)
        except Exception as e:
            st.error(f"Failed: {e}")
