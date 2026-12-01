"""Recompute E4 agreement from two supplied workbooks. Does not infer annotator identity.
Usage: python score_e4.py A.xlsx B.xlsx --out results [--secret frozen_key.csv]
Requires artifact_tool. Original workbooks are never modified.
"""
import argparse, csv, hashlib, json, math
from collections import Counter, defaultdict
from pathlib import Path
from artifact_tool import Blob, SpreadsheetFile
RUN='20261109T092545Z_853b5dd9'
OLD={'A':'b80d18f642ef999ae44dc6dee86a8075184a96d62e10409d088405469a444520','B':'446af276e2b652c4b6719746d732810fb601cc0740fc99d44008453aefc04af7'}
SECRET_HASH='da14ffa1bb48b73de0f75a64b1e2d821bd871960a4d3a28d2acc64d5a5ef60e6'
F=['feature_key','interpretable_0_1','concept_description_en','concept_description_fa','concept_category','confidence_1_to_5','en_fa_description_agrees_0_1','notes']
I=['case_id','feature_key','language','text','concept_fit_0_1_unclear','confidence_1_to_5','counterexample_note']
CAT={'biomedical','science_method','education','results','other','unclear'}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def val(v): return '' if v is None else str(int(v)) if isinstance(v,float) and v.is_integer() else str(v)
def load(p,protocol):
    w=SpreadsheetFile.import_xlsx(Blob.load(str(p)))
    start=w.worksheets.get_item('Start Here').get_range('A1:B24').values
    meta=' '.join(val(v) for row in start for v in row)
    if RUN not in meta or f'Protocol {protocol}' not in val(start[0][0]): raise ValueError('Run/protocol mismatch')
    def sheet(name,rg,cols,key,n):
        rows=w.worksheets.get_item(name).get_range(rg).values
        if list(map(val,rows[0]))!=cols: raise ValueError('Column mismatch: '+name)
        ds=[dict(zip(cols,map(val,row))) for row in rows[1:]]
        if len(ds)!=n or len({d[key] for d in ds})!=n or any(not d[key] for d in ds): raise ValueError('Missing or duplicated IDs')
        return {d[key]:d for d in ds}
    f=sheet('Features','A1:H17',F,'feature_key',16); i=sheet('Items','A1:G193',I,'case_id',192)
    for r in f.values():
        if any(r[c] not in {'0','1'} for c in [F[1],F[6]]) or r[F[4]] not in CAT or not r[F[2]].strip() or not r[F[3]].strip(): raise ValueError('Invalid feature judgment')
    for r in i.values():
        if r[I[4]] not in {'0','1','unclear'} or r['language'] not in {'en','fa'} or r['feature_key'] not in f or not r['text'].strip(): raise ValueError('Invalid item')
    if any(r['confidence_1_to_5'] not in set('12345') for r in [*i.values(),*f.values()]): raise ValueError('Invalid confidence')
    if Counter((r['feature_key'],r['language']) for r in i.values()) != Counter({(k,l):6 for k in f for l in ['en','fa']}): raise ValueError('Unbalanced feature/language')
    return f,i,{'filename':Path(p).name,'sha256':sha(p),'matches_prior_scoring_input':sha(p)==OLD[protocol],'source_header':val(start[0][0]),'source_same_model_statement': 'same model generated both sets' in meta.lower()}
def kappa(a,b):
    n=len(a); ca,cb=Counter(a),Counter(b); po=sum(x==y for x,y in zip(a,b))/n; pe=sum(ca[k]*cb[k] for k in ca.keys()|cb.keys())/n**2
    return None if pe==1 else (po-pe)/(1-pe)
