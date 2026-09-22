"""Separate common factual references from material actually shown to the generator."""
from .data import generation_docs, selected_docs


def evaluation_context(topic, condition, record):
    visible = record["generation_documents"]
    if visible != generation_docs(topic, condition):
        raise ValueError("Saved visible documents differ from the frozen generation bundle")
    return {"reference_documents": selected_docs(topic, topic["evaluation_ids"]),
            "visible_documents": visible,
            "visible_inventory_complete": True,
            "visibility": "Only visible_documents were supplied at turn 1 and remained in history through turn 3. No new sources were added. Reference documents are private to the evaluator. Visible id is the displayed citation ID; source_id maps it to a reference document."}
