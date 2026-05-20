"""Speech-to-Text Converter — Gradio web app.

Run:  python app.py
"""
import os
import time
import traceback

import gradio as gr

from exporters import export_all
from transcriber import transcribe_audio
from utils import (
    MAX_DURATION_SECONDS,
    MAX_FILE_SIZE_MB,
    ffmpeg_available,
    format_timestamp,
    safe_filename,
    session_stamp,
    validate_file,
)

TRANSCRIPTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "transcripts")
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
FAVICON_PATH = os.path.join(ASSETS_DIR, "favicon.svg")
os.makedirs(TRANSCRIPTS_DIR, exist_ok=True)

SITE_NAME = "Speech to Text"
SITE_TAGLINE = "Turn voice into text in 99 languages"

# All 99 Whisper-supported languages, plus auto-detect.
# Using (label, value) tuples — the dropdown returns the language CODE directly.
LANGUAGE_CHOICES = [
    ("🌐 Auto-detect", "auto"),
    ("Afrikaans", "af"),
    ("Albanian", "sq"),
    ("Amharic", "am"),
    ("Arabic", "ar"),
    ("Armenian", "hy"),
    ("Assamese", "as"),
    ("Azerbaijani", "az"),
    ("Bashkir", "ba"),
    ("Basque", "eu"),
    ("Belarusian", "be"),
    ("Bengali", "bn"),
    ("Bosnian", "bs"),
    ("Breton", "br"),
    ("Bulgarian", "bg"),
    ("Burmese", "my"),
    ("Cantonese", "yue"),
    ("Catalan", "ca"),
    ("Chinese", "zh"),
    ("Croatian", "hr"),
    ("Czech", "cs"),
    ("Danish", "da"),
    ("Dutch", "nl"),
    ("English", "en"),
    ("Estonian", "et"),
    ("Faroese", "fo"),
    ("Filipino (Tagalog)", "tl"),
    ("Finnish", "fi"),
    ("French", "fr"),
    ("Galician", "gl"),
    ("Georgian", "ka"),
    ("German", "de"),
    ("Greek", "el"),
    ("Gujarati", "gu"),
    ("Haitian Creole", "ht"),
    ("Hausa", "ha"),
    ("Hawaiian", "haw"),
    ("Hebrew", "he"),
    ("Hindi", "hi"),
    ("Hungarian", "hu"),
    ("Icelandic", "is"),
    ("Indonesian", "id"),
    ("Italian", "it"),
    ("Japanese", "ja"),
    ("Javanese", "jw"),
    ("Kannada", "kn"),
    ("Kazakh", "kk"),
    ("Khmer", "km"),
    ("Korean", "ko"),
    ("Lao", "lo"),
    ("Latin", "la"),
    ("Latvian", "lv"),
    ("Lingala", "ln"),
    ("Lithuanian", "lt"),
    ("Luxembourgish", "lb"),
    ("Macedonian", "mk"),
    ("Malagasy", "mg"),
    ("Malay", "ms"),
    ("Malayalam", "ml"),
    ("Maltese", "mt"),
    ("Maori", "mi"),
    ("Marathi", "mr"),
    ("Mongolian", "mn"),
    ("Nepali", "ne"),
    ("Norwegian", "no"),
    ("Nynorsk", "nn"),
    ("Occitan", "oc"),
    ("Pashto", "ps"),
    ("Persian", "fa"),
    ("Polish", "pl"),
    ("Portuguese", "pt"),
    ("Punjabi", "pa"),
    ("Romanian", "ro"),
    ("Russian", "ru"),
    ("Sanskrit", "sa"),
    ("Serbian", "sr"),
    ("Shona", "sn"),
    ("Sindhi", "sd"),
    ("Sinhala", "si"),
    ("Slovak", "sk"),
    ("Slovenian", "sl"),
    ("Somali", "so"),
    ("Spanish", "es"),
    ("Sundanese", "su"),
    ("Swahili", "sw"),
    ("Swedish", "sv"),
    ("Tagalog", "tl"),
    ("Tajik", "tg"),
    ("Tamil", "ta"),
    ("Tatar", "tt"),
    ("Telugu", "te"),
    ("Thai", "th"),
    ("Tibetan", "bo"),
    ("Turkish", "tr"),
    ("Turkmen", "tk"),
    ("Ukrainian", "uk"),
    ("Urdu", "ur"),
    ("Uzbek", "uz"),
    ("Vietnamese", "vi"),
    ("Welsh", "cy"),
    ("Yiddish", "yi"),
    ("Yoruba", "yo"),
]


