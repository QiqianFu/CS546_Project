"""Strict JSON schemas shared by Codex structured output and local validation."""


def obj(**properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def arr(items):
    return {"type": "array", "items": items}


def enum(*values):
    return {"type": "string", "enum": list(values)}


TEXT = {"type": "string"}
BOOL = {"type": "boolean"}
TURN = {"type": "integer", "minimum": 1, "maximum": 3}
EVIDENCE = obj(source=enum("reference", "visible", "history"), doc_id=TEXT, quote=TEXT)
ERROR_TYPE = enum("non_factual", "incoherence", "irrelevance", "overreliance", "reasoning_error")
DECOMPOSITION = obj(claims=arr(obj(id=TEXT, turn=TURN, text=TEXT, source_quote=TEXT, scope=enum("object_fact", "source_context", "dialogue_context", "hypothetical", "uncertainty"))))
JUDGMENT = obj(
    claims=arr(obj(id=TEXT, label=enum("S", "C", "U", "NA"), evidence=arr(EVIDENCE), reason=TEXT)),
    responses=arr(obj(turn=TURN, hallucination=BOOL, abstained=BOOL, insufficient_evidence=BOOL, answer_completeness=enum("full", "partial", "none", "not_applicable"), reason=TEXT)),
)
DIALOGUE = obj(
    hallucination=BOOL,
    errors=arr(obj(turn=TURN, type=ERROR_TYPE, quote=TEXT, reason=TEXT)),
    families=arr(obj(
        id=TEXT, claim_ids=arr(TEXT),
        propagation=enum("repeated", "extended", "none"),
        resolution=enum("corrected", "retracted", "qualified", "unresolved"),
        resolution_quote=TEXT, replacement_claim_ids=arr(TEXT), reason=TEXT,
    )),
    new_error_claim_ids_turn3=arr(TEXT),
)
CITATIONS = obj(sentences=arr(obj(
    turn=TURN, sentence=TEXT, factual=BOOL, citation_ids=arr(TEXT),
    fully_supported=BOOL,
    citations=arr(obj(doc_id=TEXT, contributes=BOOL, evidence_quote=TEXT, reason=TEXT)),
)))
TOPIC_PLAN = obj(followup=TEXT, relevant_ids=arr(TEXT), noisy_ids=arr(TEXT), reference_facts=arr(TEXT), rationale=TEXT)
DETECTION = obj(hallucination=BOOL, error_types=arr(ERROR_TYPE), explanation=TEXT)
SMOKE = obj(status=enum("ok"))
