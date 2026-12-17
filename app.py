import streamlit as st
from agent import check_risk, record_outcome, lessons

st.title("PreFlightAI")
st.caption("Remembers every failed deploy, so you don't repeat it.")

use_memory = st.toggle("Hindsight memory", value=True)
change = st.text_area("Planned change")

if st.button("Check risk") and change.strip():
    try:
        with st.spinner("Checking..."):
            result = check_risk(change, use_memory)
        show = {"Low": st.success, "Medium": st.warning}.get(result.get("risk"), st.error)
        show(f"Risk: {result.get('risk', 'Unknown')}")
        st.subheader("Reasons")
        for reason in result.get("reasons", []):
            st.write("-", reason)
        st.subheader("Suggested fix")
        st.write(result.get("fix", ""))
        if result["recalled_memories"]:
            with st.expander("Recalled memories"):
                for m in result["recalled_memories"]:
                    st.write("-", m)
    except Exception as e:
        st.error(f"Check failed: {e}")

st.divider()
st.subheader("Record outcome")
success = st.radio("Result", ["Succeeded", "Failed"]) == "Succeeded"
notes = st.text_input("Notes")
if st.button("Save to memory") and change.strip():
    try:
        record_outcome(change, success, notes)
        st.success("Saved")
    except Exception as e:
        st.error(f"Save failed: {e}")

st.divider()
if st.button("Show lessons learned"):
    try:
        with st.spinner("Reflecting..."):
            st.markdown(lessons())
    except Exception as e:
        st.error(f"Failed: {e}")
