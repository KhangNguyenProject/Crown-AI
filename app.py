import os
import json
import uuid
import base64
import textwrap
from functools import lru_cache
import requests
import streamlit as st
from PIL import Image, ImageDraw


# ==========================================
# 1. EXACT 5-POINT CROWN ICON & ASSETS
# ==========================================
CROWN_SVG_RAW = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 100" fill="none">
  <path d="M22 72 L10 35 L33 53 L36 22 L53 49 L60 15 L67 49 L84 22 L87 53 L110 35 L98 72 Q60 63 22 72 Z" fill="#D4A72C"/>
  <circle cx="9.5" cy="33" r="5.5" fill="#D4A72C"/>
  <circle cx="35.5" cy="20" r="5.8" fill="#D4A72C"/>
  <circle cx="60" cy="12.5" r="6.2" fill="#D4A72C"/>
  <circle cx="84.5" cy="20" r="5.8" fill="#D4A72C"/>
  <circle cx="110.5" cy="33" r="5.5" fill="#D4A72C"/>
  <path d="M23.5 75.5 Q60 66.5 96.5 75.5 L94.5 85.5 Q60 77.5 25.5 85.5 Z" fill="#D4A72C"/>
  <polygon points="60,72.8 68.5,76.8 60,80.8 51.5,76.8" fill="#E6C35C"/>
  <polygon points="41.5,74.8 48.5,78.2 41.5,81.6 34.5,78.2" fill="#E6C35C"/>
  <polygon points="78.5,74.8 85.5,78.2 78.5,81.6 71.5,78.2" fill="#E6C35C"/>
  <polygon points="25.5,77.2 31.5,80.2 26.2,83.2" fill="#E6C35C"/>
  <polygon points="94.5,77.2 88.5,80.2 93.8,83.2" fill="#E6C35C"/>
  <path d="M26.5 88.5 Q60 80.5 93.5 88.5 L92.2 92.8 Q60 85.2 27.8 92.8 Z" fill="#D4A72C"/>
</svg>"""

NEW_CHAT_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="34" height="22" viewBox="0 0 155 100" fill="none">
  <path d="M22 72 L10 35 L33 53 L36 22 L53 49 L60 15 L67 49 L84 22 L87 53 L110 35 L98 72 Q60 63 22 72 Z" fill="#D4A72C"/>
  <circle cx="9.5" cy="33" r="5.5" fill="#D4A72C"/>
  <circle cx="35.5" cy="20" r="5.8" fill="#D4A72C"/>
  <circle cx="60" cy="12.5" r="6.2" fill="#D4A72C"/>
  <circle cx="84.5" cy="20" r="5.8" fill="#D4A72C"/>
  <circle cx="110.5" cy="33" r="5.5" fill="#D4A72C"/>
  <path d="M23.5 75.5 Q60 66.5 96.5 75.5 L94.5 85.5 Q60 77.5 25.5 85.5 Z" fill="#D4A72C"/>
  <polygon points="60,72.8 68.5,76.8 60,80.8 51.5,76.8" fill="#E6C35C"/>
  <polygon points="41.5,74.8 48.5,78.2 41.5,81.6 34.5,78.2" fill="#E6C35C"/>
  <polygon points="78.5,74.8 85.5,78.2 78.5,81.6 71.5,78.2" fill="#E6C35C"/>
  <path d="M26.5 88.5 Q60 80.5 93.5 88.5 L92.2 92.8 Q60 85.2 27.8 92.8 Z" fill="#D4A72C"/>
  <g transform="translate(115, 48) rotate(35)">
    <rect x="0" y="0" width="9" height="28" rx="1.8" fill="#1F1F1F"/>
    <rect x="0" y="5" width="9" height="3" fill="#D4A72C"/>
    <polygon points="0,28 9,28 4.5,37" fill="#D4A72C"/>
  </g>
</svg>"""


