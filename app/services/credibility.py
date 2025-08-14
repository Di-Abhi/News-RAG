def domain_prior(meta, registry):
    dom = meta.get("source_domain","")
    d = registry.get("domains",{}).get(dom, {})
    if not d:
        d = registry.get("defaults", {"factual":0.6})
    return float(d.get("factual", 0.6))

def compute_article_quality(meta, text):
    # very rough: byline present + quotes count
    quality = 0.3*(1 if meta.get("author") else 0) + 0.7*min(text.count('"')/4, 1.0)
    return quality

def independence_score(evidences):
    domains = {e.meta.get("source_domain","") for e in evidences}
    return min(1.0, len(domains)/4)

def evidence_agreement(evidences):
    sup = sum(1 for e in evidences if e.stance=="supports")
    ref = sum(1 for e in evidences if e.stance=="refutes")
    tot = max(1, len(evidences))
    return (sup - ref) / tot * 0.5 + 0.5  # map to [0,1]

def credibility_score(meta, text, evidences, temporal_consist, registry):
    source_rel = domain_prior(meta, registry)                 # 0..1
    agree      = evidence_agreement(evidences)                # 0..1
    indep      = independence_score(evidences)                # 0..1
    recency    = float(meta.get("recency_boost", 0.7))      # 0..1
    quality    = compute_article_quality(meta, text)          # 0..1
    variance   = 1.0 - abs(0.5 - agree)*2                     # dispersion proxy
    temporal   = temporal_consist                             # 0..1

    score = (
        0.30*source_rel + 0.20*agree + 0.15*indep + 0.10*recency +
        0.10*quality + 0.10*variance + 0.05*temporal
    )
    return round(score*100, 1)
