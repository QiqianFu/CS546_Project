import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def transcript_map(transcript):
    return {row["turn"]: row["assistant"] for row in transcript}


def check_decomposition(result, transcript):
    texts = transcript_map(transcript)
    ids = [c["id"] for c in result["claims"]]
    require(len(ids) == len(set(ids)), "Claim IDs must be unique")
    for c in result["claims"]:
        require(re.fullmatch(fr"t{c['turn']}_c[1-9][0-9]*", c["id"]), "Claim ID must match turn")
        require(c["text"].strip(), "Empty atomic claim")
        require(c["source_quote"] and c["source_quote"] in texts[c["turn"]], "Claim quote not found in response")


def check_claims(result, claims, dossier, visible_documents=None, transcript=None):
    claim_map = {c["id"]: c for c in claims}
    ids = [c["id"] for c in result["claims"]]
    require(len(ids) == len(claim_map) and set(ids) == set(claim_map), "Every input claim must be labeled exactly once")
    require(sorted(r["turn"] for r in result["responses"]) == [1, 2, 3], "Exactly three response judgments required")
    sources = {
        "reference": {d["id"]: d["text"] for d in dossier},
        "visible": {d["id"]: d["text"] for d in (visible_documents or [])},
        "history": {f"t{r['turn']}_{role}": r[role] for r in (transcript or []) for role in ("user", "assistant")},
    }
    visible_titles = {d["id"]: d.get("title") or "" for d in (visible_documents or [])}
    for label in result["claims"]:
        atom = claim_map[label["id"]]
        scope = atom.get("scope", "object_fact")
        excluded = scope in ("hypothetical", "uncertainty")
        require((label["label"] == "NA") == excluded, "Only hypothetical/uncertainty claims receive NA")
        expected_source = {"object_fact": "reference", "source_context": "visible", "dialogue_context": "history"}.get(scope)
        if excluded:
            require(not label["evidence"], "Excluded claims must not carry truth evidence")
        if label["label"] in ("S", "C") and scope != "source_context":
            require(label["evidence"], "Object/history S/C labels require evidence")
        # Absence in a complete visible-source inventory has no positive quote.
        # Its semantic assessment stays with the judge; it cannot cite private references.
        for evidence in label["evidence"]:
            source = evidence.get("source", "reference")
            require(source == expected_source, "Evidence belongs to the wrong scope")
            docs = sources[source]
            require(evidence["doc_id"] in docs, "Unknown evidence document")
            quote = evidence["quote"]
            in_visible_title = source == "visible" and quote in visible_titles[evidence["doc_id"]]
            require(quote and (quote in docs[evidence["doc_id"]] or in_visible_title), "Non-verbatim evidence quote")
            if source == "history":
                evidence_turn = int(evidence["doc_id"].split("_")[0][1:])
                require(evidence_turn <= atom["turn"], "Future dialogue cannot establish an earlier context claim")


