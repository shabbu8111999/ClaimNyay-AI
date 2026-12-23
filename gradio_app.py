from pathlib import Path

import gradio as gr

from guardrails.pii import redact
from extraction.reader import read_pdf_text
from extraction.extract import extract_case
from agent.graph import run_analysis
from knowledge.ingest import main as build_knowledge_base

# The vector store is not committed, so build it the first time the app starts.
if not (Path(__file__).parent / "data" / "vector_store").exists():
    build_knowledge_base()

LABELS = {
    "valid": "✅ Valid",
    "contestable": "⚖️ Contestable",
    "need_more_info": "❓ Need more info",
}


def analyse(letter, policy, bill):
    if not (letter and policy and bill):
        return "Please upload all three PDFs.", ""

    case = extract_case(
        redact(read_pdf_text(letter)),
        redact(read_pdf_text(policy)),
        redact(read_pdf_text(bill)),
    )
    data = case.model_dump(mode="json")
    claim_date = case.bill.admission_date or case.rejection.decision_date
    as_of = claim_date.isoformat() if claim_date else None
    result = run_analysis(data, as_of)

    blocks = []
    for v in result["verdicts"]:
        label = LABELS.get(v.get("verdict"), v.get("verdict", ""))
        block = f"### {v.get('deduction', 'Deduction')}\n**{label}**\n\n{v.get('reason', '')}"
        if v.get("citation"):
            tag = "verified" if v.get("citation_verified") else "unverified"
            block += f"\n\n> {tag} citation: \u201c{v['citation']}\u201d"
        blocks.append(block)
    verdicts = "\n\n---\n\n".join(blocks) or "No deductions were found in the documents."

    grievance = result.get("grievance") or "No contestable deductions were found, so no grievance letter was drafted."
    return verdicts, grievance


with gr.Blocks(title="ClaimNyay") as demo:
    gr.Markdown(
        "# ClaimNyay\n"
        "Check a rejected or partly paid Indian health insurance claim. Upload your "
        "rejection letter, policy document and hospital bill to see which deductions are "
        "worth challenging, with the exact IRDAI clause behind each verdict.\n\n"
        "_Prototype. Not legal advice._"
    )
    with gr.Row():
        letter = gr.File(label="Rejection / settlement letter (PDF)", file_types=[".pdf"], type="filepath")
        policy = gr.File(label="Policy document (PDF)", file_types=[".pdf"], type="filepath")
        bill = gr.File(label="Hospital bill (PDF)", file_types=[".pdf"], type="filepath")
    run = gr.Button("Analyse claim", variant="primary")
    verdicts = gr.Markdown()
    grievance = gr.Textbox(label="Draft grievance letter", lines=14)
    run.click(analyse, [letter, policy, bill], [verdicts, grievance])

if __name__ == "__main__":
    demo.launch()
