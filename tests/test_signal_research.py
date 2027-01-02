import pandas as pd
from analysis.signal_research import rank_summary, score_band_summary

def test_rank_summary():
    df=pd.DataFrame({'rank':[1,1,2,2],'ticker':['A','B','C','D'],'realized_r':[2,-1,2,-1]})
    o=rank_summary(df); assert len(o)==2; assert o.loc[o['rank']==1,'win_rate'].iloc[0]==.5

def test_score_band_summary():
    df=pd.DataFrame({'technical_score':[70,71,80,81],'realized_r':[-1,-1,2,2]})
    assert len(score_band_summary(df,bins=2))==2
