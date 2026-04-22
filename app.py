import streamlit as st
import pandas as pd
import plotly.express as px
from data_loader import load_freshman_data
import os

st.set_page_config(
    page_title="新入生トップ100分析",
    page_icon="🏃",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 無駄な装飾を除いたシンプルなCSS
st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def get_data():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_dir, "新入生5000ｍタイム表.xlsx")
    return load_freshman_data(file_path)

df = get_data()

if df.empty:
    st.error("データの読み込みに失敗しました。`新入生5000ｍタイム表.xlsx` が正しい場所に存在するか確認してください。")
    st.stop()

st.title("🏃 各年度 トップ100ランナーの進学先")
st.markdown("シンプルに、各年度ごとの高校5000mタイム上位100名がどの大学に進学したかだけを確認できるダッシュボードです。")

# 対象年度を取得
# 対象年度列がもし無い・NaNばかりの場合はフォールバックする
if '対象年度' in df.columns:
    years = sorted([y for y in df['対象年度'].unique() if not pd.isna(y)], reverse=True)
    # 2025年度はデータ不十分のため選択肢から除外する
    if "2025" in years:
        years.remove("2025")
else:
    years = []

if not years:
    st.warning("対象年度のデータが見つかりません。")
    st.stop()

selected_year = st.selectbox("分析する年度を選択してください", years)

# 選択された年度のデータに絞り込み、タイムがある上位100人を抽出
year_df = df[df['対象年度'] == selected_year]
top100_df = year_df.dropna(subset=['高校5000m_秒']).sort_values('高校5000m_秒').head(100)

if top100_df.empty:
    st.warning(f"{selected_year}年度の有効なデータがありません。")
else:
    st.subheader(f"📊 {selected_year}年度 - トップ100名の進学先大学")
    
    # 大学ごとの人数を集計
    top100_counts = top100_df['進学先大学'].value_counts().reset_index()
    top100_counts.columns = ['進学先大学', '人数']
    
    fig = px.bar(
        top100_counts,
        x='進学先大学',
        y='人数',
        text='人数',
        template='plotly_white'
    )
    fig.update_traces(textposition='outside', marker_color='#2b6cb0')
    fig.update_layout(
        height=500, 
        xaxis_title="", 
        yaxis_title="トップ100からの進学人数 (名)",
        margin=dict(t=30, b=0, l=0, r=0)
    )
    
    st.plotly_chart(fig, use_container_width=True)

    # 箱根駅伝の順位を表示（対象年度の2年後）
    HAKONE_RESULTS = {
        "2024": {
            "title": "第102回 箱根駅伝 (2026年) 総合順位",
            "results": ["① 青山学院", "② 國學院", "③ 順天堂", "④ 早稲田", "⑤ 中央", "⑥ 駒澤", "⑦ 城西", "⑧ 創価"]
        },
        "2023": {
            "title": "第101回 箱根駅伝 (2025年) 総合順位",
            "results": ["① 青山学院", "② 駒澤", "③ 國學院", "④ 早稲田", "⑤ 中央", "⑥ 城西", "⑦ 創価", "⑧ 東京国際", "⑨ 東洋", "⑩ 帝京"]
        },
        "2022": {
            "title": "第100回 箱根駅伝 (2024年) 総合順位",
            "results": ["① 青山学院", "② 駒澤", "③ 城西", "④ 東洋", "⑤ 國學院", "⑥ 法政", "⑦ 早稲田", "⑧ 創価", "⑨ 帝京", "⑩ 大東文化"]
        },
        "2021": {
            "title": "第99回 箱根駅伝 (2023年) 総合順位",
            "results": ["① 駒澤", "② 中央", "③ 青山学院", "④ 國學院", "⑤ 順天堂", "⑥ 早稲田", "⑦ 法政", "⑧ 創価", "⑨ 城西", "⑩ 東洋"]
        }
    }
    
    if selected_year in HAKONE_RESULTS:
        st.info(f"**参考：{HAKONE_RESULTS[selected_year]['title']}**\n\n" + " / ".join(HAKONE_RESULTS[selected_year]['results']))

    # リストも一応確認できるようにしておく
    with st.expander(f"📝 {selected_year}年度 トップ100名の詳細リストを見る"):
        st.dataframe(
            top100_df[['高校ランク', '選手名', '高校5000m', '出身高校', '進学先大学']],
            use_container_width=True,
            hide_index=True
        )
