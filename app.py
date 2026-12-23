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
# 1. CROWN VECTOR & AVATAR ASSETS
# ==========================================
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
    crown_final = c_img.resize((128, 128), Image.Resampling.LANCZOS)

    s = 4
    u_img = Image.new("RGBA", (64 * s, 64 * s), (0, 0, 0, 0))
    du = ImageDraw.Draw(u_img)
    du.ellipse([2 * s, 2 * s, 62 * s, 62 * s], fill=(247, 239, 214, 255), outline=(212, 167, 44, 255), width=2 * s)
    du.ellipse([23 * s, 16 * s, 41 * s, 34 * s], fill=(34, 34, 34, 255))
    du.pieslice([13 * s, 37 * s, 51 * s, 68 * s], 180, 360, fill=(34, 34, 34, 255))
    user_final = u_img.resize((96, 96), Image.Resampling.LANCZOS)
    return crown_final, user_final


def get_avatar_paths():
    tmp_dir = tempfile.gettempdir()
    c_path = os.path.join(tmp_dir, "crown_assistant_avatar_v6.png")
    u_path = os.path.join(tmp_dir, "crown_user_avatar_v6.png")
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
        "back_chat_btn": "← Quay lại khung Chat",
        "open_upgrade_btn": "Nâng cấp / Đổi gói Crown",
        "mode_panel_title": "Chọn gói Subscription & Cấp độ trí tuệ Crown",
        "close_panel": "Đóng",
        "standard_btn": "Quay về Standard (Miễn phí)",
        "per_month": "/ tháng",
        "royal_price": "199.000₫",
        "royal_sub": "Nâng cấp toàn diện & mở khóa đầy đủ công cụ",
        "royal_bullets": "• <strong>1.000 tin nhắn</strong> & <strong>100 hình ảnh AI</strong> / tháng<br>• Mở khóa <strong>Deep Research</strong> & phân tích đa chiều sắc bén<br>• Bộ nhớ ngữ cảnh 24 lượt hội thoại liên tục<br>• Ưu tiên tốc độ phản hồi trên hạ tầng Cloudflare AI",
        "royal_btn": "Chọn Royal & Thanh toán",
        "royal_active_btn": "Đang dùng Royal (Gia hạn / Đổi)",
        "imperial_badge": "CAO CẤP NHẤT",
        "imperial_price": "399.000₫",
        "imperial_sub": "Trí tuệ cấp điều hành & không giới hạn tin nhắn",
        "imperial_bullets": "• <strong>Không giới hạn tin nhắn</strong> & <strong>300 hình ảnh AI</strong> / tháng<br>• Chế độ <strong>Imperial Executive</strong>: lập lộ trình, ma trận rủi ro & phản biện sâu<br>• Ưu tiên cao nhất <strong>Deep Research</strong> + nhớ mạch dài 32 lượt<br>• Trải nghiệm sớm tính năng mới & hỗ trợ ưu tiên",
        "imperial_btn": "Nâng cấp Imperial",
        "imperial_active_btn": "Đang dùng Imperial (Gia hạn)",
        "tx_title": "Thanh toán kích hoạt gói",
        "tx_name_label": "Tên hiển thị / Tài khoản",
        "tx_name_ph": "Ví dụ: Nguyễn Văn A",
        "tx_pay_label": "Phương thức thanh toán",
        "tx_pay_opts": ["Chuyển khoản QR Ngân hàng", "Thẻ Visa / Mastercard", "Ví điện tử (MoMo / ZaloPay)"],
        "tx_confirm": "Xác nhận thanh toán & Kích hoạt",
        "tx_cancel": "Hủy",
        "tx_success": "Giao dịch thành công ({code}) — Đã kích hoạt gói **Crown {plan}** qua {method}.",
        "status_img": "*Crown đang tạo hình ảnh trên Cloudflare AI...*",
        "status_research": "*Crown đang nghiên cứu chuyên sâu (Deep Research)...*",
        "status_reply": "*Crown đang phản hồi...*",
        "img_done": "Đã tạo hình ảnh theo yêu cầu:",
        "length_notice": '\n\n*(Đã đạt giới hạn độ dài tối đa của lượt trả lời — gõ "tiếp tục" để xem phần còn lại)*',
        "quota_msg_reached": "Bạn đã dùng hết **15/15 tin nhắn miễn phí** hôm nay của gói **Standard**. Hãy nâng cấp lên **Crown Royal** hoặc **Crown Imperial** ở thanh phía trên.",
        "quota_img_reached": "Bạn đã dùng hết hạn mức tạo ảnh của gói **{plan}** ({used}/{limit} ảnh). Nâng cấp gói cao hơn để tiếp tục.",
        "research_locked": "Tính năng **Deep Research** dành riêng cho gói **Crown Royal** và **Crown Imperial**. Hãy tắt Deep Research hoặc nâng cấp gói ở thanh phía trên.",
        "holo_eyebrow": "HOLOGRAM TRẠNG THÁI HỆ THỐNG",
        "holo_engine_ok": "CLOUDFLARE AI · TRỰC TUYẾN",
        "holo_engine_warn": "CHƯA GẮN API SECRETS",
        "holo_tier_tag": {
            "Standard": "PRISM PEARL CORE · MIỄN PHÍ",
            "Royal": "ROYAL AURORA CORE · 199K/THÁNG",
            "Imperial": "SOVEREIGN OBSIDIAN CORE · 399K/THÁNG",
        },
        "holo_tier_desc": {
            "Standard": "Hologram pha lê ngọc trai ánh vàng kim — đầy đủ lõi hội thoại thông minh, đọc tệp & tạo ảnh AI tiêu chuẩn.",
            "Royal": "Hologram cực quang hoàng gia — mở khóa Deep Research, tăng tốc phản hồi và bộ nhớ ngữ cảnh 24 lượt.",
            "Imperial": "Hologram lõi đen vàng ròng cao cấp nhất — không giới hạn tin nhắn, trí tuệ điều hành chiến lược & bộ nhớ 32 lượt.",
        },
        "holo_preview_label": "Chế độ hiển thị Hologram:",
        "holo_preview_note": "Đang xem trước giao diện Hologram gói **{plan}** (gói thực tế của bạn: **Crown {real}**).",
        "holo_msg_label": "Hạn mức tin nhắn",
        "holo_img_label": "Hạn mức tạo ảnh AI",
        "holo_ctx_label": "Bộ nhớ ngữ cảnh",
        "holo_ctx_unit": "lượt liên tục",
        "holo_unlimited": "Không giới hạn",
        "holo_controls_title": "Điều khiển nhanh mô-đun AI",
        "holo_features_title": "Trạng thái lõi & tính năng Crown",
        "st_on": "ĐANG BẬT",
        "st_ready": "SẴN SÀNG",
        "st_locked": "CẦN ROYAL+",
        "holo_f_core": ("Lõi hội thoại Llama 3.3 70B", "Streaming 4.096 tokens chống ngắt câu giữa chừng"),
        "holo_f_title": ("Tự tổng quan đặt tên chat", "Llama 3.1 8B tự tóm tắt chủ đề hội thoại"),
        "holo_f_img": ("Tạo ảnh AI (Flux / SDXL)", "Tạo hình ảnh độ phân giải cao trực tiếp trong chat"),
        "holo_f_search": ("Tổng hợp tri thức & Google Search", "Định hướng lập luận cập nhật và có cấu trúc"),
        "holo_f_research": ("Deep Research chuyên sâu", "Phân tích đa tầng, lập luận & phản biện chuyên sâu"),
        "holo_f_vision": ("Thị giác AI & Đọc tệp", "Phân tích ảnh (Llama 3.2 Vision) cùng file mã/dữ liệu"),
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
        "back_chat_btn": "← Return to Chat",
        "open_upgrade_btn": "Upgrade / Change Crown Plan",
        "mode_panel_title": "Select Subscription Plan & Crown Intelligence Tier",
        "close_panel": "Close",
        "standard_btn": "Switch to Standard (Free)",
        "per_month": "/ month",
        "royal_price": "$8.99",
        "royal_sub": "Full-featured upgrade with all tools unlocked",
        "royal_bullets": "• <strong>1,000 messages</strong> & <strong>100 AI images</strong> / month<br>• Unlocks <strong>Deep Research</strong> & multi-angle synthesis<br>• Extended 24-turn conversation context window<br>• Priority response speed on Cloudflare AI",
        "royal_btn": "Select Royal & Checkout",
        "royal_active_btn": "Active: Royal (Renew / Manage)",
        "imperial_badge": "FLAGSHIP TIER",
        "imperial_price": "$17.99",
        "imperial_sub": "Executive-grade reasoning & unlimited messaging",
        "imperial_bullets": "• <strong>Unlimited messages</strong> & <strong>300 AI images</strong> / month<br>• <strong>Imperial Executive AI</strong>: strategic blueprints, risk matrices & deep critique<br>• Top-priority <strong>Deep Research</strong> + 32-turn deep memory<br>• Early access to new capabilities & priority support",
        "imperial_btn": "Upgrade to Imperial",
        "imperial_active_btn": "Active: Imperial (Renew)",
        "tx_title": "Subscription Checkout",
        "tx_name_label": "Display Name / Account",
        "tx_name_ph": "e.g. Alex Morgan",
        "tx_pay_label": "Payment Method",
        "tx_pay_opts": ["Bank QR Transfer", "Visa / Mastercard", "E-Wallet (MoMo / PayPal)"],
        "tx_confirm": "Confirm Payment & Activate",
        "tx_cancel": "Cancel",
        "tx_success": "Transaction successful ({code}) — Activated **Crown {plan}** via {method}.",
        "status_img": "*Crown is generating your image on Cloudflare AI...*",
        "status_research": "*Crown is conducting Deep Research...*",
        "status_reply": "*Crown is thinking...*",
        "img_done": "Generated image for:",
        "length_notice": '\n\n*(Reached maximum response length — type "continue" to see the rest)*',
        "quota_msg_reached": "You have reached today's **15/15 free messages** on **Crown Standard**. Upgrade to **Crown Royal** or **Crown Imperial** above.",
        "quota_img_reached": "You have reached your AI image limit on **Crown {plan}** ({used}/{limit} images). Upgrade to generate more.",
        "research_locked": "**Deep Research** is exclusive to **Crown Royal** and **Crown Imperial**. Toggle off Deep Research or upgrade above.",
        "holo_eyebrow": "HOLOGRAPHIC STATUS CONSOLE",
        "holo_engine_ok": "CLOUDFLARE AI · ONLINE",
        "holo_engine_warn": "API SECRETS MISSING",
        "holo_tier_tag": {
            "Standard": "PRISM PEARL CORE · FREE TIER",
            "Royal": "ROYAL AURORA CORE · $8.99/MO",
            "Imperial": "SOVEREIGN OBSIDIAN CORE · $17.99/MO",
        },
        "holo_tier_desc": {
            "Standard": "Pearl-gold prismatic hologram — core conversational engine, file analysis, and daily AI image generation.",
            "Royal": "Royal aurora hologram — unlocks Deep Research, priority speed, and 24-turn extended memory.",
            "Imperial": "Flagship obsidian-gold hologram — unlimited messages, executive strategic reasoning, and 32-turn deep memory.",
        },
        "holo_preview_label": "Hologram Tier View:",
        "holo_preview_note": "Previewing **Crown {plan}** hologram (your active plan is **Crown {real}**).",
        "holo_msg_label": "Message Quota",
        "holo_img_label": "AI Image Quota",
        "holo_ctx_label": "Context Memory",
        "holo_ctx_unit": "turns retained",
        "holo_unlimited": "Unlimited",
        "holo_controls_title": "Quick AI Module Controls",
        "holo_features_title": "Crown Core & Feature Telemetry",
        "st_on": "ACTIVE",
        "st_ready": "READY",
        "st_locked": "ROYAL+",
        "holo_f_core": ("Llama 3.3 70B Core Engine", "Streaming responses up to 4,096 tokens without cutoff"),
        "holo_f_title": ("Smart Topic Auto-Naming", "Llama 3.1 8B summarizes chat topics automatically"),
        "holo_f_img": ("AI Image Studio (Flux / SDXL)", "High-speed image generation directly inside chat"),
        "holo_f_search": ("Factual Synthesis & Google Search", "Structured, up-to-date reasoning enhancement"),
        "holo_f_research": ("Deep Research Mode", "Multi-layered analysis with executive structure"),
        "holo_f_vision": ("Vision & File Intelligence", "Reads images (Llama 3.2 Vision), code & text files"),
        "suggestions": [
            ("Key AI Trends Summary", "Summarize the most impactful practical AI trends right now."),
            ("Project Roadmap Analysis", "Analyze pros, cons, and a launch roadmap for an AI web assistant."),
            ("Clean Python Data Script", "Write a clean Python script to parse and filter records from a CSV file."),
            ("Compare Royal & Imperial", "Compare the benefits of Crown Royal and Crown Imperial."),
        ],
    },
}