def _svg_data_uri(svg_text: str) -> str:
    encoded = base64.b64encode(svg_text.strip().encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


CROWN_ICON_URI = _svg_data_uri(CROWN_SVG_RAW)
NEW_CHAT_ICON_URI = _svg_data_uri(NEW_CHAT_ICON_SVG)


def crown_img_tag(size: int) -> str:
    return (
        f'<img src="{CROWN_ICON_URI}" width="{size}" height="{size}" '
        f'alt="Crown" style="display:inline-block; vertical-align:middle; object-fit:contain;" />'
    )


def render_html(html_block: str):
    """Strip leading indentation so Streamlit Markdown never renders HTML as a code block."""
    cleaned = "\n".join(line.lstrip() for line in textwrap.dedent(html_block).strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)


@lru_cache(maxsize=1)
def get_crown_pil_icon() -> Image.Image:
    for candidate in ["Crown.png", "crown.png", "crown_icon.png"]:
        if os.path.exists(candidate):
            try:
                img = Image.open(candidate).convert("RGBA")
                return img.resize((128, 128), Image.Resampling.LANCZOS)
            except Exception:
                pass

    scale = 4
    w, h = 120 * scale, 120 * scale
    img = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    gold = (212, 167, 44, 255)
    light_gold = (232, 196, 88, 255)
    y_off = 10

    body_pts = [
        (22, 72 + y_off), (10, 35 + y_off), (33, 53 + y_off),
        (36, 22 + y_off), (53, 49 + y_off), (60, 15 + y_off),
        (67, 49 + y_off), (84, 22 + y_off), (87, 53 + y_off),
        (110, 35 + y_off), (98, 72 + y_off), (60, 66 + y_off),
    ]
    draw.polygon([(x * scale, y * scale) for x, y in body_pts], fill=gold)

    for cx, cy, r in [
        (9.5, 33 + y_off, 5.5),
        (35.5, 20 + y_off, 5.8),
        (60.0, 12.5 + y_off, 6.2),
        (84.5, 20 + y_off, 5.8),
        (110.5, 33 + y_off, 5.5),
    ]:
        draw.ellipse(
            [(cx - r) * scale, (cy - r) * scale, (cx + r) * scale, (cy + r) * scale],
            fill=gold,
        )

    band_pts = [
        (23.5, 75.5 + y_off), (60, 69.5 + y_off), (96.5, 75.5 + y_off),
        (94.5, 85.5 + y_off), (60, 79.5 + y_off), (25.5, 85.5 + y_off),
    ]
    draw.polygon([(x * scale, y * scale) for x, y in band_pts], fill=gold)

    diamond = [
        (60, 73.5 + y_off), (68, 77.5 + y_off),
        (60, 81.5 + y_off), (52, 77.5 + y_off),
    ]
    draw.polygon([(x * scale, y * scale) for x, y in diamond], fill=light_gold)

    rim_pts = [
        (26.5, 88.5 + y_off), (60, 82.5 + y_off), (93.5, 88.5 + y_off),
        (92.2, 92.8 + y_off), (60, 86.8 + y_off), (27.8, 92.8 + y_off),
    ]
    draw.polygon([(x * scale, y * scale) for x, y in rim_pts], fill=gold)

    return img.resize((128, 128), Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def get_user_pil_icon() -> Image.Image:
    scale = 4
    s = 64 * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse(
        [2 * scale, 2 * scale, s - 2 * scale, s - 2 * scale],
        fill=(247, 239, 214, 255),
        outline=(212, 167, 44, 255),
        width=2 * scale,
    )
    draw.ellipse([23 * scale, 16 * scale, 41 * scale, 34 * scale], fill=(34, 34, 34, 255))
    draw.pieslice([13 * scale, 37 * scale, 51 * scale, 68 * scale], 180, 360, fill=(34, 34, 34, 255))
    return img.resize((64, 64), Image.Resampling.LANCZOS)


CROWN_ICON = get_crown_pil_icon()
USER_ICON = get_user_pil_icon()


# ==========================================
# 2. BILINGUAL UI DICTIONARY (VIỆT & ENGLISH)
# ==========================================
UI_TEXT = {
    "Việt": {
        "welcome_sub": "Tôi có thể hỗ trợ gì cho bạn hôm nay?",
        "chat_placeholder": "Nhập tin nhắn gửi Crown...",
        "attach_badge": "Tệp đính kèm:",
        "remove_file": "Gỡ tệp",
        "del_help": "Xóa lịch sử này",
        "tools_help": "Công cụ Crown",
        "mode_panel_title": "Chọn gói Subscription & Chế độ phân tích",
        "close_panel": "Đóng",
        "standard_btn": "Sử dụng Standard (Miễn phí)",
        "glean_price": "149.000₫",
        "per_month": "/ tháng",
        "glean_sub": "Phân tích nhanh & đi đúng trọng tâm",
        "glean_bullets": (
            "• Tóm tắt trực diện kết luận cốt lõi ngay lập tức<br>"
            "• Trình bày gọn gàng, loại bỏ thông tin dư thừa<br>"
            "• Tối ưu tốc độ phản hồi trên hạ tầng Cloudflare AI"
        ),
        "glean_btn": "Chọn Glean & Giao dịch",
        "glean_active_btn": "Đang dùng Glean (Mở giao dịch)",
        "bright_price": "299.000₫",
        "bright_sub": "Phân tích sâu & câu hỏi chi tiết",
        "bright_bullets": (
            "• Phân tích đa chiều, bóc tách nguyên nhân & hệ quả<br>"
            "• Chủ động đặt bộ câu hỏi chi tiết định hướng vấn đề<br>"
            "• Ưu tiên Deep Research & xử lý tài liệu chuyên sâu"
        ),
        "bright_btn": "Chọn Bright & Giao dịch",
        "bright_active_btn": "Đang dùng Bright (Mở giao dịch)",
        "tx_title": "Giao diện giao dịch gói",
        "tx_name_label": "Tên hiển thị / Tài khoản",
        "tx_name_ph": "Ví dụ: Nguyễn Văn A",
        "tx_pay_label": "Phương thức thanh toán",
        "tx_pay_opts": [
            "Chuyển khoản QR Ngân hàng",
            "Thẻ Visa / Mastercard",
            "Ví điện tử (MoMo / ZaloPay)",
        ],
        "tx_confirm": "Xác nhận thanh toán & Kích hoạt",
        "tx_cancel": "Hủy",
        "tx_success": "Giao dịch thành công ({code}) — Đã kích hoạt gói **Crown {plan}** qua {method}.",
        "status_img": "*Crown đang tạo hình ảnh trên Cloudflare AI...*",
        "status_research": "*Crown đang nghiên cứu chuyên sâu (Deep Research)...*",
        "status_reply": "*Crown đang phản hồi...*",
        "img_done": "Đã tạo hình ảnh theo yêu cầu:",
        "suggestions": [
            ("Tóm tắt kiến thức trọng tâm", "Tóm tắt ngắn gọn các xu hướng ứng dụng AI nổi bật hiện nay."),
            ("Phân tích ý tưởng dự án", "Phân tích ưu nhược điểm và lộ trình triển khai một ứng dụng web trợ lý AI."),
            ("Viết & tối ưu code Python", "Viết một đoạn code Python sạch để xử lý và lọc dữ liệu từ file CSV."),
            ("So sánh Glean & Bright", "Giải thích sự khác biệt giữa chế độ phân tích nhanh Glean và phân tích sâu Bright."),
        ],
    },
    "English": {
        "welcome_sub": "How can I assist you today?",
        "chat_placeholder": "Send a message to Crown...",
        "attach_badge": "Attached file:",
        "remove_file": "Remove",
        "del_help": "Delete chat",
        "tools_help": "Crown Tools",
        "mode_panel_title": "Select Subscription Plan & Analysis Mode",
        "close_panel": "Close",
        "standard_btn": "Switch to Standard (Free)",
        "glean_price": "$5.99",
        "per_month": "/ month",
        "glean_sub": "Fast & straight-to-the-point analysis",
        "glean_bullets": (
            "• Immediate, sharp core conclusions first<br>"
            "• Concise bullet points without filler<br>"
            "• High-speed responses powered by Cloudflare AI"
        ),
        "glean_btn": "Select Glean & Checkout",
        "glean_active_btn": "Active: Glean (Open Checkout)",
        "bright_price": "$11.99",
        "bright_sub": "Deep analysis & detailed clarifying questions",
        "bright_bullets": (
            "• Multi-layered breakdown of root causes & trade-offs<br>"
            "• Proactive follow-up questions to refine your goals<br>"
            "• Priority Deep Research & document synthesis"
        ),
        "bright_btn": "Select Bright & Checkout",
        "bright_active_btn": "Active: Bright (Open Checkout)",
        "tx_title": "Subscription Checkout",
        "tx_name_label": "Display Name / Account",
        "tx_name_ph": "e.g. Alex Morgan",
        "tx_pay_label": "Payment Method",
        "tx_pay_opts": [
            "Bank QR Transfer",
            "Visa / Mastercard",
            "E-Wallet (MoMo / PayPal)",
        ],
        "tx_confirm": "Confirm Payment & Activate",
        "tx_cancel": "Cancel",
        "tx_success": "Transaction successful ({code}) — Activated **Crown {plan}** via {method}.",
        "status_img": "*Crown is generating your image on Cloudflare AI...*",
        "status_research": "*Crown is conducting Deep Research...*",
        "status_reply": "*Crown is thinking...*",
        "img_done": "Generated image for:",
        "suggestions": [
            ("Key AI Trends Summary", "Summarize the most impactful practical AI trends right now."),
            ("Project Roadmap Analysis", "Analyze pros, cons, and a launch roadmap for an AI web assistant."),
            ("Clean Python Data Script", "Write a clean Python script to parse and filter records from a CSV file."),
            ("Compare Glean & Bright", "Explain the difference between fast Glean mode and deep Bright mode."),
        ],
    },
}


# ==========================================
# 3. PAGE CONFIG & WHITE + PALE GOLD + BLACK THEME
# ==========================================
st.set_page_config(
    page_title="Crown",
    page_icon=CROWN_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    background-color: #FFFFFF !important;
    color: #111111 !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}}

[data-testid="stHeader"] {{
    background-color: rgba(255, 255, 255, 0.92) !important;
    border-bottom: 1px solid #F1E9D2 !important;
}}

.stMainBlockContainer {{
    max-width: 860px !important;
    margin: 0 auto !important;
    padding-top: 1.4rem !important;
    padding-bottom: 1rem !important;
    min-height: 94vh;
    display: flex;
    flex-direction: column;
}}

/* Left Sidebar - Soft Ivory / Pale Gold */
[data-testid="stSidebar"] {{
    background-color: #FCFBF7 !important;
    border-right: 1px solid #EFE5C8 !important;
}}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] button {{
    color: #111111 !important;
}}

.sidebar-brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 2px 12px 2px;
}}
.sidebar-brand-name {{
    font-size: 1.3rem;
    font-weight: 700;
    color: #111111 !important;
    letter-spacing: -0.3px;
}}

