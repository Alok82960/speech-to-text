"""Export transcripts to TXT, SRT, VTT, DOCX, PDF."""
import os
from datetime import datetime
from html import escape as html_escape

from utils import format_timestamp


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def export_txt(result: dict, out_dir: str, base_name: str) -> str:
    _ensure_dir(out_dir)
    path = os.path.join(out_dir, f"{base_name}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(result["full_text"])
        f.write("\n")
    return path


def export_srt(result: dict, out_dir: str, base_name: str) -> str:
    _ensure_dir(out_dir)
    path = os.path.join(out_dir, f"{base_name}.srt")
    with open(path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(result["segments"], 1):
            f.write(f"{i}\n")
            f.write(
                f"{format_timestamp(seg['start'], srt=True)} --> "
                f"{format_timestamp(seg['end'], srt=True)}\n"
            )
            f.write(f"{seg['text']}\n\n")
    return path


def export_vtt(result: dict, out_dir: str, base_name: str) -> str:
    _ensure_dir(out_dir)
    path = os.path.join(out_dir, f"{base_name}.vtt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for seg in result["segments"]:
            f.write(
                f"{format_timestamp(seg['start'])} --> "
                f"{format_timestamp(seg['end'])}\n"
            )
            f.write(f"{seg['text']}\n\n")
    return path


def export_docx(result: dict, out_dir: str, base_name: str) -> str:
    from docx import Document

    _ensure_dir(out_dir)
    path = os.path.join(out_dir, f"{base_name}.docx")
    doc = Document()
    doc.add_heading("Transcription", level=0)
    doc.add_paragraph(
        f"Language: {result['language']} "
        f"(confidence {result['language_probability']:.2f})"
    )
    doc.add_paragraph(f"Duration: {result['duration']:.1f} seconds")
    doc.add_paragraph(
        f"Generated: {datetime.now().isoformat(timespec='seconds')}"
    )
    doc.add_heading("Transcript", level=1)
    for seg in result["segments"]:
        ts = (
            f"[{format_timestamp(seg['start'])} - "
            f"{format_timestamp(seg['end'])}]"
        )
        p = doc.add_paragraph()
        run = p.add_run(ts + " ")
        run.bold = True
        p.add_run(seg["text"])
    doc.save(path)
    return path


def export_pdf(result: dict, out_dir: str, base_name: str) -> str:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    _ensure_dir(out_dir)
    path = os.path.join(out_dir, f"{base_name}.pdf")
    doc = SimpleDocTemplate(
        path,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Transcription", styles["Title"]),
        Paragraph(
            f"Language: {html_escape(result['language'])} "
            f"(confidence {result['language_probability']:.2f})",
            styles["Normal"],
        ),
        Paragraph(
            f"Duration: {result['duration']:.1f} seconds",
            styles["Normal"],
        ),
        Spacer(1, 0.5 * cm),
    ]
    for seg in result["segments"]:
        ts = (
            f"[{format_timestamp(seg['start'])} - "
            f"{format_timestamp(seg['end'])}]"
        )
        text = html_escape(seg["text"])
        story.append(Paragraph(f"<b>{ts}</b> {text}", styles["Normal"]))
        story.append(Spacer(1, 0.15 * cm))
    doc.build(story)
    return path


def export_all(result: dict, out_dir: str, base_name: str) -> dict:
    return {
        "txt": export_txt(result, out_dir, base_name),
        "srt": export_srt(result, out_dir, base_name),
        "vtt": export_vtt(result, out_dir, base_name),
        "docx": export_docx(result, out_dir, base_name),
        "pdf": export_pdf(result, out_dir, base_name),
    }