# ==========================================
# 3. PAGE CONFIG & METALLIC GOLD + HOLOGRAM CSS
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

CUSTOM_CSS = """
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
.stMainBlockContainer {
  max-width:880px !important;
  margin:0 auto !important;
  padding-top:1.3rem !important;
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

/* TOP BAR & HOLOGRAPHIC STATUS BUTTON */
.crown-topbar-divider { border-bottom:1px solid #F2EAD3; margin:0.45rem 0 0.75rem 0; }
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor) div.stButton > button {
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
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor) div[data-testid="column"]:last-of-type div.stButton > button,
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor) div[data-testid="stColumn"]:last-of-type div.stButton > button {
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

/* SUBSCRIPTION DROPDOWN */
div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor) {
  background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:16px !important;
  padding:1.1rem 1.25rem 1.2rem 1.25rem !important; margin-bottom:1rem !important;
  box-shadow:0 10px 28px rgba(212,167,44,0.16) !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-tx-anchor) {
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

/* BOTTOM COMPOSER */
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor) {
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
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor) div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C1921B 100%) !important;
  border:1px solid #A87D12 !important; border-radius:12px !important; min-height:46px !important;
  color:#111111 !important; font-weight:700 !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor) div[data-testid="stSelectbox"] span,
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor) div[data-testid="stSelectbox"] svg { color:#111111 !important; fill:#111111 !important; }
[data-testid="stPopoverBody"] { background-color:#FFFFFF !important; border:1px solid #D4A72C !important; border-radius:14px !important; color:#111111 !important; }
[data-testid="stChatInput"] { background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:14px !important; }
[data-testid="stChatInput"] textarea { color:#111111 !important; background-color:#FFFFFF !important; }
[data-testid="stChatInputSubmitButton"] { background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #BE8F17 100%) !important; border:1px solid #A87D12 !important; border-radius:10px !important; }
[data-testid="stChatInputSubmitButton"] svg { fill:#111111 !important; color:#111111 !important; }
.attach-badge { display:inline-block; background:linear-gradient(135deg, #F5E2A1 0%, #E6C35A 100%); border:1px solid #C4961E; color:#111111; border-radius:8px; padding:4px 10px; font-size:0.82rem; font-weight:600; margin-bottom:6px; }

/* ==========================================
   HOLOGRAM STATUS INTERFACE (3 TIERS)
   ========================================== */
.holo-stage {
  position:relative; overflow:hidden; border-radius:24px; padding:1.7rem 1.6rem 1.6rem 1.6rem;
  margin:0.2rem 0 1rem 0; isolation:isolate;
}
.holo-stage::before {
  content:""; position:absolute; inset:0; pointer-events:none; z-index:0; opacity:0.36;
  background-image:
    linear-gradient(rgba(130,225,255,0.18) 1px, transparent 1px),
    linear-gradient(90deg, rgba(212,167,44,0.18) 1px, transparent 1px);
  background-size:28px 28px;
}
.holo-stage::after {
  content:""; position:absolute; left:-20%; right:-20%; height:110px; top:-130px; pointer-events:none; z-index:1;
  background:linear-gradient(180deg, rgba(255,255,255,0) 0%, rgba(135,235,255,0.22) 45%, rgba(255,228,140,0.34) 54%, rgba(255,255,255,0) 100%);
  animation:holoScanSweep 4.4s linear infinite;
}
@keyframes holoScanSweep {
  0% { transform:translateY(0); opacity:0; }
  12% { opacity:1; }
  88% { opacity:1; }
  100% { transform:translateY(820px); opacity:0; }
}
.holo-tier-standard {
  background:radial-gradient(circle at 50% 18%, rgba(154,230,255,0.36) 0%, rgba(255,252,242,0.96) 52%, #F9EFC9 100%);
  border:2px solid #D4A72C; color:#151515;
  box-shadow:0 14px 36px rgba(125,205,255,0.26), 0 4px 20px rgba(212,167,44,0.18);
}
.holo-tier-royal {
  background:radial-gradient(circle at 50% 16%, rgba(124,104,255,0.34) 0%, #191B38 48%, #2E2212 100%);
  border:2px solid #E8C358; color:#FAF7EE;
  box-shadow:0 16px 42px rgba(42,36,112,0.38), 0 0 28px rgba(212,167,44,0.28);
}
.holo-tier-imperial {
  background:radial-gradient(circle at 50% 15%, rgba(244,208,98,0.26) 0%, #0D0C12 46%, #241A05 100%);
  border:2px solid #F5D97E; color:#FFFDF5;
  box-shadow:0 20px 50px rgba(6,6,12,0.52), 0 0 36px rgba(244,208,98,0.42);
}
.holo-top-row {
  position:relative; z-index:2; display:flex; justify-content:space-between; align-items:center;
  flex-wrap:wrap; gap:8px; margin-bottom:1rem;
}
.holo-eyebrow { font-size:0.74rem; font-weight:800; letter-spacing:1.5px; text-transform:uppercase; opacity:0.88; }
.holo-engine-pill {
  font-size:0.71rem; font-weight:700; letter-spacing:0.7px; padding:4px 12px; border-radius:999px;
  border:1px solid rgba(212,167,44,0.72); background:rgba(212,167,44,0.18);
  display:inline-flex; align-items:center; gap:6px;
}
.holo-pulse-dot {
  width:7px; height:7px; border-radius:50%; background:#43F5A6;
  box-shadow:0 0 8px #43F5A6; animation:holoDotPulse 1.8s ease-in-out infinite;
}
@keyframes holoDotPulse { 0%, 100% { opacity:1; transform:scale(1); } 50% { opacity:0.45; transform:scale(0.8); } }

.holo-hero { position:relative; z-index:2; text-align:center; padding:0.45rem 0 1.25rem 0; }
.holo-core-wrap {
  position:relative; width:154px; height:154px; margin:0 auto 0.85rem auto;
  display:flex; align-items:center; justify-content:center;
}
.holo-aura {
  position:absolute; inset:16px; border-radius:50%;
  background:radial-gradient(circle, rgba(132,235,255,0.42) 0%, rgba(244,212,110,0.28) 52%, rgba(255,255,255,0) 75%);
  filter:blur(6px); animation:holoAuraPulse 3.2s ease-in-out infinite;
}
@keyframes holoAuraPulse { 0%, 100% { transform:scale(0.94); opacity:0.75; } 50% { transform:scale(1.1); opacity:1; } }
.holo-ring-1 {
  position:absolute; inset:0; border-radius:50%;
  border:1.6px dashed rgba(212,167,44,0.82);
  box-shadow:0 0 22px rgba(124,232,255,0.34), inset 0 0 18px rgba(212,167,44,0.24);
  animation:holoSpinCW 15s linear infinite;
}
.holo-ring-2 {
  position:absolute; inset:12px; border-radius:50%;
  border:2px solid transparent;
  border-top-color:#7CE8FF; border-right-color:#F4D46E; border-bottom-color:#DF9EFF;
  animation:holoSpinCCW 7.2s linear infinite;
}
.holo-ring-3 {
  position:absolute; inset:25px; border-radius:50%;
  border:1px solid rgba(255,255,255,0.38);
  animation:holoSpinCW 5.5s linear infinite;
}
@keyframes holoSpinCW { from { transform:rotate(0deg); } to { transform:rotate(360deg); } }
@keyframes holoSpinCCW { from { transform:rotate(360deg); } to { transform:rotate(0deg); } }
.holo-crown-float {
  position:relative; z-index:3;
  filter:drop-shadow(0 0 14px rgba(244,212,110,0.85)) drop-shadow(0 0 24px rgba(124,232,255,0.52));
  animation:holoFloat 3.4s ease-in-out infinite;
}
@keyframes holoFloat { 0%, 100% { transform:translateY(0px) scale(1); } 50% { transform:translateY(-7px) scale(1.05); } }
.holo-base-beam {
  width:116px; height:14px; margin:-4px auto 0.65rem auto; border-radius:50%;
  background:radial-gradient(ellipse at center, rgba(132,235,255,0.62) 0%, rgba(244,212,110,0.38) 55%, rgba(255,255,255,0) 78%);
}
.holo-tier-chip {
  display:inline-block; font-size:0.7rem; font-weight:800; letter-spacing:1.1px;
  padding:3px 12px; border-radius:999px; margin-bottom:0.45rem;
  border:1px solid rgba(212,167,44,0.68); background:rgba(212,167,44,0.16);
}
.holo-tier-title {
  font-size:1.78rem; font-weight:800; letter-spacing:-0.5px; margin:0.05rem 0 0.35rem 0;
  background:linear-gradient(95deg, #F6DC84 0%, #7CE8FF 34%, #FFF3C4 66%, #E2A2FF 100%);
  -webkit-background-clip:text; background-clip:text; color:transparent;
}
.holo-tier-standard .holo-tier-title {
  background:linear-gradient(95deg, #9C720A 0%, #0B7DA8 38%, #C18F12 72%, #7D3CC9 100%);
  -webkit-background-clip:text; background-clip:text; color:transparent;
}
.holo-tier-sub { font-size:0.9rem; max-width:620px; margin:0 auto; opacity:0.88; line-height:1.5; }

.holo-metrics-grid {
  position:relative; z-index:2; display:grid; grid-template-columns:repeat(3, minmax(0, 1fr));
  gap:12px; margin:1.1rem 0 1.3rem 0;
}
.holo-metric-card { border-radius:15px; padding:0.95rem 1.05rem; backdrop-filter:blur(10px); }
.holo-tier-standard .holo-metric-card { background:rgba(255,255,255,0.78); border:1px solid rgba(212,167,44,0.46); }
.holo-tier-royal .holo-metric-card, .holo-tier-imperial .holo-metric-card { background:rgba(255,255,255,0.07); border:1px solid rgba(243,213,116,0.34); }
.holo-metric-label { font-size:0.73rem; font-weight:700; text-transform:uppercase; letter-spacing:0.7px; opacity:0.78; margin-bottom:4px; }
.holo-metric-val { font-size:1.22rem; font-weight:800; margin-bottom:8px; }
.holo-bar-track { height:7px; border-radius:999px; background:rgba(150,150,150,0.24); overflow:hidden; }
.holo-bar-fill { height:100%; border-radius:999px; background:linear-gradient(90deg, #D4A72C 0%, #7AE8FF 52%, #F6DC84 100%); }

.holo-section-hd {
  position:relative; z-index:2; font-size:0.8rem; font-weight:800; text-transform:uppercase;
  letter-spacing:1px; opacity:0.85; margin:0.15rem 0 0.7rem 0;
}
.holo-features-grid {
  position:relative; z-index:2; display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:10px;
}
.holo-feat-item {
  border-radius:14px; padding:0.8rem 0.98rem; display:flex; justify-content:space-between; align-items:flex-start; gap:10px;
}
.holo-tier-standard .holo-feat-item { background:rgba(255,255,255,0.74); border:1px solid rgba(212,167,44,0.36); }
.holo-tier-royal .holo-feat-item, .holo-tier-imperial .holo-feat-item { background:rgba(255,255,255,0.06); border:1px solid rgba(243,213,116,0.26); }
.holo-feat-name { font-size:0.88rem; font-weight:700; margin-bottom:2px; }
.holo-feat-desc { font-size:0.78rem; opacity:0.8; line-height:1.4; }
.holo-badge-on { flex-shrink:0; font-size:0.67rem; font-weight:800; padding:3px 9px; border-radius:999px; background:linear-gradient(135deg, #F5D97E 0%, #D4A72C 100%); color:#111111; }
.holo-badge-ready { flex-shrink:0; font-size:0.67rem; font-weight:700; padding:3px 9px; border-radius:999px; background:rgba(124,232,255,0.22); border:1px solid rgba(124,232,255,0.62); }
.holo-badge-locked { flex-shrink:0; font-size:0.67rem; font-weight:700; padding:3px 9px; border-radius:999px; background:rgba(160,160,160,0.22); border:1px solid rgba(160,160,160,0.45); opacity:0.82; }

.holo-control-deck {
  background:#FCF9F0; border:1.2px solid #E5CE89; border-radius:16px; padding:0.9rem 1.1rem; margin-bottom:0.85rem;
}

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
@media (max-width: 720px) {
  .holo-metrics-grid, .holo-features-grid { grid-template-columns:1fr; }
}
iframe[height="0"] { display:block; height:0 !important; width:0 !important; border:0 !important; }
</style>
""".replace("__NEW_CHAT_ICON_URI__", NEW_CHAT_ICON_URI).replace("__CROWN_ICON_URI__", CROWN_ICON_URI)

