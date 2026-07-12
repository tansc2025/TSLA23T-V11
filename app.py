
import json, math, time, gc
from pathlib import Path
import requests
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

APP_VERSION="V11.0 FULL"
APP_DIR=Path(__file__).parent
GREEN="#00D77A"; RED="#FF255B"; GREY="#9BB5C9"
DEFAULT={
"default_counters":"SPCX, TSLA, RKLB, ASTS, EOSE, ORCL, BMNR, NVDA, AMD, MU, SNDK, OKLO, ARM, NVTS, AMZN, GOOGL, META, MSFT, AAPL, INTC, BTC-USD, MRVL, CBRS, NFLX, PLTR, NBIS, CRWV, LMND, LRCX, TSM",
"gap_threshold_pct":5.0,"high_volume_mult":1.5,"super_high_volume_mult":2.5,"bb_tolerance_pct":8.0,"bb_min_lookback_days":30,"bb_max_lookback_days":200,"bb_current_window_days":5,"pivot_lookback_days":10,"pivot_compression_pct":12.0,"flag_lookback_days":10,"flag_pole_days":20,"flag_pole_move_pct":12.0,"flag_volume_mult":1.2,"long_entry_threshold":60,"long_exit_threshold":-30,"short_entry_threshold":-40,"short_exit_threshold":20,"trailing_stop_pct":10.0,
"scores":{"super_gap_up":35,"pivot_buy":30,"high_gap_up":25,"up_flag":25,"pocket_pivot":20,"bb_buy":15,"rsi_bull":10,"macd_bull":10,"gap_up":10,"ma_up":12,"rs_strong":5,"macd_pos":5,"above_ma200":8,"above_ma240":5,"high_gap_down":-25,"down_flag":-25,"bb_sell":-20,"rsi_bear":-10,"macd_bear":-10,"gap_down":-10,"ma_down":-12,"rs_weak":-5,"macd_neg":-5,"below_ma200":-8,"below_ma240":-5}}

def load_cfg():
    try:
        user=json.loads((APP_DIR/'rules_config.json').read_text(encoding='utf-8')); cfg=DEFAULT.copy(); cfg.update({k:v for k,v in user.items() if k!='scores'}); cfg['scores']=DEFAULT['scores'].copy(); cfg['scores'].update(user.get('scores',{})); return cfg
    except Exception:return DEFAULT