.sidebar-section-title {{
    font-size: 0.78rem;
    font-weight: 700;
    color: #5C5338 !important;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin: 16px 0 8px 4px;
}}

/* "New Chat" Button with Gold Crown + Small Pen Icon */
[data-testid="stSidebar"] div.stButton:first-of-type > button {{
    background-color: #FBF4DF !important;
    border: 1px solid #E3C878 !important;
    border-radius: 12px !important;
    color: #111111 !important;
    font-weight: 600 !important;
    padding: 0.58rem 0.9rem !important;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    gap: 8px !important;
    transition: all 0.18s ease !important;
}}
[data-testid="stSidebar"] div.stButton:first-of-type > button::before {{
    content: "";
    display: inline-block;
    width: 30px;
    height: 20px;
    background-image: url("{NEW_CHAT_ICON_URI}");
    background-size: contain;
    background-repeat: no-repeat;
    background-position: center;
    flex-shrink: 0;
}}
[data-testid="stSidebar"] div.stButton:first-of-type > button:hover {{
    background-color: #F4E6BE !important;
    border-color: #D4A72C !important;
}}

/* Chat History Buttons in Sidebar */
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button {{
    background-color: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 10px !important;
    color: #1A1A1A !important;
    text-align: left !important;
    justify-content: flex-start !important;
    padding: 0.45rem 0.75rem !important;
    font-size: 0.88rem !important;
    font-weight: 400 !important;
}}
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button:hover {{
    background-color: #F6EED6 !important;
}}
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button[kind="primary"] {{
    background-color: #F5E7C0 !important;
    border-color: #DFC372 !important;
    color: #111111 !important;
    font-weight: 600 !important;
}}

/* Top Bar Divider */
.crown-topbar-divider {{
    border-bottom: 1px solid #F2EAD3;
    margin-top: 0.45rem;
    margin-bottom: 0.75rem;
}}
.crown-pill {{
    display: inline-block;
    font-size: 0.78rem;
    font-weight: 500;
    color: #111111;
    background-color: #FBF6E8;
    border: 1px solid #E8D59E;
    border-radius: 999px;
    padding: 4px 12px;
}}

