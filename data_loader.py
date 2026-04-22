import pandas as pd
import pathlib
import unicodedata
import re

def normalize_univ_name(name):
    if pd.isna(name) or str(name).lower() == 'nan':
        return name
    name = str(name)
    name = unicodedata.normalize('NFKC', name)
    name = re.sub(r'\s+', '', name)  # 空白の削除
    
    if not name:
        return name
        
    # 就職や実業団などはそのまま
    if any(x in name for x in ["就職", "実業団", "未定", "浪人", "引退"]):
        return name
        
    # よくある略称の展開
    alias_map = {
        "日体": "日本体育大学", "日体大": "日本体育大学",
        "青学": "青山学院大学", "青学大": "青山学院大学",
        "國學院": "國學院大学", "国学院": "國學院大学", "国学院大": "國學院大学",
        "大東": "大東文化大学", "大東大": "大東文化大学",
        "東農": "東京農業大学", "東農大": "東京農業大学", # 東京農工大などもあるが駅伝だとほぼ農大
        "東国": "東京国際大学", "東国大": "東京国際大学",
        "日大": "日本大学", "専大": "専修大学", "順大": "順天堂大学", "駒大": "駒澤大学",
        "関大": "関西大学", "関学": "関西学院大学"
    }
    if name in alias_map:
        return alias_map[name]
        
    # 末尾の「大」「大学」を正規化
    base = re.sub(r'大(学)?$', '', name)
    if not base:
        return name
    return base + "大学"

def load_freshman_data(file_path):
    """
    横並びになっている新入生5000mタイム表を縦長のデータベース形式に変換して読み込む
    """
    try:
        df_raw = pd.read_excel(file_path, sheet_name="駅伝選手データ分析の進め方")
    except Exception as e:
        print(f"Excel read error: {e}")
        return pd.DataFrame()

    # 基本の列名（サフィックスなし）
    base_cols = ['対象年度', '高校ランク', '選手名', '出身高校', '高校5000m', '進学先大学']
    
    # 結合用のリスト
    df_list = []
    
    # パターンに合致する列のグループを探す
    for i in range(10):
        suffix = f".{i}" if i > 0 else ""
        cols_to_extract = [f"{col}{suffix}" for col in base_cols]
        
        if all(c in df_raw.columns for c in cols_to_extract):
            temp_df = df_raw[cols_to_extract].copy()
            temp_df.columns = base_cols
            
            # いくつかの年度でExcelのヘッダと実際のデータの列がズレている問題の自動補正
            # 『選手名』列にタイム（13:xx等）が入ってしまっているかチェック
            sample_vals = temp_df['選手名'].dropna().head(3).astype(str).tolist()
            is_shifted = False
            for val in sample_vals:
                val = val.strip().replace('：', ':').replace('．', '.')
                # タイムの形式（13:30 や 14.28 など）か判定
                if ':' in val or re.match(r'^\d{2}\.\d{2}', val):
                    is_shifted = True
                    break
                    
            if is_shifted:
                # ズレている場合は正しくデータをマッピングし直す
                # Excelの中身: [選手名列->タイム, 出身高校列->名前, 高校5000m列->高校名]
                actual_time = temp_df['選手名'].copy()
                actual_name = temp_df['出身高校'].copy()
                actual_hs = temp_df['高校5000m'].copy()
                
                temp_df['高校5000m'] = actual_time
                temp_df['選手名'] = actual_name
                temp_df['出身高校'] = actual_hs

            temp_df = temp_df.dropna(subset=['選手名'])
            
            # 文字列全体に対して全角半角などの標準化と空白除去
            for col in temp_df.columns:
                if temp_df[col].dtype == 'object':
                    temp_df[col] = temp_df[col].astype(str).str.strip()
                    temp_df[col] = temp_df[col].apply(lambda x: unicodedata.normalize('NFKC', x) if x != 'nan' else x)
                    
            df_list.append(temp_df)
    
    if not df_list:
        return pd.DataFrame()

    # 縦に結合
    final_df = pd.concat(df_list, ignore_index=True)
    
    # NaNになっているものをフィルタリング（文字列の"nan"になっているものを削除）
    final_df = final_df[final_df['選手名'] != 'nan']
    final_df = final_df[final_df['進学先大学'] != 'nan']
    
    # 進学先大学の表記ゆれを修正
    final_df['進学先大学'] = final_df['進学先大学'].apply(normalize_univ_name)

    # 対象年度を綺麗な文字列（整数風）に統一する
    def normalize_year(y):
        if pd.isna(y) or str(y).strip() == '' or str(y).lower() == 'nan':
            return None
        try:
            return str(int(float(y))) # 2021.0 -> 2021
        except:
            return str(y).strip()
            
    final_df['対象年度'] = final_df['対象年度'].apply(normalize_year)
    
    # タイム（高校5000m）を秒数に変換するソート用カラムを追加
    def timestr_to_seconds(time_str):
        if pd.isna(time_str) or str(time_str).strip() == '' or str(time_str).lower() == 'nan':
            return None
        try:
            # 全角を半角に
            time_str = str(time_str).strip().replace('：', ':').replace('．', '.')
            if ':' in time_str:
                parts = time_str.split(':')
                m = int(parts[0])
                s = float('.'.join(parts[1:])) if len(parts) > 2 else float(parts[1])
                return m * 60 + s
            elif '.' in time_str:
                parts = time_str.split('.')
                m = int(parts[0])
                # 小数点以下が含まれている場合などへの対応
                if len(parts) == 2:
                    s = float(parts[1])
                else:
                    s = float('.'.join(parts[1:]))
                return m * 60 + s
            return None
        except:
            # 変換失敗時はとりあえずNone
            return None

    final_df['高校5000m_秒'] = final_df['高校5000m'].apply(timestr_to_seconds)
    
    # タイム順にソートしておく
    final_df = final_df.sort_values('高校5000m_秒').reset_index(drop=True)
    
    return final_df

if __name__ == "__main__":
    file_p = r"C:\Users\ktenn\OneDrive\ドキュメント\2024-助教\NASS\2026\パフォーマンス分析\競技\男子駅伝\新入生5000ｍタイム表.xlsx"
    df = load_freshman_data(file_p)
    if not df.empty:
        print(f"Data combined successfully. Total records: {len(df)}")
        print(df.head())
    else:
        print("Failed to combine data.")
