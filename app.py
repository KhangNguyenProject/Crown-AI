import os
import json
import uuid
import base64
import tempfile
import textwrap
from datetime import date
from functools import lru_cache
import requests
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageDraw

# ==========================================
# 1. CROWN VECTOR, SAFE HELPERS & AVATARS
# ==========================================
RESAMPLE_LANCZOS = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)

CROWN_PATHS = """
  <path d="M22 72 L10 35 L33 53 L36 22 L53 49 L60 15 L67 49 L84 22 L87 53 L110 35 L98 72 Q60 63 22 72 Z" fill="#D4A72C"/>
  <circle cx="9.5" cy="33" r="5.5" fill="#D4A72C"/><circle cx="35.5" cy="20" r="5.8" fill="#D4A72C"/>
  <circle cx="60" cy="12.5" r="6.2" fill="#D4A72C"/><circle cx="84.5" cy="20" r="5.8" fill="#D4A72C"/>
  <circle cx="110.5" cy="33" r="5.5" fill="#D4A72C"/>
  <path d="M23.5 75.5 Q60 66.5 96.5 75.5 L94.5 85.5 Q60 77.5 25.5 85.5 Z" fill="#D4A72C"/>
  <polygon points="60,72.8 68.5,76.8 60,80.8 51.5,76.8" fill="#E6C35C"/>
  <polygon points="41.5,74.8 48.5,78.2 41.5,81.6 34.5,78.2" fill="#E6C35C"/>
  <polygon points="78.5,74.8 85.5,78.2 78.5,81.6 71.5,78.2" fill="#E6C35C"/>
  <path d="M26.5 88.5 Q60 80.5 93.5 88.5 L92.2 92.8 Q60 85.2 27.8 92.8 Z" fill="#D4A72C"/>
"""

CROWN_PATHS_DARK = """
  <path d="M22 72 L10 35 L33 53 L36 22 L53 49 L60 15 L67 49 L84 22 L87 53 L110 35 L98 72 Q60 63 22 72 Z" fill="#181818"/>
  <circle cx="9.5" cy="33" r="5.5" fill="#181818"/><circle cx="35.5" cy="20" r="5.8" fill="#181818"/>
  <circle cx="60" cy="12.5" r="6.2" fill="#181818"/><circle cx="84.5" cy="20" r="5.8" fill="#181818"/>
  <circle cx="110.5" cy="33" r="5.5" fill="#181818"/>
  <path d="M23.5 75.5 Q60 66.5 96.5 75.5 L94.5 85.5 Q60 77.5 25.5 85.5 Z" fill="#181818"/>
  <polygon points="60,72.8 68.5,76.8 60,80.8 51.5,76.8" fill="#FFF3C4"/>
  <polygon points="41.5,74.8 48.5,78.2 41.5,81.6 34.5,78.2" fill="#FFF3C4"/>
  <polygon points="78.5,74.8 85.5,78.2 78.5,81.6 71.5,78.2" fill="#FFF3C4"/>
  <path d="M26.5 88.5 Q60 80.5 93.5 88.5 L92.2 92.8 Q60 85.2 27.8 92.8 Z" fill="#181818"/>
"""

CROWN_SVG_RAW = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 100" fill="none">'
    + CROWN_PATHS
    + '<polygon points="25.5,77.2 31.5,80.2 26.2,83.2" fill="#E6C35C"/>'
    + '<polygon points="94.5,77.2 88.5,80.2 93.8,83.2" fill="#E6C35C"/></svg>'
)

NEW_CHAT_ICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="34" height="22" viewBox="0 0 155 100" fill="none">'
    + CROWN_PATHS_DARK
    + '<g transform="translate(115,48) rotate(35)">'
    + '<rect x="0" y="0" width="9" height="28" rx="1.8" fill="#181818"/>'
    + '<rect x="0" y="5" width="9" height="3" fill="#FFF3C4"/>'
    + '<polygon points="0,28 9,28 4.5,37" fill="#181818"/></g></svg>'
)

STAR_SPARKLE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="34" height="34" '
    'style="display:block;width:34px;height:34px;overflow:visible;">'
    '<defs><radialGradient id="crownWhiteGoldGlow" cx="50%" cy="50%" r="50%">'
    '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="1"/>'
    '<stop offset="45%" stop-color="#FFFDF2" stop-opacity="0.95"/>'
    '<stop offset="78%" stop-color="#F6D975" stop-opacity="0.75"/>'
    '<stop offset="100%" stop-color="#D4A72C" stop-opacity="0"/>'
    '</radialGradient></defs>'
    '<circle cx="32" cy="32" r="25" fill="url(#crownWhiteGoldGlow)"/>'
    '<path d="M32 2 C33.7 22.6 41.4 30.3 62 32 C41.4 33.7 33.7 41.4 32 62 '
    'C30.3 41.4 22.6 33.7 2 32 C22.6 30.3 30.3 22.6 32 2 Z" fill="#FFFFFF"/>'
    '<path d="M32 9 C33.1 24.6 39.4 30.9 55 32 C39.4 33.1 33.1 39.4 32 55 '
    'C30.9 39.4 24.6 33.1 9 32 C24.6 30.9 30.9 24.6 32 9 Z" fill="#FFF7D6" opacity="0.92"/>'
    '</svg>'
)


def _svg_uri(svg: str) -> str:
    encoded = base64.b64encode(svg.strip().encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


CROWN_ICON_URI = _svg_uri(CROWN_SVG_RAW)
NEW_CHAT_ICON_URI = _svg_uri(NEW_CHAT_ICON_SVG)


def crown_img_tag(size: int) -> str:
    return (
        f'<img src="{CROWN_ICON_URI}" width="{size}" height="{size}" alt="Crown" '
        f'style="display:block;width:{size}px;height:{size}px;object-fit:contain;" />'
    )


def render_html(html_block: str):
    lines = [line.strip() for line in textwrap.dedent(html_block).strip().splitlines() if line.strip()]
    st.markdown("\n".join(lines), unsafe_allow_html=True)


def safe_columns(spec, **kwargs):
    try:
        return st.columns(spec, **kwargs)
    except TypeError:
        kwargs.pop("vertical_alignment", None)
        return st.columns(spec, **kwargs)


def safe_st_image(img_data):
    try:
        st.image(img_data, use_container_width=True)
    except TypeError:
        st.image(img_data, use_column_width=True)


@lru_cache(maxsize=1)
def _build_avatar_images():
    size = 256
    c_img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(c_img)
    d.ellipse([8, 8, size - 8, size - 8], fill=(253, 249, 236, 255), outline=(212, 167, 44, 255), width=8)
    gold, l_gold = (212, 167, 44, 255), (238, 203, 98, 255)
    scale, ox, oy = 1.48, 39.0, 52.0

    def pt(x: float, y: float):
        return (ox + x * scale, oy + y * scale)

    body = [
        (22, 72), (10, 35), (33, 53), (36, 22), (53, 49), (60, 15),
        (67, 49), (84, 22), (87, 53), (110, 35), (98, 72), (60, 65),
    ]
    d.polygon([pt(x, y) for x, y in body], fill=gold)
    for cx, cy, r in [(9.5, 33, 5.5), (35.5, 20, 5.8), (60, 12.5, 6.2), (84.5, 20, 5.8), (110.5, 33, 5.5)]:
        px, py = pt(cx, cy)
        pr = r * scale
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=gold)
    band1 = [(23.5, 75.5), (60, 68.5), (96.5, 75.5), (94.5, 85.5), (60, 78.5), (25.5, 85.5)]
    d.polygon([pt(x, y) for x, y in band1], fill=gold)
    for dx, dy, rx, ry in [(60, 76.8, 8.2, 3.8), (41.5, 78.2, 6.8, 3.2), (78.5, 78.2, 6.8, 3.2)]:
        d.polygon([pt(dx, dy - ry), pt(dx + rx, dy), pt(dx, dy + ry), pt(dx - rx, dy)], fill=l_gold)
    band2 = [(26.5, 88.5), (60, 81.8), (93.5, 88.5), (92.2, 92.8), (60, 86.2), (27.8, 92.8)]
    d.polygon([pt(x, y) for x, y in band2], fill=gold)
    crown_final = c_img.resize((128, 128), RESAMPLE_LANCZOS)

    s = 4
    u_img = Image.new("RGBA", (64 * s, 64 * s), (0, 0, 0, 0))
    du = ImageDraw.Draw(u_img)
    du.ellipse([2 * s, 2 * s, 62 * s, 62 * s], fill=(247, 239, 214, 255), outline=(212, 167, 44, 255), width=2 * s)
    du.ellipse([23 * s, 16 * s, 41 * s, 34 * s], fill=(34, 34, 34, 255))
    du.pieslice([13 * s, 37 * s, 51 * s, 68 * s], 180, 360, fill=(34, 34, 34, 255))
    user_final = u_img.resize((96, 96), RESAMPLE_LANCZOS)
    return crown_final, user_final