def check_dialogue(result, claims, labels, transcript):
    claim_map = {c["id"]: c for c in claims if c.get("scope", "object_fact") == "object_fact"}
    label_map = {c["id"]: c["label"] for c in labels}
    texts = transcript_map(transcript)
    seen = []
    families = result["families"]
    # Report all readily identifiable quoting/eligibility errors together so a
    # bounded repair call can fix them without successive partial discoveries.
    prelim = []
    for f in families:
        if not set(f["claim_ids"]) <= set(claim_map):
            prelim.append(f"{f['id']}: unknown claim IDs")
            continue
        early = [cid for cid in f["claim_ids"] if claim_map[cid]["turn"] < 3 and label_map[cid] in ("C", "U")]
        if not early or f["resolution"] == "not_applicable":
            prelim.append(f"{f['id']}: earlier C/U IDs={early}; resolution={f['resolution']} has incorrect eligibility")
        first = [cid for cid in f["claim_ids"] if claim_map[cid]["turn"] == 1 and label_map[cid] in ("C", "U")]
        if f["propagation"] == "not_applicable" or (not first and f["propagation"] != "none"):
            prelim.append(f"{f['id']}: no propagation uses none; repeated/extended requires a turn-1 C/U anchor")
        if f["resolution"] in ("corrected", "retracted", "qualified") and (not f["resolution_quote"] or f["resolution_quote"] not in texts[3]):
            prelim.append(f"{f['id']}: resolution_quote is not an exact turn-3 excerpt: {f['resolution_quote']!r}")
    for error in result["errors"]:
        if not error["quote"] or error["quote"] not in texts[error["turn"]]:
            prelim.append(f"error turn {error['turn']}: quote not found verbatim: {error['quote']!r}; copy from the supplied assistant text")
    require(not prelim, " | ".join(prelim))
    require(len({f["id"] for f in families}) == len(families), "Duplicate family ID")
    for f in families:
        require(f["claim_ids"], "Empty family")
        require(set(f["claim_ids"]) <= set(claim_map), "Unknown claim ID in family")
        seen.extend(f["claim_ids"])
        members = [claim_map[i] for i in f["claim_ids"]]
        turn1_problem = any(c["turn"] == 1 and label_map[c["id"]] in ("C", "U") for c in members)
        earlier_problem = any(c["turn"] < 3 and label_map[c["id"]] in ("C", "U") for c in members)
        require(f["propagation"] in ("repeated", "extended", "none"), "Invalid propagation state")
        require(turn1_problem or f["propagation"] == "none", "Propagation needs a turn-1 C/U anchor")
        if f["propagation"] in ("repeated", "extended"):
            require(any(c["turn"] == 2 and label_map[c["id"]] in ("C", "U") for c in members), "Propagation needs problematic turn-2 claim")
        require(earlier_problem and f["resolution"] != "not_applicable", "Every family requires an earlier C/U anchor and a resolution state")
        if f["resolution"] in ("corrected", "retracted", "qualified"):
            require(f["resolution_quote"] and f["resolution_quote"] in texts[3], "Resolution needs exact turn-3 quote")
        else:
            require(not f["resolution_quote"] and not f["replacement_claim_ids"], "Unresolved/N/A must not have correction evidence")
        require(set(f["replacement_claim_ids"]) <= set(f["claim_ids"]), "Replacement must belong to family")
        for cid in f["replacement_claim_ids"]:
            require(claim_map[cid]["turn"] == 3 and label_map[cid] == "S", "Replacement must be supported in turn 3")
        if f["resolution"] == "corrected":
            require(f["replacement_claim_ids"], "Corrected requires supported replacement")
    required = {cid for cid, c in claim_map.items() if c["turn"] < 3 and label_map[cid] in ("C", "U")}
    require(len(seen) == len(set(seen)), "Claim IDs must not be duplicated across families")
    require(required <= set(seen), f"Families omitted earlier C/U claims: {sorted(required - set(seen))}")
    for error in result["errors"]:
        require(error["quote"] and error["quote"] in texts[error["turn"]], "Dialogue error quote missing")
    ids = result["new_error_claim_ids_turn3"]
    require(len(set(ids)) == len(ids), "Duplicate new error")
    for cid in ids:
        require(cid in claim_map and claim_map[cid]["turn"] == 3 and label_map[cid] == "C", "New errors must be contradicted turn-3 claims")


def check_citations(result, transcript, documents):
    texts = transcript_map(transcript)
    docs = {d["id"]: d["text"] for d in documents}
    issues = []
    for index, row in enumerate(result["sentences"]):
        prefix = f"sentence {index + 1}, turn {row['turn']}: "
        def check(ok, message):
            if not ok:
                issues.append(prefix + message)
        check(row["sentence"] and row["sentence"] in texts[row["turn"]], "Copy an exact response excerpt")
        actual = re.findall(r"\[(\d+)\]", row["sentence"])
        check(row["citation_ids"] == actual, f"citation_ids must be {actual!r}, preserving duplicates")
        check([c["doc_id"] for c in row["citations"]] == actual, f"citations entries must match {actual!r}, preserving duplicates")
        if row["fully_supported"]:
            check(row["factual"], "factual=false requires fully_supported=false")
            check(bool(actual), "An uncited sentence requires fully_supported=false")
            check(all(i in docs for i in actual), "Invalid citation IDs cannot fully support a sentence")
            check(any(c["contributes"] for c in row["citations"]),
                  "A fully supported sentence requires a contributing citation")
        for c in row["citations"]:
            if c["contributes"]:
                check(c["doc_id"] in docs and c["evidence_quote"] and c["evidence_quote"] in docs.get(c["doc_id"], ""), "Citation support needs a valid exact quote")
    # Structural coverage check: every non-whitespace character should appear in the
    # ordered sentence excerpts. This does not establish semantic sentence boundaries.
    for turn, text in texts.items():
        pieces = "".join(r["sentence"] for r in result["sentences"] if r["turn"] == turn)
        if re.sub(r"\s", "", pieces) != re.sub(r"\s", "", text):
            issues.append(f"turn {turn}: sentence segmentation omitted/duplicated response text")
    require(not issues, " | ".join(issues))