/* Top Mode Trigger Pill Button */
div[data-testid="stVerticalBlock"]:has(> div.element-container span.crown-topbar-anchor) div.stButton > button {{
    background-color: #FBF6E8 !important;
    border: 1px solid #DFC477 !important;
    border-radius: 999px !important;
    color: #111111 !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    padding: 0.25rem 0.85rem !important;
    min-height: 32px !important;
    height: 32px !important;
}}
div[data-testid="stVerticalBlock"]:has(> div.element-container span.crown-topbar-anchor) div.stButton > button:hover {{
    background-color: #F3E3B4 !important;
    border-color: #D4A72C !important;
}}

/* Expanded Mode & Subscription Dropdown Panel Below Top Bar */
div[data-testid="stVerticalBlock"]:has(> div.element-container span.crown-mode-dropdown-anchor) {{
    background-color: #FFFFFF !important;
    border: 1.5px solid #E4CD88 !important;
    border-radius: 16px !important;
    padding: 1.1rem 1.25rem 1.2rem 1.25rem !important;
    margin-bottom: 1rem !important;
    box-shadow: 0 10px 28px rgba(212, 167, 44, 0.12) !important;
}}

/* Transaction Checkout Box Inside Mode Panel */
div[data-testid="stVerticalBlock"]:has(> div.element-container span.crown-tx-anchor) {{
    background-color: #FCF9F0 !important;
    border: 1.5px solid #D4A72C !important;
    border-radius: 14px !important;
    padding: 1rem 1.15rem !important;
    margin-top: 0.75rem !important;
}}

/* Welcome Center Screen */
.crown-welcome {{
    text-align: center;
    padding: 2.8rem 1rem 1.6rem 1rem;
}}
.crown-welcome-title {{
    font-size: 2.2rem;
    font-weight: 700;
    color: #111111;
    margin-top: 0.6rem;
    margin-bottom: 0.35rem;
    letter-spacing: -0.5px;
}}
.crown-welcome-sub {{
    font-size: 1rem;
    color: #4A4A4A;
    margin-bottom: 1.4rem;
}}

/* Basic Gold Buttons */
.stMainBlockContainer div.stButton > button {{
    background-color: #FBF5E2 !important;
    color: #111111 !important;
    border: 1px solid #E3C97B !important;
    border-radius: 12px !important;
    font-weight: 500 !important;
    transition: all 0.18s ease !important;
}}
.stMainBlockContainer div.stButton > button:hover {{
    background-color: #E5BC46 !important;
    border-color: #D4A72C !important;
    color: #111111 !important;
}}
.stMainBlockContainer div.stButton > button[kind="primary"] {{
    background-color: #D4A72C !important;
    border-color: #BE921E !important;
    color: #111111 !important;
    font-weight: 600 !important;
}}
.stMainBlockContainer div.stButton > button[kind="primary"]:hover {{
    background-color: #C49720 !important;
}}

/* Chat Messages on Pure White */
[data-testid="stChatMessage"] {{
    background-color: #FFFFFF !important;
    color: #111111 !important;
    border: none !important;
    padding: 0.85rem 0.25rem !important;
}}
[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] span,
[data-testid="stChatMessage"] h1,
[data-testid="stChatMessage"] h2,
[data-testid="stChatMessage"] h3 {{
    color: #111111 !important;
}}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
    background-color: #FCF9F0 !important;
    border: 1px solid #EFE4C4 !important;
    border-radius: 16px !important;
    padding: 0.85rem 1.15rem !important;
    margin: 0.45rem 0 !important;
}}

/* Bottom Composer Dock */
div[data-testid="stVerticalBlock"]:has(> div.element-container span.crown-bottom-anchor) {{
    position: sticky !important;
    bottom: 0 !important;
    background-color: #FFFFFF !important;
    border-top: 1px solid #F3ECD8 !important;
    padding-top: 0.85rem !important;
    padding-bottom: 0.85rem !important;
    margin-top: auto !important;
    z-index: 99 !important;
}}

/* "..." Tool Trigger Button on Bottom-Left */
div[data-testid="stPopover"] > button {{
    width: 44px !important;
    height: 44px !important;
    min-height: 44px !important;
    border-radius: 12px !important;
    background-color: #FBF5E2 !important;
    border: 1px solid #E0C472 !important;
    color: #111111 !important;
    font-size: 1.1rem !important;
    font-weight: 700 !important;
    padding: 0 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
}}
div[data-testid="stPopover"] > button:hover {{
    background-color: #E5BC46 !important;
    border-color: #D4A72C !important;
}}
div[data-testid="stPopover"] > button svg {{
    display: none !important;
}}

/* Language Selector on Bottom-Right */
div[data-testid="stVerticalBlock"]:has(> div.element-container span.crown-bottom-anchor) div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {{
    background-color: #FBF5E2 !important;
    border: 1px solid #E3C97B !important;
    border-radius: 12px !important;
    min-height: 44px !important;
    height: 44px !important;
    color: #111111 !important;
    font-weight: 600 !important;
}}
div[data-testid="stVerticalBlock"]:has(> div.element-container span.crown-bottom-anchor) div[data-testid="stSelectbox"] div[data-baseweb="select"] span,
div[data-testid="stVerticalBlock"]:has(> div.element-container span.crown-bottom-anchor) div[data-testid="stSelectbox"] svg {{
    color: #111111 !important;
    fill: #111111 !important;
}}

/* Popover Menu White & Pale Gold */
[data-testid="stPopoverBody"] {{
    background-color: #FFFFFF !important;
    border: 1px solid #E5D29A !important;
    border-radius: 14px !important;
    color: #111111 !important;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08) !important;
}}
[data-testid="stPopoverBody"] p,
[data-testid="stPopoverBody"] label,
[data-testid="stPopoverBody"] span {{
    color: #111111 !important;
}}

