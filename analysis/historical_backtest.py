from __future__ import annotations
from dataclasses import dataclass
import sqlite3
import pandas as pd

@dataclass
class BacktestResult:
    ticker:str; signal_date:pd.Timestamp; entry:float; stop:float; target:float; outcome:str; exit_date:pd.Timestamp|None; exit_price:float|None; realized_r:float|None; bars_held:int

def load_top10(db_path="data/stock_scout.db"):
    con=sqlite3.connect(db_path); x=pd.read_sql_query("SELECT * FROM top10",con); con.close()
    if "date" in x:x["date"]=pd.to_datetime(x["date"],errors="coerce")
    return x

def download_daily_history(tickers,start,end=None):
    if not tickers:return {}
    import yfinance as yf
    raw=yf.download(tickers=sorted(set(tickers)),start=start,end=end,interval="1d",auto_adjust=False,group_by="ticker",progress=False,threads=True)
    if raw.empty:return {}
    out={}
    if len(set(tickers))==1:
        f=raw.copy(); f.columns=[str(c) for c in f.columns]; return {tickers[0]:f.dropna(subset=["High","Low","Close"])}
    for t in sorted(set(tickers)):
        try:f=raw[t].copy()
        except KeyError:continue
        f.columns=[str(c) for c in f.columns]; f=f.dropna(subset=["High","Low","Close"])
        if not f.empty:out[t]=f
    return out

def simulate_signal(signal,future,max_bars=20):
    d=pd.Timestamp(signal["date"]); e=float(signal["entry"]); s=float(signal["stop"]); t=float(signal["target"]); risk=e-s
    f=future.copy(); f.index=pd.to_datetime(f.index); f=f[f.index>d].head(max_bars)
    for i,(dt,b) in enumerate(f.iterrows(),1):
        lo=float(b.High*0+b.Low); hi=float(b.High)
        if lo<=s:return BacktestResult(str(signal.ticker),d,e,s,t,"STOP_CLOSE",dt,s,-1.0,i)
        if hi>=t:return BacktestResult(str(signal.ticker),d,e,s,t,"TARGET_CLOSE",dt,t,2.0,i)
    if f.empty:return BacktestResult(str(signal.ticker),d,e,s,t,"NO_DATA",None,None,None,0)
    dt=f.index[-1]; c=float(f.iloc[-1].Close); r=(c-e)/risk if risk else None
    return BacktestResult(str(signal.ticker),d,e,s,t,"TIMEOUT",dt,c,r,len(f))

def select_v1_baseline(top10):
    x=top10.copy(); x["technical_score"]=pd.to_numeric(x["technical_score"],errors="coerce"); return x.sort_values(["date","technical_score","ticker"],ascending=[True,False,True])

def select_confirmation_challenger(top10,min_volume_ratio=1.0,min_breakout_strength=0.0):
    x=top10.copy(); x["volume_ratio_20d"]=pd.to_numeric(x.volume_ratio_20d,errors="coerce"); x["breakout_strength_20d"]=pd.to_numeric(x.breakout_strength_20d,errors="coerce")
    return x[(x.volume_ratio_20d>=min_volume_ratio)&(x.breakout_strength_20d>=min_breakout_strength)].sort_values(["date","technical_score"],ascending=[True,False])

def select_overextension_challenger(top10,max_price_vs_sma20_pct=5.0,max_price_vs_sma50_pct=10.0):
    x=top10.copy(); p=pd.to_numeric(x.price,errors="coerce"); a=pd.to_numeric(x.sma20,errors="coerce"); b=pd.to_numeric(x.sma50,errors="coerce"); x["price_vs_sma20_pct"]=(p/a-1)*100; x["price_vs_sma50_pct"]=(p/b-1)*100
    return x[(x.price_vs_sma20_pct<=max_price_vs_sma20_pct)&(x.price_vs_sma50_pct<=max_price_vs_sma50_pct)].sort_values(["date","technical_score"],ascending=[True,False])

def run_signal_backtest(signals,history,max_bars=20):
    out=[]
    for _,s in signals.iterrows():
        f=history.get(str(s.ticker));
        if f is not None and not f.empty:out.append(simulate_signal(s,f,max_bars))
    return out

def summarize_results(results):
    if not results:return pd.DataFrame()
    x=pd.DataFrame([r.__dict__ for r in results]); c=x[x.realized_r.notna()]; w=c[c.realized_r>0]; l=c[c.realized_r<0]; gp=w.realized_r.sum(); gl=abs(l.realized_r.sum())
    return pd.DataFrame([{"trades":len(c),"wins":len(w),"losses":len(l),"timeouts":int((x.outcome=="TIMEOUT").sum()),"win_rate":len(w)/len(c) if len(c) else None,"avg_r":c.realized_r.mean() if len(c) else None,"total_r":c.realized_r.sum() if len(c) else None,"profit_factor":gp/gl if gl else None}])
