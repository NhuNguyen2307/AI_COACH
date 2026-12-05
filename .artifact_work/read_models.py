import json
from pathlib import Path
for v in range(1,6):
 p=Path(f'models/phase_segmenter/v{v}.meta.json')
 d=json.loads(p.read_text(encoding='utf-8'))
 print(v,d['backend'],d['n_clips'],d['n_people'],d.get('phase_sources'),round(d['within_tol_clip_mean']*100,1),[round(x*100,1) for x in d['within_tol_clip_ci95']],d.get('seed'),d.get('augment'),d.get('tuned_decoder'),d.get('n_features'))
 print({k:(round(x['within_tol_all']*100,1),x['tol'],round(x['mae'],1),round(x['median_abs'],1),round(x['p90_abs'],1),x['missed'],x['spurious']) for k,x in d['oof_metrics'].items()})