render_html(CUSTOM_CSS)

# ==========================================
# 4. CLOUDFLARE AI ENGINE HELPERS
# ==========================================
def _read_config_value(key: str) -> str:
    if os.environ.get(key, "").strip():
        return os.environ[key].strip()
    try:
        if key in st.secrets and str(st.secrets[key]).strip():
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    if os.path.exists(".env"):
        try:
            with open(".env", "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip().startswith(f"{key}="):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
        except Exception:
            pass
    return ""


MODE_INSTRUCTIONS = {
    "Standard": (
        "You are Crown (Standard tier), a refined, helpful, and accurate AI assistant. "
        "Respond clearly and concisely in the same language the user uses (defaulting to {pref_lang} if unclear)."
    ),
    "Royal": (
        "You are Crown in ROYAL mode (Full-Featured Comprehensive Intelligence). "
        "Deliver a crisp executive takeaway first, followed by a thorough, multi-angle structured breakdown "
        "with practical examples and 2-3 insightful follow-up questions. "
        "Respond in the same language the user uses (defaulting to {pref_lang} if unclear)."
    ),
    "Imperial": (
        "You are Crown in IMPERIAL mode (Flagship Executive-Tier Intelligence). "
        "Provide an authoritative, strategic-grade response: begin with a sharp executive verdict, "
        "then dissect root causes, trade-offs, edge cases, and a concrete step-by-step execution blueprint. "
        "Anticipate unstated risks proactively and conclude with high-leverage strategic next steps. "
        "Respond in the same language the user uses (defaulting to {pref_lang} if unclear)."
    ),
}


def generate_cloudflare_image(token: str, account_id: str, prompt: str):
    headers = {"Authorization": f"Bearer {token}"}
    flux_url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    try:
        res = requests.post(flux_url, headers=headers, json={"prompt": str(prompt), "steps": 4}, timeout=60)
        res.encoding = "utf-8"
        if res.status_code == 200:
            if str(res.headers.get("content-type", "")).lower().startswith("image/"):
                return res.content, None
            b64 = res.json().get("result", {}).get("image")
            if b64:
                return base64.b64decode(str(b64)), None
    except Exception:
        pass

    sdxl_url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/stabilityai/stable-diffusion-xl-base-1.0"
    res2 = requests.post(sdxl_url, headers=headers, json={"prompt": str(prompt)}, timeout=60)
    res2.encoding = "utf-8"
    if res2.status_code == 200 and str(res2.headers.get("content-type", "")).lower().startswith("image/"):
        return res2.content, None
    return None, f"Cloudflare API ({res2.status_code}): {res2.text[:250]}"


def stream_cloudflare_response(
    token, account_id, chat_messages, uploaded_file, active_plan, use_search, deep_research, ui_lang
):
    pref_lang = "Vietnamese" if ui_lang == "Việt" else "English"
    sys_prompt = MODE_INSTRUCTIONS.get(active_plan, MODE_INSTRUCTIONS["Standard"]).format(pref_lang=pref_lang)
    if deep_research:
        if active_plan == "Imperial":
            sys_prompt += "\n\n[IMPERIAL DEEP RESEARCH ENABLED]: Produce an exhaustive, multi-perspective strategic research dossier with clear sections, comparative analysis, and risk assessment."
        else:
            sys_prompt += "\n\n[DEEP RESEARCH MODE ENABLED]: Provide an exhaustive, multi-perspective research report with structured headings."
    elif use_search:
        sys_prompt += "\n\n[FACTUAL SYNTHESIS]: Prioritize accurate, structured, up-to-date reasoning."

    window_size = PLAN_LIMITS.get(active_plan, PLAN_LIMITS["Standard"])["history_window"]
    model_name = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    api_messages = [{"role": "system", "content": str(sys_prompt)}]
    recent_messages = chat_messages[-window_size:]

    for idx, msg in enumerate(recent_messages):
        role = "user" if msg["role"] == "user" else "assistant"
        content_text = str(msg.get("content", ""))
        if idx == len(recent_messages) - 1 and role == "user" and uploaded_file is not None:
            fb = uploaded_file.getvalue()
            mime = uploaded_file.type or "application/octet-stream"
            if mime.startswith("image/"):
                model_name = "@cf/meta/llama-3.2-11b-vision-instruct"
                b64_img = base64.b64encode(fb).decode("ascii")
                api_messages.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": content_text},
                        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64_img}"}},
                    ],
                })
                continue
            decoded_file = fb.decode("utf-8", errors="ignore")[:18000]
            content_text += f"\n\n[Attached File: {uploaded_file.name}]\n```\n{decoded_file}\n```"
        api_messages.append({"role": role, "content": content_text})

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"
    payload = {
        "model": model_name,
        "messages": api_messages,
        "max_tokens": 4096,
        "temperature": 0.65 if active_plan == "Imperial" else 0.7,
        "stream": True,
    }

    with requests.post(
        url,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=payload,
        stream=True,
        timeout=120,
    ) as resp:
        resp.encoding = "utf-8"
        if resp.status_code != 200:
            raise RuntimeError(f"Cloudflare API ({resp.status_code}): {resp.text[:350]}")

        full_text = ""
        finish_reason = None
        for raw_line in resp.iter_lines(decode_unicode=False):
            if not raw_line:
                continue
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                obj = json.loads(data_str)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            choices = obj.get("choices", [])
            if choices:
                if choices[0].get("finish_reason"):
                    finish_reason = choices[0]["finish_reason"]
                delta = (choices[0].get("delta") or {}).get("content")
                if delta:
                    full_text += str(delta)
                    yield full_text
            elif obj.get("response"):
                full_text += str(obj["response"])
                yield full_text

        if finish_reason == "length" and full_text:
            notice = UI_TEXT.get(ui_lang, UI_TEXT["Việt"])["length_notice"]
            yield full_text + notice