def _format_segments_md(segments):
    if not segments:
        return "_No segments._"
    lines = []
    for seg in segments:
        ts = (
            f"`{format_timestamp(seg['start'])} → "
            f"{format_timestamp(seg['end'])}`"
        )
        lines.append(f"- {ts}  {seg['text']}")
    return "\n".join(lines)


def _format_history(history):
    if not history:
        return "_No transcriptions yet in this session._"
    lines = []
    for i, item in enumerate(history, 1):
        preview = item["full_text"][:120].replace("\n", " ")
        if len(item["full_text"]) > 120:
            preview += "…"
        lines.append(
            f"**{i}. {item['source']}** — {item['language']} "
            f"({item['duration']:.1f}s)\n\n{preview}\n"
        )
    return "\n---\n".join(lines)


def run_transcription(audio_path, model_size, language_code, translate, history):
    """Main handler, used by both Upload and Microphone tabs."""
    if not audio_path:
        return (
            "Please provide an audio file or recording.",
            "",
            "",
            None, None, None, None, None,
            history,
            _format_history(history),
        )

    ok, msg = validate_file(audio_path)
    if not ok:
        return (
            f"Validation error: {msg}",
            "",
            "",
            None, None, None, None, None,
            history,
            _format_history(history),
        )

    # "auto" sentinel -> let Whisper detect the language.
    language = None if (not language_code or language_code == "auto") else language_code
    task = "translate" if translate else "transcribe"

    try:
        start = time.time()
        result = transcribe_audio(
            audio_path,
            model_size=model_size,
            language=language,
            task=task,
        )
        elapsed = time.time() - start
    except Exception as e:
        traceback.print_exc()
        return (
            f"Transcription failed: {e}",
            "",
            "",
            None, None, None, None, None,
            history,
            _format_history(history),
        )

    base = f"{safe_filename(os.path.splitext(os.path.basename(audio_path))[0])}_{session_stamp()}"
    try:
        files = export_all(result, TRANSCRIPTS_DIR, base)
    except Exception as e:
        traceback.print_exc()
        return (
            f"Export failed: {e}",
            result["full_text"],
            _format_segments_md(result["segments"]),
            None, None, None, None, None,
            history,
            _format_history(history),
        )

    status = (
        f"Done in {elapsed:.1f}s · Detected language: "
        f"**{result['language']}** "
        f"(confidence {result['language_probability']:.2f}) · "
        f"Duration: {result['duration']:.1f}s · "
        f"Saved to `transcripts/`"
    )

    history = (history or []) + [
        {
            "source": os.path.basename(audio_path),
            "language": result["language"],
            "duration": result["duration"],
            "full_text": result["full_text"],
        }
    ]

    return (
        status,
        result["full_text"],
        _format_segments_md(result["segments"]),
        files["txt"], files["srt"], files["vtt"], files["docx"], files["pdf"],
        history,
        _format_history(history),
    )


