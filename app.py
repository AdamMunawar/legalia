"""Antarmuka Streamlit LEGALIA dengan desain duotone (cream #FAF9F6 & biru tua #1B4965)."""

import html
from io import BytesIO
import json
from pathlib import Path
import time
import uuid

import streamlit as st
import streamlit.components.v1 as components
from langchain_core.messages import AIMessage, HumanMessage
from markdown_it import MarkdownIt

from src.config import (
    get_gemini_api_key,
    get_llm_model,
    get_retriever_top_k,
)
from src.document_utils import (
    build_docx_bytes,
    extract_document_pages,
    has_docx_export,
    make_chunks,
)
from src.prompts import MODES
from src.rag import (
    LexicalIndex,
    extract_answer_text,
    generate_response,
    get_active_backend,
    get_bundle_signature,
    get_corpus_signatures,
    get_llm,
    load_bundle_chunks,
    load_corpus_chunks,
    load_corpus_manifest,
    summarize_conversation_turns,
)

CREAM = "#FAF9F6"
NAVY = "#1B4965"
_MD_PARSER = MarkdownIt("commonmark", {"html": False, "breaks": True})
RATE_LIMIT_COOLDOWN_SEC = 4
RATE_LIMIT_WINDOW_SEC = 600
RATE_LIMIT_MAX_REQUESTS = 20
HISTORY_WINDOW_MESSAGES = 10

STARTER_PROMPTS = [
    (
        "Pembayaran belum lunas",
        "Pelanggan melewati jatuh tempo. Bukti apa yang perlu saya siapkan?",
        "Pelanggan sudah lewat jatuh tempo dan belum melunasi invoice. Bukti apa yang perlu saya siapkan sebelum mengirim somasi?",
    ),
    (
        "Tinjau kontrak vendor",
        "Periksa risiko klausul pada draf kontrak vendor yang saya lampirkan.",
        "Tolong tinjau risiko klausul utama dalam kontrak vendor yang saya lampirkan.",
    ),
    (
        "Perizinan & merek dagang",
        "Apa yang perlu diperiksa sebelum mengurus NIB dan merek dagang?",
        "Apa saja yang perlu diperiksa sebelum mengurus NIB dan pendaftaran merek dagang?",
    ),
    (
        "Susun draf somasi",
        "Bantu siapkan kerangka somasi dengan placeholder data yang kosong.",
        "Buatkan kerangka draf somasi pertama dengan placeholder untuk data yang belum ada.",
    ),
]

# Bootstrap Icons: pencil-square (regular), warna cream #FAF9F6
PENCIL_SQUARE_DATA_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='15' height='15' "
    "fill='%23FAF9F6' viewBox='0 0 16 16'%3E"
    "%3Cpath d='M15.502 1.94a.5.5 0 0 1 0 .706L14.459 3.69l-2-2L13.502.646a.5.5 0 0 1 .707 0l1.293 1.293z"
    "m-1.75 2.456-2-2L4.939 9.21a.5.5 0 0 0-.121.196l-.805 2.414a.25.25 0 0 0 .316.316l2.414-.805"
    "a.5.5 0 0 0 .196-.12l6.813-6.814z'/%3E"
    "%3Cpath fill-rule='evenodd' d='M1 13.5A1.5 1.5 0 0 0 2.5 15h11a1.5 1.5 0 0 0 1.5-1.5v-6"
    "a.5.5 0 0 0-1 0v6a.5.5 0 0 1-.5.5h-11a.5.5 0 0 1-.5-.5v-11a.5.5 0 0 1 .5-.5H9a.5.5 0 0 0 0-1H2.5"
    "A1.5 1.5 0 0 0 1 2.5z'/%3E%3C/svg%3E"
)

# Arrow-up icon untuk tombol kirim, warna cream #FAF9F6
ARROW_UP_DATA_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='15' height='15' "
    "fill='none' stroke='%23FAF9F6' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' "
    "viewBox='0 0 16 16'%3E"
    "%3Cpath d='M8 13V3M3.5 7.5L8 3l4.5 4.5'/%3E%3C/svg%3E"
)

# List (hamburger) & X close icons untuk navbar/drawer mobile, warna biru tua #1B4965
LIST_ICON_DATA_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' "
    "fill='%231B4965' viewBox='0 0 256 256'%3E"
    "%3Cpath d='M224,128a8,8,0,0,1-8,8H40a8,8,0,0,1,0-16H216A8,8,0,0,1,224,128ZM40,72H216a8,8,0,0,0,0-16H40a8,8,0,0,0,0,16ZM216,184H40a8,8,0,0,0,0,16H216a8,8,0,0,0,0-16Z'/%3E%3C/svg%3E"
)

CLOSE_X_DATA_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' "
    "fill='%231B4965' viewBox='0 0 256 256'%3E"
    "%3Cpath d='M205.66,194.34a8,8,0,0,1-11.32,11.32L128,139.31,61.66,205.66a8,8,0,0,1-11.32-11.32L116.69,128,50.34,61.66A8,8,0,0,1,61.66,50.34L128,116.69l66.34-66.35a8,8,0,0,1,11.32,11.32L139.31,128Z'/%3E%3C/svg%3E"
)