/* Chat Input Box + Gold Send Button */
[data-testid="stChatInput"] {{
    background-color: #FFFFFF !important;
    border: 1.5px solid #DFC477 !important;
    border-radius: 14px !important;
}}
[data-testid="stChatInput"]:focus-within {{
    border-color: #D4A72C !important;
    box-shadow: 0 0 0 2px rgba(212, 167, 44, 0.18) !important;
}}
[data-testid="stChatInput"] textarea {{
    color: #111111 !important;
    background-color: #FFFFFF !important;
}}
[data-testid="stChatInput"] textarea::placeholder {{
    color: #6E6A5E !important;
}}
[data-testid="stChatInputSubmitButton"] {{
    background-color: #D4A72C !important;
    color: #111111 !important;
    border-radius: 10px !important;
}}
[data-testid="stChatInputSubmitButton"]:hover {{
    background-color: #BF931E !important;
}}
[data-testid="stChatInputSubmitButton"] svg {{
    fill: #111111 !important;
    color: #111111 !important;
}}

/* Subscription Plan Cards */
.sub-card {{
    background-color: #FCF9F0;
    border: 1px solid #E4CD88;
    border-radius: 14px;
    padding: 1rem 1.15rem;
    margin-bottom: 0.65rem;
}}
.sub-card-bright {{
    background-color: #FBF4DC;
    border: 1.5px solid #D4A72C;
    border-radius: 14px;
    padding: 1rem 1.15rem;
    margin-bottom: 0.65rem;
}}
.sub-title {{
    font-size: 1.12rem;
    font-weight: 700;
    color: #111111;
    margin-bottom: 0.15rem;
}}
.sub-price {{
    font-size: 1.3rem;
    font-weight: 700;
    color: #9A740E;
    margin-bottom: 0.45rem;
}}
.sub-desc {{
    font-size: 0.88rem;
    color: #222222;
    line-height: 1.5;
}}

