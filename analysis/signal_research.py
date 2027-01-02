from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import pandas as pd


def _f(v):
    try:
        return None if v is None else float(v)
    except (TypeError, ValueError):
        return None


def load_research_dataset(db_path="data/stock_scout.db", portfolio_id=None):
    con = sqlite3.connect(db_path)
    q = """SELECT id,portfolio_id,ticker,rank,entry_date,entry_price,shares,stop,target,status,technical_score,signal_snapshot,exit_date,exit_price,realized_pnl,close_reason FROM positions WHERE status='CLOSED'"""
    params=[]
    if portfolio_id is not None:
        q += " AND portfolio_id=?"; params=[portfolio_id]
    pos=pd.read_sql_query(q,con); con.close(); rows=[]
    for _,p in pos.iterrows():
        s={}
        try: s=json.loads(p.get("signal_snapshot") or "{}")
        except (TypeError,json.JSONDecodeError): pass
        r=p.to_dict(); r.update({k:s[k] for k in s if k not in r or s[k] is not None})
        entry=_f(r.get("entry",r.get("entry_price"))); stop=_f(r.get("stop")); shares=_f(r.get("shares")); pnl=_f(r.get("realized_pnl"))
        r["entry"]=entry; r["exit_price"]=_f(r.get("exit_price"))
        risk=abs(entry-stop) if entry is not None and stop is not None else None
        r["realized_r"]=pnl/(risk*shares) if risk and shares and pnl is not None else None
        for ma in (20,50,200):
            x=_f(r.get(f"sma{ma}")); r[f"price_vs_sma{ma}_pct"]=(entry/x-1)*100 if entry and x else None
        rows.append(r)
    return pd.DataFrame(rows)


def rank_summary(df):
    if df.empty: return pd.DataFrame()
    o=df.groupby("rank",dropna=False).agg(trades=("ticker","size"),wins=("realized_r",lambda s:(s>0).sum()),losses=("realized_r",lambda s:(s<0).sum()),avg_r=("realized_r","mean"),total_r=("realized_r","sum")).reset_index()
    o["win_rate"]=o["wins"]/o["trades"]; return o.sort_values("rank").reset_index(drop=True)


def component_summary(df):
    cols=["technical_score","trend_score","momentum_score","rsi_score","volume_score","breakout_score","volume_ratio_20d","breakout_strength_20d","price_vs_sma20_pct","price_vs_sma50_pct","price_vs_sma200_pct"]
    rows=[]
    for c in cols:
        if c not in df or df[c].notna().sum()<4: continue
        m=df[c].median()
        for g,mask in (("below_median",df[c]<m),("at_or_above_median",df[c]>=m)):
            x=df.loc[mask,"realized_r"].dropna(); rows.append({"feature":c,"group":g,"trades":len(x),"win_rate":(x>0).mean() if len(x) else None,"avg_r":x.mean() if len(x) else None,"median_value":m})
    return pd.DataFrame(rows)


def score_band_summary(df,bins=4):
    if df.empty or "technical_score" not in df: return pd.DataFrame()
    x=df.dropna(subset=["technical_score","realized_r"]).copy()
    if x.empty:return pd.DataFrame()
    x["score_band"]=pd.qcut(x.technical_score,q=min(bins,x.technical_score.nunique()),duplicates="drop")
    return x.groupby("score_band",observed=True).agg(trades=("realized_r","size"),win_rate=("realized_r",lambda s:(s>0).mean()),avg_r=("realized_r","mean"),total_r=("realized_r","sum")).reset_index()


def monthly_summary(df):
    if df.empty:return pd.DataFrame()
    x=df.copy(); x["exit_date"]=pd.to_datetime(x["exit_date"],errors="coerce"); x=x.dropna(subset=["exit_date","realized_r"]); x["month"]=x.exit_date.dt.to_period("M").astype(str)
    return x.groupby("month").agg(trades=("realized_r","size"),win_rate=("realized_r",lambda s:(s>0).mean()),avg_r=("realized_r","mean"),total_r=("realized_r","sum")).reset_index()


def rank1_diagnostic(df):
    x=df[df["rank"]==1] if not df.empty else df
    cols=["technical_score","trend_score","momentum_score","rsi_score","volume_score","breakout_score","volume_ratio_20d","breakout_strength_20d","price_vs_sma20_pct","price_vs_sma50_pct","price_vs_sma200_pct"]
    return pd.DataFrame({"feature":cols,"rank1_mean":[x[c].mean() if c in x else None for c in cols],"rank1_median":[x[c].median() if c in x else None for c in cols]}) if not x.empty else pd.DataFrame()


def build_research_report(db_path="data/stock_scout.db",portfolio_id=None,output_dir=None):
    df=load_research_dataset(db_path,portfolio_id)
    out={"rank_summary":rank_summary(df),"component_summary":component_summary(df),"score_bands":score_band_summary(df),"monthly_summary":monthly_summary(df),"rank1_diagnostic":rank1_diagnostic(df)}
    if output_dir:
        p=Path(output_dir); p.mkdir(parents=True,exist_ok=True)
        for n,f in out.items(): f.to_csv(p/f"{n}.csv",index=False)
    return out