CUSTOM_CSS = """
/* ==== Speech to Text — Sky × Magenta Website Theme ==== */
:root {
  --sky: #38bdf8;
  --sky-deep: #0ea5e9;
  --magenta: #d946ef;
  --magenta-deep: #c026d3;
  --ink: #0f172a;
  --ink-soft: #334155;
}

/* Remove Gradio chrome to feel like a real site */
footer { display: none !important; }

/* Page background gradient */
.gradio-container,
body, html {
  background: linear-gradient(135deg, #e0f2fe 0%, #fae8ff 55%, #fce7f3 100%) !important;
  background-attachment: fixed !important;
  font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif !important;
  color: var(--ink) !important;
}

/* Decorative blurred orbs */
body::before, body::after {
  content: ""; position: fixed; border-radius: 50%;
  filter: blur(80px); opacity: 0.45; z-index: 0; pointer-events: none;
}
body::before {
  width: 420px; height: 420px;
  background: radial-gradient(circle, var(--sky) 0%, transparent 70%);
  top: -120px; left: -120px;
}
body::after {
  width: 480px; height: 480px;
  background: radial-gradient(circle, var(--magenta) 0%, transparent 70%);
  bottom: -160px; right: -160px;
}

/* === Navbar === */
.site-navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 8px 18px;
  border-bottom: 1px solid rgba(217, 70, 239, 0.15);
  margin-bottom: 22px;
}
.site-brand {
  display: flex; align-items: center; gap: 12px;
  text-decoration: none;
}
.site-brand .logo-mark {
  width: 44px; height: 44px;
  border-radius: 12px;
  background: linear-gradient(135deg, var(--sky-deep), var(--magenta-deep));
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 10px 24px -10px rgba(192, 38, 211, 0.65);
}
.site-brand .logo-mark svg { width: 28px; height: 28px; }
.site-brand .brand-text {
  display: flex; flex-direction: column; line-height: 1.1;
}
.site-brand .brand-name {
  font-size: 1.28rem; font-weight: 800; letter-spacing: -0.01em;
  background: linear-gradient(90deg, var(--sky-deep), var(--magenta-deep));
  -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent;
}
.site-brand .brand-sub {
  font-size: 0.78rem; color: var(--ink-soft); font-weight: 500;
}
.site-nav-links {
  display: flex; gap: 22px; align-items: center;
}
.site-nav-links a {
  color: var(--ink-soft); text-decoration: none;
  font-size: 0.92rem; font-weight: 600;
  transition: color 0.2s ease;
}
.site-nav-links a:hover { color: var(--magenta-deep); }
.site-nav-links .nav-cta {
  padding: 8px 16px; border-radius: 999px;
  background: linear-gradient(90deg, var(--sky-deep), var(--magenta-deep));
  color: white !important;
  box-shadow: 0 8px 18px -8px rgba(192, 38, 211, 0.6);
}

/* === Hero === */
.hero-section {
  text-align: center;
  padding: 32px 20px 28px;
  margin-bottom: 24px;
}
.hero-section .eyebrow {
  display: inline-block;
  padding: 6px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(217, 70, 239, 0.25);
  color: var(--magenta-deep);
  font-size: 0.78rem; font-weight: 700;
  letter-spacing: 0.08em; text-transform: uppercase;
  margin-bottom: 16px;
}
.hero-section h1 {
  font-size: 3rem !important;
  font-weight: 800 !important;
  margin: 0 0 12px 0 !important;
  background: linear-gradient(90deg, var(--sky-deep) 0%, var(--magenta-deep) 100%);
  -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent;
  letter-spacing: -0.025em;
  line-height: 1.1;
}
.hero-section p.lead {
  color: var(--ink-soft);
  font-size: 1.1rem;
  max-width: 640px;
  margin: 0 auto 18px;
  line-height: 1.6;
}
.hero-section .badges {
  display: flex; justify-content: center; gap: 10px; flex-wrap: wrap;
}
.hero-section .badge {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.75);
  border: 1px solid rgba(56, 189, 248, 0.3);
  color: var(--ink); font-size: 0.82rem; font-weight: 600;
}

/* Section titles */
.section-title {
  font-size: 1.15rem;
  font-weight: 700;
  margin: 14px 0 8px;
  background: linear-gradient(90deg, var(--sky-deep), var(--magenta-deep));
  -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent;
}

/* === How it works === */
.howto {
  margin: 32px 0 8px;
}
.howto h2 {
  text-align: center;
  font-size: 1.6rem; font-weight: 800;
  margin: 0 0 22px 0;
  background: linear-gradient(90deg, var(--sky-deep), var(--magenta-deep));
  -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent;
}
.howto-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}
@media (max-width: 720px) {
  .howto-grid { grid-template-columns: 1fr; }
  .hero-section h1 { font-size: 2.1rem !important; }
  .site-nav-links { display: none; }
}
.howto-card {
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(217, 70, 239, 0.18);
  border-radius: 18px;
  padding: 22px 20px;
  transition: transform 0.25s ease, box-shadow 0.25s ease;
}
.howto-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 18px 40px -18px rgba(217, 70, 239, 0.4);
}
.howto-card .step-num {
  display: inline-flex; align-items: center; justify-content: center;
  width: 36px; height: 36px;
  border-radius: 12px;
  background: linear-gradient(135deg, var(--sky-deep), var(--magenta-deep));
  color: white; font-weight: 800; font-size: 0.95rem;
  margin-bottom: 10px;
  box-shadow: 0 8px 18px -8px rgba(192, 38, 211, 0.55);
}
.howto-card h3 {
  font-size: 1.05rem; font-weight: 700; margin: 0 0 6px;
  color: var(--ink);
}
.howto-card p {
  margin: 0; color: var(--ink-soft); font-size: 0.92rem; line-height: 1.5;
}

/* === Footer === */
.site-footer {
  margin-top: 44px;
  padding: 24px 8px;
  border-top: 1px solid rgba(217, 70, 239, 0.15);
  display: flex; justify-content: space-between; align-items: center;
  flex-wrap: wrap; gap: 12px;
}
.site-footer .footer-brand {
  font-weight: 700;
  background: linear-gradient(90deg, var(--sky-deep), var(--magenta-deep));
  -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent;
}
.site-footer .footer-meta {
  color: var(--ink-soft); font-size: 0.85rem;
}
.site-footer a { color: var(--magenta-deep); text-decoration: none; font-weight: 600; }
.site-footer a:hover { text-decoration: underline; }

/* Primary buttons — gradient with glow */
button.primary, .gr-button-primary {
  background: linear-gradient(90deg, var(--sky-deep) 0%, var(--magenta-deep) 100%) !important;
  border: none !important;
  color: white !important;
  font-weight: 700 !important;
  letter-spacing: 0.02em;
  border-radius: 14px !important;
  transition: transform 0.18s ease, filter 0.18s ease !important;
  box-shadow: 0 12px 28px -12px rgba(14, 165, 233, 0.7),
              0 12px 28px -12px rgba(192, 38, 211, 0.6) !important;
}
button.primary:hover, .gr-button-primary:hover {
  transform: translateY(-2px) !important;
  filter: brightness(1.08) !important;
}

/* Scrollbars */
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb {
  background: linear-gradient(180deg, var(--sky), var(--magenta));
  border-radius: 999px;
}
::-webkit-scrollbar-track { background: transparent; }
"""


