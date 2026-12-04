def detection_precision_recall(tp:int, fp:int, fn:int):
    return {"precision":tp/(tp+fp) if tp+fp else 0.0,"recall":tp/(tp+fn) if tp+fn else 0.0}

def character_accuracy(prediction:str, truth:str):
    """Normalized character accuracy based on Levenshtein edit distance."""
    a,b=prediction or "",truth or ""; prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]
        for j,cb in enumerate(b,1): cur.append(min(cur[-1]+1,prev[j]+1,prev[j-1]+(ca!=cb)))
        prev=cur
    return max(0.0,1-prev[-1]/max(1,len(b)))

def exact_plate_accuracy(predictions, truths):
    if not truths:return 0.0
    return sum(i<len(predictions) and (predictions[i] or "").upper()==(truth or "").upper() for i,truth in enumerate(truths))/len(truths)

def runtime_metrics(frame_latencies_ms):
    """Summarize measured end-to-end processing latency and effective throughput."""
    values=sorted(float(x) for x in frame_latencies_ms if x>=0)
    if not values:return {"frames":0,"fps":0.0,"mean_latency_ms":0.0,"p95_latency_ms":0.0}
    total_seconds=sum(values)/1000
    return {"frames":len(values),"fps":len(values)/total_seconds if total_seconds else 0.0,"mean_latency_ms":sum(values)/len(values),"p95_latency_ms":values[min(len(values)-1,int(.95*(len(values)-1)))]}