def generate_chat_title(token: str, account_id: str, messages: list, ui_lang: str) -> str:
    snippet_lines = []
    for m in messages[-4:]:
        role_tag = "User" if m["role"] == "user" else "Assistant"
        raw_content = str(m.get("content", ""))
        for marker in ("\n\n*Tệp đính kèm:", "\n\n*Attached file:"):
            raw_content = raw_content.split(marker)[0]
        snippet_lines.append(f"{role_tag}: {raw_content.strip()[:300]}")
    conversation_text = "\n".join(snippet_lines)

    lang_hint = "tiếng Việt" if ui_lang == "Việt" else "English"
    sys_msg = (
        f"Summarize the core topic of this conversation into a concise chat title "
        f"(3 to 6 words) in {lang_hint} (or match the user's language). "
        f"Return ONLY the title text without quotes, period, or prefix."
    )

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"
    payload = {
        "model": "@cf/meta/llama-3.1-8b-instruct-fast",
        "messages": [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": conversation_text},
        ],
        "max_tokens": 24,
        "temperature": 0.3,
        "stream": False,
    }
    try:
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json=payload,
            timeout=12,
        )
        resp.encoding = "utf-8"
        if resp.status_code == 200:
            data = resp.json()
            raw_title = (
                ((data.get("choices") or [{}])[0].get("message") or {}).get("content")
                or (data.get("result") or {}).get("response")
                or ""
            )
            title = str(raw_title).strip().strip('"').strip("'").rstrip(".")
            if title:
                return title[:36] + ("..." if len(title) > 36 else "")
    except Exception:
        pass
    return ""