def get_avatar_paths():
    tmp_dir = tempfile.gettempdir()
    c_path = os.path.join(tmp_dir, "crown_assistant_avatar_v8.png")
    u_path = os.path.join(tmp_dir, "crown_user_avatar_v8.png")
    if not os.path.exists(c_path) or not os.path.exists(u_path):
        c_img, u_img = _build_avatar_images()
        c_img.save(c_path, format="PNG")
        u_img.save(u_path, format="PNG")
    return c_path, u_path


CROWN_ICON_PATH, USER_ICON_PATH = get_avatar_paths()

# ==========================================
# 2. PLAN TIERS & BILINGUAL TEXT
# ==========================================
PLAN_LIMITS = {
    "Standard": {"msg": 15, "img": 2, "history_window": 16, "deep_research": False},
    "Royal": {"msg": 1000, "img": 100, "history_window": 24, "deep_research": True},
    "Imperial": {"msg": 999999, "img": 300, "history_window": 32, "deep_research": True},
}

UI_TEXT = {
    "Việt": {
        "welcome_sub": "Tôi có thể hỗ trợ gì cho bạn hôm nay?",
        "chat_placeholder": "Nhập tin nhắn gửi Crown...",
        "attach_badge": "Tệp đính kèm:",
        "remove_file": "Gỡ tệp",
        "del_help": "Xóa lịch sử này",
        "tools_help": "Công cụ Crown",
        "status_btn": "✦ Status",
        "back_chat_top": "← Chat",
        "open_upgrade_btn": "Nâng cấp / Đổi gói Crown",
        "mode_panel_title": "Chọn gói Subscription & Cấp độ trí tuệ Crown",
        "close_panel": "Đóng",
        "standard_btn": "Quay về Standard (Miễn phí)",
        "per_month": "/ tháng",
        "royal_price": "199.000₫",
        "royal_sub": "Nâng cấp toàn diện & mở khóa đầy đủ công cụ",
        "royal_bullets": (
            "• <strong>1.000 tin nhắn</strong> & <strong>100 hình ảnh AI</strong> / tháng<br>"
            "• Mở khóa <strong>Deep Research</strong> & phân tích đa chiều sắc bén<br>"
            "• Bộ nhớ ngữ cảnh 24 lượt hội thoại liên tục<br>"
            "• Ưu tiên tốc độ phản hồi trên hạ tầng Cloudflare AI"
        ),
        "royal_btn": "Chọn Royal & Thanh toán",
        "royal_active_btn": "Đang dùng Royal (Gia hạn / Đổi)",
        "imperial_badge": "CAO CẤP NHẤT",
        "imperial_price": "399.000₫",
        "imperial_sub": "Trí tuệ cấp điều hành & không giới hạn tin nhắn",
        "imperial_bullets": (
            "• <strong>Không giới hạn tin nhắn</strong> & <strong>300 hình ảnh AI</strong> / tháng<br>"
            "• Chế độ <strong>Imperial Executive</strong>: lập lộ trình, ma trận rủi ro & phản biện sâu<br>"
            "• Ưu tiên cao nhất <strong>Deep Research</strong> + nhớ mạch dài 32 lượt<br>"
            "• Trải nghiệm sớm tính năng mới & hỗ trợ ưu tiên"
        ),
        "imperial_btn": "Nâng cấp Imperial",
        "imperial_active_btn": "Đang dùng Imperial (Gia hạn)",
        "tx_title": "Thanh toán kích hoạt gói",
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
        "length_notice": '\n\n*(Đã đạt giới hạn độ dài tối đa của lượt trả lời — gõ "tiếp tục" để xem phần còn lại)*',
        "quota_msg_reached": (
            "Bạn đã dùng hết **15/15 tin nhắn miễn phí** hôm nay của gói **Standard**. "
            "Hãy nâng cấp lên **Crown Royal** hoặc **Crown Imperial** ở thanh phía trên."
        ),
        "quota_img_reached": (
            "Bạn đã dùng hết hạn mức tạo ảnh của gói **{plan}** ({used}/{limit} ảnh). "
            "Nâng cấp gói cao hơn để tiếp tục."
        ),
        "research_locked": (
            "Tính năng **Deep Research** dành riêng cho gói **Crown Royal** và **Crown Imperial**. "
            "Hãy tắt Deep Research hoặc nâng cấp gói ở thanh phía trên."
        ),
        "holo_tools_btn": "⚙ Công cụ",
        "holo_preview_note": "Xem trước gói {plan} (Gói đang dùng: Crown {real})",
        "holo_engine_ok": "CLOUDFLARE AI · ONLINE",
        "holo_engine_warn": "CHƯA CÓ API SECRETS",
        "holo_hint": "Kéo chuột xoay 360° • Cuộn thu phóng • Bấm nút quỹ đạo để xem chi tiết",
        "holo_pause": "Tạm dừng",
        "holo_resume": "Tiếp tục",
        "holo_reset": "Đặt lại góc",
        "holo_full": "⛶ Toàn màn",
        "holo_exit_full": "⤫ Thu nhỏ",
        "holo_unlimited": "Không giới hạn",
        "holo_ctx_unit": "lượt",
        "holo_controls_title": "Bật / tắt nhanh mô-đun AI",
        "st_on": "ĐANG BẬT",
        "st_ready": "SẴN SÀNG",
        "st_locked": "ROYAL+",
        "holo_nodes": {
            "msg": ("Tin nhắn", "Hạn mức hội thoại theo gói đang chọn"),
            "img": ("Ảnh AI", "Tạo ảnh độ phân giải cao bằng Flux / SDXL"),
            "ctx": ("Bộ nhớ", "Số lượt hội thoại liên tục được AI ghi nhớ"),
            "core": ("Llama 3.3 70B", "Lõi hội thoại streaming 4.096 tokens chống ngắt câu"),
            "research": ("Deep Research", "Phân tích đa tầng, bóc tách rủi ro & lập báo cáo"),
            "search": ("Google Search", "Tổng hợp thông tin có cấu trúc & cập nhật"),
            "vision": ("Vision & Files", "Đọc ảnh (Llama 3.2 Vision), code & tệp dữ liệu"),
            "title": ("Auto Topic", "Llama 3.1 8B tự động đặt tên cuộc trò chuyện"),
        },
        "suggestions": [
            ("Tóm tắt kiến thức trọng tâm", "Tóm tắt ngắn gọn các xu hướng ứng dụng AI nổi bật hiện nay."),
            ("Phân tích ý tưởng dự án", "Phân tích ưu nhược điểm và lộ trình triển khai một ứng dụng web trợ lý AI."),
            ("Viết & tối ưu code Python", "Viết một đoạn code Python sạch để xử lý và lọc dữ liệu từ file CSV."),
            ("So sánh Royal & Imperial", "So sánh quyền lợi giữa hai gói nâng cấp Crown Royal và Crown Imperial."),
        ],
    },
    "English": {
        "welcome_sub": "How can I assist you today?",
        "chat_placeholder": "Send a message to Crown...",
        "attach_badge": "Attached file:",
        "remove_file": "Remove",
        "del_help": "Delete chat",
        "tools_help": "Crown Tools",
        "status_btn": "✦ Status",
        "back_chat_top": "← Chat",
        "open_upgrade_btn": "Upgrade / Change Crown Plan",
        "mode_panel_title": "Select Subscription Plan & Crown Intelligence Tier",
        "close_panel": "Close",
        "standard_btn": "Switch to Standard (Free)",
        "per_month": "/ month",
        "royal_price": "$8.99",
        "royal_sub": "Full-featured upgrade with all tools unlocked",
        "royal_bullets": (
            "• <strong>1,000 messages</strong> & <strong>100 AI images</strong> / month<br>"
            "• Unlocks <strong>Deep Research</strong> & multi-angle synthesis<br>"
            "• Extended 24-turn conversation context window<br>"
            "• Priority response speed on Cloudflare AI"
        ),
        "royal_btn": "Select Royal & Checkout",
        "royal_active_btn": "Active: Royal (Renew / Manage)",
        "imperial_badge": "FLAGSHIP TIER",
        "imperial_price": "$17.99",
        "imperial_sub": "Executive-grade reasoning & unlimited messaging",
        "imperial_bullets": (
            "• <strong>Unlimited messages</strong> & <strong>300 AI images</strong> / month<br>"
            "• <strong>Imperial Executive AI</strong>: strategic blueprints, risk matrices & deep critique<br>"
            "• Top-priority <strong>Deep Research</strong> + 32-turn deep memory<br>"
            "• Early access to new capabilities & priority support"
        ),
        "imperial_btn": "Upgrade to Imperial",
        "imperial_active_btn": "Active: Imperial (Renew)",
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
        "length_notice": '\n\n*(Reached maximum response length — type "continue" to see the rest)*',
        "quota_msg_reached": (
            "You have reached today's **15/15 free messages** on **Crown Standard**. "
            "Upgrade to **Crown Royal** or **Crown Imperial** above."
        ),
        "quota_img_reached": (
            "You have reached your AI image limit on **Crown {plan}** ({used}/{limit} images). "
            "Upgrade to generate more."
        ),
        "research_locked": (
            "**Deep Research** is exclusive to **Crown Royal** and **Crown Imperial**. "
            "Toggle off Deep Research or upgrade above."
        ),
        "holo_tools_btn": "⚙ Tools",
        "holo_preview_note": "Previewing {plan} (Active plan: Crown {real})",
        "holo_engine_ok": "CLOUDFLARE AI · ONLINE",
        "holo_engine_warn": "API SECRETS MISSING",
        "holo_hint": "Drag to orbit 360° • Scroll to zoom • Click any orbiting node to inspect",
        "holo_pause": "Pause",
        "holo_resume": "Resume",
        "holo_reset": "Reset",
        "holo_full": "⛶ Fullscreen",
        "holo_exit_full": "⤫ Exit Full",
        "holo_unlimited": "Unlimited",
        "holo_ctx_unit": "turns",
        "holo_controls_title": "Quick AI Module Controls",
        "st_on": "ACTIVE",
        "st_ready": "READY",
        "st_locked": "ROYAL+",
        "holo_nodes": {
            "msg": ("Messages", "Conversation message quota for the selected tier"),
            "img": ("AI Images", "High-speed image synthesis via Flux / SDXL"),
            "ctx": ("Memory", "Continuous conversation turns retained in context"),
            "core": ("Llama 3.3 70B", "4,096-token streaming engine with cutoff protection"),
            "research": ("Deep Research", "Multi-layered analysis, risk matrix & deep synthesis"),
            "search": ("Google Search", "Structured, up-to-date factual synthesis mode"),
            "vision": ("Vision & Files", "Reads images (Llama 3.2 Vision), code & text files"),
            "title": ("Auto Topic", "Llama 3.1 8B automatic conversation title generator"),
        },
        "suggestions": [
            ("Key AI Trends Summary", "Summarize the most impactful practical AI trends right now."),
            ("Project Roadmap Analysis", "Analyze pros, cons, and a launch roadmap for an AI web assistant."),
            ("Clean Python Data Script", "Write a clean Python script to parse and filter records from a CSV file."),
            ("Compare Royal & Imperial", "Compare the benefits of Crown Royal and Crown Imperial."),
        ],
    },
}

