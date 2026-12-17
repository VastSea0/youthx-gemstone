from math import hypot
import numpy as np


def overlap(a,b):
    x,y,w,h=a
    u,v,s,t=b
    inter=max(0,min(x+w,u+s)-max(x,u))*max(0,min(y+h,v+t)-max(y,v))
    return inter/max(1e-9,w*h+s*t-inter)


def match(truth,boxes,scale):
    pairs=[]
    for i,item in enumerate(truth):
        x,y,w,h=item['box']
        for j,(u,v,s,t) in enumerate(boxes):
            score=overlap(item['box'],boxes[j])
            dist=hypot(x+w/2-u-s/2,y+h/2-v-t/2)
            if score>=.25 or (max(w,h,s,t)*scale<=2 and dist*scale<=.4):
                pairs.append((score,-dist,i,j))
    seen=set()
    used=set()
    scores=[]
    for score,_,i,j in sorted(pairs,reverse=True):
        if i not in seen and j not in used:
            seen.add(i)
            used.add(j)
            scores.append(score)
    return dict(tp=len(seen),fp=len(boxes)-len(used),fn=len(truth)-len(seen),
                tn=int(not boxes and not truth),iou=float(np.mean(scores)) if scores else None)


def summary(rows):
    def ratio(a,b):
        return round(a/b,4) if b else None
    tp,fp,fn,tn=[sum(r[k] for r in rows) for k in ['tp','fp','fn','tn']]
    negatives=[r for r in rows if r['kind']=='clean']
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),
                f1=ratio(2*tp,2*tp+fp+fn),specificity=ratio(tn,len(negatives)),
                p50_p95_p99_ms=np.percentile([r['ms'] for r in rows],[50,95,99]).tolist())