def write_csv(p,rows):
    with p.open('w',encoding='utf-8',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('a',type=Path);ap.add_argument('b',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--secret',type=Path);args=ap.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
    fa,ia,pa=load(args.a,'A'); fb,ib,pb=load(args.b,'B')
    if fa.keys()!=fb.keys() or ia.keys()!=ib.keys(): raise ValueError('IDs differ')
    for k in ia:
        if any(ia[k][c]!=ib[k][c] for c in ['feature_key','language','text']): raise ValueError('Source text/ID mismatch '+k)
    def pair(d1,d2,c,keys):return [d1[k][c] for k in keys],[d2[k][c] for k in keys]
    def both(d1,d2,c): return sum(d1[k][c]==d2[k][c]=='1' for k in d1)/len(d1)
    x,y=pair(ia,ib,I[4],list(ia));s={'run_id':RUN,'status':'AGREEMENT_RECOMPUTED','features_n':len(fa),'n_items':len(ia),'proportion_both_protocols_interpretable':both(fa,fb,F[1]),'protocol_kappa_feature_binary':kappa(*pair(fa,fb,F[1],list(fa))),'protocol_kappa_item_3class':kappa(x,y),'protocol_kappa_concept_category':kappa(*pair(fa,fb,F[4],list(fa))),'protocol_kappa_cross_language_binary':kappa(*pair(fa,fb,F[6],list(fa))),'proportion_both_agree_cross_language_description':both(fa,fb,F[6]),'item_exact_agreement':sum(a==b for a,b in zip(x,y))/len(x),'item_counts_A':dict(Counter(x)),'item_counts_B':dict(Counter(y)),'joint_fit_count':sum(a==b=='1' for a,b in zip(x,y)),'joint_negative_count':sum(a==b=='0' for a,b in zip(x,y))}
    features=[]
    for k in sorted(fa):
        row={'feature_key':k}
        for suffix,d in [('r1',fa),('r2',fb)]:
            for c in [F[1],F[6],F[4]]:row[c+'_'+suffix]=d[k][c]
        row['both_interpretable']=fa[k][F[1]]==fb[k][F[1]]=='1';row['both_bilingual_agreement']=fa[k][F[6]]==fb[k][F[6]]=='1';features.append(row)
    write_csv(out/'E4_FEATURE_AGREEMENT.csv',features)
    segments=[]
    for enc in ['e5','labse','all']:
        for lang in ['en','fa','all']:
            ks=[k for k,r in ia.items() if (enc=='all' or r['feature_key'].startswith(enc+'_')) and (lang=='all' or r['language']==lang)]
            a,b=pair(ia,ib,I[4],ks);segments.append({'encoder':enc,'language':lang,'n':len(ks),'kappa':kappa(a,b),'exact_agreement':sum(u==v for u,v in zip(a,b))/len(ks),'joint_fit':sum(u==v=='1' for u,v in zip(a,b))/len(ks)})
    write_csv(out/'E4_SEGMENT_AGREEMENT.csv',segments)
    write_csv(out/'E4_ITEM_CONFUSION.csv',[{'A':a,'B':b,'count':sum(u==a and v==b for u,v in zip(x,y))} for a in ['0','1','unclear'] for b in ['0','1','unclear']])
    if args.secret:
        if sha(args.secret)!=SECRET_HASH:raise ValueError('Frozen holdout key hash mismatch')
        with args.secret.open(encoding='utf-8-sig',newline='') as h: sr=list(csv.DictReader(h))
        if len(sr)!=192 or len({r['case_id'] for r in sr})!=192 or set(r['case_id'] for r in sr)!=set(ia):raise ValueError('Secret IDs mismatch')
        for r in sr:
            if any(r[c]!=ia[r['case_id']][c] for c in ['feature_key','language','text']):raise ValueError('Secret source mismatch')
        counts=Counter((r['feature_key'],r['language'],r['truth_group']) for r in sr)
        if counts!=Counter({(k,l,g):2 for k in fa for l in ['en','fa'] for g in ['high_activation','inactive_control','lexical_near_miss']}):raise ValueError('Secret group imbalance')
        groups=[]
        for g in ['high_activation','inactive_control','lexical_near_miss']:
            ks=[r['case_id'] for r in sr if r['truth_group']==g];a,b=pair(ia,ib,I[4],ks);n=len(ks);groups.append({'truth_group':g,'n':n,'r1_fit':a.count('1')/n,'r2_fit':b.count('1')/n,'both_fit':sum(u==v=='1' for u,v in zip(a,b))/n,'both_negative':sum(u==v=='0' for u,v in zip(a,b))/n})
        write_csv(out/'E4_GROUP_AGREEMENT.csv',groups);s['n_unique_source_pairs']=len({r['pair_id'] for r in sr});s['frozen_key_verified']=True
    else:s['frozen_key_verified']=False;s['group_metrics_recomputed']=False
    (out/'E4_AGREEMENT_RESULTS.json').write_text(json.dumps(s,indent=2,allow_nan=False),encoding='utf-8')
    (out/'E4_INPUT_AUDIT.json').write_text(json.dumps({'run_id':RUN,'inputs':[pa,pb],'investigator_statement':'Investigator reports human semantic judgments; AI was used only for textual cleanup.','origin_status':'Scoring does not authenticate origin. See E4_HUMAN_STATUS.json for the investigator report and historical discrepancy.','cross_workbook_source_text_and_ids_match':True,'frozen_kit_verified':False},indent=2),encoding='utf-8')
    print(json.dumps(s,indent=2));print('Saved agreement results in',out)
if __name__=='__main__':main()