# ==========================================
# 5. SESSION STATE INITIALIZATION
# ==========================================
if "chats" not in st.session_state:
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

# ==========================================
# 6. LEFT SIDEBAR
# ==========================================
with st.sidebar:
    render_html(f'<div class="sidebar-brand">{crown_img_tag(30)}<span class="sidebar-brand-name">Crown</span></div>')
    if st.button("New Chat", key="btn_new_chat", use_container_width=True):
        nid = str(uuid.uuid4())
        st.session_state.chats[nid] = {"title": "New Chat", "messages": []}
        st.session_state.current_chat_id = nid
        st.session_state.active_view = "chat"
        st.rerun()

    render_html('<div class="sidebar-section-title">Chat History</div>')
    for cid in reversed(list(st.session_state.chats.keys())):
        c_col, d_col = st.columns([5.3, 1], vertical_alignment="center")
        with c_col:
            is_selected = cid == st.session_state.current_chat_id and st.session_state.active_view == "chat"
            btn_type = "primary" if is_selected else "secondary"
            if st.button(st.session_state.chats[cid]["title"], key=f"hist_{cid}", use_container_width=True, type=btn_type):
                st.session_state.current_chat_id = cid
                st.session_state.active_view = "chat"
                st.rerun()
        with d_col:
            if st.button("×", key=f"del_{cid}", help=T["del_help"]):
                if len(st.session_state.chats) > 1:
                    del st.session_state.chats[cid]
                    if st.session_state.current_chat_id == cid:
                        st.session_state.current_chat_id = list(st.session_state.chats.keys())[-1]
                else:
                    st.session_state.chats[cid] = {"title": "New Chat", "messages": []}
                st.rerun()

# ==========================================
# 7. TOP BAR & SUBSCRIPTION PANEL
# ==========================================
cf_token = _read_config_value("CLOUDFLARE_API_TOKEN")
cf_account_id = _read_config_value("CLOUDFLARE_ACCOUNT_ID")
current_chat = st.session_state.chats[st.session_state.current_chat_id]

with st.container():
    render_html('<span class="crown-topbar-anchor"></span>')
    c1, c2, c_spacer, c4 = st.columns([1.6, 2.7, 3.8, 1.9], vertical_alignment="center")
    with c1:
        render_html(
            f'<div style="display:flex;align-items:center;gap:9px;">{crown_img_tag(24)}'
            f'<span style="font-weight:700;font-size:1.08rem;color:#111;">Crown</span></div>'
        )
    with c2:
        arrow = "▴" if st.session_state.show_mode_panel else "▾"
        if st.button(f"Mode: {st.session_state.active_plan} {arrow}", key="toggle_mode_panel_btn"):
            st.session_state.show_mode_panel = not st.session_state.show_mode_panel
            if not st.session_state.show_mode_panel:
                st.session_state.selected_checkout_plan = None
            st.rerun()
    with c4:
        status_btn_label = T["back_chat_top"] if st.session_state.active_view == "hologram" else T["status_btn"]
        if st.button(status_btn_label, key="toggle_hologram_status_btn", use_container_width=True):
            if st.session_state.active_view == "hologram":
                st.session_state.active_view = "chat"
                st.session_state.holo_preview_tier = None
            else:
                st.session_state.active_view = "hologram"
                st.session_state.holo_preview_tier = st.session_state.active_plan
            st.session_state.show_mode_panel = False
            st.rerun()
render_html('<div class="crown-topbar-divider"></div>')

