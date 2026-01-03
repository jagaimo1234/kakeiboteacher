import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import streamlit.components.v1 as components

# ページ設定
st.set_page_config(page_title="収支分析ダッシュボード", layout="wide")

# カスタムCSSでUIを調整
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stMetric {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    div[data-testid="stMetricValue"] > div {
        font-size: 24px !important;
    }
    /* タブのスタイル調整 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        font-weight: 600;
    }
    </style>
    """, unsafe_allow_html=True)

# 5分（300秒）ごとにリロードするJavaScript
components.html(
    """
    <script>
    setTimeout(function(){
        window.parent.location.reload();
    }, 300000);
    </script>
    """,
    height=0,
)

# データ読み込み関数
@st.cache_data(ttl=300)
def load_data():
    # スプレッドシートのCSVエクスポートURL
    sheet_id = "1lN9dMqvlagTklCxKGt5l1s50vJ3z76DvMP8hckaJXFU"
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid=0"
    
    # 1行目が空行の場合があるため、skiprowsを調整
    df = pd.read_csv(url)
    if df.columns[0].startswith('Unnamed'):
        df = pd.read_csv(url, skiprows=1)
    
    # カラム名のクリーニング
    df.columns = [c.strip() for c in df.columns]
    
    # 日付変換
    df['date'] = pd.to_datetime(df['date'])
    # 金額を数値に変換（カンマや記号を除去）
    if df['amount'].dtype == object:
        df['amount'] = df['amount'].str.replace('¥', '').str.replace(',', '').astype(float)
    
    # 年・月の抽出
    df['year'] = df['date'].dt.year
    df['month'] = df['date'].dt.month
    # 内部処理用のラベル
    df['month_label'] = df['date'].dt.strftime('%Y-%m')
    # 表示用の日本語ラベル
    df['month_label_jp'] = df['date'].apply(lambda x: f"{x.year}年{x.month}月")
    
    # モアイ活動の自動分類ロジック
    def classify_moai_income(row):
        if 'モアイ活動_収入' not in str(row['category']):
            return None
        content = str(row['content']).lower()
        if any(x in content for x in ['minne', 'ec', 'フリマ', 'メルカリ', 'ラクマ']):
            return 'フリマ'
        elif any(x in content for x in ['マルシェ', 'デザフェス', 'デザインフェスタ', 'イベント', '対面']):
            return 'マルシェ'
        else:
            return 'その他'

    def classify_moai_expense(row):
        if 'モアイ活動_支出' not in str(row['category']):
            return None
        content = str(row['content']).lower()
        if any(x in content for x in ['材料', '資材', 'パーツ', '粘土', '塗料']):
            return '材料費'
        elif any(x in content for x in ['梱包', '発送', '送料', '箱', '封筒', '切手']):
            return '梱包・発送関連'
        elif any(x in content for x in ['出展', '参加', 'ブース', '交通', '宿泊', '搬入']):
            return '出展・イベント関連'
        elif any(x in content for x in ['ツール', 'サービス', '手数料', '月額', 'サブスク', '広告']):
            return 'ツール・サービス'
        else:
            return 'その他'

    df['moai_income_type'] = df.apply(classify_moai_income, axis=1)
    df['moai_expense_type'] = df.apply(classify_moai_expense, axis=1)
    
    return df

try:
    df = load_data()
    
    st.title("収支分析ダッシュボード")
    st.caption(f"最終更新: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (5分ごとに自動更新)")

    # サイドバーで月を選択
    month_options = sorted(df['month_label_jp'].unique(), reverse=True)
    selected_month_jp = st.selectbox("表示する月を選択", month_options)
    
    # 選択された月のデータを抽出
    selected_df = df[df['month_label_jp'] == selected_month_jp]
    selected_year = selected_df['year'].iloc[0]
    selected_month_val = selected_df['month'].iloc[0]
    
    # 年間累計（YTD）の計算：選択された「年」の全データ
    year_df = df[df['year'] == selected_year]
    ytd_income = year_df[year_df['amount'] > 0]['amount'].sum()
    ytd_expense = abs(year_df[year_df['amount'] < 0]['amount'].sum())
    ytd_balance = ytd_income - ytd_expense

    # 1. 年累計サマリー（YTD）
    st.subheader(f"🗓️ {selected_year}年 年間累計")
    col_y1, col_y2, col_y3 = st.columns(3)
    col_y1.metric("年間収入合計", f"¥{int(ytd_income):,}")
    col_y2.metric("年間支出合計", f"¥{int(ytd_expense):,}")
    col_y3.metric("年間収支", f"¥{int(ytd_balance):,}", delta=f"¥{int(ytd_balance):,}", delta_color="normal")

    st.divider()

    # 2. 月次サマリー（メイン）
    st.header(f"🚀 {selected_month_jp} の収支状況")
    
    monthly_income = selected_df[selected_df['amount'] > 0]['amount'].sum()
    monthly_expense = abs(selected_df[selected_df['amount'] < 0]['amount'].sum())
    monthly_balance = monthly_income - monthly_expense

    col_m1, col_m2, col_m3 = st.columns(3)
    col_m1.metric("今月の収入", f"¥{int(monthly_income):,}")
    col_m2.metric("今月の支出", f"¥{int(monthly_expense):,}")
    col_m3.metric("今月の収支", f"¥{int(monthly_balance):,}", delta=f"¥{int(monthly_balance):,}")

    # タブ構成
    tab1, tab2, tab3 = st.tabs(["📊 今月", "📈 月別推移", "🗿 モアイ活動"])

    with tab1:
        st.subheader("支出構造の把握")
        
        # 支出データのみ抽出
        expense_df = selected_df[selected_df['amount'] < 0].copy()
        expense_df['abs_amount'] = abs(expense_df['amount'])
        
        if not expense_df.empty:
            col_chart, col_list = st.columns([2, 1])
            
            with col_chart:
                # 支出円グラフ
                fig = px.pie(
                    expense_df, 
                    values='abs_amount', 
                    names='category',
                    hole=0.6,
                    color_discrete_sequence=px.colors.qualitative.Pastel
                )
                fig.update_traces(
                    textposition='inside', 
                    textinfo='percent+label',
                    hovertemplate="<b>%{label}</b><br>金額: ¥%{value:,.0f}<br>割合: %{percent}"
                )
                
                # 中央のテキストをHTML/JSで制御するためにIDを付与
                fig.update_layout(
                    showlegend=True,
                    legend=dict(orientation="h", yanchor="bottom", y=-0.3, xanchor="center", x=0.5),
                    margin=dict(t=0, b=80, l=0, r=0),
                    annotations=[{
                        "text": f"支出合計<br>¥{int(monthly_expense):,}",
                        "showarrow": False,
                        "font": {"size": 20},
                        "x": 0.5, "y": 0.5
                    }]
                )
                
                # 表示項目の選択（マルチセレクトを凡例の代わりに使用）
                all_categories = expense_df['category'].unique().tolist()
                selected_categories = st.multiselect(
                    "表示するカテゴリを選択（中央の合計値に連動します）",
                    options=all_categories,
                    default=all_categories,
                    key="expense_categories"
                )
                
                # 選択されたカテゴリでフィルタリングして合計を再計算
                filtered_expense_df = expense_df[expense_df['category'].isin(selected_categories)]
                current_total = filtered_expense_df['abs_amount'].sum()
                
                # 支出円グラフ
                fig = px.pie(
                    filtered_expense_df, 
                    values='abs_amount', 
                    names='category',
                    hole=0.6,
                    color_discrete_sequence=px.colors.qualitative.Pastel
                )
                fig.update_traces(
                    textposition='inside', 
                    textinfo='percent+label',
                    hovertemplate="<b>%{label}</b><br>金額: ¥%{value:,.0f}<br>割合: %{percent}"
                )
                
                fig.update_layout(
                    showlegend=True,
                    legend=dict(orientation="h", yanchor="bottom", y=-0.3, xanchor="center", x=0.5),
                    margin=dict(t=0, b=80, l=0, r=0),
                    annotations=[{
                        "text": f"支出合計<br>¥{int(current_total):,}",
                        "showarrow": False,
                        "font": {"size": 20},
                        "x": 0.5, "y": 0.5
                    }]
                )
                
                st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
            
            with col_list:
                st.write("カテゴリ別支出額")
                summary_list = expense_df.groupby('category')['abs_amount'].sum().reset_index()
                summary_list = summary_list.sort_values('abs_amount', ascending=False)
                summary_list['金額'] = summary_list['abs_amount'].apply(lambda x: f"¥{int(x):,}")
                st.table(summary_list[['category', '金額']])
        else:
            st.info("今月の支出データはありません。")

        with st.expander(f"📋 {selected_month_jp} の全明細ログ"):
            display_df = selected_df.copy()
            display_df['amount'] = display_df['amount'].apply(lambda x: f"¥{int(x):,}")
            st.dataframe(display_df[['date', 'category', 'content', 'partner', 'amount', 'memo']], use_container_width=True)

    with tab2:
        st.subheader(f"📈 {selected_year}年 収支推移")
        
        # 12ヶ月分のベースデータ作成
        months = list(range(1, 13))
        month_names = [f"{m}月" for m in months]
        
        # 選択された年のデータを月ごとに集計
        trend_data = []
        for m in months:
            m_df = year_df[year_df['month'] == m]
            inc = m_df[m_df['amount'] > 0]['amount'].sum()
            exp = abs(m_df[m_df['amount'] < 0]['amount'].sum())
            trend_data.append({'月': f"{m}月", '収入': inc, '支出': exp, 'year': selected_year})
        
        trend_df = pd.DataFrame(trend_data)
        
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Bar(
            x=trend_df['月'], y=trend_df['収入'], name='収入',
            marker_color='#8BC34A', text=[f"¥{int(v):,}" if v > 0 else "" for v in trend_df['収入']], textposition='auto'
        ))
        fig_trend.add_trace(go.Bar(
            x=trend_df['月'], y=trend_df['支出'], name='支出',
            marker_color='#FF5722', text=[f"¥{int(v):,}" if v > 0 else "" for v in trend_df['支出']], textposition='auto'
        ))
        
        fig_trend.update_layout(
            barmode='group',
            xaxis_title=f"{selected_year}年",
            yaxis_title="金額 (円)",
            yaxis=dict(tickformat=",d"), # k表記を無効化しカンマ区切りに
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=0, r=0, t=30, b=0),
            height=500
        )
        # ホバー時のフォーマット強制
        fig_trend.update_traces(hovertemplate="¥%{y:,.0f}")
        
        st.plotly_chart(fig_trend, use_container_width=True)

    with tab3:
        st.header("🗿 モアイ活動分析")
        
        # モアイ活動データのみ抽出
        moai_df = df[df['category'].str.contains('モアイ活動', na=False)].copy()
        moai_selected_month = moai_df[moai_df['month_label_jp'] == selected_month_jp]
        moai_year_df = moai_df[moai_df['year'] == selected_year]
        
        # 月次サマリー
        st.subheader(f"📅 {selected_month_jp} のモアイ収支")
        m_moai_inc = moai_selected_month[moai_selected_month['amount'] > 0]['amount'].sum()
        m_moai_exp = abs(moai_selected_month[moai_selected_month['amount'] < 0]['amount'].sum())
        m_moai_profit = m_moai_inc - m_moai_exp
        
        col_m1, col_m2, col_m3 = st.columns(3)
        col_m1.metric("今月のモアイ収入", f"¥{int(m_moai_inc):,}")
        col_m2.metric("今月のモアイ支出", f"¥{int(m_moai_exp):,}")
        col_m3.metric("今月のモアイ純利益", f"¥{int(m_moai_profit):,}")
        
        # 年次サマリー
        st.subheader(f"📈 {selected_year}年 モアイ累計")
        y_moai_inc = moai_year_df[moai_year_df['amount'] > 0]['amount'].sum()
        y_moai_exp = abs(moai_year_df[moai_year_df['amount'] < 0]['amount'].sum())
        y_moai_profit = y_moai_inc - y_moai_exp
        
        col_y1, col_y2, col_y3 = st.columns(3)
        col_y1.metric("今年のモアイ収入", f"¥{int(y_moai_inc):,}")
        col_y2.metric("今年のモアイ支出", f"¥{int(y_moai_exp):,}")
        col_y3.metric("今年のモアイ純利益", f"¥{int(y_moai_profit):,}")

        st.divider()
        
        # 戦略的分析（円グラフ）
        st.subheader("🎯 戦略的分析")
        col_inc_chart, col_exp_chart = st.columns(2)
        
        with col_inc_chart:
            st.write("💰 収入構成（販売チャネル別）")
            inc_data = moai_selected_month[moai_selected_month['amount'] > 0]
            if not inc_data.empty:
                fig_inc = px.pie(
                    inc_data, values='amount', names='moai_income_type', hole=0.5,
                    color_discrete_sequence=px.colors.qualitative.Set2
                )
                fig_inc.update_traces(textinfo='percent+label', hovertemplate="<b>%{label}</b><br>金額: ¥%{value:,.0f}<br>割合: %{percent}")
                fig_inc.add_annotation(text=f"収入合計<br>¥{int(m_moai_inc):,}", showarrow=False, font_size=16)
                fig_inc.update_layout(showlegend=False, margin=dict(t=0, b=0, l=0, r=0))
                st.plotly_chart(fig_inc, use_container_width=True)
            else:
                st.info("今月の収入データはありません。")
                
        with col_exp_chart:
            st.write("💸 支出構成（コスト構造別）")
            exp_data = moai_selected_month[moai_selected_month['amount'] < 0].copy()
            exp_data['abs_amount'] = abs(exp_data['amount'])
            if not exp_data.empty:
                fig_exp = px.pie(
                    exp_data, values='abs_amount', names='moai_expense_type', hole=0.5,
                    color_discrete_sequence=px.colors.qualitative.Set3
                )
                fig_exp.update_traces(textinfo='percent+label', hovertemplate="<b>%{label}</b><br>金額: ¥%{value:,.0f}<br>割合: %{percent}")
                fig_exp.add_annotation(text=f"支出合計<br>¥{int(m_moai_exp):,}", showarrow=False, font_size=16)
                fig_exp.update_layout(showlegend=False, margin=dict(t=0, b=0, l=0, r=0))
                st.plotly_chart(fig_exp, use_container_width=True)
            else:
                st.info("今月の支出データはありません。")

        # モアイ活動・月別推移グラフ
        st.subheader(f"📈 {selected_year}年 モアイ活動推移")
        moai_trend_data = []
        for m in months:
            m_df = moai_year_df[moai_year_df['month'] == m]
            inc = m_df[m_df['amount'] > 0]['amount'].sum()
            exp = abs(m_df[m_df['amount'] < 0]['amount'].sum())
            moai_trend_data.append({'月': f"{m}月", '収入': inc, '支出': exp})
        
        moai_trend_df = pd.DataFrame(moai_trend_data)
        fig_moai_trend = go.Figure()
        fig_moai_trend.add_trace(go.Bar(x=moai_trend_df['月'], y=moai_trend_df['収入'], name='収入', marker_color='#4CAF50'))
        fig_moai_trend.add_trace(go.Bar(x=moai_trend_df['月'], y=moai_trend_df['支出'], name='支出', marker_color='#FF9800'))
        fig_moai_trend.update_layout(
            barmode='group', xaxis_title="月", yaxis_title="金額 (円)",
            yaxis=dict(tickformat=",d"), hovermode="x unified", height=400,
            margin=dict(l=0, r=0, t=30, b=0)
        )
        fig_moai_trend.update_traces(hovertemplate="¥%{y:,.0f}")
        st.plotly_chart(fig_moai_trend, use_container_width=True)

        with st.expander("📜 モアイ活動の全履歴"):
            moai_display = moai_selected_month.copy()
            moai_display['amount'] = moai_display['amount'].apply(lambda x: f"¥{int(x):,}")
            st.dataframe(moai_display[['date', 'category', 'content', 'partner', 'amount', 'memo']], use_container_width=True)

except Exception as e:
    st.error(f"エラーが発生しました: {e}")
    st.write("スプレッドシートの形式やURLを確認してください。")
