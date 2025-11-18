#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="MySQL数据可视化",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

def create_connection():
    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", 3306)),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "")
        )
        return connection
    except Error as e:
        st.error(f"数据库连接错误: {e}")
        return None

def get_tables(connection):
    try:
        cursor = connection.cursor()
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        return [table[0] for table in tables]
    except Error as e:
        st.error(f"获取表列表错误: {e}")
        return []

def get_table_data(connection, table_name, limit=100):
    try:
        query = f"SELECT * FROM {table_name} LIMIT {limit}"
        df = pd.read_sql(query, connection)
        return df
    except Error as e:
        st.error(f"获取表数据错误: {e}")
        return pd.DataFrame()

def get_table_schema(connection, table_name):
    try:
        query = f"DESCRIBE {table_name}"
        df = pd.read_sql(query, connection)
        return df
    except Error as e:
        st.error(f"获取表结构错误: {e}")
        return pd.DataFrame()

def execute_custom_query(connection, query):
    try:
        df = pd.read_sql(query, connection)
        return df
    except Error as e:
        st.error(f"执行查询错误: {e}")
        return pd.DataFrame()

def main():
    st.title("MySQL数据可视化")
    st.sidebar.title("数据库连接")
    st.sidebar.info(f"""
    **连接信息:**
    - 主机: {os.getenv('DB_HOST', 'localhost')}
    - 端口: {os.getenv('DB_PORT', 3306)}
    - 用户: {os.getenv('DB_USER', 'root')}
    - 数据库: {os.getenv('DB_NAME', '')}
    """)
    if st.sidebar.button("连接数据库", key="connect_btn"):
        connection = create_connection()
        if connection:
            st.session_state.connection = connection
            st.sidebar.success("数据库连接成功!", icon="✅")
        else:
            st.sidebar.error("数据库连接失败!", icon="❌")
    if 'connection' not in st.session_state:
        st.warning("请先连接数据库!")
        return
    connection = st.session_state.connection
    tables = get_tables(connection)
    if not tables:
        st.error("数据库中没有找到任何表!")
        return
    tab1, tab2, tab3 = st.tabs(["数据浏览", "数据可视化", "自定义查询"])
    with tab1:
        selected_table = st.selectbox("选择表", tables)
        if selected_table:
            schema_df = get_table_schema(connection, selected_table)
            st.dataframe(schema_df, use_container_width=True)
            limit = st.slider("显示行数", 10, 1000, 100)
            data_df = get_table_data(connection, selected_table, limit)
            if not data_df.empty:
                st.dataframe(data_df, use_container_width=True)
    with tab2:
        viz_table = st.selectbox("选择要可视化的表", tables, key="viz_table")
        if viz_table:
            viz_df = get_table_data(connection, viz_table, 1000)
            if not viz_df.empty:
                viz_type = st.selectbox(
                    "选择可视化类型",
                    ["表格", "柱状图", "折线图", "散点图", "饼图", "直方图"]
                )
                numeric_columns = viz_df.select_dtypes(include=['number']).columns.tolist()
                all_columns = viz_df.columns.tolist()
                if viz_type == "表格":
                    st.dataframe(viz_df, use_container_width=True)
                elif viz_type == "柱状图" and len(numeric_columns) >= 1:
                    x_col = st.selectbox("选择X轴列", all_columns)
                    y_col = st.selectbox("选择Y轴列", numeric_columns)
                    fig = px.bar(viz_df, x=x_col, y=y_col)
                    st.plotly_chart(fig, use_container_width=True)
                elif viz_type == "折线图" and len(numeric_columns) >= 1:
                    x_col = st.selectbox("选择X轴列", all_columns, key="line_x")
                    y_col = st.selectbox("选择Y轴列", numeric_columns, key="line_y")
                    fig = px.line(viz_df, x=x_col, y=y_col)
                    st.plotly_chart(fig, use_container_width=True)
                elif viz_type == "散点图" and len(numeric_columns) >= 2:
                    x_col = st.selectbox("选择X轴列", numeric_columns, key="scatter_x")
                    y_col = st.selectbox("选择Y轴列", numeric_columns, key="scatter_y")
                    fig = px.scatter(viz_df, x=x_col, y=y_col)
                    st.plotly_chart(fig, use_container_width=True)
                elif viz_type == "饼图" and len(all_columns) >= 1:
                    values_col = st.selectbox("选择数值列", numeric_columns, key="pie_values")
                    names_col = st.selectbox("选择标签列", all_columns, key="pie_names")
                    fig = px.pie(viz_df, values=values_col, names=names_col)
                    st.plotly_chart(fig, use_container_width=True)
                elif viz_type == "直方图" and len(numeric_columns) >= 1:
                    col = st.selectbox("选择列", numeric_columns, key="hist_col")
                    bins = st.slider("分箱数", 5, 100, 20)
                    fig = px.histogram(viz_df, x=col, nbins=bins)
                    st.plotly_chart(fig, use_container_width=True)
    with tab3:
        query = st.text_area("输入SQL查询语句", height=150)
        if st.button("执行查询", key="execute_query"):
            if query:
                result_df = execute_custom_query(connection, query)
                if not result_df.empty:
                    st.success("查询执行成功!")
                    st.dataframe(result_df, use_container_width=True)
    
if __name__ == "__main__":
    main()