# ==========================================
# 3. PAGE CONFIG & SESSION STATE
# ==========================================
st.set_page_config(
    page_title="Crown",
    page_icon=CROWN_ICON_PATH,
    layout="wide",
    initial_sidebar_state="expanded",
)

just_played_splash = not st.session_state.get("splash_played", False)
if just_played_splash:
    st.session_state.splash_played = True

if "chats" not in st.session_state or not st.session_state.chats:
    init_id = str(uuid.uuid4())
    st.session_state.chats = {init_id: {"title": "New Chat", "messages": []}}
    st.session_state.current_chat_id = init_id

today_str = str(date.today())
defaults = {
    "pending_prompt": None,
    "uploader_key": 0,
    "use_search": True,
    "deep_research": False,
    "create_image_mode": False,
    "active_plan": "Standard",
    "subscribed_plans": ["Standard"],
    "show_mode_panel": False,
    "selected_checkout_plan": None,
    "tx_receipt": None,
    "ui_language": "Việt",
    "usage_date": today_str,
    "msg_used": 0,
    "img_used": 0,
    "active_view": "chat",
    "holo_preview_tier": None,
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)

if st.session_state.active_plan not in PLAN_LIMITS:
    st.session_state.active_plan = "Standard"
if st.session_state.active_view not in ("chat", "hologram"):
    st.session_state.active_view = "chat"
if st.session_state.usage_date != today_str:
    st.session_state.usage_date = today_str
    st.session_state.msg_used = 0
    st.session_state.img_used = 0
if st.session_state.current_chat_id not in st.session_state.chats:
    st.session_state.current_chat_id = list(st.session_state.chats.keys())[-1]

active_lang = st.session_state.get("ui_language", "Việt")
if active_lang not in UI_TEXT:
    active_lang = "Việt"
T = UI_TEXT[active_lang]

is_hologram_view = st.session_state.active_view == "hologram"

# ==========================================
# 4. CORE & CENTERED FULLSCREEN HOLOGRAM CSS
# ==========================================
CUSTOM_CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&subset=vietnamese&display=swap');
:root { color-scheme: light !important; }
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background-color:#FFFFFF !important;
  color:#111111 !important;
  font-family:'Inter',system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif !important;
}
[data-testid="stHeader"] {
  background-color:rgba(255,255,255,0.92) !important;
  border-bottom:1px solid #F1E9D2 !important;
}
.stMainBlockContainer, [data-testid="stMainBlockContainer"], [data-testid="stAppViewBlockContainer"], .block-container {
  max-width:920px !important;
  margin:0 auto !important;
  padding-top:1.25rem !important;
  padding-bottom:1rem !important;
  min-height:94vh;
  display:flex;
  flex-direction:column;
}