if st.session_state.show_mode_panel:
    with st.container():
        render_html('<span class="crown-mode-dropdown-anchor"></span>')
        h1, h2 = st.columns([8.5, 1.5], vertical_alignment="center")
        h1.markdown(f"**{T['mode_panel_title']}**")
        if h2.button(f"{T['close_panel']} ✕", key="close_mode_panel_btn", use_container_width=True):
            st.session_state.show_mode_panel = False
            st.session_state.selected_checkout_plan = None
            st.rerun()

        cur_limits = PLAN_LIMITS[st.session_state.active_plan]
        msg_cap_txt = "∞" if st.session_state.active_plan == "Imperial" else str(cur_limits["msg"])
        if active_lang == "Việt":
            quota_label = (
                f"Gói hiện tại: <strong>Crown {st.session_state.active_plan}</strong> &nbsp;|&nbsp; "
                f"Đã dùng: <strong>{st.session_state.msg_used}/{msg_cap_txt}</strong> tin nhắn · "
                f"<strong>{st.session_state.img_used}/{cur_limits['img']}</strong> ảnh AI"
            )
        else:
            quota_label = (
                f"Current Plan: <strong>Crown {st.session_state.active_plan}</strong> &nbsp;|&nbsp; "
                f"Used: <strong>{st.session_state.msg_used}/{msg_cap_txt}</strong> messages · "
                f"<strong>{st.session_state.img_used}/{cur_limits['img']}</strong> AI images"
            )
        render_html(f'<div class="quota-strip">{quota_label}</div>')

        cr, ci = st.columns(2, gap="medium")
        with cr:
            render_html(
                f'<div class="sub-card"><div class="sub-title">Crown Royal</div>'
                f'<div class="sub-price">{T["royal_price"]} <span style="font-size:0.84rem;font-weight:400;color:#444;">{T["per_month"]}</span></div>'
                f'<div class="sub-desc"><strong>{T["royal_sub"]}</strong><br><br>{T["royal_bullets"]}</div></div>'
            )
            royal_label = T["royal_active_btn"] if st.session_state.active_plan == "Royal" else T["royal_btn"]
            royal_type = "primary" if st.session_state.active_plan == "Royal" else "secondary"
            if st.button(royal_label, key="select_royal_mode_btn", use_container_width=True, type=royal_type):
                st.session_state.selected_checkout_plan = "Royal"
                st.rerun()
        with ci:
            render_html(
                f'<div class="sub-card-imperial"><div class="sub-title">Crown Imperial <span class="imperial-tag">{T["imperial_badge"]}</span></div>'
                f'<div class="sub-price">{T["imperial_price"]} <span style="font-size:0.84rem;font-weight:400;color:#444;">{T["per_month"]}</span></div>'
                f'<div class="sub-desc"><strong>{T["imperial_sub"]}</strong><br><br>{T["imperial_bullets"]}</div></div>'
            )
            imp_label = T["imperial_active_btn"] if st.session_state.active_plan == "Imperial" else T["imperial_btn"]
            imp_type = "primary" if st.session_state.active_plan == "Imperial" else "secondary"
            if st.button(imp_label, key="select_imperial_mode_btn", use_container_width=True, type=imp_type):
                st.session_state.selected_checkout_plan = "Imperial"
                st.rerun()

        tp = st.session_state.selected_checkout_plan
        if tp in ("Royal", "Imperial"):
            with st.container():
                render_html('<span class="crown-tx-anchor"></span>')
                plan_price = T["royal_price"] if tp == "Royal" else T["imperial_price"]
                st.markdown(f"#### {T['tx_title']}: **Crown {tp}** ({plan_price} {T['per_month']})")
                cn, cp = st.columns(2)
                cn.text_input(T["tx_name_label"], placeholder=T["tx_name_ph"], key="inline_sub_name")
                pm = cp.selectbox(T["tx_pay_label"], T["tx_pay_opts"], key="inline_sub_pay_method")
                bc, bx = st.columns([7, 3])
                if bc.button(f"{T['tx_confirm']} ({tp})", key="confirm_inline_tx_btn", type="primary", use_container_width=True):
                    if tp not in st.session_state.subscribed_plans:
                        st.session_state.subscribed_plans.append(tp)
                    st.session_state.active_plan = tp
                    st.session_state.holo_preview_tier = tp
                    code = f"CRW-{uuid.uuid4().hex[:8].upper()}"
                    st.session_state.tx_receipt = T["tx_success"].format(code=code, plan=tp, method=pm)
                    st.session_state.selected_checkout_plan = None
                    st.rerun()
                if bx.button(T["tx_cancel"], key="cancel_inline_tx_btn", use_container_width=True):
                    st.session_state.selected_checkout_plan = None
                    st.rerun()
        if st.session_state.tx_receipt:
            st.success(st.session_state.tx_receipt)
        if st.session_state.active_plan != "Standard":
            if st.button(T["standard_btn"], key="back_to_standard_btn", use_container_width=True):
                st.session_state.active_plan = "Standard"
                st.session_state.holo_preview_tier = "Standard"
                st.session_state.selected_checkout_plan = None
                st.rerun()

