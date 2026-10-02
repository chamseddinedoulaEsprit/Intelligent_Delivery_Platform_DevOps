from pathlib import Path
import pandas as pd
from model_lab import synthetic_data,targets,FEATURES

X,d,risk,rng=synthetic_data(n=2000,seed=34)
frame=pd.DataFrame(X,columns=FEATURES)
for agent_id,y in targets(d,risk,rng).items(): frame['target_'+agent_id.replace('.','_')]=y
out=Path(__file__).resolve().parent/'data'/'demo_pipeline_runs.csv'; out.parent.mkdir(exist_ok=True)
frame.to_csv(out,index=False)
print(f'Wrote {len(frame)} synthetic rows to {out}')