def inject_styles() -> None:
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=Inter:wght@400;600;700&display=swap');

        :root {{
            --cream: {CREAM};
            --navy: {NAVY};
        }}

        @keyframes legaliaFadeUp {{
            from {{
                opacity: 0;
                transform: translateY(6px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        @keyframes legaliaFadeIn {{
            from {{ opacity: 0; }}
            to {{ opacity: 1; }}
        }}

        @keyframes legaliaDotPulse {{
            0%, 80%, 100% {{
                opacity: 0.25;
                transform: scale(0.85);
            }}
            40% {{
                opacity: 1;
                transform: scale(1);
            }}
        }}

        @keyframes legaliaSpin {{
            to {{ transform: rotate(360deg); }}
        }}

        [data-testid="stStatusWidget"] {{
            display: none !important;
        }}

        /* Jangan redupkan riwayat chat & sidebar yang sedang aktif saat rerun */
        [data-stale="true"] {{
            opacity: 1 !important;
        }}

        /* Hapus elemen New Chat lama HANYA saat sudah masuk Active Chat (.legalia-topbar--bordered),
           dan hapus composer lama HANYA saat sedang generate (.legalia-loading) */
        [data-testid="stMainBlockContainer"]:has(.legalia-topbar--bordered) [data-stale="true"]:has(.legalia-welcome),
        [data-testid="stMainBlockContainer"]:has(.legalia-topbar--bordered) [data-stale="true"]:has(div[class*="st-key-starter_grid"]),
        [data-testid="stMainBlockContainer"]:has(.legalia-topbar--bordered) [data-stale="true"]:has(div[class*="st-key-composer_shell"]),
        [data-testid="stMainBlockContainer"]:has(.legalia-topbar--bordered) [data-stale="true"]:has([data-testid="stTextArea"]),
        [data-testid="stMainBlockContainer"]:has(.legalia-topbar--bordered) [data-stale="true"]:has([data-testid="stFileUploader"]),
        [data-testid="stMainBlockContainer"]:has(.legalia-loading) [data-stale="true"]:has(div[class*="st-key-composer_shell"]),
        [data-testid="stMainBlockContainer"]:has(.legalia-loading) [data-stale="true"]:has([data-testid="stTextArea"]),
        [data-testid="stMainBlockContainer"]:has(.legalia-loading) [data-stale="true"]:has([data-testid="stFileUploader"]) {{
            display: none !important;
        }}

        /* Full-page plain loader: bg cream polos + spinner berputar di tengah layar */
        .legalia-page-loader {{
            position: fixed !important;
            inset: 0 !important;
            background-color: var(--cream) !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            z-index: 9999 !important;
            animation: legaliaFadeIn 150ms ease 120ms both !important;
        }}

        .legalia-spinner {{
            width: 34px !important;
            height: 34px !important;
            border: 3px solid rgba(27, 73, 101, 0.2) !important;
            border-top-color: var(--navy) !important;
            border-radius: 50% !important;
            animation: legaliaSpin 0.75s linear infinite !important;
        }}

        button,
        button p,
        button strong,
        button::after,
        .legalia-source-chip {{
            transition: background-color 180ms ease, color 180ms ease, border-color 180ms ease, opacity 180ms ease, transform 180ms ease !important;
        }}

        html, body, .stApp, [data-testid="stAppViewContainer"],
        [data-testid="stMain"], [data-testid="stMainBlockContainer"] {{
            background-color: var(--cream) !important;
            color: var(--navy) !important;
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
        }}

        /* Sembunyikan chrome bawaan Streamlit */
        [data-testid="stHeader"],
        [data-testid="stToolbar"],
        [data-testid="stDecoration"] {{
            display: none !important;
        }}

        /* Desktop: sidebar permanen selalu terbuka (abaikan state collapse dari mobile) */
        @media (min-width: 769px) {{
            [data-testid="stSidebar"] {{
                transform: none !important;
                margin-left: 0 !important;
                visibility: visible !important;
                display: flex !important;
                position: relative !important;
            }}
            [data-testid="stSidebarHeader"],
            [data-testid="stSidebarCollapseButton"],
            [data-testid="collapsedControl"],
            [data-testid="stSidebarCollapsedControl"] {{
                display: none !important;
                height: 0 !important;
                min-height: 0 !important;
                padding: 0 !important;
                margin: 0 !important;
            }}
        }}

        .block-container,
        [data-testid="stMainBlockContainer"] {{
            max-width: 824px !important; /* 760px content + 32px L/R padding */
            padding: 24px 32px 24px 32px !important;
            margin: 0 auto !important;
        }}

        /* Saat Active Chat (ada topbar 64px), rapatkan jarak bubble pertama ke navbar */
        .legalia-has-topbar + div,
        [data-testid="stMainBlockContainer"]:has(.legalia-topbar--bordered) {{
            padding: 68px 32px 28px 32px !important;
        }}

        [data-testid="stElementContainer"]:has(#legalia-mobile-menu-btn),
        [data-testid="stElementContainer"]:has(.legalia-topbar) {{
            height: 0 !important;
            min-height: 0 !important;
            margin: 0 0 -16px 0 !important;
            padding: 0 !important;
            overflow: visible !important;
        }}

        /* Saat New Chat (tanpa navbar), pusatkan vertikal dalam 100dvh tanpa terpotong */
        [data-testid="stMainBlockContainer"]:has(.legalia-welcome) {{
            min-height: 100dvh !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            padding: 20px 32px 20px 32px !important;
            box-sizing: border-box !important;
        }}

        [data-testid="stMainBlockContainer"]:has(.legalia-welcome) > div {{
            width: 100% !important;
        }}

        /* Sembunyikan gap container dari iframe JS helper (0px) */
        [data-testid="stElementContainer"]:has(iframe[height="0"]) {{
            display: none !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }}

        /* === SIDEBAR (272px, pad=20,16,20,16, gap=16, sw=1) === */
        [data-testid="stSidebar"] {{
            background-color: var(--cream) !important;
            border-right: 1px solid var(--navy) !important;
            width: 272px !important;
            min-width: 272px !important;
            max-width: 272px !important;
        }}

        [data-testid="stSidebar"] > div:first-child {{
            padding: 20px 16px 20px 16px !important;
            margin: 0 !important;
            box-sizing: border-box !important;
        }}

        [data-testid="stSidebarContent"],
        [data-testid="stSidebarUserContent"] {{
            display: block !important;
            padding: 0 !important;
            margin: 0 !important;
        }}

        [data-testid="stSidebarUserContent"] > div:first-child {{
            padding-top: 0 !important;
            margin-top: 0 !important;
        }}

        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
            display: flex !important;
            flex-direction: column !important;
            justify-content: flex-start !important;
            align-items: stretch !important;
            gap: 4px !important;
        }}

        [data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.legalia-sb-brand),
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"]:has(.legalia-sb-brand) {{
            margin: 0 0 12px 0 !important;
            padding: 0 !important;
        }}

        .legalia-sb-brand {{
            font-family: "DM Serif Display", Georgia, serif !important;
            font-size: 21px !important;
            line-height: 25px !important;
            height: 25px !important;
            display: flex !important;
            align-items: center !important;
            letter-spacing: 1.2px !important;
            color: var(--navy) !important;
            margin: 0 !important;
            padding: 0 0 0 12px !important;
            white-space: nowrap !important;
        }}

        /* Tombol panjang Percakapan baru dengan ikon pensil-kertas (Solid Biru, rata kiri) */
        div[class*="st-key-new_chat_btn"] {{
            margin: 0 0 10px 0 !important;
            padding: 0 !important;
        }}

        div[class*="st-key-new_chat_btn"] button {{
            width: 100% !important;
            height: 36px !important;
            min-height: 36px !important;
            padding: 8px 12px !important;
            border-radius: 8px !important;
            background-color: var(--navy) !important;
            border: 1px solid var(--navy) !important;
            color: var(--cream) !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
            text-align: left !important;
            gap: 8px !important;
            box-shadow: none !important;
        }}

        div[class*="st-key-new_chat_btn"] button > div {{
            display: inline-flex !important;
            justify-content: flex-start !important;
            text-align: left !important;
            padding: 0 !important;
            margin: 0 !important;
        }}

        div[class*="st-key-new_chat_btn"] button::before {{
            content: "" !important;
            width: 15px !important;
            height: 15px !important;
            flex: 0 0 15px !important;
            background-image: url("{PENCIL_SQUARE_DATA_URI}") !important;
            background-repeat: no-repeat !important;
            background-position: center !important;
            background-size: 15px 15px !important;
            display: inline-block !important;
        }}

        div[class*="st-key-new_chat_btn"] button p {{
            color: var(--cream) !important;
            font-size: 13px !important;
            font-weight: 600 !important;
            line-height: 18px !important;
            margin: 0 !important;
        }}

        div[class*="st-key-new_chat_btn"] button:hover,
        div[class*="st-key-new_chat_btn"] button:focus {{
            background-color: var(--navy) !important;
            border-color: var(--navy) !important;
            opacity: 0.9 !important;
            box-shadow: none !important;
            outline: none !important;
        }}

        /* Label Terbaru Row: h=28, pad=4,12,4,12, jarak 4px ke item pertama (sama persis FigCraft) */
        [data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.legalia-sb-section),
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"]:has(.legalia-sb-section) {{
            margin: 0 !important;
            padding: 0 !important;
        }}

        .legalia-sb-section {{
            font-family: "Inter", sans-serif !important;
            font-size: 13px !important;
            font-weight: 700 !important;
            line-height: 20px !important;
            height: 28px !important;
            color: var(--navy) !important;
            padding: 4px 12px 4px 12px !important;
            margin: 0 !important;
            box-sizing: border-box !important;
        }}

        .legalia-sb-empty {{
            padding: 8px 12px !important;
            font-size: 13px !important;
            line-height: 20px !important;
            color: var(--navy) !important;
            opacity: 0.72 !important;
        }}

        div[class*="st-key-conv_active_"] button,
        div[class*="st-key-conv_item_"] button {{
            width: 100% !important;
            height: 36px !important;
            min-height: 36px !important;
            padding: 8px 12px !important;
            border-radius: 8px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
            text-align: left !important;
            box-shadow: none !important;
            overflow: hidden !important;
        }}

        div[class*="st-key-conv_active_"] button > div,
        div[class*="st-key-conv_item_"] button > div {{
            width: 100% !important;
            min-width: 0 !important;
            display: flex !important;
            justify-content: flex-start !important;
            text-align: left !important;
            padding: 0 !important;
            margin: 0 !important;
        }}

        div[class*="st-key-conv_active_"] button {{
            background-color: var(--navy) !important;
            color: var(--cream) !important;
            border: 1px solid var(--navy) !important;
        }}

        div[class*="st-key-conv_active_"] button p {{
            width: 100% !important;
            min-width: 0 !important;
            color: var(--cream) !important;
            font-size: 13px !important;
            font-weight: 600 !important;
            line-height: 18px !important;
            text-align: left !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            margin: 0 !important;
        }}

        div[class*="st-key-conv_item_"] button {{
            background-color: transparent !important;
            color: var(--navy) !important;
            border: 1px solid transparent !important;
        }}

        div[class*="st-key-conv_item_"] button:hover {{
            border: 1px solid var(--navy) !important;
            background-color: transparent !important;
        }}

        div[class*="st-key-conv_item_"] button p {{
            width: 100% !important;
            min-width: 0 !important;
            color: var(--navy) !important;
            font-size: 13px !important;
            font-weight: 400 !important;
            line-height: 18px !important;
            text-align: left !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            margin: 0 !important;
        }}

        /* Sidebar Footer: w=239, pad=14,12,0,12, gap=4, sw=1, pinned bottom (20px) */
        .legalia-sb-footer {{
            position: fixed !important;
            left: 16px !important;
            bottom: 20px !important;
            width: 239px !important;
            background-color: var(--cream) !important;
            border-top: 1px solid var(--navy) !important;
            padding: 14px 12px 0 12px !important;
            font-size: 11px !important;
            line-height: 15px !important;
            color: var(--navy) !important;
            z-index: 100 !important;
            box-sizing: border-box !important;
        }}

        /* === TOP BAR === */
        .legalia-topbar {{
            position: fixed !important;
            top: 0 !important;
            left: 272px !important;
            right: 0 !important;
            height: 64px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            padding: 0 32px !important;
            background-color: var(--cream) !important;
            z-index: 99 !important;
            box-sizing: border-box !important;
            animation: legaliaFadeIn 220ms ease-out !important;
        }}

        .legalia-topbar--bordered {{
            border-bottom: 1px solid var(--navy) !important;
        }}

        .legalia-topbar-title {{
            font-size: 15px !important;
            font-weight: 600 !important;
            color: var(--navy) !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
        }}

        .legalia-topbar-note {{
            font-size: 12px !important;
            font-weight: 400 !important;
            color: var(--navy) !important;
            white-space: nowrap !important;
        }}

        /* === WELCOME / EMPTY STATE (nilai exact FigCraft, tanpa padding atas besar) === */
        .legalia-welcome {{
            text-align: center !important;
            margin: 0 0 24px 0 !important;
            animation: legaliaFadeUp 240ms cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}

        .legalia-eyebrow {{
            font-size: 11px !important;
            font-weight: 700 !important;
            letter-spacing: 1.6px !important;
            text-transform: uppercase !important;
            color: var(--navy) !important;
            margin: 0 0 10px 0 !important;
        }}

        .legalia-wordmark {{
            font-family: "DM Serif Display", Georgia, serif !important;
            font-size: 48px !important;
            line-height: 58px !important;
            letter-spacing: 1.5px !important;
            color: var(--navy) !important;
            margin: 0 0 10px 0 !important;
        }}

        .legalia-subtitle {{
            font-size: 16px !important;
            font-weight: 400 !important;
            line-height: 19px !important;
            color: var(--navy) !important;
            margin: 0 !important;
        }}

        /* === COMPOSER BOX (exact FigCraft: max-width=720, pad=16, gap=16, r=12, sw=1) === */
        div[class*="st-key-composer_shell"] {{
            position: relative !important;
            max-width: 720px !important;
            margin: 0 auto 24px auto !important;
            background-color: var(--cream) !important;
            border: 1px solid var(--navy) !important;
            border-radius: 12px !important;
            padding: 16px 16px 16px 16px !important;
            box-sizing: border-box !important;
        }}

        div[class*="st-key-composer_shell"] [data-testid="stVerticalBlock"] {{
            gap: 16px !important;
        }}

        /* Hilangkan SEMUA border bawaan dari textarea & wrapper di dalam composer_shell */
        div[class*="st-key-composer_shell"] [data-testid="stElementContainer"]:has([data-testid="stTextArea"]),
        div[class*="st-key-composer_shell"] [data-testid="stTextArea"],
        div[class*="st-key-composer_shell"] [data-testid="stTextArea"] > div,
        div[class*="st-key-composer_shell"] [data-baseweb="textarea"],
        div[class*="st-key-composer_shell"] [data-baseweb="base-input"] {{
            width: 100% !important;
            min-width: 100% !important;
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            outline: none !important;
            padding: 0 !important;
            margin: 0 !important;
            min-height: 32px !important;
        }}

        div[class*="st-key-composer_shell"] textarea {{
            width: 100% !important;
            min-width: 100% !important;
            background-color: transparent !important;
            color: var(--navy) !important;
            border: none !important;
            box-shadow: none !important;
            outline: none !important;
            padding: 0 !important;
            margin: 0 !important;
            font-family: "Inter", sans-serif !important;
            font-size: 14px !important;
            line-height: 22px !important;
            resize: none !important;
            height: 24px;
            min-height: 24px !important;
            max-height: 96px !important;
            overflow-y: auto !important;
            box-sizing: border-box !important;
        }}

        div[class*="st-key-composer_shell"] textarea::placeholder {{
            color: var(--navy) !important;
            opacity: 0.72 !important;
            white-space: nowrap !important;
        }}

        /* Hilangkan tulisan bawaan "Press Ctrl+Enter to apply" saat mengetik */
        div[class*="st-key-composer_shell"] [data-testid="InputInstructions"] {{
            display: none !important;
        }}

        /* Toolbar row inside composer: sejajar bawah, tombol kirim tetap di pojok kanan (16px dari border) */
        div[class*="st-key-composer_shell"] > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] {{
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            width: 100% !important;
            align-items: flex-end !important;
            justify-content: space-between !important;
            min-height: 36px !important;
            height: auto !important;
            gap: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }}

        div[class*="st-key-composer_shell"] > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:first-child {{
            display: flex !important;
            align-items: flex-end !important;
            justify-content: flex-start !important;
            flex: 1 1 auto !important;
            min-width: 0 !important;
            padding: 0 !important;
            margin: 0 !important;
        }}

        div[class*="st-key-composer_shell"] > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:last-child {{
            display: flex !important;
            align-items: flex-end !important;
            justify-content: flex-end !important;
            flex: 0 0 36px !important;
            width: 36px !important;
            max-width: 36px !important;
            padding: 0 !important;
            margin: 0 !important;
        }}

        div[class*="st-key-composer_shell"] > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] [data-testid="stElementContainer"],
        div[class*="st-key-composer_shell"] > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] [data-testid="stPopover"] {{
            display: flex !important;
            align-items: flex-end !important;
            padding: 0 !important;
            margin: 0 !important;
            width: 100% !important;
        }}

        /* Tombol kirim (36x36 solid biru, arrow-up cream 15px) — dikunci absolut 16px dari kanan & bawah */
        div[class*="st-key-send_btn"] {{
            position: absolute !important;
            right: 16px !important;
            bottom: 16px !important;
            width: 36px !important;
            height: 36px !important;
            margin: 0 !important;
            padding: 0 !important;
            z-index: 5 !important;
        }}

        /* === DIRECT UPLOAD BUTTON (+ ikon 36x36) dikunci tepat 36px sejajar bawah tombol kirim === */
        div[class*="st-key-composer_shell"] [data-testid="stFileUploader"],
        div[class*="st-key-composer_shell"] [data-testid="stFileUploader"] > div,
        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"],
        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"] > div,
        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"] > div > span {{
            width: 36px !important;
            min-width: 36px !important;
            height: 36px !important;
            min-height: 36px !important;
            max-height: 36px !important;
            margin: 0 !important;
            padding: 0 !important;
            gap: 0 !important;
            overflow: visible !important;
        }}

        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"] {{
            background-color: transparent !important;
            border: none !important;
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
        }}

        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"] > div > div {{
            display: flex !important;
            flex-wrap: wrap !important;
            gap: 8px !important;
            width: 100% !important;
        }}

        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzoneInstructions"],
        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"] small,
        div[class*="st-key-composer_shell"] [data-testid="stFileUploader"] label {{
            display: none !important;
        }}

        /* Target tombol Upload (+ ikon saja, 36x36 Outline Biru, sejajar tombol kirim ↑) */
        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"] button {{
            background-color: var(--cream) !important;
            color: transparent !important;
            border: 1px solid var(--navy) !important;
            border-radius: 8px !important;
            width: 36px !important;
            min-width: 36px !important;
            max-width: 36px !important;
            height: 36px !important;
            min-height: 36px !important;
            max-height: 36px !important;
            padding: 0 !important;
            font-size: 0 !important;
            line-height: 1 !important;
            box-shadow: none !important;
            outline: none !important;
            position: relative !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='%231B4965' stroke-width='2' stroke-linecap='round' viewBox='0 0 16 16'%3E%3Cpath d='M8 3v10M3 8h10'/%3E%3C/svg%3E") !important;
            background-repeat: no-repeat !important;
            background-position: center center !important;
            background-size: 16px 16px !important;
        }}

        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"] button > * {{
            display: none !important;
        }}

        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"] button:hover {{
            background-color: var(--navy) !important;
            border-color: var(--navy) !important;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='%23FAF9F6' stroke-width='2' stroke-linecap='round' viewBox='0 0 16 16'%3E%3Cpath d='M8 3v10M3 8h10'/%3E%3C/svg%3E") !important;
        }}

        /* Sembunyikan daftar file bawaan di dalam Dropzone agar kartu lampiran bisa tampil rapi di ATAS textarea */
        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderDropzone"] > div > div {{
            display: none !important;
        }}

        div[class*="st-key-composer_shell"] > div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:first-child:not(:has(button)) {{
            display: none !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }}

        div[class*="st-key-composer_files_row"],
        div[class*="st-key-composer_files_row"] [data-testid="stHorizontalBlock"] {{
            width: 100% !important;
            display: flex !important;
            flex-wrap: wrap !important;
            justify-content: flex-start !important;
            gap: 8px !important;
            margin: 0 !important;
            padding: 0 !important;
        }}

        div[class*="st-key-composer_files_row"] [data-testid="stColumn"] {{
            flex: 0 0 auto !important;
            width: auto !important;
            min-width: 0 !important;
            padding: 0 !important;
        }}

        div[class*="st-key-rm_doc_"] button {{
            position: relative !important;
            overflow: visible !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            height: auto !important;
            min-height: 0 !important;
            padding: 8px 14px !important;
            border-radius: 8px !important;
            border: 1px solid var(--navy) !important;
            background-color: var(--cream) !important;
            color: var(--navy) !important;
            box-shadow: none !important;
            outline: none !important;
        }}

        div[class*="st-key-rm_doc_"] button > div,
        div[class*="st-key-rm_doc_"] button [data-testid="stMarkdownContainer"] {{
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            padding: 0 !important;
            margin: 0 !important;
            line-height: 1 !important;
        }}

        div[class*="st-key-rm_doc_"] button p {{
            color: var(--navy) !important;
            font-size: 13px !important;
            font-weight: 500 !important;
            line-height: 1 !important;
            margin: 0 !important;
            padding: 0 !important;
            display: inline-flex !important;
            align-items: center !important;
        }}

        div[class*="st-key-rm_doc_"] button::after {{
            content: "×" !important;
            position: absolute !important;
            top: -7px !important;
            right: -7px !important;
            width: 16px !important;
            height: 16px !important;
            border-radius: 50% !important;
            background-color: var(--navy) !important;
            color: var(--cream) !important;
            border: 1px solid var(--cream) !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            line-height: 1 !important;
            opacity: 0 !important;
            transform: scale(0.85) !important;
            transition: opacity 150ms ease, transform 150ms ease !important;
        }}

        div[class*="st-key-rm_doc_"] button:hover {{
            background-color: var(--cream) !important;
            border-color: var(--navy) !important;
        }}

        div[class*="st-key-rm_doc_"] button:hover p {{
            color: var(--navy) !important;
        }}

        div[class*="st-key-rm_doc_"] button:hover::after {{
            opacity: 1 !important;
            transform: scale(1) !important;
        }}

        div[class*="st-key-composer_shell"] [data-testid="stFileUploader"] ul,
        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderFile"],
        div[class*="st-key-composer_shell"] [data-testid="stFileUploaderPagination"] {{
            display: none !important;
        }}

        /* Baris chip dokumen terlampir tepat di ujung atas kanan bubble chat user */
        div[class*="st-key-doc_row_"],
        div[class*="st-key-doc_row_"] [data-testid="stHorizontalBlock"] {{
            width: 100% !important;
            display: flex !important;
            flex-wrap: wrap !important;
            justify-content: flex-end !important;
            gap: 8px !important;
            margin: 14px 0 -8px 0 !important;
        }}

        div[class*="st-key-doc_row_"] [data-testid="stColumn"] {{
            flex: 0 0 auto !important;
            width: auto !important;
            min-width: 0 !important;
            padding: 0 !important;
        }}

        /* Tombol preview dokumen: chip polos tanpa ikon, border navy, teks di tengah */
        div[class*="st-key-doc_chip_"] button {{
            background-color: var(--cream) !important;
            color: var(--navy) !important;
            border: 1px solid var(--navy) !important;
            border-radius: 8px !important;
            height: auto !important;
            min-height: 0 !important;
            padding: 8px 14px !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            box-shadow: none !important;
            outline: none !important;
        }}

        div[class*="st-key-doc_chip_"] button > div,
        div[class*="st-key-doc_chip_"] button [data-testid="stMarkdownContainer"] {{
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            padding: 0 !important;
            margin: 0 !important;
            line-height: 1 !important;
        }}

        div[class*="st-key-doc_chip_"] button:hover {{
            background-color: var(--navy) !important;
            border-color: var(--navy) !important;
        }}

        div[class*="st-key-doc_chip_"] button:hover p {{
            color: var(--cream) !important;
        }}

        div[class*="st-key-doc_chip_"] button p {{
            color: var(--navy) !important;
            font-size: 13px !important;
            font-weight: 500 !important;
            line-height: 1 !important;
            margin: 0 !important;
            padding: 0 !important;
            display: inline-flex !important;
            align-items: center !important;
        }}

        [data-testid="stDialog"] div[role="dialog"] {{
            background-color: var(--cream) !important;
            color: var(--navy) !important;
            border: 1px solid var(--navy) !important;
            border-radius: 12px !important;
        }}

        /* Tombol kirim (36x36 solid biru, arrow-up cream 15px) */
        div[class*="st-key-send_btn"] {{
            display: flex !important;
            justify-content: flex-end !important;
        }}

        div[class*="st-key-send_btn"] button {{
            width: 36px !important;
            min-width: 36px !important;
            max-width: 36px !important;
            height: 36px !important;
            min-height: 36px !important;
            max-height: 36px !important;
            padding: 0 !important;
            border-radius: 8px !important;
            background-color: var(--navy) !important;
            background-image: url("{ARROW_UP_DATA_URI}") !important;
            background-repeat: no-repeat !important;
            background-position: center center !important;
            background-size: 15px 15px !important;
            border: 1px solid var(--navy) !important;
            color: transparent !important;
            box-shadow: none !important;
        }}

        div[class*="st-key-send_btn"] button:hover,
        div[class*="st-key-send_btn"] button:focus {{
            background-color: var(--navy) !important;
            border-color: var(--navy) !important;
            opacity: 0.9 !important;
            box-shadow: none !important;
        }}

        /* 2x2 Starter prompt cards (nilai exact FigCraft: w=353, h=92, pad=16, gap=6, r=10, sw=1) */
        div[class*="st-key-starter_grid"] {{
            max-width: 720px !important;
            margin: 0 auto !important;
        }}

        div[class*="st-key-starter_grid"] [data-testid="stVerticalBlock"] {{
            gap: 14px !important;
        }}

        div[class*="st-key-starter_grid"] [data-testid="stHorizontalBlock"] {{
            gap: 14px !important;
        }}

        div[class*="st-key-starter_"] button {{
            background-color: var(--cream) !important;
            color: var(--navy) !important;
            border: 1px solid var(--navy) !important;
            border-radius: 10px !important;
            padding: 16px 16px 16px 16px !important;
            min-height: 92px !important;
            height: 92px !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: flex-start !important;
            justify-content: flex-start !important;
            text-align: left !important;
            box-shadow: none !important;
            box-sizing: border-box !important;
        }}

        div[class*="st-key-starter_"] button:hover {{
            background-color: var(--navy) !important;
            border-color: var(--navy) !important;
        }}

        div[class*="st-key-starter_"] button:hover p,
        div[class*="st-key-starter_"] button:hover strong {{
            color: var(--cream) !important;
        }}

        div[class*="st-key-starter_"] button > div {{
            display: flex !important;
            flex-direction: column !important;
            align-items: flex-start !important;
            justify-content: flex-start !important;
            padding: 0 !important;
            margin: 0 !important;
            width: 100% !important;
        }}

        div[class*="st-key-starter_"] button p {{
            color: var(--navy) !important;
            font-size: 12px !important;
            font-weight: 400 !important;
            line-height: 18px !important;
            text-align: left !important;
            white-space: normal !important;
            margin: 0 !important;
            padding: 0 !important;
            display: -webkit-box !important;
            -webkit-line-clamp: 3 !important;
            -webkit-box-orient: vertical !important;
            overflow: hidden !important;
        }}

        div[class*="st-key-starter_"] button strong {{
            color: var(--navy) !important;
            font-size: 13px !important;
            font-weight: 700 !important;
            line-height: 16px !important;
            display: block !important;
            margin: 0 0 6px 0 !important;
        }}

        /* === ACTIVE CHAT === */
        .legalia-user-row {{
            display: flex !important;
            justify-content: flex-end !important;
            margin: 12px 0 14px 0 !important;
            animation: legaliaFadeUp 220ms cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}

        .legalia-user-bubble {{
            background-color: var(--navy) !important;
            color: var(--cream) !important;
            border-radius: 16px 16px 0 16px !important;
            padding: 12px 16px !important;
            max-width: 72% !important;
            font-size: 14px !important;
            line-height: 1.5 !important;
            white-space: pre-wrap !important;
            word-break: break-word !important;
        }}

        .legalia-ai-head {{
            display: flex !important;
            align-items: flex-start !important;
            gap: 14px !important;
            margin-top: 12px !important;
            animation: legaliaFadeUp 220ms cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}

        .legalia-loading {{
            display: inline-flex !important;
            align-items: center !important;
            gap: 10px !important;
            min-height: 32px !important;
            font-size: 13px !important;
            font-weight: 600 !important;
            color: var(--navy) !important;
        }}

        .legalia-dots {{
            display: inline-flex !important;
            align-items: center !important;
            gap: 4px !important;
        }}

        .legalia-dots span {{
            width: 6px !important;
            height: 6px !important;
            border-radius: 50% !important;
            background-color: var(--navy) !important;
            display: inline-block !important;
            animation: legaliaDotPulse 1.2s infinite ease-in-out !important;
        }}

        .legalia-dots span:nth-child(2) {{
            animation-delay: 0.2s !important;
        }}

        .legalia-dots span:nth-child(3) {{
            animation-delay: 0.4s !important;
        }}

        .legalia-monogram {{
            flex: 0 0 32px !important;
            width: 32px !important;
            height: 32px !important;
            border-radius: 8px !important;
            background-color: var(--navy) !important;
            color: var(--cream) !important;
            font-family: "DM Serif Display", Georgia, serif !important;
            font-size: 16px !important;
            line-height: 1 !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            padding-bottom: 1px !important;
        }}

        .legalia-ai-markdown {{
            flex: 1 1 auto !important;
            min-width: 0 !important;
            color: var(--navy) !important;
            font-size: 14px !important;
            line-height: 1.6 !important;
        }}

        .legalia-ai-markdown p {{
            margin: 0 0 8px 0 !important;
            color: var(--navy) !important;
        }}

        .legalia-ai-markdown p:last-child {{
            margin-bottom: 0 !important;
        }}

        .legalia-ai-markdown strong {{
            font-weight: 700 !important;
            color: var(--navy) !important;
        }}

        .legalia-ai-markdown ul,
        .legalia-ai-markdown ol {{
            margin: 4px 0 8px 0 !important;
            padding-left: 20px !important;
            color: var(--navy) !important;
        }}

        .legalia-ai-markdown li {{
            margin-bottom: 4px !important;
            color: var(--navy) !important;
        }}

        .legalia-ai-markdown h1,
        .legalia-ai-markdown h2,
        .legalia-ai-markdown h3,
        .legalia-ai-markdown h4 {{
            font-family: "Inter", sans-serif !important;
            font-size: 15px !important;
            font-weight: 700 !important;
            margin: 10px 0 6px 0 !important;
            color: var(--navy) !important;
        }}

        /* Sumber chips (Outline Biru) */
        .legalia-sources {{
            display: flex !important;
            flex-wrap: wrap !important;
            align-items: center !important;
            gap: 8px !important;
            margin: 8px 0 8px 46px !important;
        }}

        .legalia-sources-label {{
            font-size: 12px !important;
            font-weight: 600 !important;
            color: var(--navy) !important;
        }}

        .legalia-source-chip {{
            display: inline-flex !important;
            align-items: center !important;
            padding: 6px 12px !important;
            border-radius: 6px !important;
            border: 1px solid var(--navy) !important;
            background-color: var(--cream) !important;
            color: var(--navy) !important;
            font-size: 12px !important;
            font-weight: 600 !important;
            line-height: 1.2 !important;
        }}

        /* Outline Biru buttons (Unduh draf, Lampirkan dokumen, tombol secondary popover) */
        div[class*="st-key-download_"] {{
            margin-left: 46px !important;
            margin-top: 2px !important;
            margin-bottom: 14px !important;
        }}

        div[class*="st-key-download_"] button,
        [data-testid="stDownloadButton"] button,
        [data-testid="stPopover"] > button,
        [data-testid="stPopoverBody"] button[kind="secondary"] {{
            background-color: var(--cream) !important;
            color: var(--navy) !important;
            border: 1px solid var(--navy) !important;
            border-radius: 8px !important;
            height: 36px !important;
            min-height: 36px !important;
            padding: 8px 16px !important;
            box-shadow: none !important;
            outline: none !important;
        }}

        div[class*="st-key-download_"] button:hover,
        div[class*="st-key-download_"] button:focus,
        [data-testid="stDownloadButton"] button:hover,
        [data-testid="stDownloadButton"] button:focus,
        [data-testid="stPopover"] > button:hover,
        [data-testid="stPopover"] > button:focus,
        [data-testid="stPopoverBody"] button[kind="secondary"]:hover,
        [data-testid="stPopoverBody"] button[kind="secondary"]:focus {{
            background-color: var(--navy) !important;
            color: var(--cream) !important;
            border: 1px solid var(--navy) !important;
            box-shadow: none !important;
            outline: none !important;
        }}

        div[class*="st-key-download_"] button:hover p,
        div[class*="st-key-download_"] button:focus p,
        [data-testid="stDownloadButton"] button:hover p,
        [data-testid="stDownloadButton"] button:focus p,
        [data-testid="stPopover"] > button:hover p,
        [data-testid="stPopover"] > button:focus p,
        [data-testid="stPopoverBody"] button[kind="secondary"]:hover p,
        [data-testid="stPopoverBody"] button[kind="secondary"]:focus p {{
            color: var(--cream) !important;
        }}

        div[class*="st-key-download_"] button p,
        [data-testid="stDownloadButton"] button p,
        [data-testid="stPopover"] > button p,
        [data-testid="stPopoverBody"] button[kind="secondary"] p {{
            color: var(--navy) !important;
            font-size: 13px !important;
            font-weight: 600 !important;
            line-height: 18px !important;
            margin: 0 !important;
        }}

        /* Primary solid buttons inside popover */
        button[kind="primary"],
        [data-testid="stPopoverBody"] button[kind="primary"] {{
            background-color: var(--navy) !important;
            color: var(--cream) !important;
            border: 1px solid var(--navy) !important;
            border-radius: 8px !important;
            height: 36px !important;
            min-height: 36px !important;
            padding: 8px 16px !important;
            font-size: 13px !important;
            font-weight: 600 !important;
            box-shadow: none !important;
            outline: none !important;
        }}

        button[kind="primary"] p,
        [data-testid="stPopoverBody"] button[kind="primary"] p {{
            color: var(--cream) !important;
            font-size: 13px !important;
            font-weight: 600 !important;
            line-height: 18px !important;
            margin: 0 !important;
        }}

        .legalia-disclaimer {{
            text-align: center !important;
            font-size: 11px !important;
            line-height: 16px !important;
            color: var(--navy) !important;
            margin-top: 8px !important;
        }}

        [data-testid="stPopoverBody"] {{
            background-color: var(--cream) !important;
            color: var(--navy) !important;
            border: 1px solid var(--navy) !important;
            border-radius: 10px !important;
        }}

        div[data-testid="stAlert"] {{
            background-color: var(--cream) !important;
            color: var(--navy) !important;
            border: 1px solid var(--navy) !important;
            border-radius: 8px !important;
        }}

        .legalia-mobile-menu-btn {{
            display: none !important;
        }}

        @media (max-width: 768px) {{
            /* Pakai tombol expand sidebar native Streamlit langsung di kiri atas (tanpa border) */
            [data-testid="stHeader"] {{
                display: block !important;
                background: transparent !important;
                height: 56px !important;
                min-height: 56px !important;
                pointer-events: none !important;
                z-index: 106 !important;
            }}

            [data-testid="stHeader"] [data-testid="stSidebarCollapsedControl"],
            [data-testid="stHeader"] [data-testid="collapsedControl"],
            [data-testid="stHeader"] [data-testid="stExpandSidebarButton"],
            [data-testid="stSidebarCollapsedControl"],
            [data-testid="collapsedControl"] {{
                display: flex !important;
                visibility: visible !important;
                opacity: 1 !important;
                pointer-events: auto !important;
                position: fixed !important;
                top: 10px !important;
                left: 16px !important;
                z-index: 107 !important;
                background: transparent !important;
                border: none !important;
                padding: 0 !important;
                margin: 0 !important;
            }}

            [data-testid="stSidebarCollapsedControl"] button,
            [data-testid="collapsedControl"] button,
            [data-testid="stExpandSidebarButton"] {{
                width: 36px !important;
                height: 36px !important;
                min-width: 36px !important;
                min-height: 36px !important;
                padding: 0 !important;
                background-color: transparent !important;
                background-image: url("{LIST_ICON_DATA_URI}") !important;
                background-repeat: no-repeat !important;
                background-position: center !important;
                background-size: 20px 20px !important;
                border: none !important;
                box-shadow: none !important;
                outline: none !important;
                cursor: pointer !important;
                pointer-events: auto !important;
            }}

            [data-testid="stSidebarCollapsedControl"] button svg,
            [data-testid="collapsedControl"] button svg,
            [data-testid="stExpandSidebarButton"] svg {{
                display: none !important;
            }}

            .legalia-mobile-menu-btn {{
                display: none !important;
            }}

            .block-container,
            [data-testid="stMainBlockContainer"] {{
                padding: 16px 16px 24px 16px !important;
            }}

            [data-testid="stMainBlockContainer"]:has(.legalia-topbar--bordered) {{
                padding: 60px 16px 24px 16px !important;
            }}

            [data-testid="stMain"]:has(.legalia-welcome) {{
                display: flex !important;
                flex-direction: column !important;
                justify-content: center !important;
                align-items: center !important;
                min-height: 100dvh !important;
                height: 100dvh !important;
            }}

            [data-testid="stMainBlockContainer"]:has(.legalia-welcome) {{
                width: 100% !important;
                max-width: 100% !important;
                min-height: auto !important;
                height: auto !important;
                display: flex !important;
                flex-direction: column !important;
                justify-content: center !important;
                align-items: center !important;
                padding: 16px !important;
                margin: auto 0 !important;
                box-sizing: border-box !important;
            }}

            [data-testid="stMainBlockContainer"]:has(.legalia-welcome) > div,
            [data-testid="stMainBlockContainer"]:has(.legalia-welcome) > div > [data-testid="stVerticalBlock"],
            [data-testid="stMainBlockContainer"]:has(.legalia-welcome) [data-testid="stElementContainer"],
            [data-testid="stMainBlockContainer"]:has(.legalia-welcome) [data-testid="stMarkdownContainer"] {{
                width: 100% !important;
                max-width: 100% !important;
                gap: 0 !important;
                margin: 0 !important;
                padding: 0 !important;
            }}

            [data-testid="stElementContainer"]:has(.legalia-mobile-menu-btn) {{
                height: 0 !important;
                margin: 0 !important;
                padding: 0 !important;
                overflow: visible !important;
            }}

            .legalia-welcome {{
                margin: 0 0 10px 0 !important;
                width: 100% !important;
            }}

            .legalia-eyebrow {{
                margin: 0 0 10px 0 !important;
            }}

            .legalia-wordmark {{
                margin: 0 0 10px 0 !important;
            }}

            /* Sembunyikan kartu prompt statis & wrapper gap-nya di mobile */
            div[class*="st-key-starter_grid"],
            [data-testid="stElementContainer"]:has(div[class*="st-key-starter_grid"]) {{
                display: none !important;
                height: 0 !important;
                margin: 0 !important;
                padding: 0 !important;
            }}

            div[class*="st-key-composer_shell"] {{
                margin: 0 0 10px 0 !important;
                width: 100% !important;
                max-width: 100% !important;
            }}

            .legalia-disclaimer {{
                margin: 0 !important;
                width: 100% !important;
                text-align: center !important;
            }}

            /* Pastikan tombol Lampirkan & Kirim tetap sejajar 1 baris di mobile */
            div[class*="st-key-composer_shell"] > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:first-child {{
                width: auto !important;
                min-width: 0 !important;
                flex: 1 1 auto !important;
            }}

            div[class*="st-key-composer_shell"] > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:last-child {{
                width: 36px !important;
                min-width: 36px !important;
                flex: 0 0 36px !important;
            }}

            div[class*="st-key-composer_shell"] textarea::placeholder {{
                white-space: normal !important;
            }}

            /* Topbar mobile + ruang kiri untuk ikon buka sidebar tanpa border */
            .legalia-topbar {{
                left: 0 !important;
                height: 56px !important;
                padding: 0 16px 0 56px !important;
            }}

            .legalia-topbar-note {{
                display: none !important;
            }}

            /* Ikon buka sidebar di kiri navbar (tanpa kotak border) */
            [data-testid="collapsedControl"],
            [data-testid="stSidebarCollapsedControl"] {{
                position: fixed !important;
                top: 10px !important;
                left: 16px !important;
                z-index: 101 !important;
                background: transparent !important;
                border: none !important;
                padding: 0 !important;
                margin: 0 !important;
            }}

            [data-testid="collapsedControl"] button,
            [data-testid="stSidebarCollapsedControl"] button {{
                width: 36px !important;
                height: 36px !important;
                min-width: 36px !important;
                min-height: 36px !important;
                padding: 0 !important;
                background-color: transparent !important;
                background-image: url("{LIST_ICON_DATA_URI}") !important;
                background-repeat: no-repeat !important;
                background-position: center !important;
                background-size: 18px 18px !important;
                border: none !important;
                box-shadow: none !important;
                outline: none !important;
            }}

            [data-testid="collapsedControl"] button svg,
            [data-testid="stSidebarCollapsedControl"] button svg {{
                display: none !important;
            }}

            /* Ikon tutup sidebar di kanan drawer (tanpa kotak border) */
            [data-testid="stSidebarHeader"] {{
                display: flex !important;
                justify-content: flex-end !important;
                padding: 0 !important;
                margin: 0 0 -36px 0 !important;
                height: 36px !important;
                min-height: 36px !important;
                position: relative !important;
                z-index: 102 !important;
            }}

            [data-testid="stSidebarCollapseButton"] {{
                display: flex !important;
            }}

            [data-testid="stSidebarCollapseButton"] button {{
                width: 36px !important;
                height: 36px !important;
                min-width: 36px !important;
                min-height: 36px !important;
                padding: 0 !important;
                background-color: transparent !important;
                background-image: url("{CLOSE_X_DATA_URI}") !important;
                background-repeat: no-repeat !important;
                background-position: center !important;
                background-size: 16px 16px !important;
                border: none !important;
                box-shadow: none !important;
                outline: none !important;
            }}

            [data-testid="stSidebarCollapseButton"] button svg {{
                display: none !important;
            }}

            .legalia-wordmark {{
                font-size: 38px !important;
                line-height: 44px !important;
            }}

            .legalia-subtitle {{
                font-size: 14px !important;
                line-height: 20px !important;
            }}

            .legalia-user-bubble {{
                max-width: 84% !important;
                font-size: 13px !important;
            }}

            .legalia-ai-head {{
                gap: 10px !important;
            }}

            .legalia-sources,
            div[class*="st-key-download_"] {{
                margin-left: 42px !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource(show_spinner=False)
def get_cached_lexical_index(signatures: tuple[tuple[str, int, int], ...]) -> LexicalIndex | None:
    if not signatures:
        return None
    chunks = load_corpus_chunks(signatures)
    return LexicalIndex(chunks)


@st.cache_resource(show_spinner=False)
def get_cached_bundle_index(signature: tuple[tuple[str, int, int], ...]) -> LexicalIndex | None:
    if not signature:
        return None
    chunks, meta_table = load_bundle_chunks()
    return LexicalIndex(chunks, meta_table=meta_table)


def _init_session_state() -> None:
    st.session_state.setdefault("conversations", {})
    st.session_state.setdefault("conv_order", [])
    st.session_state.setdefault("active_conv_id", None)
    st.session_state.setdefault("documents", {})
    st.session_state.setdefault("document_files", {})
    st.session_state.setdefault("turn_attachments", [])
    st.session_state.setdefault("upload_version", 0)
    st.session_state.setdefault("pending_prompt", None)
    st.session_state.setdefault("composer_nonce", 0)
    st.session_state.setdefault("request_timestamps", [])


def _check_rate_limit() -> str | None:
    """Mengembalikan pesan error bila user melewati cooldown atau batas kuota sesi."""
    now = time.time()
    recent = [
        ts for ts in st.session_state["request_timestamps"]
        if now - ts < RATE_LIMIT_WINDOW_SEC
    ]
    st.session_state["request_timestamps"] = recent

    if recent and (now - recent[-1]) < RATE_LIMIT_COOLDOWN_SEC:
        wait_s = max(1, int(RATE_LIMIT_COOLDOWN_SEC - (now - recent[-1]) + 0.99))
        return f"Mohon tunggu {wait_s} detik sebelum mengirim pertanyaan berikutnya."
    if len(recent) >= RATE_LIMIT_MAX_REQUESTS:
        oldest_wait = max(1, int((RATE_LIMIT_WINDOW_SEC - (now - recent[0])) / 60 + 0.99))
        return (
            f"Batas sementara tercapai ({RATE_LIMIT_MAX_REQUESTS} pesan per 10 menit). "
            f"Silakan coba lagi dalam sekitar {oldest_wait} menit."
        )
    return None


def _fallback_title(text: str) -> str:
    words = [w for w in text.strip().split() if w]
    if not words:
        return "Percakapan hukum baru"
    return " ".join(words[:4])


def _generate_conversation_title(user_query: str, model_name: str, api_key: str) -> str:
    """Menghasilkan judul ringkas 4 kata dari input pertama pengguna."""
    fallback = _fallback_title(user_query)
    if not api_key:
        return fallback
    try:
        llm = get_llm(model=model_name, api_key=api_key)
        prompt = (
            "Buat judul percakapan hukum berbahasa Indonesia dalam tepat 4 kata yang merangkum topik pertanyaan ini. "
            "Tulis hanya 4 kata saja tanpa tanda kutip, tanpa titik, dan tanpa nomor.\n\n"
            f"Pertanyaan: {user_query[:400]}"
        )
        res = llm.invoke(prompt)
        raw = extract_answer_text(getattr(res, "content", res)).strip().strip("\"'.,:;!?")
        words = [w for w in raw.split() if w]
        if words:
            return " ".join(words[:4])
    except Exception:
        pass
    return fallback


def _create_new_conversation() -> str:
    conv_id = str(uuid.uuid4())[:8]
    st.session_state["active_conv_id"] = conv_id
    return conv_id


def _get_active_conversation() -> tuple[str | None, list, list[list[dict]]]:
    active_id = st.session_state["active_conv_id"]
    convs = st.session_state["conversations"]
    if active_id and active_id in convs:
        entry = convs[active_id]
        return active_id, entry["messages"], entry["sources"]
    return active_id, [], []


def _unique_source_names(sources: list[dict]) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for src in sources:
        label = str(src.get("source") or src.get("label") or "").strip()
        if not label:
            continue
        key = label.lower()
        if key not in seen:
            seen.add(key)
            names.append(label)
    return names


def render_source_chips(sources: list[dict]) -> None:
    names = _unique_source_names(sources)
    if not names:
        return
    chips_html = "".join(
        f'<span class="legalia-source-chip">{html.escape(name)}</span>'
        for name in names
    )
    st.markdown(
        f'<div class="legalia-sources">'
        f'<span class="legalia-sources-label">Sumber:</span>{chips_html}'
        f"</div>",
        unsafe_allow_html=True,
    )


def render_download_button(content: str, sources: list[dict], key: str) -> None:
    if has_docx_export():
        source_notes = ""
        if sources:
            lines = [
                f"- {s.get('source', '')}".strip()
                for s in sources
                if s.get("source")
            ]
            if lines:
                source_notes = "\n\nSUMBER:\n" + "\n".join(dict.fromkeys(lines))
        st.download_button(
            label="Unduh draf (.docx)",
            data=build_docx_bytes("Draf Bantuan Hukum LEGALIA", content + source_notes),
            file_name="legalia-draf.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            key=key,
        )
    else:
        payload = content + "\n\n" + json.dumps(sources, ensure_ascii=False, indent=2)
        st.download_button(
            label="Unduh draf (.txt)",
            data=payload,
            file_name="legalia-draf.txt",
            mime="text/plain",
            key=key,
        )


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown('<div class="legalia-sb-brand">LEGALIA</div>', unsafe_allow_html=True)

        if st.button("Percakapan baru", key="new_chat_btn", use_container_width=True):
            _create_new_conversation()
            st.rerun()

        st.markdown('<div class="legalia-sb-section">Terbaru</div>', unsafe_allow_html=True)

        conv_order: list[str] = st.session_state["conv_order"]
        convs: dict = st.session_state["conversations"]
        active_id: str | None = st.session_state["active_conv_id"]

        if not conv_order:
            st.markdown(
                '<div class="legalia-sb-empty">Belum ada percakapan</div>',
                unsafe_allow_html=True,
            )
        else:
            for cid in conv_order:
                entry = convs.get(cid)
                if not entry:
                    continue
                is_active = cid == active_id
                btn_key = f"conv_active_{cid}" if is_active else f"conv_item_{cid}"
                if st.button(entry["title"], key=btn_key, use_container_width=True):
                    st.session_state["active_conv_id"] = cid
                    st.rerun()

        st.markdown(
            '<div class="legalia-sb-footer">'
            "<strong>Riwayat sesi</strong><br>"
            "Tersimpan selama sesi browser ini."
            "</div>",
            unsafe_allow_html=True,
        )


def _sync_uploaded_documents(uploads: list | None) -> bool:
    """Memproses file unggahan baru dari tombol + Lampirkan dokumen."""
    if not uploads:
        return False
    added = False
    for uploaded in uploads:
        if uploaded.name in st.session_state["documents"]:
            if uploaded.name not in st.session_state["turn_attachments"]:
                st.session_state["turn_attachments"].append(uploaded.name)
                added = True
            continue
        try:
            raw_bytes = uploaded.read()
            pages = extract_document_pages(uploaded.name, raw_bytes)
            chunks = make_chunks(
                uploaded.name,
                pages,
                "Dokumen kasus / kontrak pengguna",
            )
            st.session_state["documents"][uploaded.name] = chunks
            st.session_state["document_files"][uploaded.name] = {
                "bytes": raw_bytes,
                "mime": getattr(uploaded, "type", None) or "application/octet-stream",
                "ext": Path(uploaded.name).suffix.lower(),
            }
            if uploaded.name not in st.session_state["turn_attachments"]:
                st.session_state["turn_attachments"].append(uploaded.name)
            added = True
        except Exception as exc:
            st.error(f"{uploaded.name}: gagal dibaca ({str(exc)[:120]})")
    return added


@st.dialog("Pratinjau Dokumen", width="large")
def _open_document_dialog(doc_name: str) -> None:
    """Membuka dan merender isi dokumen terlampir sesuai formatnya."""
    file_info = st.session_state.get("document_files", {}).get(doc_name)
    if not file_info:
        st.info(f"File **{doc_name}** tidak tersedia di sesi ini.")
        return

    raw_bytes: bytes = file_info["bytes"]
    ext: str = file_info["ext"]
    mime: str = file_info["mime"]

    st.markdown(f"**{doc_name}**")
    st.download_button(
        label="Unduh file asli",
        data=raw_bytes,
        file_name=doc_name,
        mime=mime,
        key=f"dlg_dl_{uuid.uuid4().hex[:6]}",
    )

    if ext == ".pdf":
        import pymupdf

        with pymupdf.open(stream=raw_bytes, filetype="pdf") as pdf:
            total = len(pdf)
            shown = min(total, 15)
            st.caption(f"Menampilkan {shown} dari {total} halaman")
            for idx in range(shown):
                pix = pdf[idx].get_pixmap(dpi=130)
                st.image(pix.tobytes("png"), caption=f"Halaman {idx + 1}", use_container_width=True)
    elif ext == ".docx":
        import docx

        document = docx.Document(BytesIO(raw_bytes))
        paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        if paragraphs:
            st.markdown("\n\n".join(paragraphs))
        for table in document.tables:
            rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
            if rows:
                st.table(rows)
    elif ext == ".csv":
        import pandas as pd

        df = pd.read_csv(BytesIO(raw_bytes))
        st.dataframe(df, use_container_width=True)
    elif ext == ".json":
        try:
            st.json(json.loads(raw_bytes.decode("utf-8-sig", errors="replace")))
        except Exception:
            st.code(raw_bytes.decode("utf-8-sig", errors="replace"), language="json")
    elif ext == ".md":
        st.markdown(raw_bytes.decode("utf-8-sig", errors="replace"))
    elif ext == ".html":
        st.code(raw_bytes.decode("utf-8-sig", errors="replace"), language="html")
    else:
        st.code(raw_bytes.decode("utf-8-sig", errors="replace"), language="text")


def render_direct_upload_button(nonce: int) -> None:
    uploads = st.file_uploader(
        "Lampirkan dokumen",
        type=["pdf", "docx", "txt", "md", "csv", "json", "html"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        key=f"direct_uploads_{st.session_state['upload_version']}_{nonce}",
    )
    if _sync_uploaded_documents(uploads):
        st.session_state["upload_version"] += 1
        st.rerun()


def _remove_pending_attachment(doc_name: str) -> None:
    """Menghapus dokumen dari lampiran pesan yang sedang disusun."""
    st.session_state["turn_attachments"] = [
        n for n in st.session_state.get("turn_attachments", []) if n != doc_name
    ]
    st.session_state.get("documents", {}).pop(doc_name, None)
    st.session_state.get("document_files", {}).pop(doc_name, None)
    st.session_state["upload_version"] += 1


def render_composer_attachments() -> None:
    """Menampilkan kartu dokumen di bagian paling atas composer (di atas textarea) dengan × saat hover."""
    pending: list[str] = st.session_state.get("turn_attachments", [])
    if not pending:
        return
    with st.container(key="composer_files_row"):
        cols = st.columns(len(pending))
        for idx, name in enumerate(pending):
            with cols[idx]:
                if st.button(name, key=f"rm_doc_{idx}_{name}", help="Klik untuk hapus dari lampiran"):
                    _remove_pending_attachment(name)
                    st.rerun()


def render_message_attachments(attachments: list[str], msg_idx: int) -> None:
    """Menampilkan chip dokumen terlampir tepat di ujung atas kanan bubble pengguna dan bisa diklik."""
    if not attachments:
        return
    with st.container(key=f"doc_row_{msg_idx}"):
        cols = st.columns(len(attachments))
        for idx, name in enumerate(attachments):
            with cols[idx]:
                if st.button(name, key=f"doc_chip_{msg_idx}_{idx}_{name}", help="Klik untuk membuka dokumen"):
                    _open_document_dialog(name)


def _bind_enter_to_submit() -> None:
    """Mengaktifkan Enter untuk kirim pesan (Shift+Enter baris baru) & auto-resize hingga 4 baris."""
    components.html(
        """
        <script>
        (function() {
            const doc = window.parent.document;
            if (window.parent.innerWidth >= 769) {
                const expandBtn = doc.querySelector('[data-testid="collapsedControl"] button, [data-testid="stSidebarCollapsedControl"] button');
                if (expandBtn) expandBtn.click();
            }
            if (doc.__legaliaClickHandler) doc.removeEventListener("click", doc.__legaliaClickHandler, true);
            if (doc.__legaliaInputHandler) doc.removeEventListener("input", doc.__legaliaInputHandler, true);
            if (doc.__legaliaKeydownHandler) doc.removeEventListener("keydown", doc.__legaliaKeydownHandler, true);

            doc.__legaliaClickHandler = function(e) {
                const menuBtn = e.target && e.target.closest ? e.target.closest("#legalia-mobile-menu-btn") : null;
                if (menuBtn) {
                    const nativeBtn = doc.querySelector('[data-testid="collapsedControl"] button, [data-testid="stSidebarCollapsedControl"] button');
                    if (nativeBtn) nativeBtn.click();
                }
            };

            doc.__legaliaInputHandler = function(e) {
                const ta = e.target && e.target.closest ? e.target.closest('div[class*="st-key-composer_shell"] textarea') : null;
                if (!ta) return;
                ta.style.setProperty("height", "24px", "important");
                if (ta.scrollHeight > 26) {
                    const next = Math.min(ta.scrollHeight, 96);
                    ta.style.setProperty("height", next + "px", "important");
                }
            };

            doc.__legaliaKeydownHandler = function(e) {
                const ta = e.target && e.target.closest ? e.target.closest('div[class*="st-key-composer_shell"] textarea') : null;
                if (!ta) return;
                if (e.key === "Enter" && !e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey && !e.isComposing) {
                    e.preventDefault();
                    e.stopPropagation();
                    e.stopImmediatePropagation();
                    const isMac = /Mac|iPhone|iPad/i.test(navigator.platform || "");
                    ta.dispatchEvent(new KeyboardEvent("keydown", {
                        key: "Enter",
                        code: "Enter",
                        keyCode: 13,
                        which: 13,
                        ctrlKey: !isMac,
                        metaKey: isMac,
                        bubbles: true,
                        cancelable: true
                    }));
                    ta.blur();
                    let tries = 0;
                    const tryClickSend = function() {
                        const btns = doc.querySelectorAll('div[class*="st-key-composer_shell"] div[class*="st-key-send_btn"] button:not([disabled])');
                        const liveBtn = Array.from(btns).reverse().find(function(b) {
                            return !b.closest('[data-stale="true"]');
                        });
                        if (liveBtn) {
                            liveBtn.click();
                        } else if (tries < 12) {
                            tries += 1;
                            setTimeout(tryClickSend, 50);
                        }
                    };
                    setTimeout(tryClickSend, 80);
                }
            };

            doc.addEventListener("click", doc.__legaliaClickHandler, true);
            doc.addEventListener("input", doc.__legaliaInputHandler, true);
            doc.addEventListener("keydown", doc.__legaliaKeydownHandler, true);
        })();
        </script>
        """,
        height=0,
        width=0,
    )


def _render_markdown_html(text: str) -> str:
    """Merender Markdown (bold, list, heading) menjadi HTML aman tanpa raw HTML."""
    return _MD_PARSER.render(text or "")


def _stream_reply_words(slot, reply_text: str) -> None:
    """Menampilkan jawaban kata per kata secara halus dengan format Markdown."""
    tokens = reply_text.split(" ")
    if len(tokens) <= 1:
        rendered = _render_markdown_html(reply_text)
        slot.markdown(
            '<div class="legalia-ai-head">'
            '<div class="legalia-monogram">L</div>'
            f'<div class="legalia-ai-markdown">{rendered}</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        return

    step = 2 if len(tokens) < 120 else 3
    shown: list[str] = []
    for idx in range(0, len(tokens), step):
        shown.extend(tokens[idx : idx + step])
        rendered = _render_markdown_html(" ".join(shown))
        slot.markdown(
            '<div class="legalia-ai-head">'
            '<div class="legalia-monogram">L</div>'
            f'<div class="legalia-ai-markdown">{rendered}</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        time.sleep(0.018)


def render_composer(placeholder: str) -> str | None:
    """Satu container border saja: textarea polos + tombol upload langsung + tombol kirim."""
    nonce = st.session_state["composer_nonce"]
    submitted_text: str | None = None

    with st.container(key=f"composer_shell_{nonce}"):
        files_slot = st.empty()
        draft = st.text_area(
            "Pesan",
            value="",
            placeholder=placeholder,
            label_visibility="collapsed",
            height=54,
            key=f"composer_input_{nonce}",
        )
        attach_col, send_col = st.columns([0.85, 0.15], vertical_alignment="bottom")
        with attach_col:
            render_direct_upload_button(nonce)
        with send_col:
            if st.button("", key=f"send_btn_{nonce}", help="Kirim pesan"):
                if draft and draft.strip():
                    submitted_text = draft.strip()
                    st.session_state["composer_nonce"] += 1
        with files_slot.container():
            render_composer_attachments()

    return submitted_text


def _load_corpus_index() -> LexicalIndex | None:
    active_items, _ = load_corpus_manifest()
    local_signatures = get_corpus_signatures(active_items)
    bundle_signature = get_bundle_signature()
    backend = get_active_backend()

    if backend == "lexical_corpus":
        try:
            return get_cached_lexical_index(local_signatures)
        except Exception:
            return None
    if backend == "bundle_corpus":
        try:
            return get_cached_bundle_index(bundle_signature)
        except Exception:
            return None
    return None


def main() -> None:
    st.set_page_config(
        page_title="LEGALIA — Bantuan Hukum Awal",
        page_icon="⚖️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()
    _init_session_state()
    st.session_state.setdefault("pending_generation", None)

    api_key = get_gemini_api_key()
    model_name = get_llm_model()
    top_k = get_retriever_top_k()

    if not st.session_state.get("corpus_loaded"):
        loader_slot = st.empty()
        loader_slot.markdown(
            '<div class="legalia-page-loader"><div class="legalia-spinner"></div></div>',
            unsafe_allow_html=True,
        )
        corpus_index = _load_corpus_index()
        loader_slot.empty()
        st.session_state["corpus_loaded"] = True
    else:
        corpus_index = _load_corpus_index()

    render_sidebar()

    active_id, history, msg_sources = _get_active_conversation()
    active_title = (
        st.session_state["conversations"][active_id]["title"]
        if active_id and active_id in st.session_state["conversations"]
        else ""
    )

    user_prompt: str | None = None
    pending_gen = st.session_state.get("pending_generation")

    mobile_menu_html = (
        '<button id="legalia-mobile-menu-btn" class="legalia-mobile-menu-btn" aria-label="Buka menu">'
        '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="#1B4965" viewBox="0 0 256 256">'
        '<path d="M224,128a8,8,0,0,1-8,8H40a8,8,0,0,1,0-16H216A8,8,0,0,1,224,128ZM40,72H216a8,8,0,0,0,0-16H40a8,8,0,0,0,0,16ZM216,184H40a8,8,0,0,0,0,16H216a8,8,0,0,0,0-16Z"/>'
        "</svg>"
        "</button>"
    )

    if not history and not pending_gen:
        st.markdown(mobile_menu_html, unsafe_allow_html=True)
        st.markdown(
            '<div class="legalia-welcome">'
            '<div class="legalia-eyebrow">LEGAL DESK · BANTUAN HUKUM AWAL</div>'
            '<div class="legalia-wordmark">LEGALIA</div>'
            '<div class="legalia-subtitle">Pahami persoalan hukum. Siapkan langkah berikutnya.</div>'
            "</div>",
            unsafe_allow_html=True,
        )

        # Composer tepat di tengah antara subtitle dan kartu prompt (sesuai gambar 1)
        user_prompt = render_composer(
            "Ceritakan persoalan hukum Anda, misalnya kontrak, NIB, merek, atau somasi..."
        )

        with st.container(key="starter_grid"):
            row1 = st.columns(2)
            row2 = st.columns(2)
            slots = [row1[0], row1[1], row2[0], row2[1]]
            for idx, (title, desc, prompt_text) in enumerate(STARTER_PROMPTS):
                with slots[idx]:
                    if st.button(f"**{title}**\n{desc}", key=f"starter_{idx}", use_container_width=True):
                        st.session_state["pending_prompt"] = prompt_text
                        st.rerun()

        st.markdown(
            '<div class="legalia-disclaimer">'
            "Untuk UMKM, startup, dan freelancer. Hindari membagikan NIK, NPWP, atau data sensitif lainnya."
            "</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(mobile_menu_html, unsafe_allow_html=True)
        st.markdown(
            f'<div class="legalia-topbar legalia-topbar--bordered">'
            f'<div class="legalia-topbar-title">{html.escape(active_title)}</div>'
            f'<div class="legalia-topbar-note">Bantuan hukum awal · bukan nasihat resmi</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
        assistant_idx = 0
        user_idx = 0
        for msg in history:
            if isinstance(msg, HumanMessage):
                msg_attachments = msg.additional_kwargs.get("attachments", []) if hasattr(msg, "additional_kwargs") else []
                if msg_attachments:
                    render_message_attachments(msg_attachments, msg_idx=user_idx)
                st.markdown(
                    '<div class="legalia-user-row">'
                    f'<div class="legalia-user-bubble">{html.escape(str(msg.content))}</div>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                user_idx += 1
            else:
                st.markdown(
                    '<div class="legalia-ai-head">'
                    '<div class="legalia-monogram">L</div>'
                    f'<div class="legalia-ai-markdown">{_render_markdown_html(str(msg.content))}</div>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                sources = msg_sources[assistant_idx] if assistant_idx < len(msg_sources) else []
                if sources:
                    render_source_chips(sources)
                render_download_button(str(msg.content), sources, key=f"download_{active_id}_{assistant_idx}")
                assistant_idx += 1

        if not pending_gen:
            st.markdown('<div style="height: 16px;"></div>', unsafe_allow_html=True)
            user_prompt = render_composer("Tulis pertanyaan atau tindak lanjut di sini...")
            st.markdown(
                '<div class="legalia-disclaimer">'
                "Hindari membagikan NIK, NPWP, atau kata sandi. Jawaban bersifat informasi awal, bukan nasihat hukum resmi."
                "</div>",
                unsafe_allow_html=True,
            )

    _bind_enter_to_submit()

    if not user_prompt and st.session_state.get("pending_prompt"):
        user_prompt = st.session_state.pop("pending_prompt")

    # Langkah 1: saat pesan baru dikirim, cek rate limit lalu simpan & pindah bersih ke Active Chat
    if user_prompt:
        if not api_key:
            st.error(
                "Konfigurasi `GEMINI_API_KEY` belum ditemukan di `.env` atau Streamlit Secrets."
            )
            return

        limit_msg = _check_rate_limit()
        if limit_msg:
            st.warning(limit_msg)
            return

        st.session_state["request_timestamps"].append(time.time())

        is_first_turn = not active_id or active_id not in st.session_state["conversations"]
        if is_first_turn:
            active_id = str(uuid.uuid4())[:8]
            st.session_state["conversations"][active_id] = {
                "title": _fallback_title(user_prompt),
                "messages": [],
                "sources": [],
                "summary": "",
                "summarized_count": 0,
            }
            st.session_state["conv_order"].insert(0, active_id)
            st.session_state["active_conv_id"] = active_id

        conv = st.session_state["conversations"][active_id]
        attached_for_turn = list(st.session_state.get("turn_attachments", []))
        st.session_state["turn_attachments"] = []
        conv["messages"].append(
            HumanMessage(
                content=user_prompt,
                additional_kwargs={"attachments": attached_for_turn} if attached_for_turn else {},
            )
        )
        st.session_state["pending_generation"] = {
            "conv_id": active_id,
            "query": user_prompt,
            "is_first_turn": is_first_turn,
        }
        st.rerun()

    # Langkah 2: di Active Chat yang bersih (tanpa sisa New Chat), tampilkan loading lalu stream kata per kata
    if pending_gen:
        st.markdown(
            """
            <style>
            [data-testid="stElementContainer"]:has(.legalia-welcome),
            [data-testid="stElementContainer"]:has(div[class*="st-key-starter_grid"]),
            [data-testid="stElementContainer"]:has(div[class*="st-key-composer_shell"]),
            [data-testid="stElementContainer"]:has([data-testid="stTextArea"]),
            [data-testid="stElementContainer"]:has([data-testid="stFileUploader"]),
            div[class*="st-key-composer_shell"] {
                display: none !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
        target_id = pending_gen["conv_id"]
        query = pending_gen["query"]
        is_first_turn = pending_gen["is_first_turn"]
        conv = st.session_state["conversations"][target_id]
        prior_history = conv["messages"][:-1]
        last_msg = conv["messages"][-1]
        turn_att_names = (
            last_msg.additional_kwargs.get("attachments", [])
            if hasattr(last_msg, "additional_kwargs")
            else []
        )
        ordered_doc_names = list(turn_att_names) + [
            n for n in st.session_state["documents"] if n not in turn_att_names
        ]
        uploaded_chunks = [
            c
            for name in ordered_doc_names
            for c in st.session_state["documents"].get(name, [])
        ]

        response_slot = st.empty()
        response_slot.markdown(
            '<div class="legalia-ai-head">'
            '<div class="legalia-monogram">L</div>'
            '<div class="legalia-loading">'
            '<span class="legalia-dots"><span></span><span></span><span></span></span>'
            "<span>Menelusuri dasar hukum &amp; menyusun jawaban...</span>"
            "</div>"
            "</div>",
            unsafe_allow_html=True,
        )

        try:
            # Rolling summary ringan: ringkas pesan lama jika percakapan melebihi window aktif
            summarized_count = conv.get("summarized_count", 0)
            if len(prior_history) - summarized_count > HISTORY_WINDOW_MESSAGES:
                cutoff = len(prior_history) - HISTORY_WINDOW_MESSAGES
                dropped = prior_history[summarized_count:cutoff]
                conv["summary"] = summarize_conversation_turns(
                    conv.get("summary", ""),
                    dropped,
                    model=model_name,
                    api_key=api_key,
                )
                conv["summarized_count"] = cutoff

            reply, sources = generate_response(
                user_query=query,
                chat_history=prior_history[-HISTORY_WINDOW_MESSAGES:],
                uploaded_chunks=uploaded_chunks,
                corpus_index=corpus_index,
                mode=list(MODES)[0],
                location="",
                model=model_name,
                api_key=api_key,
                web_search_query="",
                serpapi_key="",
                top_k=top_k,
                conversation_summary=conv.get("summary", ""),
            )
            _stream_reply_words(response_slot, reply)
            if is_first_turn:
                conv["title"] = _generate_conversation_title(query, model_name, api_key)
            conv["messages"].append(AIMessage(content=reply))
            conv["sources"].append(sources)
            st.session_state["pending_generation"] = None
            st.rerun()
        except Exception as exc:
            st.session_state["pending_generation"] = None
            response_slot.empty()
            detail = str(exc).strip() or type(exc).__name__
            if api_key:
                detail = detail.replace(api_key, "[API key disensor]")
            st.error(
                "Jawaban belum berhasil dibuat. Periksa koneksi, kuota, atau konfigurasi API key di `.env` lalu kirim ulang."
            )
            st.caption(f"Detail teknis: {type(exc).__name__}: {detail[:400]}")


if __name__ == "__main__":
    main()