.attach-badge {{
    display: inline-block;
    background-color: #FBF5E2;
    border: 1px solid #DFC477;
    color: #111111;
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 0.82rem;
    margin-bottom: 6px;
}}
</style>
"""
render_html(CUSTOM_CSS)


# ==========================================
# 4. AUTOMATIC CLOUDFLARE CREDENTIALS LOADER
# ==========================================
def _read_config_value(key_name: str) -> str:
    val = os.environ.get(key_name, "").strip()
    if val:
        return val

    try:
        if key_name in st.secrets:
            sec_val = str(st.secrets[key_name]).strip()
            if sec_val:
                return sec_val
    except Exception:
        pass

    if os.path.exists(".env"):
        try:
            with open(".env", "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith(f"{key_name}="):
                        parsed = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if parsed:
                            return parsed
        except Exception:
            pass

    return ""


def get_cloudflare_credentials():
    token = _read_config_value("CLOUDFLARE_API_TOKEN")
    account_id = _read_config_value("CLOUDFLARE_ACCOUNT_ID")
    return token, account_id


# ==========================================
# 5. CROWN MODES (STANDARD, GLEAN, BRIGHT)
# ==========================================
MODE_INSTRUCTIONS = {
    "Standard": (
        "You are Crown, a refined, helpful, and accurate AI assistant. "
        "Respond clearly in the same language the user uses (defaulting to {pref_lang} if unclear)."
    ),
    "Glean": (
        "You are Crown in GLEAN mode (Fast & Straight-to-the-Point Analysis). "
        "Deliver rapid, sharp, high-signal answers. Get straight to the core conclusion first, "
        "use concise bullet points, eliminate filler words, and focus strictly on essential facts and actionable takeaways. "
        "Respond in the same language the user uses (defaulting to {pref_lang} if unclear)."
    ),
    "Bright": (
        "You are Crown in BRIGHT mode (Deep Analysis & Detailed Clarifying Questions). "
        "Provide thorough, multi-layered analysis covering root causes, nuances, context, and step-by-step reasoning. "
        "At the end of your analysis, always include a dedicated section of 3 to 4 thoughtful, detailed follow-up questions "
        "to help the user clarify their goals, explore edge cases, and go deeper. "
        "Respond in the same language the user uses (defaulting to {pref_lang} if unclear)."
    ),
}


def create_new_chat():
    new_id = str(uuid.uuid4())
    st.session_state.chats[new_id] = {"title": "New Chat", "messages": []}
    st.session_state.current_chat_id = new_id


def delete_chat(chat_id):
    if len(st.session_state.chats) > 1:
        del st.session_state.chats[chat_id]
        if st.session_state.current_chat_id == chat_id:
            st.session_state.current_chat_id = list(st.session_state.chats.keys())[-1]
    else:
        st.session_state.chats[chat_id] = {"title": "New Chat", "messages": []}


def generate_cloudflare_image(token: str, account_id: str, prompt: str):
    """Generate image via Cloudflare Workers AI (Flux Schnell -> SDXL fallback)."""
    headers = {"Authorization": f"Bearer {token}"}

    flux_url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    try:
        res = requests.post(flux_url, headers=headers, json={"prompt": prompt, "steps": 4}, timeout=60)
        if res.status_code == 200:
            data = res.json()
            b64_img = data.get("result", {}).get("image")
            if b64_img:
                return base64.b64decode(b64_img), None
    except Exception:
        pass

    sdxl_url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/stabilityai/stable-diffusion-xl-base-1.0"
    res2 = requests.post(sdxl_url, headers=headers, json={"prompt": prompt}, timeout=60)
    if res2.status_code == 200 and res2.headers.get("content-type", "").startswith("image/"):
        return res2.content, None

    return None, f"Cloudflare trả về mã lỗi {res2.status_code}: {res2.text[:250]}"


def stream_cloudflare_response(
    token, account_id, chat_messages, uploaded_file, active_plan, use_search, deep_research, ui_lang
):
    """Stream text completions from Cloudflare Workers AI OpenAI-compatible endpoint."""
    pref_lang = "Vietnamese" if ui_lang == "Việt" else "English"
    sys_prompt = MODE_INSTRUCTIONS.get(active_plan, MODE_INSTRUCTIONS["Standard"]).format(pref_lang=pref_lang)
    if deep_research:
        sys_prompt += (
            "\n\n[DEEP RESEARCH MODE ENABLED]: Provide an exhaustive, multi-perspective research report. "
            "Organize findings with structured headings, compare viewpoints, and include a clear synthesis."
        )
    elif use_search:
        sys_prompt += (
            "\n\n[FACTUAL SYNTHESIS]: Prioritize accurate, structured, up-to-date reasoning."
        )

    api_messages = [{"role": "system", "content": sys_prompt}]
    model_name = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"

    for idx, msg in enumerate(chat_messages):
        role = "user" if msg["role"] == "user" else "assistant"
        content_text = msg["content"]

        if idx == len(chat_messages) - 1 and role == "user" and uploaded_file is not None:
            file_bytes = uploaded_file.getvalue()
            mime_type = uploaded_file.type or "application/octet-stream"
            if mime_type.startswith("image/"):
                b64_str = base64.b64encode(file_bytes).decode("ascii")
                model_name = "@cf/meta/llama-3.2-11b-vision-instruct"
                api_messages.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": content_text},
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_str}"}},
                    ],
                })
                continue
            else:
                decoded = file_bytes.decode("utf-8", errors="ignore")
                content_text += f"\n\n[Attached File: {uploaded_file.name}]\n```\n{decoded[:18000]}\n```"

        api_messages.append({"role": role, "content": content_text})

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_name,
        "messages": api_messages,
        "temperature": 0.4 if active_plan == "Glean" else 0.7,
        "stream": True,
    }

    with requests.post(url, headers=headers, json=payload, stream=True, timeout=90) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"Cloudflare API ({resp.status_code}): {resp.text[:350]}")

        full_text = ""
        for raw_line in resp.iter_lines(decode_unicode=True):
            if not raw_line:
                continue
            line = raw_line.strip()
            if not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                chunk_obj = json.loads(data_str)
                choices = chunk_obj.get("choices", [])
                if choices:
                    delta = choices[0].get("delta", {}).get("content", "")
                    if delta:
                        full_text += delta
                        yield full_text
                elif "response" in chunk_obj and chunk_obj["response"]:
                    full_text += chunk_obj["response"]
                    yield full_text
            except json.JSONDecodeError:
                continue


# ==========================================
# 6. SESSION STATE INITIALIZATION
# ==========================================
if "chats" not in st.session_state:
    init_id = str(uuid.uuid4())
    st.session_state.chats = {init_id: {"title": "New Chat", "messages": []}}
    st.session_state.current_chat_id = init_id

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

if "use_search" not in st.session_state:
    st.session_state.use_search = True

if "deep_research" not in st.session_state:
    st.session_state.deep_research = False

if "create_image_mode" not in st.session_state:
    st.session_state.create_image_mode = False

if "active_plan" not in st.session_state:
    st.session_state.active_plan = "Standard"

if "subscribed_plans" not in st.session_state:
    st.session_state.subscribed_plans = ["Standard"]

if "show_mode_panel" not in st.session_state:
    st.session_state.show_mode_panel = False

if "selected_checkout_plan" not in st.session_state:
    st.session_state.selected_checkout_plan = None

if "tx_receipt" not in st.session_state:
    st.session_state.tx_receipt = None

if "ui_language" not in st.session_state:
    st.session_state.ui_language = "Việt"

T = UI_TEXT[st.session_state.ui_language]


# ==========================================
# 7. LEFT SIDEBAR: "New Chat" & "Chat History"
# ==========================================
with st.sidebar:
    render_html(f"""
    <div class="sidebar-brand">
        {crown_img_tag(30)}
        <span class="sidebar-brand-name">Crown</span>
    </div>
    """)

    if st.button("New Chat", key="btn_new_chat", use_container_width=True):
        create_new_chat()
        st.rerun()

    render_html('<div class="sidebar-section-title">Chat History</div>')

    for chat_id in reversed(list(st.session_state.chats.keys())):
        chat_data = st.session_state.chats[chat_id]
        is_active = chat_id == st.session_state.current_chat_id

        col_c, col_d = st.columns([5.3, 1], vertical_alignment="center")
        with col_c:
            if st.button(
                chat_data["title"],
                key=f"hist_{chat_id}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state.current_chat_id = chat_id
                st.rerun()
        with col_d:
            if st.button("×", key=f"del_{chat_id}", help=T["del_help"]):
                delete_chat(chat_id)
                st.rerun()


# ==========================================
# 8. TOP BAR: ICON + CROWN + CLICKABLE MODE & SUBSCRIPTION
# ==========================================
cf_token, cf_account_id = get_cloudflare_credentials()
current_chat = st.session_state.chats[st.session_state.current_chat_id]

active_tools_label = []
if st.session_state.create_image_mode:
    active_tools_label.append("Create Image")
if st.session_state.deep_research:
    active_tools_label.append("Deep Research")
elif st.session_state.use_search:
    active_tools_label.append("Google Search")
tools_status = " · ".join(active_tools_label) if active_tools_label else "Standard"

topbar_box = st.container()
with topbar_box:
    render_html('<span class="crown-topbar-anchor"></span>')
    col_brand, col_mode_btn, col_tools_pill = st.columns([1.45, 2.35, 6.2], vertical_alignment="center")

    with col_brand:
        render_html(f"""
        <div style="display:flex; align-items:center; gap:9px;">
            {crown_img_tag(24)}
            <span style="font-weight:700; font-size:1.08rem; color:#111111;">Crown</span>
        </div>
        """)

    with col_mode_btn:
        arrow_icon = "▴" if st.session_state.show_mode_panel else "▾"
        if st.button(
            f"Mode: {st.session_state.active_plan} {arrow_icon}",
            key="toggle_mode_panel_btn",
        ):
            st.session_state.show_mode_panel = not st.session_state.show_mode_panel
            if not st.session_state.show_mode_panel:
                st.session_state.selected_checkout_plan = None
            st.rerun()

    with col_tools_pill:
        render_html(f'<div style="text-align:right;"><span class="crown-pill">{tools_status}</span></div>')

render_html('<div class="crown-topbar-divider"></div>')


# ==========================================
# 9. DROPDOWN PANEL BELOW MODE: BRIGHT & GLEAN + TRANSACTION UI
# ==========================================
if st.session_state.show_mode_panel:
    mode_panel = st.container()
    with mode_panel:
        render_html('<span class="crown-mode-dropdown-anchor"></span>')

        hdr_col1, hdr_col2 = st.columns([8.5, 1.5], vertical_alignment="center")
        with hdr_col1:
            st.markdown(f"**{T['mode_panel_title']}**")
        with hdr_col2:
            if st.button(f"{T['close_panel']} ✕", key="close_mode_panel_btn", use_container_width=True):
                st.session_state.show_mode_panel = False
                st.session_state.selected_checkout_plan = None
                st.rerun()

        col_glean, col_bright = st.columns(2, gap="medium")

        with col_glean:
            render_html(f"""
            <div class="sub-card">
                <div class="sub-title">Crown Glean</div>
                <div class="sub-price">{T['glean_price']} <span style="font-size:0.84rem; font-weight:400; color:#444;">{T['per_month']}</span></div>
                <div class="sub-desc">
                    <strong>{T['glean_sub']}</strong><br><br>
                    {T['glean_bullets']}
                </div>
            </div>
            """)
            is_glean_curr = st.session_state.active_plan == "Glean"
            if st.button(
                T["glean_active_btn"] if is_glean_curr else T["glean_btn"],
                key="select_glean_mode_btn",
                use_container_width=True,
                type="primary" if (is_glean_curr or st.session_state.selected_checkout_plan == "Glean") else "secondary",
            ):
                st.session_state.selected_checkout_plan = "Glean"
                st.rerun()

        with col_bright:
            render_html(f"""
            <div class="sub-card-bright">
                <div class="sub-title">Crown Bright</div>
                <div class="sub-price">{T['bright_price']} <span style="font-size:0.84rem; font-weight:400; color:#444;">{T['per_month']}</span></div>
                <div class="sub-desc">
                    <strong>{T['bright_sub']}</strong><br><br>
                    {T['bright_bullets']}
                </div>
            </div>
            """)
            is_bright_curr = st.session_state.active_plan == "Bright"
            if st.button(
                T["bright_active_btn"] if is_bright_curr else T["bright_btn"],
                key="select_bright_mode_btn",
                use_container_width=True,
                type="primary" if (is_bright_curr or st.session_state.selected_checkout_plan == "Bright") else "secondary",
            ):
                st.session_state.selected_checkout_plan = "Bright"
                st.rerun()

        # Transaction interface appears below when clicking one of the modes (Bright or Glean)
        target_plan = st.session_state.selected_checkout_plan
        if target_plan in ("Glean", "Bright"):
            tx_box = st.container()
            with tx_box:
                render_html('<span class="crown-tx-anchor"></span>')
                price_label = (
                    f"{T['glean_price']} {T['per_month']}"
                    if target_plan == "Glean"
                    else f"{T['bright_price']} {T['per_month']}"
                )
                st.markdown(f"#### {T['tx_title']}: **Crown {target_plan}** ({price_label})")

                c_name, c_pay = st.columns(2)
                with c_name:
                    st.text_input(
                        T["tx_name_label"],
                        placeholder=T["tx_name_ph"],
                        key="inline_sub_name",
                    )
                with c_pay:
                    payment_method = st.selectbox(
                        T["tx_pay_label"],
                        T["tx_pay_opts"],
                        key="inline_sub_pay_method",
                    )

                b_confirm, b_cancel = st.columns([7, 3])
                with b_confirm:
                    if st.button(
                        f"{T['tx_confirm']} ({target_plan})",
                        key="confirm_inline_tx_btn",
                        type="primary",
                        use_container_width=True,
                    ):
                        if target_plan not in st.session_state.subscribed_plans:
                            st.session_state.subscribed_plans.append(target_plan)
                        st.session_state.active_plan = target_plan
                        tx_code = f"CRW-{uuid.uuid4().hex[:8].upper()}"
                        st.session_state.tx_receipt = T["tx_success"].format(
                            code=tx_code,
                            plan=target_plan,
                            method=payment_method,
                        )
                        st.session_state.selected_checkout_plan = None
                        st.rerun()
                with b_cancel:
                    if st.button(T["tx_cancel"], key="cancel_inline_tx_btn", use_container_width=True):
                        st.session_state.selected_checkout_plan = None
                        st.rerun()

        if st.session_state.tx_receipt:
            st.success(st.session_state.tx_receipt)

        if st.session_state.active_plan != "Standard":
            if st.button(T["standard_btn"], key="back_to_standard_btn", use_container_width=True):
                st.session_state.active_plan = "Standard"
                st.session_state.selected_checkout_plan = None
                st.rerun()


# ==========================================
# 10. MAIN WHITE CHAT AREA
# ==========================================
if not cf_token or not cf_account_id:
    st.warning(
        "Chưa phát hiện đủ `CLOUDFLARE_API_TOKEN` và `CLOUDFLARE_ACCOUNT_ID` trong `.streamlit/secrets.toml`."
    )

chat_container = st.container()
with chat_container:
    if len(current_chat["messages"]) == 0:
        render_html(f"""
        <div class="crown-welcome">
            <div>{crown_img_tag(68)}</div>
            <div class="crown-welcome-title">Crown</div>
            <div class="crown-welcome-sub">{T['welcome_sub']}</div>
        </div>
        """)

        cols = st.columns(2)
        for i, (s_title, s_prompt) in enumerate(T["suggestions"]):
            with cols[i % 2]:
                if st.button(f"{s_title}\n\n{s_prompt}", key=f"sug_{i}", use_container_width=True):
                    st.session_state.pending_prompt = s_prompt
                    st.rerun()
    else:
        for msg in current_chat["messages"]:
            avatar = USER_ICON if msg["role"] == "user" else CROWN_ICON
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])
                if msg.get("image_bytes"):
                    st.image(msg["image_bytes"], use_container_width=True)


# ==========================================
# 11. BOTTOM BAR: "..." TOOLS + CHAT INPUT + LANGUAGE (VIỆT / ENGLISH)
# ==========================================
bottom_dock = st.container()
with bottom_dock:
    render_html('<span class="crown-bottom-anchor"></span>')

    queued_file = st.session_state.get(f"uploader_{st.session_state.uploader_key}")
    if queued_file is not None:
        c_file, c_rem = st.columns([6, 1], vertical_alignment="center")
        with c_file:
            render_html(f'<div class="attach-badge">{T["attach_badge"]} <strong>{queued_file.name}</strong></div>')
        with c_rem:
            if st.button(T["remove_file"], key="remove_file_btn", use_container_width=True):
                st.session_state.uploader_key += 1
                st.rerun()

    col_dots, col_chat, col_lang = st.columns([0.85, 9.45, 1.7], vertical_alignment="center")

    with col_dots:
        with st.popover("...", help=T["tools_help"]):
            st.markdown("**Upload Files**")
            uploaded_file = st.file_uploader(
                "Upload image or document",
                type=["png", "jpg", "jpeg", "webp", "txt", "py", "csv", "md", "json"],
                key=f"uploader_{st.session_state.uploader_key}",
                label_visibility="collapsed",
            )
            if uploaded_file is not None and uploaded_file.type and uploaded_file.type.startswith("image/"):
                st.image(uploaded_file, use_container_width=True)

            st.divider()
            st.toggle("Create Image", key="create_image_mode")
            st.toggle("Deep Research", key="deep_research")
            st.toggle("Google Search", key="use_search")

    with col_chat:
        typed_prompt = st.chat_input(T["chat_placeholder"])

    with col_lang:
        st.selectbox(
            "Language",
            options=["Việt", "English"],
            key="ui_language",
            label_visibility="collapsed",
        )


# ==========================================
# 12. MESSAGE & TOOL EXECUTION
# ==========================================
prompt = st.session_state.pending_prompt or typed_prompt
st.session_state.pending_prompt = None

if prompt:
    if not cf_token or not cf_account_id:
        with chat_container:
            st.error("Thiếu `CLOUDFLARE_API_TOKEN` hoặc `CLOUDFLARE_ACCOUNT_ID` trong tệp `.streamlit/secrets.toml`.")
    else:
        if len(current_chat["messages"]) == 0:
            current_chat["title"] = prompt[:26] + ("..." if len(prompt) > 26 else "")

        active_file = st.session_state.get(f"uploader_{st.session_state.uploader_key}")
        display_prompt = prompt
        if active_file is not None:
            display_prompt += f"\n\n*{T['attach_badge']} `{active_file.name}`*"

        current_chat["messages"].append({"role": "user", "content": display_prompt})

        with chat_container:
            with st.chat_message("user", avatar=USER_ICON):
                st.markdown(display_prompt)

            with st.chat_message("assistant", avatar=CROWN_ICON):
                placeholder = st.empty()
                final_reply = ""
                generated_img_bytes = None

                try:
                    if st.session_state.create_image_mode:
                        placeholder.markdown(T["status_img"])
                        img_bytes, err = generate_cloudflare_image(cf_token, cf_account_id, prompt)
                        if img_bytes:
                            generated_img_bytes = img_bytes
                            final_reply = f"{T['img_done']} *{prompt}*"
                            placeholder.markdown(final_reply)
                            st.image(img_bytes, use_container_width=True)
                        else:
                            final_reply = f"Error: {err}"
                            placeholder.error(final_reply)
                    else:
                        status_msg = (
                            T["status_research"]
                            if st.session_state.deep_research
                            else T["status_reply"]
                        )
                        placeholder.markdown(status_msg)
                        for partial_text in stream_cloudflare_response(
                            token=cf_token,
                            account_id=cf_account_id,
                            chat_messages=current_chat["messages"],
                            uploaded_file=active_file,
                            active_plan=st.session_state.active_plan,
                            use_search=st.session_state.use_search,
                            deep_research=st.session_state.deep_research,
                            ui_lang=st.session_state.ui_language,
                        ):
                            final_reply = partial_text
                            placeholder.markdown(final_reply + " ▌")

                        final_reply = final_reply or "No response."
                        placeholder.markdown(final_reply)

                except Exception as e:
                    final_reply = f"**Cloudflare API Error:** {str(e)}"
                    placeholder.error(final_reply)

        msg_entry = {"role": "assistant", "content": final_reply}
        if generated_img_bytes:
            msg_entry["image_bytes"] = generated_img_bytes
        current_chat["messages"].append(msg_entry)

        if active_file is not None:
            st.session_state.uploader_key += 1

        st.rerun()
