#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MySQL数据可视化应用
使用Streamlit实现对MySQL数据库中数据的可视化展示
"""

import os
import sys
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 页面配置
st.set_page_config(
    page_title="MySQL数据可视化",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #42A5F5;
        margin-bottom: 1rem;
    }
    .success-msg {
        color: #4CAF50;
        font-weight: bold;
    }
    .error-msg {
        color: #F44336;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# 数据库连接函数
def create_connection():
    """创建数据库连接"""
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

# 获取数据库中的所有表
def get_tables(connection):
    """获取数据库中的所有表"""
    try:
        cursor = connection.cursor()
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        return [table[0] for table in tables]
    except Error as e:
        st.error(f"获取表列表错误: {e}")
        return []

# 获取表的数据
def get_table_data(connection, table_name, limit=100):
    """获取表的数据"""
    try:
        query = f"SELECT * FROM {table_name} LIMIT {limit}"
        df = pd.read_sql(query, connection)
        return df
    except Error as e:
        st.error(f"获取表数据错误: {e}")
        return pd.DataFrame()

# 获取表结构
def get_table_schema(connection, table_name):
    """获取表结构"""
    try:
        query = f"DESCRIBE {table_name}"
        df = pd.read_sql(query, connection)
        return df
    except Error as e:
        st.error(f"获取表结构错误: {e}")
        return pd.DataFrame()

# 执行自定义SQL查询
def execute_custom_query(connection, query):
    """执行自定义SQL查询"""
    try:
        df = pd.read_sql(query, connection)
        return df
    except Error as e:
        st.error(f"执行查询错误: {e}")
        return pd.DataFrame()

# 主应用
def main():
    """主应用函数"""
    st.markdown("<h1 class='main-header'>MySQL数据可视化</h1>", unsafe_allow_html=True)
    
    # 侧边栏
    st.sidebar.title("数据库连接")
    
    # 显示数据库连接信息
    st.sidebar.info(f"""
    **连接信息:**
    - 主机: {os.getenv('DB_HOST', 'localhost')}
    - 端口: {os.getenv('DB_PORT', 3306)}
    - 用户: {os.getenv('DB_USER', 'root')}
    - 数据库: {os.getenv('DB_NAME', '')}
    """)
    
    # 连接按钮
    if st.sidebar.button("连接数据库", key="connect_btn"):
        connection = create_connection()
        if connection:
            st.session_state.connection = connection
            st.sidebar.success("数据库连接成功!", icon="✅")
        else:
            st.sidebar.error("数据库连接失败!", icon="❌")
    
    # 检查连接状态
    if 'connection' not in st.session_state:
        st.warning("请先连接数据库!")
        return
    
    connection = st.session_state.connection
    
    # 获取所有表
    tables = get_tables(connection)
    if not tables:
        st.error("数据库中没有找到任何表!")
        return
    
    # 创建选项卡
    tab1, tab2, tab3 = st.tabs(["数据浏览", "数据可视化", "自定义查询"])
    
    # 选项卡1: 数据浏览
    with tab1:
        st.markdown("<h2 class='sub-header'>数据浏览</h2>", unsafe_allow_html=True)
        
        # 选择表
        selected_table = st.selectbox("选择表", tables)
        
        if selected_table:
            # 显示表结构
            st.subheader(f"表 '{selected_table}' 的结构")
            schema_df = get_table_schema(connection, selected_table)
            st.dataframe(schema_df, use_container_width=True)
            
            # 显示表数据
            st.subheader(f"表 '{selected_table}' 的数据")
            
            # 设置数据行数限制
            limit = st.slider("显示行数", 10, 1000, 100)
            
            # 获取表数据
            data_df = get_table_data(connection, selected_table, limit)
            
            if not data_df.empty:
                st.dataframe(data_df, use_container_width=True)
                
                # 显示数据统计信息
                st.subheader("数据统计")
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"总行数: {len(data_df)}")
                    st.write(f"总列数: {len(data_df.columns)}")
                
                with col2:
                    st.write("列名:")
                    for col in data_df.columns:
                        st.write(f"- {col}")
            else:
                st.warning("表中没有数据!")
    
    # 选项卡2: 数据可视化
    with tab2:
        st.markdown("<h2 class='sub-header'>数据可视化</h2>", unsafe_allow_html=True)
        
        # 选择表
        viz_table = st.selectbox("选择要可视化的表", tables, key="viz_table")
        
        if viz_table:
            # 获取表数据
            viz_df = get_table_data(connection, viz_table, 1000)
            
            if not viz_df.empty:
                # 选择可视化类型
                viz_type = st.selectbox(
                    "选择可视化类型",
                    ["表格", "柱状图", "折线图", "散点图", "饼图", "直方图"]
                )
                
                # 选择列
                numeric_columns = viz_df.select_dtypes(include=['number']).columns.tolist()
                all_columns = viz_df.columns.tolist()
                
                if viz_type == "表格":
                    st.dataframe(viz_df, use_container_width=True)
                
                elif viz_type == "柱状图":
                    if len(numeric_columns) >= 1:
                        x_col = st.selectbox("选择X轴列", all_columns)
                        y_col = st.selectbox("选择Y轴列", numeric_columns)
                        
                        fig = px.bar(viz_df, x=x_col, y=y_col, title=f"{viz_table} - {x_col} vs {y_col}")
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.warning("表中没有数值列可用于柱状图!")
                
                elif viz_type == "折线图":
                    if len(numeric_columns) >= 1:
                        x_col = st.selectbox("选择X轴列", all_columns, key="line_x")
                        y_col = st.selectbox("选择Y轴列", numeric_columns, key="line_y")
                        
                        fig = px.line(viz_df, x=x_col, y=y_col, title=f"{viz_table} - {x_col} vs {y_col}")
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.warning("表中没有数值列可用于折线图!")
                
                elif viz_type == "散点图":
                    if len(numeric_columns) >= 2:
                        x_col = st.selectbox("选择X轴列", numeric_columns, key="scatter_x")
                        y_col = st.selectbox("选择Y轴列", numeric_columns, key="scatter_y")
                        
                        fig = px.scatter(viz_df, x=x_col, y=y_col, title=f"{viz_table} - {x_col} vs {y_col}")
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.warning("表中至少需要两个数值列才能创建散点图!")
                
                elif viz_type == "饼图":
                    if len(all_columns) >= 1:
                        values_col = st.selectbox("选择数值列", numeric_columns, key="pie_values")
                        names_col = st.selectbox("选择标签列", all_columns, key="pie_names")
                        
                        fig = px.pie(viz_df, values=values_col, names=names_col, title=f"{viz_table} - {names_col} 分布")
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.warning("表中没有足够的列可用于饼图!")
                
                elif viz_type == "直方图":
                    if len(numeric_columns) >= 1:
                        col = st.selectbox("选择列", numeric_columns, key="hist_col")
                        bins = st.slider("分箱数", 5, 100, 20)
                        
                        fig = px.histogram(viz_df, x=col, nbins=bins, title=f"{viz_table} - {col} 分布")
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.warning("表中没有数值列可用于直方图!")
            else:
                st.warning("表中没有数据可用于可视化!")
    
    # 选项卡3: 自定义查询
    with tab3:
        st.markdown("<h2 class='sub-header'>自定义SQL查询</h2>", unsafe_allow_html=True)
        
        # SQL查询输入框
        query = st.text_area("输入SQL查询语句", height=150)
        
        # 执行查询按钮
        if st.button("执行查询", key="execute_query"):
            if query:
                result_df = execute_custom_query(connection, query)
                
                if not result_df.empty:
                    st.success("查询执行成功!")
                    st.dataframe(result_df, use_container_width=True)
                    
                    # 显示查询结果统计
                    st.write(f"查询结果: {len(result_df)} 行, {len(result_df.columns)} 列")
                else:
                    st.warning("查询没有返回任何结果!")
            else:
                st.warning("请输入SQL查询语句!")
        
        # 查询示例
        st.subheader("查询示例")
        examples = [
            "SELECT * FROM table_name LIMIT 10",
            "SELECT COUNT(*) as total FROM table_name",
            "SELECT column1, column2 FROM table_name WHERE condition",
            "SELECT column1, COUNT(*) FROM table_name GROUP BY column1"
        ]
        
        for example in examples:
            st.code(example, language="sql")

# 运行应用
if __name__ == "__main__":
    main()