# ==========================================
# 8. HOLOGRAM VIEW OR MAIN CHAT VIEW
# ==========================================
def render_hologram_view():
    real_plan = st.session_state.active_plan
    view_plan = st.session_state.holo_preview_tier or real_plan
    if view_plan not in PLAN_LIMITS:
        view_plan = real_plan

    # Quick Tier Preview Bar for all 3 Hologram styles
    p_lbl, p1, p2, p3 = st.columns([3.1, 2.3, 2.3, 2.3], vertical_alignment="center")
    p_lbl.markdown(f"**{T['holo_preview_label']}**")
    for col, tier_name in zip((p1, p2, p3), ("Standard", "Royal", "Imperial")):
        badge = " ★" if tier_name == real_plan else ""
        b_type = "primary" if tier_name == view_plan else "secondary"
        if col.button(f"{tier_name}{badge}", key=f"holo_pick_{tier_name}", use_container_width=True, type=b_type):
            st.session_state.holo_preview_tier = tier_name
            st.rerun()

    if view_plan != real_plan:
        st.info(T["holo_preview_note"].format(plan=view_plan, real=real_plan))

    limits = PLAN_LIMITS[view_plan]
    tier_cls = f"holo-tier-{view_plan.lower()}"
    engine_ok = bool(cf_token and cf_account_id)
    engine_status = T["holo_engine_ok"] if engine_ok else T["holo_engine_warn"]

    if view_plan == "Imperial":
        msg_val_str = f"{st.session_state.msg_used} / ∞ ({T['holo_unlimited']})"
        msg_pct = 100
    else:
        msg_val_str = f"{st.session_state.msg_used} / {limits['msg']}"
        msg_pct = min(100, int((st.session_state.msg_used / max(1, limits["msg"])) * 100))

    img_val_str = f"{st.session_state.img_used} / {limits['img']}"
    img_pct = min(100, int((st.session_state.img_used / max(1, limits["img"])) * 100))
    ctx_val_str = f"{limits['history_window']} {T['holo_ctx_unit']}"
    ctx_pct = int((limits["history_window"] / 32) * 100)

    def _feat_card(title: str, desc: str, badge_type: str) -> str:
        if badge_type == "on":
            b_html = f'<span class="holo-badge-on">{T["st_on"]}</span>'
        elif badge_type == "ready":
            b_html = f'<span class="holo-badge-ready">{T["st_ready"]}</span>'
        else:
            b_html = f'<span class="holo-badge-locked">{T["st_locked"]}</span>'
        return (
            '<div class="holo-feat-item">'
            f'<div><div class="holo-feat-name">{title}</div><div class="holo-feat-desc">{desc}</div></div>'
            f'{b_html}</div>'
        )

    research_state = "locked" if not limits["deep_research"] else ("on" if st.session_state.deep_research else "ready")
    img_state = "on" if st.session_state.create_image_mode else "ready"
    search_state = "on" if st.session_state.use_search else "ready"

    features_html = "".join([
        _feat_card(T["holo_f_core"][0], T["holo_f_core"][1], "on"),
        _feat_card(T["holo_f_title"][0], T["holo_f_title"][1], "on"),
        _feat_card(T["holo_f_img"][0], T["holo_f_img"][1], img_state),
        _feat_card(T["holo_f_search"][0], T["holo_f_search"][1], search_state),
        _feat_card(T["holo_f_research"][0], T["holo_f_research"][1], research_state),
        _feat_card(T["holo_f_vision"][0], T["holo_f_vision"][1], "ready"),
    ])

    dot_html = '<span class="holo-pulse-dot"></span>' if engine_ok else ""
    holo_html = f"""
    <div class="holo-stage {tier_cls}">
      <div class="holo-top-row">
        <span class="holo-eyebrow">✦ {T["holo_eyebrow"]}</span>
        <span class="holo-engine-pill">{dot_html}{engine_status}</span>
      </div>
      <div class="holo-hero">
        <div class="holo-core-wrap">
          <div class="holo-aura"></div>
          <div class="holo-ring-1"></div>
          <div class="holo-ring-2"></div>
          <div class="holo-ring-3"></div>
          <div class="holo-crown-float">{crown_img_tag(72)}</div>
        </div>
        <div class="holo-base-beam"></div>
        <div class="holo-tier-chip">{T["holo_tier_tag"][view_plan]}</div>
        <div class="holo-tier-title">Crown {view_plan} Hologram</div>
        <div class="holo-tier-sub">{T["holo_tier_desc"][view_plan]}</div>
      </div>
      <div class="holo-metrics-grid">
        <div class="holo-metric-card">
          <div class="holo-metric-label">{T["holo_msg_label"]}</div>
          <div class="holo-metric-val">{msg_val_str}</div>
          <div class="holo-bar-track"><div class="holo-bar-fill" style="width:{max(6, msg_pct)}%;"></div></div>
        </div>
        <div class="holo-metric-card">
          <div class="holo-metric-label">{T["holo_img_label"]}</div>
          <div class="holo-metric-val">{img_val_str}</div>
          <div class="holo-bar-track"><div class="holo-bar-fill" style="width:{max(6, img_pct)}%;"></div></div>
        </div>
        <div class="holo-metric-card">
          <div class="holo-metric-label">{T["holo_ctx_label"]}</div>
          <div class="holo-metric-val">{ctx_val_str}</div>
          <div class="holo-bar-track"><div class="holo-bar-fill" style="width:{ctx_pct}%;"></div></div>
        </div>
      </div>
      <div class="holo-section-hd">{T["holo_features_title"]}</div>
      <div class="holo-features-grid">{features_html}</div>
    </div>
    """
    render_html(holo_html)

    # Interactive Module Deck right under the Hologram
    with st.container():
        st.markdown(f"**{T['holo_controls_title']}**")
        t1, t2, t3 = st.columns(3)
        t1.toggle("Create Image", key="create_image_mode")
        dr_lbl = "Deep Research (Royal+)" if real_plan == "Standard" else "Deep Research"
        t2.toggle(dr_lbl, key="deep_research")
        t3.toggle("Google Search", key="use_search")

    ha1, ha2, ha3 = st.columns([4.2, 4.1, 1.7], vertical_alignment="center")
    with ha1:
        if st.button(T["back_chat_btn"], key="holo_back_chat_btn", use_container_width=True, type="primary"):
            st.session_state.active_view = "chat"
            st.session_state.holo_preview_tier = None
            st.rerun()
    with ha2:
        if st.button(T["open_upgrade_btn"], key="holo_open_upgrade_btn", use_container_width=True):
            st.session_state.show_mode_panel = True
            st.rerun()
    with ha3:
        st.selectbox("Language", options=["Việt", "English"], key="ui_language", label_visibility="collapsed")


if st.session_state.active_view == "hologram":
    render_hologram_view()
else:
    if not cf_token or not cf_account_id:
        st.warning("Chưa phát hiện đủ `CLOUDFLARE_API_TOKEN` và `CLOUDFLARE_ACCOUNT_ID` trong Secrets.")

    chat_container = st.container()
    with chat_container:
        if not current_chat["messages"]:
            slot_cls = "crown-welcome-slot crown-welcome-slot-delayed" if just_played_splash else "crown-welcome-slot"
            render_html(
                f'<div class="crown-welcome"><div class="{slot_cls}" id="crown-welcome-slot">{crown_img_tag(74)}</div>'
                f'<div class="crown-welcome-sub">{T["welcome_sub"]}</div></div>'
            )
            cols = st.columns(2)
            for i, (st_title, st_prompt) in enumerate(T["suggestions"]):
                if cols[i % 2].button(f"{st_title}\n\n{st_prompt}", key=f"sug_{i}", use_container_width=True):
                    st.session_state.pending_prompt = st_prompt
                    st.rerun()
        else:
            crown_av, user_av = get_avatar_paths()
            for msg in current_chat["messages"]:
                with st.chat_message(msg["role"], avatar=user_av if msg["role"] == "user" else crown_av):
                    st.markdown(msg["content"])
                    if msg.get("image_bytes"):
                        st.image(msg["image_bytes"], use_container_width=True)

    with st.container():
        render_html('<span class="crown-bottom-anchor"></span>')
        qf = st.session_state.get(f"uploader_{st.session_state.uploader_key}")
        if qf is not None:
            cf1, cf2 = st.columns([6, 1], vertical_alignment="center")
            cf1.markdown(f'<div class="attach-badge">{T["attach_badge"]} <strong>{qf.name}</strong></div>', unsafe_allow_html=True)
            if cf2.button(T["remove_file"], key="remove_file_btn", use_container_width=True):
                st.session_state.uploader_key += 1
                st.rerun()

        cd, cc, cl = st.columns([0.85, 9.45, 1.7], vertical_alignment="center")
        with cd:
            with st.popover("...", help=T["tools_help"]):
                st.markdown("**Upload Files**")
                uf = st.file_uploader(
                    "Upload",
                    type=["png", "jpg", "jpeg", "webp", "txt", "py", "csv", "md", "json"],
                    key=f"uploader_{st.session_state.uploader_key}",
                    label_visibility="collapsed",
                )
                if uf is not None and uf.type and uf.type.startswith("image/"):
                    st.image(uf, use_container_width=True)
                st.divider()
                st.toggle("Create Image", key="create_image_mode")
                dr_label = "Deep Research (Royal+)" if st.session_state.active_plan == "Standard" else "Deep Research"
                st.toggle(dr_label, key="deep_research")
                st.toggle("Google Search", key="use_search")
        typed_prompt = cc.chat_input(T["chat_placeholder"])
        cl.selectbox("Language", options=["Việt", "English"], key="ui_language", label_visibility="collapsed")

    # ==========================================
    # 9. MESSAGE EXECUTION & QUOTA ENFORCEMENT
    # ==========================================
    prompt = st.session_state.pending_prompt or typed_prompt
    st.session_state.pending_prompt = None
    if prompt:
        active_plan = st.session_state.active_plan
        limits = PLAN_LIMITS[active_plan]

        if not cf_token or not cf_account_id:
            chat_container.error("Thiếu `CLOUDFLARE_API_TOKEN` hoặc `CLOUDFLARE_ACCOUNT_ID` trong Secrets.")
        elif st.session_state.deep_research and not limits["deep_research"]:
            chat_container.warning(T["research_locked"])
        elif st.session_state.create_image_mode and st.session_state.img_used >= limits["img"]:
            chat_container.warning(
                T["quota_img_reached"].format(plan=active_plan, used=st.session_state.img_used, limit=limits["img"])
            )
        elif not st.session_state.create_image_mode and st.session_state.msg_used >= limits["msg"]:
            chat_container.warning(T["quota_msg_reached"])
        else:
            p_str = str(prompt)
            if not current_chat["messages"]:
                current_chat["title"] = p_str[:26] + ("..." if len(p_str) > 26 else "")
            af = st.session_state.get(f"uploader_{st.session_state.uploader_key}")
            disp = p_str + (f"\n\n*{T['attach_badge']} `{af.name}`*" if af is not None else "")
            current_chat["messages"].append({"role": "user", "content": disp})
            crown_av, user_av = get_avatar_paths()

            with chat_container:
                with st.chat_message("user", avatar=user_av):
                    st.markdown(disp)
                with st.chat_message("assistant", avatar=crown_av):
                    ph, final_reply, img_out = st.empty(), "", None
                    try:
                        if st.session_state.create_image_mode:
                            ph.markdown(T["status_img"])
                            img_out, err = generate_cloudflare_image(cf_token, cf_account_id, p_str)
                            if img_out:
                                st.session_state.img_used += 1
                                final_reply = f"{T['img_done']} *{p_str}*"
                                ph.markdown(final_reply)
                                st.image(img_out, use_container_width=True)
                            else:
                                final_reply = f"Error: {err}"
                                ph.error(final_reply)
                        else:
                            ph.markdown(T["status_research"] if st.session_state.deep_research else T["status_reply"])
                            for part in stream_cloudflare_response(
                                cf_token,
                                cf_account_id,
                                current_chat["messages"],
                                af,
                                active_plan,
                                st.session_state.use_search,
                                st.session_state.deep_research,
                                active_lang,
                            ):
                                final_reply = str(part)
                                ph.markdown(final_reply + " ▌")
                            final_reply = final_reply or "No response."
                            ph.markdown(final_reply)
                            st.session_state.msg_used += 1
                    except Exception as e:
                        final_reply = f"**Cloudflare API Error:** {str(e)}"
                        ph.error(final_reply)

            entry = {"role": "assistant", "content": final_reply}
            if img_out:
                entry["image_bytes"] = img_out
            current_chat["messages"].append(entry)

            msg_count = len(current_chat["messages"])
            if msg_count in (2, 4) and not current_chat.get("title_locked"):
                smart_title = generate_chat_title(cf_token, cf_account_id, current_chat["messages"], active_lang)
                if smart_title:
                    current_chat["title"] = smart_title
                    if msg_count >= 4:
                        current_chat["title_locked"] = True

            if af is not None:
                st.session_state.uploader_key += 1
            st.rerun()

