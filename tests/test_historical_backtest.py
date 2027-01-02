import pandas as pd
from analysis.historical_backtest import simulate_signal

def test_target():
    s=pd.Series({'ticker':'TEST','date':'2026-01-01','entry':100,'stop':95,'target':110})
    f=pd.DataFrame({'High':[111],'Low':[99],'Close':[109]},index=pd.to_datetime(['2026-01-02']))
    r=simulate_signal(s,f); assert r.outcome=='TARGET_CLOSE' and r.realized_r==2

def test_conservative_tie():
    s=pd.Series({'ticker':'TEST','date':'2026-01-01','entry':100,'stop':95,'target':110})
    f=pd.DataFrame({'High':[110],'Low':[95],'Close':[100]},index=pd.to_datetime(['2026-01-02']))
    r=simulate_signal(s,f); assert r.outcome=='STOP_CLOSE' and r.realized_r==-1