LOGO_SVG_INLINE = """
<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <rect x="26" y="14" width="12" height="22" rx="6" fill="white"/>
  <path d="M20 30 a12 12 0 0 0 24 0" fill="none" stroke="white" stroke-width="2.6" stroke-linecap="round"/>
  <line x1="32" y1="42" x2="32" y2="50" stroke="white" stroke-width="2.6" stroke-linecap="round"/>
  <line x1="26" y1="50" x2="38" y2="50" stroke="white" stroke-width="2.6" stroke-linecap="round"/>
</svg>
"""


def _navbar_html() -> str:
    return f"""
    <nav class="site-navbar">
      <a href="#top" class="site-brand">
        <span class="logo-mark">{LOGO_SVG_INLINE}</span>
        <span class="brand-text">
          <span class="brand-name">{SITE_NAME}</span>
          <span class="brand-sub">{SITE_TAGLINE}</span>
        </span>
      </a>
      <div class="site-nav-links">
        <a href="#app">App</a>
        <a href="#how">How it works</a>
        <a href="#about">About</a>
        <a href="#app" class="nav-cta">Try Now</a>
      </div>
    </nav>
    """


def _hero_html() -> str:
    return """
    <section class="hero-section" id="top">
      <span class="eyebrow">AI Speech Recognition</span>
      <h1>Speak. Convert. Done.</h1>
      <p class="lead">
        A free, private, offline-first speech-to-text engine. Drop in audio
        or video, or record from your microphone — get clean transcripts in
        seconds, in 99 languages.
      </p>
      <div class="badges">
        <span class="badge">🔒 100% Offline</span>
        <span class="badge">🌍 99 Languages</span>
        <span class="badge">⚡ Faster-Whisper</span>
        <span class="badge">📥 5 Export Formats</span>
      </div>
    </section>
    """


def _howto_html() -> str:
    return """
    <section class="howto" id="how">
      <h2>How it works</h2>
      <div class="howto-grid">
        <div class="howto-card">
          <div class="step-num">1</div>
          <h3>Upload or Record</h3>
          <p>Drop in any audio or video file, or click the microphone tab to record live from your browser.</p>
        </div>
        <div class="howto-card">
          <div class="step-num">2</div>
          <h3>Pick your language</h3>
          <p>Auto-detect handles 99 languages. Override manually if you want, and toggle translate-to-English.</p>
        </div>
        <div class="howto-card">
          <div class="step-num">3</div>
          <h3>Download & share</h3>
          <p>Export as TXT, SRT, VTT, DOCX, or PDF. Everything is auto-saved locally on your machine.</p>
        </div>
      </div>
    </section>
    """


