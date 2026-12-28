import glob, numpy as np, pandas as pd
def load(sym,tf):
    rows=[]
    for f in sorted(glob.glob(f'/tmp/claude-0/s/348816040280/scratchpad/mwcbt/raw/{sym}-{tf}-*.csv')):
        d=pd.read_csv(f,header=None); d=d[pd.to_numeric(d[0],errors='coerce').notna()]
        rows.append(d.iloc[:,:6].astype(float))
    df=pd.concat(rows).drop_duplicates(0).sort_values(0).reset_index(drop=True)
    return {k:df[i].values for i,k in enumerate('tohlcv')}
