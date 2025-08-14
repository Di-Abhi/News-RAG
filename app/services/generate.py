def compose_answer(query, top_chunks, claim_to_evidence, credibility):
    lines = [f"### Answer to: {query}"]
    lines.append(f"Credibility score (article under review): **{credibility}/100**")
    lines.append("")
    lines.append("**Key evidence:**")
    for i,(score,text,meta,_id) in enumerate(top_chunks[:3], 1):
        lines.append(f"{i}. {meta.get('title','(untitled)')} — {meta.get('source_domain')} ({meta.get('published_utc','')})")
    lines.append("")
    lines.append("**Claim checks:**")
    for claim, evs in claim_to_evidence.items():
        stances = [e.stance for e in evs]
        summary = "supports" if stances.count("supports")>stances.count("refutes") else ("refutes" if stances.count("refutes")>stances.count("supports") else "insufficient")
        lines.append(f"- \“{claim}\” → **{summary}** (based on {len(evs)} sources)")
    lines.append("")
    lines.append("_This is an automated check; review sources before final conclusions._")
    return "\n".join(lines)