# ==========================================
# 10. SPLASH INTRO CHOREOGRAPHY
# ==========================================
if just_played_splash and st.session_state.active_view == "chat":
    splash_script = """
    <script>
    (function() {
      let attempts = 0;
      const CROWN_HTML = __CROWN_HTML__;
      const STAR_HTML = __STAR_HTML__;

      const finishCleanup = (doc, anchor, bg, slot) => {
        if (slot) {
          slot.style.opacity = '1';
          slot.classList.remove('crown-welcome-slot-delayed');
        }
        if (anchor && anchor.parentNode === doc.body) doc.body.removeChild(anchor);
        if (bg && bg.parentNode === doc.body) doc.body.removeChild(bg);
      };

      const runSplash = () => {
        let doc;
        try { doc = window.parent.document; } catch (e) { return; }
        const slot = doc.getElementById('crown-welcome-slot');
        if (!doc.body || !slot) {
          if (attempts < 60) { attempts++; requestAnimationFrame(runSplash); }
          return;
        }
        if (doc.getElementById('crown-splash-anchor')) return;

        const bg = doc.createElement('div');
        bg.id = 'crown-splash-bg';
        bg.className = 'crown-splash-bg';

        const anchor = doc.createElement('div');
        anchor.id = 'crown-splash-anchor';
        anchor.className = 'crown-splash-anchor';
        anchor.innerHTML =
          '<div class="crown-splash-icon" id="crown-splash-icon">' +
            CROWN_HTML +
            '<div class="crown-splash-glint-mask"><div class="crown-splash-glint-beam" id="crown-splash-glint"></div></div>' +
            '<div class="crown-splash-star" id="crown-splash-star">' + STAR_HTML + '</div>' +
          '</div>' +
          '<div class="crown-splash-word-clip"><span class="crown-splash-word" id="crown-splash-word">Crown</span></div>';

        doc.body.appendChild(bg);
        doc.body.appendChild(anchor);

        const iconWrap = doc.getElementById('crown-splash-icon');
        const glint = doc.getElementById('crown-splash-glint');
        const star = doc.getElementById('crown-splash-star');
        const word = doc.getElementById('crown-splash-word');

        setTimeout(() => finishCleanup(doc, anchor, bg, slot), 3700);

        try {
          iconWrap.animate(
            [{ opacity: 0, transform: 'scale(0.76)' }, { opacity: 1, transform: 'scale(1)' }],
            { duration: 360, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' }
          );
          if (glint) {
            glint.animate(
              [
                { transform: 'translate3d(-70px, 0, 0) skewX(-24deg)', opacity: 0, offset: 0 },
                { opacity: 1, offset: 0.16 },
                { opacity: 1, offset: 0.84 },
                { transform: 'translate3d(210px, 0, 0) skewX(-24deg)', opacity: 0, offset: 1 }
              ],
              { delay: 500, duration: 580, easing: 'cubic-bezier(0.25, 0.9, 0.3, 1)', fill: 'forwards' }
            );
          }
          if (star) {
            star.animate(
              [
                { transform: 'scale(0) rotate(-18deg)', opacity: 0, offset: 0 },
                { transform: 'scale(1.22) rotate(10deg)', opacity: 1, offset: 0.34 },
                { transform: 'scale(0.96) rotate(22deg)', opacity: 1, offset: 0.68 },
                { transform: 'scale(0) rotate(42deg)', opacity: 0, offset: 1 }
              ],
              { delay: 980, duration: 760, fill: 'forwards' }
            );
          }
          const wordAnim = word.animate(
            [
              { transform: 'translate3d(0, -115%, 0)', opacity: 0, offset: 0 },
              { transform: 'translate3d(0, 0%, 0)', opacity: 1, offset: 0.28 },
              { transform: 'translate3d(0, 0%, 0)', opacity: 1, offset: 0.76 },
              { transform: 'translate3d(0, -115%, 0)', opacity: 0, offset: 1 }
            ],
            { delay: 280, duration: 1850, fill: 'forwards' }
          );
          wordAnim.onfinish = () => {
            iconWrap.style.background = 'transparent';
            const aRect = anchor.getBoundingClientRect();
            const sRect = slot.getBoundingClientRect();
            const dx = (sRect.left + sRect.width / 2) - (aRect.left + aRect.width / 2);
            const dy = (sRect.top + sRect.height / 2) - (aRect.top + aRect.height / 2);

            bg.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 520, fill: 'forwards' });
            const flyAnim = anchor.animate(
              [{ transform: 'translate3d(0px, 0px, 0px)' }, { transform: 'translate3d(' + dx + 'px, ' + dy + 'px, 0px)' }],
              { duration: 680, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' }
            );
            flyAnim.onfinish = () => window.parent.requestAnimationFrame(() => finishCleanup(doc, anchor, bg, slot));
          };
        } catch (err) {
          finishCleanup(doc, anchor, bg, slot);
        }
      };

      runSplash();
    })();
    </script>
    """.replace("__CROWN_HTML__", json.dumps(crown_img_tag(74))).replace("__STAR_HTML__", json.dumps(STAR_SPARKLE_SVG))

    components.html(splash_script, height=0)