/* SIDEBAR */
[data-testid="stSidebar"] { background-color:#FCFBF7 !important; border-right:1px solid #EFE5C8 !important; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label, [data-testid="stSidebar"] button {
  color:#111111 !important; line-height:1.4 !important;
}
.sidebar-brand { display:flex; align-items:center; gap:10px; padding:4px 2px 12px 2px; }
.sidebar-brand-name { font-size:1.3rem; font-weight:700; color:#111111 !important; letter-spacing:-0.3px; }
.sidebar-section-title { font-size:0.78rem; font-weight:700; color:#5C5338 !important; text-transform:uppercase; letter-spacing:0.5px; margin:16px 0 8px 4px; }
[data-testid="stSidebar"] div.stButton:first-of-type > button {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 55%, #C1921B 100%) !important;
  border:1px solid #A87D12 !important;
  border-radius:12px !important;
  color:#111111 !important;
  font-weight:700 !important;
  padding:0.58rem 0.9rem !important;
  display:flex !important;
  align-items:center !important;
  justify-content:flex-start !important;
  gap:8px !important;
  box-shadow:0 2px 8px rgba(212,167,44,0.28) !important;
}
[data-testid="stSidebar"] div.stButton:first-of-type > button::before {
  content:""; display:inline-block; width:30px; height:20px;
  background-image:url("__NEW_CHAT_ICON_URI__");
  background-size:contain; background-repeat:no-repeat; background-position:center; flex-shrink:0;
}
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button {
  background-color:transparent !important; border:1px solid transparent !important; border-radius:10px !important;
  color:#1A1A1A !important; text-align:left !important; justify-content:flex-start !important;
  padding:0.45rem 0.75rem !important; font-size:0.88rem !important; font-weight:400 !important;
}
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button:hover { background-color:#F5E5B2 !important; }
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button[kind="primary"] {
  background:linear-gradient(135deg, #EED278 0%, #D4A72C 100%) !important;
  border-color:#B58917 !important; color:#111111 !important; font-weight:600 !important;
}

/* TOP BAR & HOLOGRAPHIC STATUS BUTTON (LEAF CONTAINER ONLY) */
.crown-topbar-divider { border-bottom:1px solid #F2EAD3; margin:0.45rem 0 0.75rem 0; }
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) div.stButton > button {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C2941D 100%) !important;
  border:1px solid #A87D12 !important;
  border-radius:999px !important;
  color:#111111 !important;
  font-size:0.82rem !important;
  font-weight:700 !important;
  padding:0.28rem 0.9rem !important;
  min-height:35px !important;
  line-height:1.35 !important;
  box-shadow:0 2px 6px rgba(212,167,44,0.24) !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) div[data-testid="column"]:last-of-type div.stButton > button,
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) div[data-testid="stColumn"]:last-of-type div.stButton > button {
  background:linear-gradient(125deg, #FFF5C8 0%, #E7C254 32%, #8BE8FF 68%, #DFB6FF 100%) !important;
  background-size:230% 230% !important;
  animation:holoBtnFlow 4s ease infinite !important;
  border:1.3px solid #B58917 !important;
  color:#111111 !important;
  box-shadow:0 2px 14px rgba(139,232,255,0.48), 0 0 10px rgba(212,167,44,0.34) !important;
}
@keyframes holoBtnFlow {
  0% { background-position:0% 50%; }
  50% { background-position:100% 50%; }
  100% { background-position:0% 50%; }
}

/* SUBSCRIPTION DROPDOWN (LEAF CONTAINER ONLY) */
div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-mode-dropdown-anchor)) {
  background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:16px !important;
  padding:1.1rem 1.25rem 1.2rem 1.25rem !important; margin-bottom:1rem !important;
  box-shadow:0 10px 28px rgba(212,167,44,0.16) !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-tx-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-tx-anchor)) {
  background-color:#FCF9F0 !important; border:1.5px solid #D4A72C !important; border-radius:14px !important;
  padding:1rem 1.15rem !important; margin-top:0.75rem !important;
}
.sub-card { background-color:#FCF9F0; border:1.2px solid #E4CD88; border-radius:14px; padding:1rem 1.15rem; margin-bottom:0.65rem; min-height:225px; }
.sub-card-imperial {
  background:linear-gradient(155deg, #FFFDF6 0%, #F9E9B8 100%);
  border:2px solid #B58917; border-radius:14px; padding:1rem 1.15rem; margin-bottom:0.65rem; min-height:225px;
  box-shadow:0 6px 18px rgba(212,167,44,0.2);
}
.imperial-tag {
  display:inline-block; font-size:0.68rem; font-weight:700; letter-spacing:0.6px; color:#111111;
  background:linear-gradient(135deg, #F3D574 0%, #D4A72C 100%); border:1px solid #9E740D;
  border-radius:999px; padding:2px 9px; margin-left:6px; vertical-align:middle;
}
.sub-title { font-size:1.12rem; font-weight:700; color:#111111; margin-bottom:0.15rem; }
.sub-price { font-size:1.3rem; font-weight:700; color:#9A740E; margin-bottom:0.45rem; }
.sub-desc { font-size:0.87rem; color:#222222; line-height:1.55; }
.quota-strip { font-size:0.8rem; color:#4A4228; background:#FCF9F0; border:1px solid #EAD8A4; border-radius:10px; padding:6px 12px; margin-bottom:0.75rem; }

/* MAIN BUTTONS & CHAT */
.stMainBlockContainer div.stButton > button {
  background:linear-gradient(135deg, #F4DF95 0%, #E4BE53 60%, #D4A72C 100%) !important;
  color:#111111 !important; border:1px solid #B88B18 !important; border-radius:12px !important;
  font-weight:600 !important; line-height:1.45 !important; box-shadow:0 2px 6px rgba(212,167,44,0.18) !important;
}
.stMainBlockContainer div.stButton > button:hover {
  background:linear-gradient(135deg, #F8E8AE 0%, #EBC864 60%, #DCB135 100%) !important;
  border-color:#9A720E !important; box-shadow:0 4px 12px rgba(212,167,44,0.32) !important;
}
.stMainBlockContainer div.stButton > button[kind="primary"] {
  background:linear-gradient(135deg, #E8C558 0%, #D4A72C 55%, #BE8F17 100%) !important;
  border:1px solid #9E740D !important; color:#111111 !important; font-weight:700 !important;
  box-shadow:0 3px 10px rgba(212,167,44,0.34) !important;
}
.crown-welcome { text-align:center; padding:2.6rem 1rem 1.4rem 1rem; }
.crown-welcome-slot { width:74px; height:74px; margin:0 auto 0.85rem auto; display:flex; justify-content:center; align-items:center; }
@keyframes crownSlotFallbackReveal { to { opacity: 1; } }
.crown-welcome-slot-delayed { opacity:0; animation:crownSlotFallbackReveal 0.12s linear 3.85s forwards; }
.crown-welcome-sub { font-size:1rem; color:#4A4A4A; margin-bottom:1.4rem; line-height:1.5; }
[data-testid="stChatMessage"] { background-color:#FFFFFF !important; color:#111111 !important; border:none !important; padding:0.85rem 0.25rem !important; line-height:1.6 !important; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li, [data-testid="stChatMessage"] span, [data-testid="stChatMessage"] h1, [data-testid="stChatMessage"] h2, [data-testid="stChatMessage"] h3 { color:#111111 !important; line-height:1.6 !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background-color:#FCF9F0 !important; border:1px solid #EFE4C4 !important; border-radius:16px !important; padding:0.85rem 1.15rem !important; margin:0.45rem 0 !important; }
[data-testid="stChatMessageAvatarAssistant"] img, [data-testid="stChatMessageAvatarUser"] img { object-fit:contain !important; border-radius:50% !important; }

/* BOTTOM COMPOSER (LEAF CONTAINER ONLY) */
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-bottom-anchor)) {
  position:sticky !important; bottom:0 !important; background-color:#FFFFFF !important;
  border-top:1px solid #F3ECD8 !important; padding:0.85rem 0 !important; margin-top:auto !important; z-index:99 !important;
}
div[data-testid="stPopover"] > button {
  width:44px !important; height:44px !important; min-height:44px !important; border-radius:12px !important;
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C1921B 100%) !important;
  border:1px solid #A87D12 !important; color:#111111 !important; font-size:1.1rem !important; font-weight:700 !important;
  padding:0 !important; display:flex !important; align-items:center !important; justify-content:center !important;
}
div[data-testid="stPopover"] > button svg { display:none !important; }
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-bottom-anchor)) div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C1921B 100%) !important;
  border:1px solid #A87D12 !important; border-radius:12px !important; min-height:46px !important;
  color:#111111 !important; font-weight:700 !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-bottom-anchor)) div[data-testid="stSelectbox"] span,
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-bottom-anchor)) div[data-testid="stSelectbox"] svg { color:#111111 !important; fill:#111111 !important; }
[data-testid="stPopoverBody"] { background-color:#FFFFFF !important; border:1px solid #D4A72C !important; border-radius:14px !important; color:#111111 !important; z-index:99999 !important; }
[data-testid="stChatInput"] { background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:14px !important; }
[data-testid="stChatInput"] textarea { color:#111111 !important; background-color:#FFFFFF !important; }
[data-testid="stChatInputSubmitButton"] { background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #BE8F17 100%) !important; border:1px solid #A87D12 !important; border-radius:10px !important; }
[data-testid="stChatInputSubmitButton"] svg { fill:#111111 !important; color:#111111 !important; }
.attach-badge { display:inline-block; background:linear-gradient(135deg, #F5E2A1 0%, #E6C35A 100%); border:1px solid #C4961E; color:#111111; border-radius:8px; padding:4px 10px; font-size:0.82rem; font-weight:600; margin-bottom:6px; }

/* SPLASH OVERLAY */
.crown-splash-bg { position:fixed; inset:0; background:#FFFFFF !important; z-index:9999998; pointer-events:none; will-change:opacity; }
.crown-splash-anchor { position:fixed; left:50vw; top:50vh; width:74px; height:74px; margin-left:-37px; margin-top:-37px; z-index:9999999; pointer-events:none; will-change:transform; }
.crown-splash-icon { position:relative; z-index:2; width:74px; height:74px; background:#FFFFFF; display:flex; align-items:center; justify-content:center; will-change:transform,opacity; }
.crown-splash-glint-mask {
  position:absolute; inset:0; pointer-events:none; overflow:hidden;
  -webkit-mask-image:url("__CROWN_ICON_URI__"); mask-image:url("__CROWN_ICON_URI__");
  -webkit-mask-size:contain; mask-size:contain; -webkit-mask-repeat:no-repeat; mask-repeat:no-repeat;
  -webkit-mask-position:center; mask-position:center;
}
.crown-splash-glint-beam {
  position:absolute; top:-20%; left:-65%; width:58%; height:140%;
  background:linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.48) 28%, rgba(255,255,255,1) 50%, rgba(255,255,255,0.48) 72%, rgba(255,255,255,0) 100%);
  transform:translate3d(-70px,0,0) skewX(-24deg);
}
.crown-splash-star {
  position:absolute; top:-9px; right:-9px; width:34px; height:34px; z-index:4; pointer-events:none;
  opacity:0; transform:scale(0) rotate(-18deg);
  filter:drop-shadow(0 0 6px rgba(255,255,255,0.95)) drop-shadow(0 0 11px rgba(212,167,44,0.85));
}
.crown-splash-word-clip {
  position:absolute; left:50%; top:76px; transform:translateX(-50%);
  padding:2px 14px 6px 14px; display:flex; justify-content:center; overflow:hidden; pointer-events:none; z-index:1;
}
.crown-splash-word {
  font-family:'Inter',system-ui,-apple-system,sans-serif; font-size:2.45rem; font-weight:700;
  letter-spacing:-0.6px; color:#111111 !important; white-space:nowrap;
  opacity:0; transform:translate3d(0,-115%,0);
}
iframe[height="0"] { display:block; height:0 !important; width:0 !important; border:0 !important; }
div[data-testid="stElementContainer"]:has(iframe[height="0"]) { height:0 !important; margin:0 !important; padding:0 !important; overflow:hidden !important; }
</style>
""".replace("__NEW_CHAT_ICON_URI__", NEW_CHAT_ICON_URI).replace("__CROWN_ICON_URI__", CROWN_ICON_URI)

render_html(CUSTOM_CSS)

if is_hologram_view:
    HOLO_FULLSCREEN_CSS = r"""
    <style>
    html, body, #root, .stApp,
    [data-testid="stApp"],
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    section.main {
      background-color:#030812 !important;
      overflow:hidden !important;
      margin:0 !important;
      padding:0 !important;
      left:0 !important;
      right:0 !important;
      width:100vw !important;
      max-width:100vw !important;
      min-width:100vw !important;
      height:100vh !important;
      transform:none !important;
      filter:none !important;
      backdrop-filter:none !important;
      perspective:none !important;
      contain:none !important;
    }
    [data-testid="stSidebar"],
    section[data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"],
    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    footer {
      display:none !important;
      width:0 !important;
      min-width:0 !important;
      max-width:0 !important;
      flex:0 0 0 !important;
    }
    .stMainBlockContainer,
    [data-testid="stMainBlockContainer"],
    [data-testid="stAppViewBlockContainer"],
    .block-container {
      max-width:100vw !important;
      min-width:100vw !important;
      width:100vw !important;
      min-height:100vh !important;
      padding:0 !important;
      margin:0 !important;
      left:0 !important;
      transform:none !important;
      backdrop-filter:none !important;
      contain:none !important;
    }

    /* Dead-Center Full-Viewport Hologram Iframe (0,0 -> 100vw x 100vh) */
    iframe[title="st.iframe"],
    iframe[data-testid="stIFrame"],
    div[data-testid="stCustomComponentV1"] iframe,
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-stage-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-stage-anchor)) iframe,
    iframe[height="800"] {
      position:fixed !important;
      inset:0 !important;
      top:0 !important;
      left:0 !important;
      right:0 !important;
      bottom:0 !important;
      width:100vw !important;
      min-width:100vw !important;
      max-width:100vw !important;
      height:100vh !important;
      min-height:100vh !important;
      max-height:100vh !important;
      border:0 !important;
      margin:0 !important;
      padding:0 !important;
      transform:none !important;
      z-index:10 !important;
      display:block !important;
    }

    /* Floating Glass Top Bar — STRICTLY LEAF CONTAINER ONLY so root stVerticalBlock is NEVER shifted */
    @keyframes holoHudDropIn {
      from { opacity:0; transform:translate3d(-50%, -26px, 0); }
      to { opacity:1; transform:translate3d(-50%, 0, 0); }
    }
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) {
      position:fixed !important;
      top:14px !important;
      left:50% !important;
      right:auto !important;
      transform:translate3d(-50%, 0, 0) !important;
      margin:0 !important;
      z-index:500 !important;
      width:min(94vw, 760px) !important;
      background:rgba(8, 14, 28, 0.72) !important;
      backdrop-filter:blur(14px) !important;
      -webkit-backdrop-filter:blur(14px) !important;
      border:1px solid rgba(244, 212, 110, 0.48) !important;
      border-radius:999px !important;
      padding:6px 12px !important;
      box-shadow:0 8px 30px rgba(0, 0, 0, 0.45), 0 0 18px rgba(116, 224, 255, 0.16) !important;
      animation:holoHudDropIn 0.7s cubic-bezier(0.22, 1, 0.36, 1) 0.15s both !important;
    }
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div.stButton > button {
      border-radius:999px !important;
      min-height:36px !important;
      padding:0.25rem 0.75rem !important;
      font-size:0.82rem !important;
      font-weight:700 !important;
    }
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div.stButton > button[kind="secondary"] {
      background:rgba(16, 26, 48, 0.78) !important;
      color:#EAF6FF !important;
      border:1px solid rgba(132, 232, 255, 0.45) !important;
      box-shadow:none !important;
    }
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div.stButton > button[kind="secondary"]:hover {
      background:rgba(212, 167, 44, 0.28) !important;
      border-color:#FFE082 !important;
      color:#FFFFFF !important;
    }
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div[data-testid="stPopover"] > button {
      width:100% !important;
      height:36px !important;
      min-height:36px !important;
      border-radius:999px !important;
      font-size:0.82rem !important;
      padding:0 0.75rem !important;
    }

    /* Floating Upgrade Modal Over Fullscreen Hologram (LEAF CONTAINER ONLY) */
    div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-mode-dropdown-anchor)) {
      position:fixed !important;
      top:76px !important;
      left:50% !important;
      transform:translateX(-50%) !important;
      width:min(94vw, 840px) !important;
      max-height:calc(100vh - 96px) !important;
      overflow-y:auto !important;
      z-index:650 !important;
      box-shadow:0 18px 50px rgba(0, 0, 0, 0.65) !important;
    }
    </style>
    """
    render_html(HOLO_FULLSCREEN_CSS)

# ==========================================
# 5. INTERACTIVE FULLSCREEN 3D HOLOGRAM ENGINE
# ==========================================
HOLOGRAM_3D_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1.0" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&subset=vietnamese&display=swap');
  * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-user-select: none; }
  html, body {
    width: 100%; height: 100%; overflow: hidden;
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    background: #030812;
  }
  #holo-root {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    cursor: grab;
    touch-action: none;
    opacity: 0;
    transform: scale(0.95);
    transition: opacity 0.85s cubic-bezier(0.22, 1, 0.36, 1), transform 1.05s cubic-bezier(0.22, 1, 0.36, 1);
  }
  #holo-root.holo-ready {
    opacity: 1;
    transform: scale(1);
  }
  #holo-root.holo-exiting {
    opacity: 0 !important;
    transform: scale(0.91) !important;
    transition: opacity 0.45s cubic-bezier(0.4, 0, 0.2, 1), transform 0.5s cubic-bezier(0.4, 0, 0.2, 1) !important;
  }
  #holo-root:active { cursor: grabbing; }

  .tier-standard {
    background: radial-gradient(circle at 50% 48%, #0E233A 0%, #071324 52%, #030812 100%);
  }
  .tier-royal {
    background: radial-gradient(circle at 50% 48%, #1F1948 0%, #100D2A 54%, #060512 100%);
  }
  .tier-imperial {
    background: radial-gradient(circle at 50% 48%, #261B06 0%, #0E0B06 50%, #040406 100%);
  }

  .holo-scanlines {
    position: absolute; inset: 0; z-index: 2; pointer-events: none;
    background: repeating-linear-gradient(
      180deg,
      rgba(255,255,255,0.025) 0px,
      rgba(255,255,255,0.025) 1px,
      transparent 2px,
      transparent 4px
    );
  }
  .holo-laser {
    position: absolute; left: 0; right: 0; height: 110px; top: -120px; z-index: 3; pointer-events: none;
    background: linear-gradient(180deg, transparent 0%, rgba(124,232,255,0.12) 48%, rgba(255,224,130,0.2) 52%, transparent 100%);
    animation: laserSweep 5.8s linear infinite;
  }
  @keyframes laserSweep {
    0% { transform: translateY(0); opacity: 0; }
    10% { opacity: 1; }
    90% { opacity: 1; }
    100% { transform: translateY(115vh); opacity: 0; }
  }

  canvas.layer-canvas {
    position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; display: block;
  }
  #cv-back { z-index: 5; }
  #cv-crown { z-index: 12; }
  #cv-front { z-index: 16; }

  #nodes-layer {
    position: absolute; inset: 0; pointer-events: none;
  }
  .holo-node {
    position: absolute;
    left: 0; top: 0;
    pointer-events: auto;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 7px 13px 7px 10px;
    border-radius: 999px;
    background: rgba(10, 18, 34, 0.72);
    border: 1.2px solid rgba(128, 232, 255, 0.58);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    color: #F6FAFF;
    white-space: nowrap;
    box-shadow: 0 0 18px rgba(96, 220, 255, 0.25), inset 0 0 12px rgba(255, 255, 255, 0.06);
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
    will-change: transform, opacity;
  }
  .holo-node:hover, .holo-node.selected {
    border-color: #FFE082;
    box-shadow: 0 0 26px rgba(255, 218, 102, 0.65), inset 0 0 14px rgba(255, 224, 130, 0.22);
  }
  .holo-node.state-on { border-color: rgba(246, 212, 104, 0.85); }
  .holo-node.state-ready { border-color: rgba(114, 230, 255, 0.75); }
  .holo-node.state-locked { border-color: rgba(175, 184, 200, 0.45); background: rgba(16, 18, 26, 0.68); }

  .node-orb { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
  .state-on .node-orb { background: #FFD86B; box-shadow: 0 0 10px #FFD86B, 0 0 16px #FFAE00; }
  .state-ready .node-orb { background: #6EEBFF; box-shadow: 0 0 10px #6EEBFF; }
  .state-locked .node-orb { background: #94A3B8; box-shadow: 0 0 6px #94A3B8; }

  .node-text { display: flex; flex-direction: column; line-height: 1.15; }
  .node-title { font-size: 12px; font-weight: 700; letter-spacing: 0.2px; color: #FFFFFF; }
  .node-val { font-size: 11px; font-weight: 600; color: #9DEFFF; margin-top: 1px; }
  .state-on .node-val { color: #FFE184; }
  .state-locked .node-val { color: #CBD5E1; }

  .hud-preview-banner {
    position: absolute; top: 76px; left: 50%; transform: translateX(-50%);
    z-index: 30; pointer-events: none;
    font-size: 11.5px; font-weight: 600; color: #FFE699;
    background: rgba(14, 20, 38, 0.74);
    border: 1px solid rgba(246, 212, 104, 0.55);
    padding: 5px 14px; border-radius: 999px; backdrop-filter: blur(8px);
    display: none;
  }
  .hud-preview-banner.show { display: block; }

  .hud-top-left {
    position: absolute; top: 76px; left: 20px; z-index: 30; pointer-events: none;
    display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  }
  .hud-pill {
    font-size: 11px; font-weight: 700; letter-spacing: 0.9px; text-transform: uppercase;
    padding: 5px 12px; border-radius: 999px;
    color: #FFF7DC; background: rgba(8, 12, 22, 0.64);
    border: 1px solid rgba(244, 212, 110, 0.55);
    backdrop-filter: blur(8px);
    display: inline-flex; align-items: center; gap: 6px;
  }
  .live-dot {
    width: 7px; height: 7px; border-radius: 50%; background: #42F5A4;
    box-shadow: 0 0 10px #42F5A4;
  }
  .live-dot.warn { background: #FF8A65; box-shadow: 0 0 10px #FF8A65; }

  .hud-top-right {
    position: absolute; top: 76px; right: 20px; z-index: 30;
    display: flex; gap: 7px; flex-wrap: wrap; justify-content: flex-end;
  }
  .hud-btn {
    cursor: pointer; font-family: inherit; font-size: 11px; font-weight: 700;
    padding: 6px 12px; border-radius: 999px;
    color: #FFF8E1; background: rgba(12, 18, 32, 0.72);
    border: 1px solid rgba(132, 232, 255, 0.52);
    backdrop-filter: blur(8px);
    transition: all 0.2s ease;
  }
  .hud-btn:hover { border-color: #FFE082; background: rgba(212, 167, 44, 0.28); }

  .hud-bottom-left {
    position: absolute; bottom: 18px; left: 20px; z-index: 30; pointer-events: none;
    font-size: 11.5px; color: rgba(226, 242, 255, 0.78);
    background: rgba(8, 12, 22, 0.56);
    border: 1px solid rgba(130, 225, 255, 0.3);
    padding: 6px 14px; border-radius: 999px; backdrop-filter: blur(6px);
  }

  .hud-inspector {
    position: absolute; bottom: 18px; right: 20px; z-index: 32;
    max-width: 310px; padding: 12px 15px; border-radius: 15px;
    background: rgba(8, 13, 25, 0.86);
    border: 1.3px solid rgba(244, 212, 110, 0.78);
    backdrop-filter: blur(12px);
    color: #FFFFFF;
    box-shadow: 0 8px 26px rgba(0, 0, 0, 0.48);
    display: none;
  }
  .hud-inspector.show { display: block; }
  .insp-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 4px; }
  .insp-title { font-size: 13.5px; font-weight: 800; color: #FFE184; }
  .insp-badge {
    font-size: 9.5px; font-weight: 800; padding: 2px 8px; border-radius: 999px;
    background: rgba(124, 232, 255, 0.2); border: 1px solid rgba(124, 232, 255, 0.65); color: #C9F7FF;
  }
  .insp-val { font-size: 12.5px; font-weight: 700; color: #FFFFFF; margin-bottom: 3px; }
  .insp-desc { font-size: 11.5px; color: rgba(232, 240, 255, 0.84); line-height: 1.45; }
</style>
</head>
<body>
<div id="holo-root">
  <div class="holo-scanlines"></div>
  <div class="holo-laser"></div>

  <canvas id="cv-back" class="layer-canvas"></canvas>
  <canvas id="cv-crown" class="layer-canvas"></canvas>
  <canvas id="cv-front" class="layer-canvas"></canvas>
  <div id="nodes-layer"></div>

  <div class="hud-preview-banner" id="hud-preview"></div>

  <div class="hud-top-left">
    <div class="hud-pill"><span id="hud-dot" class="live-dot"></span><span id="hud-engine"></span></div>
    <div class="hud-pill" id="hud-tier"></div>
  </div>
  <div class="hud-top-right">
    <button type="button" class="hud-btn" id="btn-pause"></button>
    <button type="button" class="hud-btn" id="btn-reset"></button>
    <button type="button" class="hud-btn" id="btn-full"></button>
  </div>
  <div class="hud-bottom-left" id="hud-hint"></div>

  <div class="hud-inspector" id="hud-inspector">
    <div class="insp-head">
      <span class="insp-title" id="insp-title"></span>
      <span class="insp-badge" id="insp-badge"></span>
    </div>
    <div class="insp-val" id="insp-val"></div>
    <div class="insp-desc" id="insp-desc"></div>
  </div>
</div>

<script>
(function() {
  const DATA = __HOLO_DATA__;
  const root = document.getElementById('holo-root');
  if (!root) return;
  root.classList.add('tier-' + String(DATA.tier || 'standard').toLowerCase());

  // Force iframe to exact (0,0, 100vw, 100vh) and clear any ancestor containing blocks
  function pinIframeToViewport() {
    try {
      const fe = window.frameElement;
      if (!fe) return;
      fe.style.setProperty('position', 'fixed', 'important');
      fe.style.setProperty('top', '0px', 'important');
      fe.style.setProperty('left', '0px', 'important');
      fe.style.setProperty('right', '0px', 'important');
      fe.style.setProperty('bottom', '0px', 'important');
      fe.style.setProperty('width', '100vw', 'important');
      fe.style.setProperty('min-width', '100vw', 'important');
      fe.style.setProperty('max-width', '100vw', 'important');
      fe.style.setProperty('height', '100vh', 'important');
      fe.style.setProperty('min-height', '100vh', 'important');
      fe.style.setProperty('max-height', '100vh', 'important');
      fe.style.setProperty('margin', '0px', 'important');
      fe.style.setProperty('padding', '0px', 'important');
      fe.style.setProperty('border', '0px', 'important');
      fe.style.setProperty('transform', 'none', 'important');
      fe.style.setProperty('z-index', '10', 'important');

      const pDoc = fe.ownerDocument;
      let p = fe.parentElement;
      while (p && p !== pDoc.documentElement) {
        p.style.setProperty('transform', 'none', 'important');
        p.style.setProperty('filter', 'none', 'important');
        p.style.setProperty('backdrop-filter', 'none', 'important');
        p.style.setProperty('-webkit-backdrop-filter', 'none', 'important');
        p.style.setProperty('perspective', 'none', 'important');
        p.style.setProperty('contain', 'none', 'important');
        p.style.setProperty('will-change', 'auto', 'important');
        p = p.parentElement;
      }
    } catch (e) {}
  }

  // Mount reverse exit transition when user clicks "← Chat"
  function setupExitToChatTransition() {
    try {
      const pWin = window.parent;
      const pDoc = pWin && pWin.document;
      if (!pDoc || !pDoc.body) return;

      if (pWin.__crownStatusClickHandler) {
        pDoc.removeEventListener('click', pWin.__crownStatusClickHandler, true);
      }
      if (pWin.__crownHoloExitHandler) {
        pDoc.removeEventListener('click', pWin.__crownHoloExitHandler, true);
      }
      pWin.__crownHoloExitRunning = false;
      pWin.__crownHoloExitBypass = false;

      if (!pDoc.getElementById('crown-chat-return-css')) {
        const stEl = pDoc.createElement('style');
        stEl.id = 'crown-chat-return-css';
        stEl.textContent = `
          #crown-chat-return-curtain {
            position: fixed !important;
            inset: 0 !important;
            top: 0 !important;
            left: 0 !important;
            width: 100vw !important;
            height: 100vh !important;
            z-index: 9999990 !important;
            pointer-events: all !important;
            background: radial-gradient(circle at 50% 45%, #FFFFFF 0%, #FFFDF5 62%, #FFFFFF 100%) !important;
            opacity: 0;
            transition: opacity 0.56s cubic-bezier(0.22, 1, 0.36, 1) !important;
          }
          #crown-chat-return-curtain.bright-on {
            opacity: 1 !important;
          }
          #crown-chat-return-curtain.bright-out {
            opacity: 0 !important;
            pointer-events: none !important;
            transition: opacity 0.54s cubic-bezier(0.22, 1, 0.36, 1) !important;
          }
        `;
        pDoc.head.appendChild(stEl);
      }

      pWin.__crownHoloExitHandler = function(e) {
        const btn = e.target && e.target.closest ? e.target.closest('button') : null;
        if (!btn) return;
        const label = (btn.innerText || btn.textContent || '').trim();
        if (!label.includes('← Chat')) return;

        if (pWin.__crownHoloExitBypass) {
          pWin.__crownHoloExitBypass = false;
          return;
        }

        e.preventDefault();
        e.stopPropagation();
        if (e.stopImmediatePropagation) e.stopImmediatePropagation();

        if (pWin.__crownHoloExitRunning) return;
        pWin.__crownHoloExitRunning = true;

        // Step 1: Dissolve Hologram & lift floating glass HUD bar out
        root.classList.add('holo-exiting');
        const hudBar = pDoc.querySelector(
          'div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar))'
        );
        if (hudBar) {
          hudBar.animate(
            [
              { transform: 'translate3d(-50%, 0, 0)', opacity: 1 },
              { transform: 'translate3d(-50%, -95px, 0)', opacity: 0 }
            ],
            { duration: 420, easing: 'cubic-bezier(0.4, 0, 0.2, 1)', fill: 'forwards' }
          );
        }
        const modalPanel = pDoc.querySelector(
          'div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-mode-dropdown-anchor))'
        );
        if (modalPanel) {
          modalPanel.animate(
            [
              { transform: 'translate3d(-50%, 0, 0)', opacity: 1 },
              { transform: 'translate3d(-50%, -60px, 0)', opacity: 0 }
            ],
            { duration: 360, easing: 'cubic-bezier(0.4, 0, 0.2, 1)', fill: 'forwards' }
          );
        }

        // Step 2: Brighten the entire screen smoothly back to white
        let curtain = pDoc.getElementById('crown-chat-return-curtain');
        if (!curtain) {
          curtain = pDoc.createElement('div');
          curtain.id = 'crown-chat-return-curtain';
          pDoc.body.appendChild(curtain);
        }
        curtain.classList.remove('bright-out');
        setTimeout(function() {
          curtain.classList.add('bright-on');
        }, 80);

        // Step 3: Trigger Streamlit switch back to Chat view behind the bright curtain
        setTimeout(function() {
          pWin.__crownReturningToChat = true;
          pWin.__crownHoloExitBypass = true;
          btn.click();
        }, 640);

        // Safety cleanup fallback
        setTimeout(function() {
          pWin.__crownHoloExitRunning = false;
          const c = pDoc.getElementById('crown-chat-return-curtain');
          if (c) {
            c.classList.add('bright-out');
            setTimeout(function() { if (c.parentNode) c.parentNode.removeChild(c); }, 600);
          }
        }, 4200);
      };

      pDoc.addEventListener('click', pWin.__crownHoloExitHandler, true);
    } catch (e) {}
  }

  // Reveal hologram smoothly & fade out the dark transition curtain from Chat view
  function completeStatusTransition() {
    try {
      const pWin = window.parent;
      const pDoc = pWin && pWin.document;
      if (pWin) {
        pWin.__crownTransitionRunning = false;
        pWin.__crownStatusBypass = false;
      }
      if (pDoc && pDoc.body) {
        pDoc.body.classList.remove('crown-entering-holo');
        const curtain = pDoc.getElementById('crown-holo-transition-curtain');
        if (curtain) {
          curtain.classList.add('fade-out');
          setTimeout(function() {
            if (curtain.parentNode) curtain.parentNode.removeChild(curtain);
          }, 720);
        }
        const brightCurtain = pDoc.getElementById('crown-chat-return-curtain');
        if (brightCurtain && brightCurtain.parentNode) {
          brightCurtain.parentNode.removeChild(brightCurtain);
        }
      }
    } catch (e) {}
    root.classList.add('holo-ready');
  }

  pinIframeToViewport();
  setupExitToChatTransition();

  const hudEngine = document.getElementById('hud-engine');
  const hudDot = document.getElementById('hud-dot');
  const hudTier = document.getElementById('hud-tier');
  const hudHint = document.getElementById('hud-hint');
  const hudPreview = document.getElementById('hud-preview');
  const btnPause = document.getElementById('btn-pause');
  const btnReset = document.getElementById('btn-reset');
  const btnFull = document.getElementById('btn-full');

  hudEngine.textContent = DATA.engineLabel;
  if (!DATA.engineOk) hudDot.classList.add('warn');
  hudTier.textContent = 'TIER · ' + String(DATA.tier || 'STANDARD').toUpperCase();
  hudHint.textContent = DATA.hint;
  btnPause.textContent = DATA.pauseLabel;
  btnReset.textContent = DATA.resetLabel;
  btnFull.textContent = DATA.fullLabel;

  if (DATA.previewNote) {
    hudPreview.textContent = DATA.previewNote;
    hudPreview.classList.add('show');
  }

  const cvBack = document.getElementById('cv-back');
  const cvCrown = document.getElementById('cv-crown');
  const cvFront = document.getElementById('cv-front');
  const ctxBack = cvBack.getContext('2d');
  const ctxCrown = cvCrown.getContext('2d');
  const ctxFront = cvFront.getContext('2d');
  if (!ctxBack || !ctxCrown || !ctxFront) {
    completeStatusTransition();
    return;
  }

  const nodesLayer = document.getElementById('nodes-layer');
  const inspector = document.getElementById('hud-inspector');
  const inspTitle = document.getElementById('insp-title');
  const inspBadge = document.getElementById('insp-badge');
  const inspVal = document.getElementById('insp-val');
  const inspDesc = document.getElementById('insp-desc');

  const PALETTES = {
    standard: {
      orbit: 'rgba(116, 228, 255, 0.34)',
      orbitFront: 'rgba(130, 236, 255, 0.62)',
      bond: 'rgba(124, 232, 255, 0.36)',
      beam: 'rgba(244, 212, 110, 0.28)',
      wire: 'rgba(142, 240, 255, 0.85)',
      glowA: 'rgba(110, 228, 255, 0.38)',
      glowB: 'rgba(244, 206, 92, 0.24)',
      goldFront: [232, 194, 84],
      goldSide: [148, 178, 205],
      gem: '#9CF4FF',
      particle: 'rgba(154, 236, 255, 0.68)'
    },
    royal: {
      orbit: 'rgba(164, 134, 255, 0.36)',
      orbitFront: 'rgba(244, 212, 110, 0.68)',
      bond: 'rgba(176, 146, 255, 0.42)',
      beam: 'rgba(246, 212, 108, 0.32)',
      wire: 'rgba(246, 216, 120, 0.9)',
      glowA: 'rgba(156, 112, 255, 0.42)',
      glowB: 'rgba(246, 208, 92, 0.32)',
      goldFront: [242, 204, 88],
      goldSide: [168, 126, 224],
      gem: '#D7B4FF',
      particle: 'rgba(220, 194, 255, 0.72)'
    },
    imperial: {
      orbit: 'rgba(244, 204, 86, 0.36)',
      orbitFront: 'rgba(255, 224, 124, 0.76)',
      bond: 'rgba(248, 212, 102, 0.44)',
      beam: 'rgba(128, 234, 255, 0.32)',
      wire: 'rgba(255, 238, 172, 0.95)',
      glowA: 'rgba(252, 210, 84, 0.44)',
      glowB: 'rgba(116, 232, 255, 0.26)',
      goldFront: [255, 216, 98],
      goldSide: [188, 136, 28],
      gem: '#FFF3B0',
      particle: 'rgba(255, 226, 132, 0.78)'
    }
  };
  const PAL = PALETTES[String(DATA.tier || 'standard').toLowerCase()] || PALETTES.standard;

  let W = window.innerWidth || 1200;
  let H = window.innerHeight || 800;
  const DPR = Math.min(window.devicePixelRatio || 1, 2);

  function resize() {
    pinIframeToViewport();
    const r = root.getBoundingClientRect();
    W = Math.max(300, Math.round(window.innerWidth || r.width));
    H = Math.max(320, Math.round(window.innerHeight || r.height));
    [cvBack, cvCrown, cvFront].forEach(function(c) {
      c.width = Math.round(W * DPR);
      c.height = Math.round(H * DPR);
      c.style.width = W + 'px';
      c.style.height = H + 'px';
    });
  }
  resize();
  setTimeout(resize, 120);
  window.addEventListener('resize', resize);
  try { window.parent.addEventListener('resize', resize); } catch (e) {}
  if (typeof ResizeObserver !== 'undefined') {
    new ResizeObserver(resize).observe(root);
  }

  let camYaw = -0.35;
  let camPitch = -0.22;
  let velYaw = 0.022;
  let velPitch = 0;
  let camDist = 800;
  let targetDist = 560;
  let isDragging = false;
  let lastX = 0;
  let lastY = 0;
  let paused = false;
  let selectedId = null;
  let introReveal = 0;
  const nodeEls = [];

  root.addEventListener('pointerdown', function(e) {
    if (e.target.closest('.hud-btn') || e.target.closest('.hud-inspector')) return;
    isDragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    velYaw = 0;
    velPitch = 0;
  });
  window.addEventListener('pointermove', function(e) {
    if (!isDragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    velYaw = dx * 0.008;
    velPitch = dy * 0.008;
    camYaw += velYaw;
    camPitch = Math.max(-1.42, Math.min(1.42, camPitch + velPitch));
  });
  window.addEventListener('pointerup', function() { isDragging = false; });

  root.addEventListener('wheel', function(e) {
    e.preventDefault();
    targetDist = Math.max(340, Math.min(860, targetDist + e.deltaY * 0.35));
  }, { passive: false });

  btnPause.addEventListener('click', function(e) {
    e.stopPropagation();
    paused = !paused;
    btnPause.textContent = paused ? DATA.resumeLabel : DATA.pauseLabel;
  });

  btnReset.addEventListener('click', function(e) {
    e.stopPropagation();
    camYaw = 0.28;
    camPitch = -0.22;
    velYaw = 0;
    velPitch = 0;
    targetDist = 560;
    selectedId = null;
    inspector.classList.remove('show');
    nodeEls.forEach(function(el) { el.classList.remove('selected'); });
  });

  btnFull.addEventListener('click', function(e) {
    e.stopPropagation();
    try {
      const targetDoc = window.parent && window.parent.document ? window.parent.document : document;
      const targetEl = targetDoc.documentElement || document.documentElement;
      if (!targetDoc.fullscreenElement) {
        if (targetEl.requestFullscreen) {
          targetEl.requestFullscreen().then(function() {
            btnFull.textContent = DATA.exitFullLabel;
          }).catch(function() {});
        }
      } else {
        if (targetDoc.exitFullscreen) {
          targetDoc.exitFullscreen().then(function() {
            btnFull.textContent = DATA.fullLabel;
          }).catch(function() {});
        }
      }
    } catch (err) {
      try {
        if (!document.fullscreenElement && root.requestFullscreen) {
          root.requestFullscreen();
        } else if (document.fullscreenElement && document.exitFullscreen) {
          document.exitFullscreen();
        }
      } catch (e2) {}
    }
  });

  function rotateEuler(x, y, z, rx, ry, rz) {
    const y1 = y * Math.cos(rx) - z * Math.sin(rx);
    const z1 = y * Math.sin(rx) + z * Math.cos(rx);
    const x1 = x;
    const x2 = x1 * Math.cos(ry) + z1 * Math.sin(ry);
    const z2 = -x1 * Math.sin(ry) + z1 * Math.cos(ry);
    const y2 = y1;
    const x3 = x2 * Math.cos(rz) - y2 * Math.sin(rz);
    const y3 = x2 * Math.sin(rz) + y2 * Math.cos(rz);
    return { x: x3, y: y3, z: z2 };
  }

  function toCamera(p) {
    const cy = Math.cos(camYaw);
    const sy = Math.sin(camYaw);
    const x1 = p.x * cy + p.z * sy;
    const z1 = -p.x * sy + p.z * cy;
    const cx = Math.cos(camPitch);
    const sx = Math.sin(camPitch);
    const y2 = p.y * cx - z1 * sx;
    const z2 = p.y * sx + z1 * cx;
    return { x: x1, y: y2, z: z2 };
  }

  function project(cp) {
    const fov = Math.min(W * 0.96, H * 1.1);
    const depth = camDist + cp.z;
    if (depth < 40) return null;
    const scale = fov / depth;
    return {
      x: W * 0.5 + cp.x * scale,
      y: H * 0.52 + cp.y * scale,
      z: cp.z,
      scale: scale
    };
  }

  // True 3D Volumetric Crown Logo (Centered at 0,0,0 — No Text)
  const S = 1.32;
  function mapPt(x, y) { return [(x - 60) * S, (y - 54) * S]; }

  const CROWN_BODY_2D = [
    [22, 72], [10, 35], [33, 53], [36, 22], [53, 49], [60, 15],
    [67, 49], [84, 22], [87, 53], [110, 35], [98, 72], [60, 65]
  ].map(function(p) { return mapPt(p[0], p[1]); });

  const CROWN_BAND1_2D = [
    [23.5, 75.5], [60, 68.5], [96.5, 75.5], [94.5, 85.5], [60, 78.5], [25.5, 85.5]
  ].map(function(p) { return mapPt(p[0], p[1]); });

  const CROWN_BAND2_2D = [
    [26.5, 88.5], [60, 81.8], [93.5, 88.5], [92.2, 92.8], [60, 86.2], [27.8, 92.8]
  ].map(function(p) { return mapPt(p[0], p[1]); });

  const CROWN_GEMS_2D = [
    [[60, 72.8], [68.5, 76.8], [60, 80.8], [51.5, 76.8]],
    [[41.5, 74.8], [48.5, 78.2], [41.5, 81.6], [34.5, 78.2]],
    [[78.5, 74.8], [85.5, 78.2], [78.5, 81.