CFG=load_cfg()
TEXT={
"English":{"cover":"Cover","scanner":"Scanner","chart":"Chart","market":"Market","backtest":"Backtesting","position":"Position Size","portfolio":"Portfolio","journal":"Journal","guide":"Guide","enter":"Enter System","buy_rules":"Buy Rules","sell_rules":"Sell Rules","title":"Quantitative Trading Rule Screening System","run_scan":"Run Scanner","view_chart":"View Chart","score":"Score","no_signal":"No major signal","zoom":"Phone chart zoom: pinch with two fingers, drag to pan, double tap/click to reset.","disclaimer":"Educational technical-alert scanner only. Not financial advice. No trade execution.","long_dash":"Long Position Dashboard","short_dash":"Short Position Dashboard"},
"繁體中文":{"cover":"封面","scanner":"掃描器","chart":"圖表","market":"大盤","backtest":"回測","position":"倉位計算","portfolio":"投資組合","journal":"日誌","guide":"指南","enter":"進入系統","buy_rules":"做多規則","sell_rules":"做空規則","title":"量化交易規則篩選系統","run_scan":"開始掃描","view_chart":"查看圖表","score":"分數","no_signal":"暫無主要訊號","zoom":"手機圖表縮放：用兩隻手指放大或縮小，拖曳平移，雙擊重設。","disclaimer":"此系統只作技術分析提示及學習用途，不是投資建議，不會自動下單。","long_dash":"多頭倉位儀表板","short_dash":"空頭倉位儀表板"}}
NAMES={
"English":{"super_gap_up":"Super High Volume Gap Up","pivot_buy":"Pivot Point Buy","high_gap_up":"High Volume Gap Up","up_flag":"Upward Flag Breakout","pocket_pivot":"Pocket Pivot Buy","bb_buy":"BB Buy / Support Retest","rsi_bull":"RSI Bullish Divergence","macd_bull":"MACD Bullish Divergence","gap_up":"Gap Up Breakout","ma_up":"5/10/20 MA Bullish Alignment","rs_strong":"Relative Strength","macd_pos":"MACD Above Zero","above_ma200":"Price Above MA200","above_ma240":"Price Above MA240","high_gap_down":"High Volume Gap Down","down_flag":"Downward Flag Breakdown","bb_sell":"BB Sell / Resistance Retest","rsi_bear":"RSI Bearish Divergence","macd_bear":"MACD Bearish Divergence","gap_down":"Gap Down Breakdown","ma_down":"5/10/20 MA Bearish Alignment","rs_weak":"Relative Weakness","macd_neg":"MACD Below Zero","below_ma200":"Price Below MA200","below_ma240":"Price Below MA240"},
"繁體中文":{"super_gap_up":"超高量跳空高開","pivot_buy":"支點買入點","high_gap_up":"高量跳空高開","up_flag":"上行旗突破","pocket_pivot":"Pocket Pivot 買點","bb_buy":"BB反彈／支撐回測","rsi_bull":"RSI低檔背離","macd_bull":"MACD低檔背離","gap_up":"跳空高開突破","ma_up":"5/10/20均線多頭排列","rs_strong":"相對強勢","macd_pos":"MACD零軸以上","above_ma200":"股價在MA200之上","above_ma240":"股價在MA240之上","high_gap_down":"高量跳空低開","down_flag":"下行旗跌破","bb_sell":"BB反跌／阻力回測","rsi_bear":"RSI高檔背離","macd_bear":"MACD高檔背離","gap_down":"跳空低開跌破","ma_down":"5/10/20均線空頭排列","rs_weak":"相對弱勢","macd_neg":"MACD零軸以下","below_ma200":"股價在MA200之下","below_ma240":"股價在MA240之下"}}
BUY_KEYS=["super_gap_up","pivot_buy","high_gap_up","up_flag","pocket_pivot","bb_buy","rsi_bull","macd_bull","gap_up","ma_up","rs_strong","macd_pos","above_ma200","above_ma240"]
SELL_KEYS=["high_gap_down","down_flag","bb_sell","rsi_bear","macd_bear","gap_down","ma_down","rs_weak","macd_neg","below_ma200","below_ma240"]
if 'lang' not in st.session_state:st.session_state.lang='繁體中文'
if 'page' not in st.session_state:st.session_state.page='Cover'
if 'results' not in st.session_state:st.session_state.results=[]
if 'selected' not in st.session_state:st.session_state.selected='TSLA'
st.set_page_config(page_title='TSLA23T V11',page_icon='📈',layout='wide',initial_sidebar_state='expanded')
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Noto+Sans+TC:wght@400;600;700;900&display=swap');
:root{{--green:{GREEN};--red:{RED};--grey:{GREY}}}.stApp{{background:#030911;color:#d6e4ef}}.cover{{min-height:100vh;padding:4px 14px 24px;text-align:center;background-image:linear-gradient(rgba(45,95,130,.14) 1px,transparent 1px),linear-gradient(90deg,rgba(45,95,130,.14) 1px,transparent 1px);background-size:58px 58px}}.title{{font:900 60px Orbitron;color:#ffe36d;letter-spacing:14px;line-height:1;margin:0}}.sub{{font:700 16px Orbitron;color:#7ac9ff;letter-spacing:9px;margin-top:8px}}.ver{{color:#7ac9ff;letter-spacing:7px;margin:5px}}.cn{{font:900 27px 'Noto Sans TC';color:#b9e4ff;letter-spacing:7px;margin:18px 0 9px}}.author{{border:1px solid #e7b900;color:#e7b900;max-width:600px;margin:0 auto;padding:9px;border-radius:6px;letter-spacing:3px}}.copy{{color:#b9e4ff;font-size:13px;margin:1px 0 0}}div[data-testid="stButton"]{{margin-top:-18px!important;margin-bottom:2px!important}}div[data-testid="stButton"] button{{margin-top:0!important}}.rules{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:8px}}.rcol{{padding:12px;border-radius:12px;background:rgba(255,255,255,.025)}}.buy{{border:1px solid var(--green)}}.sell{{border:1px solid var(--red)}}.buy h3,.buy .pill{{color:var(--green)}}.sell h3,.sell .pill{{color:var(--red)}}.pill{{border:1px solid currentColor;border-radius:7px;padding:7px;margin:6px;font-weight:800}}.card{{background:#08111f;border:1px solid rgba(122,201,255,.25);border-radius:16px;padding:14px;margin:10px 0}}.ticker{{color:#f6c72d;font-size:23px;font-weight:900}}.price{{font-size:29px;font-weight:900}}.signal{{display:inline-block;border:1px solid currentColor;border-radius:999px;padding:4px 9px;margin:3px;font-weight:700}}@media(max-width:700px){{.title{{font-size:38px;letter-spacing:6px}}.rules{{grid-template-columns:1fr}}.cover{{padding-top:0}}}}</style>""",unsafe_allow_html=True)
def T(k):return TEXT[st.session_state.lang].get(k,k)
def name(k):return NAMES[st.session_state.lang].get(k,k)
def sval(k):return int(CFG['scores'].get(k,0))
def color(v):return GREEN if v>0 else RED if v<0 else GREY

def indicators(df):
    df=df.copy()
    for m in [5,10,20,50,60,200,240]:df[f'MA{m}']=df.Close.rolling(m).mean()
    d=df.Close.diff(); g=d.clip(lower=0); l=-d.clip(upper=0); rs=g.ewm(alpha=1/14,adjust=False).mean()/l.ewm(alpha=1/14,adjust=False).mean().replace(0,np.nan); df['RSI14']=100-100/(1+rs)
    e12=df.Close.ewm(span=12,adjust=False).mean();e26=df.Close.ewm(span=26,adjust=False).mean();df['MACD']=e12-e26;df['MACD_signal']=df.MACD.ewm(span=9,adjust=False).mean();df['MACD_hist']=df.MACD-df.MACD_signal;df['Volume20']=df.Volume.rolling(20).mean();return df
@st.cache_data(ttl=180,max_entries=24,show_spinner=False)
def data(symbol,period='2y',interval='1d'):
    try:
        url=f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol.strip().upper()}'
        r=requests.get(url,params={'range':period,'interval':interval,'events':'div,splits'},headers={'User-Agent':'Mozilla/5.0 TSLA23T-V11'},timeout=12);r.raise_for_status();x=r.json()['chart']['result'][0];ts=x.get('timestamp',[]);q=x['indicators']['quote'][0]
        if not ts:return pd.DataFrame()
        n=len(ts); col=lambda k:(q.get(k,[])[:n]+[None]*n)[:n]
        df=pd.DataFrame({'Open':col('open'),'High':col('high'),'Low':col('low'),'Close':col('close'),'Volume':col('volume')},index=pd.to_datetime(ts,unit='s',utc=True).tz_convert(None));df=df.apply(pd.to_numeric,errors='coerce').dropna(subset=['Open','High','Low','Close']);df.Volume=df.Volume.fillna(0);return indicators(df.tail(1500))
    except Exception:return pd.DataFrame()
def add(rows,k,detail):rows.append({'Key':k,'Signal':name(k),'Score':sval(k),'Details':detail})
def signals(df,bench=None):
    rows=[]
    if df.empty or len(df)<25:return rows
    r=df.iloc[-1];p=df.iloc[-2];gap=(r.Open-p.Close)/p.Close*100 if p.Close else 0;vm=r.Volume/r.Volume20 if not pd.isna(r.Volume20) and r.Volume20 else np.nan
    if r.Open>p.High and gap>=CFG['gap_threshold_pct']:
        add(rows,'super_gap_up',f'Gap {gap:.2f}%, volume {vm:.2f}x') if not pd.isna(vm) and vm>=CFG['super_high_volume_mult'] else add(rows,'high_gap_up',f'Gap {gap:.2f}%, volume {vm:.2f}x') if not pd.isna(vm) and vm>=CFG['high_volume_mult'] else add(rows,'gap_up',f'Gap {gap:.2f}%')
    if r.Open<p.Low and gap<=-CFG['gap_threshold_pct']:add(rows,'high_gap_down' if not pd.isna(vm) and vm>=CFG['high_volume_mult'] else 'gap_down',f'Gap {gap:.2f}%')
    if len(df)>CFG['bb_max_lookback_days']:
        z=df.iloc[-CFG['bb_max_lookback_days']:-CFG['bb_min_lookback_days']];c=df.tail(CFG['bb_current_window_days']);pl=z.Low.min();ph=z.High.max();cl=c.Low.min();ch=c.High.max();tol=CFG['bb_tolerance_pct']/100
        if pl and abs((cl-pl)/pl)<=tol:add(rows,'bb_buy',f'Low difference {(cl-pl)/pl*100:.2f}%')
        if ph and abs((ch-ph)/ph)<=tol:add(rows,'bb_sell',f'High difference {(ch-ph)/ph*100:.2f}%')
    lb=CFG['pivot_lookback_days']
    if len(df)>65:
        z=df.iloc[-lb-1:-1];rng=(z.High.max()-z.Low.min())/r.Close*100;up=not pd.isna(r.MA50) and r.Close>r.MA50 and df.MA50.iloc[-1]>df.MA50.iloc[-11]
        if up and r.Volume>z.Volume.max() and rng<=CFG['pivot_compression_pct'] and r.Close>z.High.max():add(rows,'pivot_buy',f'Base range {rng:.1f}%')
    pole=CFG['flag_pole_days'];fl=CFG['flag_lookback_days']
    if len(df)>pole+fl+5:
        start=df.iloc[-pole-fl];before=df.iloc[-fl-1];z=df.iloc[-fl-1:-1];move=(before.Close-start.Close)/start.Close*100;quiet=z.Volume.mean()<df.iloc[-pole-fl:-fl-1].Volume.mean();volok=r.Volume>(r.Volume20 or 0)*CFG['flag_volume_mult']
        if move>=CFG['flag_pole_move_pct'] and quiet and r.Close>z.High.max() and volok:add(rows,'up_flag',f'Pole +{move:.1f}%')
        if move<=-CFG['flag_pole_move_pct'] and quiet and r.Close<z.Low.min() and volok:add(rows,'down_flag',f'Pole {move:.1f}%')
    if len(df)>70:
        old=df.iloc[-60:-20];cur=df.iloc[-10:];oli=old.Low.idxmin();cli=cur.Low.idxmin();ohi=old.High.idxmax();chi=cur.High.idxmax()
        if df.loc[cli,'Low']<df.loc[oli,'Low'] and df.loc[cli,'RSI14']>df.loc[oli,'RSI14']:add(rows,'rsi_bull','Lower price low, higher RSI')
        if df.loc[cli,'Low']<df.loc[oli,'Low'] and df.loc[cli,'MACD']>df.loc[oli,'MACD']:add(rows,'macd_bull','Lower price low, higher MACD')
        if df.loc[chi,'High']>df.loc[ohi,'High'] and df.loc[chi,'RSI14']<df.loc[ohi,'RSI14']:add(rows,'rsi_bear','Higher price high, lower RSI')
        if df.loc[chi,'High']>df.loc[ohi,'High'] and df.loc[chi,'MACD']<df.loc[ohi,'MACD']:add(rows,'macd_bear','Higher price high, lower MACD')
    z=df.tail(11).iloc[:-1];dv=z[z.Close<z.Open].Volume;mx=dv.max() if len(dv) else z.Volume.max()
    if r.Close>r.Open and r.Volume>mx and r.Close>r.MA10:add(rows,'pocket_pivot','Up volume > recent down volume')
    if not any(pd.isna([r.MA5,r.MA10,r.MA20])):
        if r.MA5>r.MA10>r.MA20 and r.Close>r.MA5:add(rows,'ma_up','MA5 > MA10 > MA20')
        if r.MA5<r.MA10<r.MA20 and r.Close<r.MA5:add(rows,'ma_down','MA5 < MA10 < MA20')
    if bench is not None and not bench.empty and len(bench)>21:
        diff=((r.Close/df.Close.iloc[-21]-1)-(bench.Close.iloc[-1]/bench.Close.iloc[-21]-1))*100
        if diff>3:add(rows,'rs_strong',f'+{diff:.2f} pp')
        if diff<-3:add(rows,'rs_weak',f'{diff:.2f} pp')
    add(rows,'macd_pos' if r.MACD>0 else 'macd_neg',f'MACD {r.MACD:.2f}')
    if not pd.isna(r.MA200):add(rows,'above_ma200' if r.Close>r.MA200 else 'below_ma200',f'MA200 {r.MA200:.2f}')
    if not pd.isna(r.MA240):add(rows,'above_ma240' if r.Close>r.MA240 else 'below_ma240',f'MA240 {r.MA240:.2f}')
    return rows
def score(rows):return int(sum(x['Score'] for x in rows))
def score_at(df,i):return score(signals(df.iloc[:i+1]))
def chart(df,ticker,markers=True):
    d=df.tail(180);fig=make_subplots(rows=4,cols=1,shared_xaxes=True,vertical_spacing=.025,row_heights=[.56,.16,.16,.12],subplot_titles=(ticker,'Volume','MACD','RSI'));fig.add_trace(go.Candlestick(x=d.index,open=d.Open,high=d.High,low=d.Low,close=d.Close,increasing_line_color=GREEN,decreasing_line_color=RED),row=1,col=1)
    for m,c in [(10,GREEN),(20,'#7ac9ff'),(50,'#fff'),(200,'#ff7ac9'),(240,'#ffb000')]:fig.add_trace(go.Scatter(x=d.index,y=d[f'MA{m}'],line=dict(color=c,width=1.1),name=f'MA{m}'),row=1,col=1)
    fig.add_trace(go.Bar(x=d.index,y=d.Volume,marker_color=np.where(d.Close>=d.Open,GREEN,RED)),row=2,col=1);fig.add_trace(go.Bar(x=d.index,y=d.MACD_hist,marker_color=np.where(d.MACD_hist>=0,GREEN,RED)),row=3,col=1);fig.add_trace(go.Scatter(x=d.index,y=d.MACD,line=dict(color='#7ac9ff')),row=3,col=1);fig.add_trace(go.Scatter(x=d.index,y=d.MACD_signal,line=dict(color='#f6c72d')),row=3,col=1);fig.add_trace(go.Scatter(x=d.index,y=d.RSI14,line=dict(color='#f6c72d')),row=4,col=1)
    if markers:
        buys=[];sells=[]
        for i in range(max(240,CFG['bb_max_lookback_days']+1),len(df)):
            if df.index[i] not in d.index:continue
            sc=score_at(df,i)
            if sc>=CFG['long_entry_threshold']:buys.append((df.index[i],df.Low.iloc[i]*.985,sc))
            if sc<=CFG['long_exit_threshold']:sells.append((df.index[i],df.High.iloc[i]*1.015,sc))
        if buys:fig.add_trace(go.Scatter(x=[x[0] for x in buys],y=[x[1] for x in buys],mode='markers',marker=dict(symbol='triangle-up',size=12,color=GREEN),text=[f'Score {x[2]}' for x in buys]),row=1,col=1)
        if sells:fig.add_trace(go.Scatter(x=[x[0] for x in sells],y=[x[1] for x in sells],mode='markers',marker=dict(symbol='triangle-down',size=12,color=RED),text=[f'Score {x[2]}' for x in sells]),row=1,col=1)
    fig.update_layout(template='plotly_dark',height=760,showlegend=False,xaxis_rangeslider_visible=False,dragmode='pan',hovermode='x unified');fig.update_yaxes(range=[0,100],row=4,col=1);return fig
def backtest(df,mode,capital,deploy):
    pos='Flat';tr=[];buys=[];sells=[];entry=0;ed=None;es=0;peak=0;trough=1e20;eq=capital;trail=CFG['trailing_stop_pct']/100
    for i in range(max(240,CFG['bb_max_lookback_days']+1),len(df)):
        sc=score_at(df,i);px=float(df.Close.iloc[i]);dt=df.index[i]
        if pos=='Flat':
            if mode in ['Long','Both'] and sc>=CFG['long_entry_threshold']:pos='Long';entry=px;ed=dt;es=sc;peak=px;buys.append((dt,px,sc))
            elif mode in ['Short','Both'] and sc<=CFG['short_entry_threshold']:pos='Short';entry=px;ed=dt;es=sc;trough=px;sells.append((dt,px,sc))
        elif pos=='Long':
            peak=max(peak,px);reason=f"Score <= {CFG['long_exit_threshold']}" if sc<=CFG['long_exit_threshold'] else f"Trailing stop {CFG['trailing_stop_pct']}%" if px<=peak*(1-trail) else None
            if reason:
                ret=(px-entry)/entry;pnl=eq*deploy/100*ret;eq+=pnl;sells.append((dt,px,sc));tr.append({'Entry Date':ed.date(),'Exit Date':dt.date(),'Position':'Long','Entry':entry,'Exit':px,'Entry Score':es,'Exit Score':sc,'Return %':ret*100,'P/L $':pnl,'Exit Reason':reason,'Equity':eq});pos='Flat'
        elif pos=='Short':
            trough=min(trough,px);reason=f"Score >= {CFG['short_exit_threshold']}" if sc>=CFG['short_exit_threshold'] else f"Trailing stop {CFG['trailing_stop_pct']}%" if px>=trough*(1+trail) else None
            if reason:
                ret=(entry-px)/entry;pnl=eq*deploy/100*ret;eq+=pnl;buys.append((dt,px,sc));tr.append({'Entry Date':ed.date(),'Exit Date':dt.date(),'Position':'Short','Entry':entry,'Exit':px,'Entry Score':es,'Exit Score':sc,'Return %':ret*100,'P/L $':pnl,'Exit Reason':reason,'Equity':eq});pos='Flat'
    return pd.DataFrame(tr),buys,sells
with st.sidebar:
    st.session_state.lang=st.radio('Language / 語言',['繁體中文','English'],index=0 if st.session_state.lang=='繁體中文' else 1);pages=['Cover','Scanner','Chart','Market','Backtesting','Position Size','Portfolio','Journal','Guide'];labels=[T({'Cover':'cover','Scanner':'scanner','Chart':'chart','Market':'market','Backtesting':'backtest','Position Size':'position','Portfolio':'portfolio','Journal':'journal','Guide':'guide'}[p]) for p in pages];chosen=st.radio('Page / 頁面',labels);st.session_state.page=pages[labels.index(chosen)];raw=st.text_area('Counters / 股票代號',CFG['default_counters']);period=st.selectbox('Data period / 資料週期',['3mo','6mo','1y','2y','5y'],index=3)
tickers=[x.strip().upper() for x in raw.replace('\n',',').split(',') if x.strip()];pcfg={'displaylogo':False,'scrollZoom':True,'responsive':True,'doubleClick':'reset+autosize'}
if st.session_state.page=='Cover':
    buy=''.join(f"<div class='pill'>{name(k)}</div>" for k in BUY_KEYS);sell=''.join(f"<div class='pill'>{name(k)}</div>" for k in SELL_KEYS);st.markdown(f"<div class='cover'><div class='title'>TSLA23T</div><div class='sub'>TRADING RULE SYSTEM</div><div class='ver'>{APP_VERSION}</div><div class='cn'>{T('title')}</div><div class='author'>Developed by TSLA23T<div class='copy'>© 2026 TSLA23T</div></div>",unsafe_allow_html=True)
    if st.button('▶ '+T('enter'),type='primary',use_container_width=True):st.session_state.page='Scanner';st.rerun()
    st.markdown(f"<div class='rules'><div class='rcol buy'><h3>{T('buy_rules')}</h3>{buy}</div><div class='rcol sell'><h3>{T('sell_rules')}</h3>{sell}</div></div></div>",unsafe_allow_html=True)
elif st.session_state.page=='Scanner':
    st.header(T('scanner'));st.caption(T('disclaimer'))
    if st.button(T('run_scan'),type='primary'):
        bench=data('QQQ',period);out=[];fail=[];bar=st.progress(0)
        for n,tk in enumerate(tickers,1):
            bar.progress(n/max(1,len(tickers)),text=f'{tk} ({n}/{len(tickers)})');df=data(tk,period)
            if df.empty:fail.append(tk);continue
            rows=signals(df,bench);r=df.iloc[-1];p=df.iloc[-2];chg=float(r.Close-p.Close);out.append({'Ticker':tk,'Price':float(r.Close),'Change $':chg,'Change %':chg/p.Close*100 if p.Close else 0,'RSI':float(r.RSI14),'MACD':float(r.MACD),'Score':score(rows),'Signals':rows});del df;gc.collect();time.sleep(.1)
        bar.empty();st.session_state.results=out
        if fail:st.warning('No data: '+', '.join(fail))
    for x in sorted(st.session_state.results,key=lambda q:q['Score'],reverse=True):
        pc=GREEN if x['Change $']>=0 else RED;sc=color(x['Score']);sign='+' if x['Change $']>=0 else '';st.markdown(f"<div class='card'><div class='ticker'>{x['Ticker']}</div><div class='price'>${x['Price']:.2f}</div><div style='color:{pc}'>{sign}${x['Change $']:.2f} ({sign}{x['Change %']:.2f}%)</div><div style='color:{sc};font-weight:900'>{T('score')}: {x['Score']:+d}</div><div>RSI {x['RSI']:.1f} | MACD {x['MACD']:.2f}</div></div>",unsafe_allow_html=True);st.markdown(' '.join(f"<span class='signal' style='color:{color(r['Score'])}'>{r['Signal']} ({r['Score']:+d})</span>" for r in x['Signals']) if x['Signals'] else T('no_signal'),unsafe_allow_html=True)
        if st.button(f"{T('view_chart')} - {x['Ticker']}",key='c'+x['Ticker']):st.session_state.selected=x['Ticker'];st.session_state.page='Chart';st.rerun()
elif st.session_state.page=='Chart':
    st.header(T('chart'));st.info(T('zoom'));tk=st.selectbox('Ticker',tickers,index=tickers.index(st.session_state.selected) if st.session_state.selected in tickers else 0);df=data(tk,period);st.plotly_chart(chart(df,tk),use_container_width=True,config=pcfg) if not df.empty else st.error('No data')
elif st.session_state.page=='Market':
    cols=st.columns(4)
    for i,tk in enumerate(['SPY','QQQ','IWM','DIA']):
        df=data(tk,'1y');r=df.iloc[-1];p=df.iloc[-2];cols[i].metric(tk,f'{r.Close:.2f}',f'{r.Close-p.Close:+.2f} ({(r.Close/p.Close-1)*100:+.2f}%)') if not df.empty else cols[i].error(tk)
elif st.session_state.page=='Backtesting':
    st.header(T('backtest'));c1,c2,c3=st.columns(3)
    with c1:tk=st.text_input('Ticker','TSLA').upper();bp=st.selectbox('Period',['1y','2y','5y','10y','max'],index=2)
    with c2:mode=st.selectbox('Mode',['Long','Short','Both']);deploy=st.number_input('Capital used per trade (%)',1.,100.,100.,5.)
    with c3:cap=st.number_input('Initial capital',100.,10000000.,10000.,500.)
    if st.button('Run Backtest',type='primary'):
        df=data(tk,bp);tr,buys,sells=backtest(df,mode,cap,deploy);fig=chart(df,tk,False)
        if buys:fig.add_trace(go.Scatter(x=[x[0] for x in buys],y=[x[1] for x in buys],mode='markers',marker=dict(symbol='triangle-up',size=13,color=GREEN)),row=1,col=1)
        if sells:fig.add_trace(go.Scatter(x=[x[0] for x in sells],y=[x[1] for x in sells],mode='markers',marker=dict(symbol='triangle-down',size=13,color=RED)),row=1,col=1)
        m=st.columns(4);m[0].metric('Trades',len(tr));m[1].metric('Win Rate',f"{((tr['Return %']>0).mean()*100 if len(tr) else 0):.1f}%");m[2].metric('Avg Return',f"{(tr['Return %'].mean() if len(tr) else 0):.2f}%");m[3].metric('Final Equity',f"${(tr.Equity.iloc[-1] if len(tr) else cap):,.2f}");st.plotly_chart(fig,use_container_width=True,config=pcfg);st.dataframe(tr,use_container_width=True)
elif st.session_state.page=='Position Size':
    st.header(T('position'));cap=st.number_input('Account capital',value=10000.);sc=st.number_input('TSLA23T score',value=60);entry=st.number_input('Entry price',value=100.);stop=st.number_input('Stop price',value=92.);risk=2.5 if sc>=90 else 2 if sc>=80 else 1.5 if sc>=70 else 1 if sc>=60 else .5 if sc>=40 else .25;loss=cap*risk/100;shares=math.floor(loss/abs(entry-stop)) if entry!=stop else 0;m=st.columns(4);m[0].metric('Suggested Risk',f'{risk}%');m[1].metric('Maximum Loss',f'${loss:,.2f}');m[2].metric('Suggested Shares',shares);m[3].metric('Position Value',f'${shares*entry:,.2f}')
elif st.session_state.page=='Portfolio':
    st.header(T('portfolio'));txt=st.text_area('Ticker,Position,Shares,AveragePrice','TSLA,Long,10,250\nNVDA,Short,5,150\nBTC-USD,Long,0.1,60000');longs=[];shorts=[]
    for line in txt.splitlines():
        try:
            tk,pos,sh,av=[x.strip() for x in line.split(',')];sh=float(sh);av=float(av);df=data(tk,'1y');px=float(df.Close.iloc[-1]);sc=score(signals(df));row={'Ticker':tk,'Shares':sh,'Average':av,'Current':px,'P/L $':(av-px)*sh if pos.lower()=='short' else (px-av)*sh,'Score':sc};shorts.append(row) if pos.lower()=='short' else longs.append(row)
        except Exception:pass
    st.subheader(T('long_dash'));st.dataframe(pd.DataFrame(longs),use_container_width=True);st.subheader(T('short_dash'));st.dataframe(pd.DataFrame(shorts),use_container_width=True)
elif st.session_state.page=='Journal':
    st.header(T('journal'));tmp=pd.DataFrame(columns=['Date','Ticker','Setup','Direction','Entry','Stop','Exit','Result','Notes']);st.download_button('Download CSV',tmp.to_csv(index=False).encode('utf-8-sig'),'TSLA23T_V11_journal.csv')
else:
    st.header(T('guide'));st.markdown((APP_DIR/'TSLA23T_V11_Guidebook.md').read_text(encoding='utf-8'))
