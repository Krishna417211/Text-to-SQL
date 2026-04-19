import os
import sqlite3
import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

# ------------------ CONFIG ------------------
st.set_page_config(page_title="SQL Agent", page_icon="🤖", layout="wide")

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite")

conn = sqlite3.connect("agent.db", check_same_thread=False)
cursor = conn.cursor()

# Session state
if "table_name" not in st.session_state:
    st.session_state.table_name = None
if "columns" not in st.session_state:
    st.session_state.columns = None


# ------------------ HELPERS ------------------
def clean_sql(sql):
    sql = sql.strip()
    if "```" in sql:
        sql = sql.split("```")[1]
    sql = sql.replace("sql", "").strip()
    return sql


# ------------------ SIDEBAR ------------------
with st.sidebar:
    st.title("⚙️ Control Panel")

    if st.session_state.table_name:
        st.success(f"Active Table: {st.session_state.table_name}")

        st.write("**Columns:**")
        for col in st.session_state.columns.split(","):
            st.code(col.strip())

        if st.button("🗑️ Delete Table", use_container_width=True):
            cursor.execute(f"DROP TABLE {st.session_state.table_name}")
            conn.commit()

            st.session_state.table_name = None
            st.session_state.columns = None
            st.rerun()
    else:
        st.info("No active table")


# ------------------ MAIN UI ------------------
st.title("🤖 AI SQL Agent")
st.caption("Convert natural language into SQL and run it instantly.")

st.divider()

# ------------------ CREATE TABLE ------------------
if st.session_state.table_name is None:

    col1, col2 = st.columns(2)

    with col1:
        table = st.text_input("📌 Table Name", placeholder="e.g. students")

    with col2:
        cols = st.text_input("📊 Columns", placeholder="id, name, marks, city")

    if st.button("🚀 Create Table", use_container_width=True):

        prompt = f"""
        You are an SQL expert.
        Return ONLY raw SQL. DO NOT use ``` or markdown.

        Create a SQL CREATE TABLE query.

        Table name: {table}
        Columns: {cols}

        Infer correct datatypes.
        """

        with st.spinner("Generating schema..."):
            raw_sql = llm.invoke(prompt).content
            create_sql = clean_sql(raw_sql)

        st.code(create_sql, language="sql")

        try:
            cursor.execute(create_sql)
            conn.commit()

            st.session_state.table_name = table
            st.session_state.columns = cols

            st.success("✅ Table created successfully!")
            st.rerun()

        except Exception as e:
            st.error(f"❌ Error: {e}")


# ------------------ QUERY SECTION ------------------
else:
    st.subheader(f"📂 Working on: `{st.session_state.table_name}`")

    user_query = st.text_input(
        "💬 Ask your query",
        placeholder="e.g. students from Kochi with marks > 400"
    )

    if st.button("⚡ Run Query", use_container_width=True):

        # DELETE TABLE
        if "delete" in user_query.lower() and "table" in user_query.lower():
            cursor.execute(f"DROP TABLE {st.session_state.table_name}")
            conn.commit()

            st.success("🗑️ Table deleted successfully!")

            st.session_state.table_name = None
            st.session_state.columns = None
            st.rerun()

        else:
            prompt = f"""
            You are an SQL expert.
            Return ONLY raw SQL query.
            DO NOT use ``` or markdown.

            IMPORTANT:
            - Use EXACT table name: {st.session_state.table_name}

            Table: {st.session_state.table_name}
            Columns: {st.session_state.columns}

            Convert this to SQL:
            {user_query}
            """

            with st.spinner("Thinking..."):
                raw_sql = llm.invoke(prompt).content
                sql_query = clean_sql(raw_sql)

            st.markdown("### 🔹 Generated SQL")
            st.code(sql_query, language="sql")

            try:
                cursor.execute(sql_query)
                conn.commit()

                if sql_query.strip().lower().startswith("select"):
                    result = cursor.fetchall()

                    # st.markdown("### 📊 Result")
                    # df = pd.DataFrame(result)
                    # st.dataframe(df, use_container_width=True)
                else:
                    st.success("✅ Query executed successfully!")

            except Exception as e:
                st.error(f"❌ SQL Error:\n{sql_query}\n\n{e}")