def _footer_html() -> str:
    return f"""
    <footer class="site-footer" id="about">
      <div class="footer-brand">{SITE_NAME}</div>
      <div class="footer-meta">
        Built with <a href="https://gradio.app" target="_blank" rel="noopener">Gradio</a> ·
        Powered by <a href="https://github.com/SYSTRAN/faster-whisper" target="_blank" rel="noopener">Faster-Whisper</a> ·
        Runs locally · No data leaves your device
      </div>
    </footer>
    """


def build_ui():
    with gr.Blocks(title=f"{SITE_NAME} — {SITE_TAGLINE}") as demo:
        gr.HTML(_navbar_html())
        gr.HTML(_hero_html())

        if not ffmpeg_available():
            gr.Markdown(
                "⚠️ **ffmpeg not found on PATH.** Some formats may fail. "
                "See the README for install instructions."
            )

        gr.HTML('<div id="app"></div>')
        history_state = gr.State([])

        with gr.Row():
            with gr.Column(scale=2):
                with gr.Tabs():
                    with gr.Tab("📁 Upload File"):
                        upload_input = gr.Audio(
                            label="Audio / Video file",
                            sources=["upload"],
                            type="filepath",
                        )
                        gr.Markdown(
                            f"Supported: any format ffmpeg reads. "
                            f"Max **{MAX_FILE_SIZE_MB} MB / "
                            f"{MAX_DURATION_SECONDS // 60} min**."
                        )
                        upload_btn = gr.Button(
                            "✨ Transcribe", variant="primary", size="lg"
                        )

                    with gr.Tab("🎤 Microphone"):
                        mic_input = gr.Audio(
                            label="Record from microphone",
                            sources=["microphone"],
                            type="filepath",
                        )
                        mic_btn = gr.Button(
                            "✨ Transcribe", variant="primary", size="lg"
                        )

            with gr.Column(scale=1):
                gr.HTML('<div class="section-title">⚙️ Settings</div>')
                model_size = gr.Dropdown(
                    choices=["tiny", "base", "small", "medium"],
                    value="base",
                    label="Model size",
                    info="base = fast & good. small/medium = more accurate but slower.",
                    allow_custom_value=False,
                    interactive=True,
                )
                language_label = gr.Dropdown(
                    choices=LANGUAGE_CHOICES,
                    value="auto",
                    label="Language",
                    info="Auto-detect handles all 99 supported languages.",
                    allow_custom_value=False,
                    interactive=True,
                    filterable=True,
                )
                translate = gr.Checkbox(
                    value=False,
                    label="Translate to English",
                    info="If on, output is translated regardless of input language.",
                )

        status = gr.Markdown("✨ _Ready when you are._")

        with gr.Tabs():
            with gr.Tab("📄 Transcript"):
                transcript_text = gr.Textbox(
                    label="Full transcript (select all and copy)",
                    lines=14,
                    interactive=True,
                )
            with gr.Tab("⏱ Timestamped"):
                timestamped_md = gr.Markdown("")
            with gr.Tab("🕘 Session history"):
                history_md = gr.Markdown(
                    "_No transcriptions yet in this session._"
                )

        gr.HTML('<div class="section-title">⬇️ Downloads</div>')
        with gr.Row():
            txt_file = gr.File(label="TXT")
            srt_file = gr.File(label="SRT")
            vtt_file = gr.File(label="VTT")
            docx_file = gr.File(label="DOCX")
            pdf_file = gr.File(label="PDF")

        outputs = [
            status,
            transcript_text,
            timestamped_md,
            txt_file, srt_file, vtt_file, docx_file, pdf_file,
            history_state,
            history_md,
        ]

        upload_btn.click(
            run_transcription,
            inputs=[upload_input, model_size, language_label, translate, history_state],
            outputs=outputs,
        )
        mic_btn.click(
            run_transcription,
            inputs=[mic_input, model_size, language_label, translate, history_state],
            outputs=outputs,
        )

        gr.HTML(_howto_html())
        gr.HTML(_footer_html())

    return demo


if __name__ == "__main__":
    app = build_ui()
    theme = gr.themes.Soft(
        primary_hue="sky",
        secondary_hue="fuchsia",
        neutral_hue="slate",
        font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"],
    )
    launch_kwargs = dict(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", 7860)),
        show_error=True,
        inbrowser=True,
        theme=theme,
        css=CUSTOM_CSS,
    )
    if os.path.exists(FAVICON_PATH):
        launch_kwargs["favicon_path"] = FAVICON_PATH
    app.queue().launch(**launch_kwargs)
