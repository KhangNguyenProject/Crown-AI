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
        "holo_upgrade_short": "Nâng cấp",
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
        "holo_engine_ok": "ONLINE",
        "holo_engine_warn": "NO API",
        "holo_hint": "Kéo chuột xoay 360° • Cuộn thu phóng • Bấm nút quỹ đạo để xem chi tiết",
        "holo_pause": "Tạm dừng",
        "holo_resume": "Tiếp tục",
        "holo_reset": "Đặt lại góc",
        "holo_unlimited": "Không giới hạn",
        "holo_ctx_unit": "lượt",
        "holo_stat_msg": "Tin nhắn",
        "holo_stat_img": "Ảnh AI",
        "holo_stat_ctx": "Bộ nhớ",
        "holo_stat_orb": "Tính năng",
        "holo_stat_node_unit": "nút",
        "st_on": "ĐANG BẬT",
        "st_ready": "SẴN SÀNG",
        "st_royal": "ROYAL+",
        "st_imp": "IMPERIAL",
        "holo_nodes": {
            "msg": ("Tin nhắn", "Hạn mức hội thoại thay đổi mượt theo từng gói"),
            "img": ("Ảnh AI", "Tạo ảnh độ phân giải cao bằng Flux / SDXL"),
            "ctx": ("Bộ nhớ", "Số lượt hội thoại liên tục được AI ghi nhớ"),
            "core": ("Llama 3.3 70B", "Lõi hội thoại streaming 4.096 tokens chống ngắt câu"),
            "search": ("Google Search", "Tổng hợp thông tin có cấu trúc & cập nhật"),
            "vision": ("Vision & Files", "Đọc ảnh (Llama 3.2 Vision), code & tệp dữ liệu"),
            "title": ("Auto Topic", "Llama 3.1 8B tự động đặt tên cuộc trò chuyện"),
            "research": ("Deep Research", "Nghiên cứu chuyên sâu, phân tích đa tầng & lập báo cáo"),
            "multiangle": ("Phân tích đa chiều", "Bóc tách góc nhìn phản biện kèm ví dụ thực tiễn"),
            "speed": ("Ưu tiên tốc độ", "Độ trễ thấp trên hạ tầng Cloudflare AI"),
            "executive": ("Imperial Executive", "Tư duy điều hành: chiến lược, phán quyết & lộ trình"),
            "riskmatrix": ("Ma trận rủi ro", "Tự dự báo rủi ro ẩn & phản biện phương án sâu"),
            "earlyaccess": ("Early Access AI", "Truy cập sớm tính năng mới & hỗ trợ ưu tiên"),
        },
        "holo_speed_val": {"Royal": "Ưu tiên cao", "Imperial": "Tối đa"},
        "holo_research_val": {"Royal": "Mở khóa", "Imperial": "Ưu tiên #1"},
        "holo_active_plan_tip": "Gói hiện tại",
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
        "holo_upgrade_short": "Upgrade",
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
        "holo_engine_ok": "ONLINE",
        "holo_engine_warn": "NO API",
        "holo_hint": "Drag to orbit 360° • Scroll to zoom • Click any orbiting node to inspect",
        "holo_pause": "Pause",
        "holo_resume": "Resume",
        "holo_reset": "Reset View",
        "holo_unlimited": "Unlimited",
        "holo_ctx_unit": "turns",
        "holo_stat_msg": "Messages",
        "holo_stat_img": "AI Images",
        "holo_stat_ctx": "Memory",
        "holo_stat_orb": "Features",
        "holo_stat_node_unit": "nodes",
        "st_on": "ACTIVE",
        "st_ready": "READY",
        "st_royal": "ROYAL+",
        "st_imp": "IMPERIAL",
        "holo_nodes": {
            "msg": ("Messages", "Message quota morphs smoothly per tier"),
            "img": ("AI Images", "High-speed image synthesis via Flux / SDXL"),
            "ctx": ("Memory", "Continuous conversation turns retained in context"),
            "core": ("Llama 3.3 70B", "4,096-token streaming engine with cutoff protection"),
            "search": ("Google Search", "Structured, up-to-date factual synthesis mode"),
            "vision": ("Vision & Files", "Reads images (Llama 3.2 Vision), code & text files"),
            "title": ("Auto Topic", "Llama 3.1 8B automatic conversation title generator"),
            "research": ("Deep Research", "Multi-layered analysis, synthesis & full reports"),
            "multiangle": ("Multi-Angle AI", "Structured critique with practical breakdowns"),
            "speed": ("Priority Speed", "Low-latency priority routing on Cloudflare AI"),
            "executive": ("Imperial Executive", "Strategic verdict, execution blueprints & leadership grade"),
            "riskmatrix": ("Risk Matrix", "Proactively anticipates unstated risks & edge cases"),
            "earlyaccess": ("Early Access AI", "First access to new releases & priority support"),
        },
        "holo_speed_val": {"Royal": "Priority", "Imperial": "Maximum"},
        "holo_research_val": {"Royal": "Unlocked", "Imperial": "Priority #1"},
        "holo_active_plan_tip": "Active plan",
        "suggestions": [
            ("Key AI Trends Summary", "Summarize the most impactful practical AI trends right now."),
            ("Project Roadmap Analysis", "Analyze pros, cons, and a launch roadmap for an AI web assistant."),
            ("Clean Python Data Script", "Write a clean Python script to parse and filter records from a CSV file."),
            ("Compare Royal & Imperial", "Compare the benefits of Crown Royal and Crown Imperial."),
        ],
    },
}

# ==========================================
# 3. PAGE CONFIG & CORE UI CSS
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

/* TOP BAR & HOLOGRAPHIC STATUS BUTTON */
.crown-topbar-divider { border-bottom:1px solid #F2EAD3; margin:0.45rem 0 0.75rem 0; }
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stChatInput"])) div.stButton > button {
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
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stChatInput"])) div[data-testid="column"]:last-of-type div.stButton > button,
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stChatInput"])) div[data-testid="stColumn"]:last-of-type div.stButton > button {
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
div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor):not(:has(div[data-testid="stChatInput"])) {
  background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:16px !important;
  padding:1.1rem 1.25rem 1.2rem 1.25rem !important; margin-bottom:1rem !important;
  box-shadow:0 10px 28px rgba(212,167,44,0.16) !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-tx-anchor):not(:has(span.crown-mode-dropdown-anchor)) {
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
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(span.crown-topbar-anchor)) {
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
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(span.crown-topbar-anchor)) div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C1921B 100%) !important;
  border:1px solid #A87D12 !important; border-radius:12px !important; min-height:46px !important;
  color:#111111 !important; font-weight:700 !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(span.crown-topbar-anchor)) div[data-testid="stSelectbox"] span,
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(span.crown-topbar-anchor)) div[data-testid="stSelectbox"] svg { color:#111111 !important; fill:#111111 !important; }
[data-testid="stPopoverBody"] { background-color:#FFFFFF !important; border:1px solid #D4A72C !important; border-radius:14px !important; color:#111111 !important; }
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
</style>
""".replace("__NEW_CHAT_ICON_URI__", NEW_CHAT_ICON_URI).replace("__CROWN_ICON_URI__", CROWN_ICON_URI)

FULLSCREEN_HOLO_CSS = """
<style>
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
footer {
  display:none !important;
}
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"], .stMainBlockContainer {
  overflow:hidden !important;
  padding:0 !important;
  margin:0 !important;
  max-width:100vw !important;
  width:100vw !important;
  height:100vh !important;
  min-height:100vh !important;
  background:#030812 !important;
}
iframe[height="789"] {
  position:fixed !important;
  inset:0 !important;
  width:100vw !important;
  height:100vh !important;
  border:none !important;
  margin:0 !important;
  padding:0 !important;
  z-index:100 !important;
  display:block !important;
}
div[data-testid="stElementContainer"]:has(span.holo-floating-controls-anchor) {
  height:0 !important;
  min-height:0 !important;
  margin:0 !important;
  padding:0 !important;
  overflow:hidden !important;
  opacity:0 !important;
  pointer-events:none !important;
}
div[data-testid="stVerticalBlock"]:has(span.holo-floating-controls-anchor):not(:has(iframe[height="789"])) {
  position:fixed !important;
  top:14px !important;
  left:16px !important;
  z-index:99999 !important;
  width:214px !important;
  min-width:214px !important;
  max-width:214px !important;
  background:transparent !important;
  padding:0 !important;
  margin:0 !important;
  gap:0 !important;
}
div[data-testid="stVerticalBlock"]:has(span.holo-floating-controls-anchor):not(:has(iframe[height="789"])) [data-testid="stHorizontalBlock"] {
  gap:8px !important;
  flex-wrap:nowrap !important;
}
div[data-testid="stVerticalBlock"]:has(span.holo-floating-controls-anchor):not(:has(iframe[height="789"])) div.stButton > button {
  background:rgba(10,16,30,0.74) !important;
  border:1.2px solid rgba(244,212,110,0.68) !important;
  border-radius:999px !important;
  color:#FFF8E1 !important;
  min-height:36px !important;
  height:36px !important;
  padding:0 12px !important;
  box-shadow:0 4px 16px rgba(0,0,0,0.38) !important;
  backdrop-filter:blur(10px) !important;
  -webkit-backdrop-filter:blur(10px) !important;
}
div[data-testid="stVerticalBlock"]:has(span.holo-floating-controls-anchor):not(:has(iframe[height="789"])) div.stButton > button p {
  color:#FFF8E1 !important;
  font-size:0.78rem !important;
  font-weight:700 !important;
  white-space:nowrap !important;
  margin:0 !important;
}
div[data-testid="stVerticalBlock"]:has(span.holo-floating-controls-anchor):not(:has(iframe[height="789"])) div.stButton > button:hover {
  border-color:#FFE082 !important;
  background:rgba(212,167,44,0.36) !important;
}
div[data-testid="stVerticalBlock"]:has(span.holo-floating-controls-anchor):not(:has(iframe[height="789"])) div[data-testid="stColumn"]:last-of-type div.stButton > button,
div[data-testid="stVerticalBlock"]:has(span.holo-floating-controls-anchor):not(:has(iframe[height="789"])) div[data-testid="column"]:last-of-type div.stButton > button {
  background:linear-gradient(125deg, #FFF3BF 0%, #E7C254 42%, #8BE8FF 100%) !important;
  border:1.2px solid rgba(255,238,168,0.92) !important;
}
div[data-testid="stVerticalBlock"]:has(span.holo-floating-controls-anchor):not(:has(iframe[height="789"])) div[data-testid="stColumn"]:last-of-type div.stButton > button p,
div[data-testid="stVerticalBlock"]:has(span.holo-floating-controls-anchor):not(:has(iframe[height="789"])) div[data-testid="column"]:last-of-type div.stButton > button p {
  color:#111111 !important;
}
</style>
"""

render_html(CUSTOM_CSS)

# ==========================================
# 4. FULLSCREEN 3D ATOMIC HOLOGRAM ENGINE
#    (100% client-side smooth morphing, zero reload!)
# ==========================================
HOLOGRAM_3D_TEMPLATE = """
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
    position: fixed; inset: 0; width: 100vw; height: 100vh;
    overflow: hidden; cursor: grab; touch-action: none;
  }
  #holo-root:active { cursor: grabbing; }

  .holo-scanlines {
    position: absolute; inset: 0; z-index: 2; pointer-events: none;
    background: repeating-linear-gradient(
      180deg,
      rgba(255,255,255,0.022) 0px,
      rgba(255,255,255,0.022) 1px,
      transparent 2px,
      transparent 4px
    );
  }
  .holo-laser {
    position: absolute; left: 0; right: 0; height: 110px; top: -120px; z-index: 3; pointer-events: none;
    background: linear-gradient(180deg, transparent 0%, var(--laser-a, rgba(124,232,255,0.12)) 48%, var(--laser-b, rgba(255,224,130,0.22)) 52%, transparent 100%);
    animation: laserSweep 5.4s linear infinite;
    transition: background 0.55s ease;
  }
  @keyframes laserSweep {
    0% { transform: translateY(0); opacity: 0; }
    10% { opacity: 1; }
    90% { opacity: 1; }
    100% { transform: translateY(115vh); opacity: 0; }
  }

  /* Depth-layered canvases for true 3D occlusion around central Crown logo */
  canvas.layer-canvas { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
  #cv-back { z-index: 5; }
  #cv-crown { z-index: 14; }
  #cv-front { z-index: 18; }
  #nodes-layer { position: absolute; inset: 0; pointer-events: none; }

  /* Orbiting Status Nodes */
  .holo-node {
    position: absolute; left: 0; top: 0;
    pointer-events: auto; cursor: pointer;
    display: flex; align-items: center; gap: 8px;
    padding: 6px 12px 6px 9px;
    border-radius: 999px;
    background: rgba(8, 15, 29, 0.72);
    border: 1.2px solid rgba(128, 232, 255, 0.58);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    color: #F6FAFF; white-space: nowrap;
    box-shadow: 0 0 18px rgba(96, 220, 255, 0.25), inset 0 0 12px rgba(255,255,255,0.06);
    transition: border-color 0.35s ease, box-shadow 0.35s ease, background 0.35s ease;
    will-change: transform, opacity;
  }
  .holo-node:hover, .holo-node.selected {
    border-color: #FFE082 !important;
    box-shadow: 0 0 28px rgba(255, 218, 102, 0.72), inset 0 0 16px rgba(255, 224, 130, 0.24) !important;
  }
  .holo-node.state-on { border-color: rgba(246, 212, 104, 0.85); }
  .holo-node.state-ready { border-color: rgba(114, 230, 255, 0.72); }
  .holo-node.state-royal { border-color: rgba(186, 152, 255, 0.88); background: rgba(24, 14, 52, 0.78); }
  .holo-node.state-imperial { border-color: rgba(255, 222, 114, 0.94); background: rgba(34, 24, 6, 0.82); box-shadow: 0 0 22px rgba(255, 208, 72, 0.38); }
  .holo-node.node-pulse { animation: nodeFlash 0.65s ease; }
  @keyframes nodeFlash {
    0% { filter: brightness(1); }
    35% { filter: brightness(1.65); }
    100% { filter: brightness(1); }
  }

  .node-orb { width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; transition: background 0.35s ease, box-shadow 0.35s ease; }
  .state-on .node-orb { background: #FFD86B; box-shadow: 0 0 10px #FFD86B, 0 0 16px #FFAE00; }
  .state-ready .node-orb { background: #6EEBFF; box-shadow: 0 0 10px #6EEBFF; }
  .state-royal .node-orb { background: #D2AEFF; box-shadow: 0 0 10px #C294FF, 0 0 18px #9A6CFF; }
  .state-imperial .node-orb { background: #FFF2A6; box-shadow: 0 0 12px #FFD75E, 0 0 20px #FFA800; }

  .node-text { display: flex; flex-direction: column; line-height: 1.15; }
  .node-title { font-size: 11.2px; font-weight: 700; letter-spacing: 0.2px; color: #FFFFFF; }
  .node-val { font-size: 10.2px; font-weight: 600; color: #9DEFFF; margin-top: 1px; }
  .state-on .node-val { color: #FFE184; }
  .state-royal .node-val { color: #E2CEFF; }
  .state-imperial .node-val { color: #FFF0AE; }

  /* TOP CENTER TIER SWITCHER (Sliding active pill!) */
  .top-center-dock {
    position: absolute; top: 14px; left: 50%; transform: translateX(-50%);
    z-index: 45; display: flex; flex-direction: column; align-items: center; gap: 8px;
    pointer-events: none;
  }
  .tier-switcher {
    position: relative; pointer-events: auto;
    display: inline-flex; align-items: center;
    padding: 4px; border-radius: 999px;
    background: rgba(8, 13, 25, 0.72);
    border: 1.2px solid rgba(255, 255, 255, 0.22);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.42);
  }
  #tier-indicator {
    position: absolute; top: 4px; bottom: 4px; left: 4px;
    border-radius: 999px; z-index: 0; pointer-events: none;
    transition: transform 0.42s cubic-bezier(0.22, 1, 0.36, 1),
                width 0.42s cubic-bezier(0.22, 1, 0.36, 1),
                background 0.45s ease, box-shadow 0.45s ease;
  }
  .tier-tab {
    position: relative; z-index: 1; cursor: pointer;
    font-family: inherit; font-size: 12px; font-weight: 700; letter-spacing: 0.25px;
    color: rgba(235, 243, 255, 0.78);
    background: transparent; border: none; padding: 7px 18px;
    border-radius: 999px; white-space: nowrap;
    transition: color 0.3s ease;
  }
  .tier-tab:hover { color: #FFFFFF; }
  .tier-tab.active { color: #0B0F1A; }
  .tier-star { color: #FFD75E; margin-left: 3px; font-size: 11px; }
  .tier-tab.active .tier-star { color: #6E4A00; }

  /* Compact Live Animated Stats Strip right beneath tier switcher */
  .stats-strip {
    display: flex; align-items: center; gap: 8px;
    padding: 5px 10px; border-radius: 999px;
    background: rgba(8, 13, 25, 0.56);
    border: 1px solid rgba(255, 255, 255, 0.14);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    pointer-events: auto;
  }
  .stat-chip {
    display: flex; align-items: center; gap: 6px;
    padding: 2px 8px; border-radius: 999px;
    font-size: 10.6px; color: rgba(230, 240, 255, 0.85); white-space: nowrap;
  }
  .stat-chip + .stat-chip { border-left: 1px solid rgba(255, 255, 255, 0.14); }
  .stat-k { opacity: 0.7; font-weight: 600; }
  .stat-v { font-weight: 800; color: #FFFFFF; font-variant-numeric: tabular-nums; transition: color 0.35s ease; }
  .stat-bar-wrap { width: 34px; height: 4px; border-radius: 99px; background: rgba(255,255,255,0.16); overflow: hidden; }
  .stat-bar-fill { height: 100%; border-radius: 99px; width: 10%; transition: width 0.55s cubic-bezier(0.22, 1, 0.36, 1), background 0.45s ease; }

  /* TOP RIGHT HUD (stays clear of top-left Streamlit Exit/Upgrade buttons) */
  .hud-top-right {
    position: absolute; top: 14px; right: 16px; z-index: 45;
    display: flex; align-items: center; gap: 7px;
  }
  .hud-pill {
    font-size: 10.8px; font-weight: 700; letter-spacing: 0.7px; text-transform: uppercase;
    padding: 7px 11px; border-radius: 999px;
    color: #FFF7DC; background: rgba(8, 12, 22, 0.65);
    border: 1px solid rgba(244, 212, 110, 0.48);
    backdrop-filter: blur(10px); display: inline-flex; align-items: center; gap: 6px;
  }
  .live-dot { width: 7px; height: 7px; border-radius: 50%; background: #42F5A4; box-shadow: 0 0 10px #42F5A4; }
  .live-dot.warn { background: #FF8A65; box-shadow: 0 0 10px #FF8A65; }
  .hud-btn {
    cursor: pointer; font-family: inherit; font-size: 11px; font-weight: 700;
    padding: 7px 12px; border-radius: 999px;
    color: #FFF8E1; background: rgba(10, 16, 30, 0.72);
    border: 1px solid rgba(132, 232, 255, 0.5);
    backdrop-filter: blur(10px); transition: all 0.22s ease;
  }
  .hud-btn:hover { border-color: #FFE082; background: rgba(212, 167, 44, 0.28); }

  /* BOTTOM HUD */
  .hud-bottom-left {
    position: absolute; bottom: 16px; left: 16px; z-index: 40; pointer-events: none;
    font-size: 11px; color: rgba(226, 242, 255, 0.78);
    background: rgba(8, 12, 22, 0.56);
    border: 1px solid rgba(130, 225, 255, 0.28);
    padding: 6px 13px; border-radius: 999px; backdrop-filter: blur(8px);
  }
  .hud-inspector {
    position: absolute; bottom: 16px; right: 16px; z-index: 42;
    max-width: 300px; padding: 11px 15px; border-radius: 14px;
    background: rgba(8, 13, 25, 0.86);
    border: 1.3px solid rgba(244, 212, 110, 0.76);
    backdrop-filter: blur(12px); color: #FFFFFF;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.48);
    opacity: 0; transform: translateY(10px); pointer-events: none;
    transition: opacity 0.28s ease, transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.4s ease;
  }
  .hud-inspector.show { opacity: 1; transform: translateY(0); pointer-events: auto; }
  .insp-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 4px; }
  .insp-title { font-size: 13px; font-weight: 800; color: #FFE184; }
  .insp-badge {
    font-size: 9.5px; font-weight: 800; padding: 2px 8px; border-radius: 999px;
    background: rgba(124, 232, 255, 0.2); border: 1px solid rgba(124, 232, 255, 0.65); color: #C9F7FF;
  }
  .insp-val { font-size: 12px; font-weight: 700; color: #FFFFFF; margin-bottom: 3px; }
  .insp-desc { font-size: 11px; color: rgba(232, 240, 255, 0.84); line-height: 1.42; }

  @media (max-width: 1020px) {
    .top-center-dock { top: 62px; }
    .hud-top-right .hud-pill { display: none; }
    .stats-strip { flex-wrap: wrap; justify-content: center; border-radius: 16px; max-width: 92vw; }
    .stat-chip + .stat-chip { border-left: none; }
    .hud-bottom-left { display: none; }
  }
</style>
</head>
<body>
<div id="holo-root">
  <div class="holo-scanlines"></div>
  <div class="holo-laser" id="holo-laser"></div>

  <canvas id="cv-back" class="layer-canvas"></canvas>
  <canvas id="cv-crown" class="layer-canvas"></canvas>
  <canvas id="cv-front" class="layer-canvas"></canvas>
  <div id="nodes-layer"></div>

  <div class="top-center-dock">
    <div class="tier-switcher" id="tier-switcher">
      <div id="tier-indicator"></div>
      <button class="tier-tab" data-tier="Standard">Standard</button>
      <button class="tier-tab" data-tier="Royal">Royal</button>
      <button class="tier-tab" data-tier="Imperial">Imperial</button>
    </div>
    <div class="stats-strip" id="stats-strip">
      <div class="stat-chip">
        <span class="stat-k" id="sk-msg"></span>
        <span class="stat-v" id="sv-msg"></span>
        <span class="stat-bar-wrap"><span class="stat-bar-fill" id="sb-msg"></span></span>
      </div>
      <div class="stat-chip">
        <span class="stat-k" id="sk-img"></span>
        <span class="stat-v" id="sv-img"></span>
        <span class="stat-bar-wrap"><span class="stat-bar-fill" id="sb-img"></span></span>
      </div>
      <div class="stat-chip">
        <span class="stat-k" id="sk-ctx"></span>
        <span class="stat-v" id="sv-ctx"></span>
      </div>
      <div class="stat-chip">
        <span class="stat-k" id="sk-orb"></span>
        <span class="stat-v" id="sv-orb"></span>
      </div>
    </div>
  </div>

  <div class="hud-top-right">
    <div class="hud-pill"><span id="hud-dot" class="live-dot"></span><span id="hud-engine"></span></div>
    <button class="hud-btn" id="btn-pause"></button>
    <button class="hud-btn" id="btn-reset"></button>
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
  const TIER_RANK = { Standard: 0, Royal: 1, Imperial: 2 };

  const root = document.getElementById('holo-root');
  const laserEl = document.getElementById('holo-laser');
  document.getElementById('hud-engine').textContent = DATA.engineLabel;
  if (!DATA.engineOk) document.getElementById('hud-dot').classList.add('warn');
  document.getElementById('hud-hint').textContent = DATA.hint;

  document.getElementById('sk-msg').textContent = DATA.statLabels.msg + ':';
  document.getElementById('sk-img').textContent = DATA.statLabels.img + ':';
  document.getElementById('sk-ctx').textContent = DATA.statLabels.ctx + ':';
  document.getElementById('sk-orb').textContent = DATA.statLabels.orb + ':';

  const svMsg = document.getElementById('sv-msg');
  const sbMsg = document.getElementById('sb-msg');
  const svImg = document.getElementById('sv-img');
  const sbImg = document.getElementById('sb-img');
  const svCtx = document.getElementById('sv-ctx');
  const svOrb = document.getElementById('sv-orb');

  const btnPause = document.getElementById('btn-pause');
  const btnReset = document.getElementById('btn-reset');
  btnPause.textContent = DATA.pauseLabel;
  btnReset.textContent = DATA.resetLabel;

  const indicator = document.getElementById('tier-indicator');
  const tierTabs = Array.from(document.querySelectorAll('.tier-tab'));
  tierTabs.forEach(tab => {
    const tName = tab.dataset.tier;
    if (tName === DATA.activeTier) {
      tab.innerHTML = tName + '<span class="tier-star" title="' + DATA.activePlanTip + '">★</span>';
    }
    tab.addEventListener('click', (e) => {
      e.stopPropagation();
      setTier(tName, true);
    });
  });

  const cvBack = document.getElementById('cv-back');
  const cvCrown = document.getElementById('cv-crown');
  const cvFront = document.getElementById('cv-front');
  const ctxBack = cvBack.getContext('2d');
  const ctxCrown = cvCrown.getContext('2d');
  const ctxFront = cvFront.getContext('2d');
  const nodesLayer = document.getElementById('nodes-layer');

  const inspector = document.getElementById('hud-inspector');
  const inspTitle = document.getElementById('insp-title');
  const inspBadge = document.getElementById('insp-badge');
  const inspVal = document.getElementById('insp-val');
  const inspDesc = document.getElementById('insp-desc');

  // Numeric RGB palettes for buttery-smooth frame-by-frame color morphing!
  const PALETTES = {
    Standard: {
      bgCenter: [14, 38, 66],
      bgMid: [7, 20, 38],
      bgEdge: [3, 8, 18],
      orbit: [110, 224, 255],
      orbitFront: [140, 240, 255],
      bond: [124, 232, 255],
      beam: [236, 204, 108],
      wire: [148, 242, 255],
      glowA: [98, 222, 255],
      glowB: [244, 204, 92],
      goldFront: [228, 194, 94],
      goldSide: [130, 178, 210],
      gem: [148, 244, 255],
      particle: [146, 236, 255],
      orbTop: [255, 255, 255],
      orbMid: [222, 246, 255],
      orbDark: [68, 146, 186],
      accentCss: 'linear-gradient(125deg, #9CEBFF 0%, #E7D282 100%)',
      accentShadow: '0 0 18px rgba(130, 232, 255, 0.58)',
      barCss: 'linear-gradient(90deg, #6CE4FF, #EED47B)',
      laserA: 'rgba(116, 228, 255, 0.14)',
      laserB: 'rgba(255, 228, 146, 0.2)',
      coreScale: 0.96,
      distOffset: -55,
      speedMult: 0.95,
      baseRings: 3
    },
    Royal: {
      bgCenter: [40, 24, 88],
      bgMid: [18, 12, 46],
      bgEdge: [6, 5, 18],
      orbit: [176, 142, 255],
      orbitFront: [242, 210, 110],
      bond: [192, 152, 255],
      beam: [246, 212, 108],
      wire: [242, 214, 124],
      glowA: [164, 118, 255],
      glowB: [246, 206, 94],
      goldFront: [242, 204, 88],
      goldSide: [164, 120, 232],
      gem: [218, 182, 255],
      particle: [218, 188, 255],
      orbTop: [255, 255, 255],
      orbMid: [236, 208, 255],
      orbDark: [130, 88, 206],
      accentCss: 'linear-gradient(125deg, #D3B2FF 0%, #F4CE62 100%)',
      accentShadow: '0 0 20px rgba(196, 150, 255, 0.65)',
      barCss: 'linear-gradient(90deg, #C79CFF, #F5CE5E)',
      laserA: 'rgba(176, 134, 255, 0.16)',
      laserB: 'rgba(248, 214, 112, 0.25)',
      coreScale: 1.04,
      distOffset: -12,
      speedMult: 1.18,
      baseRings: 4
    },
    Imperial: {
      bgCenter: [52, 36, 8],
      bgMid: [20, 14, 6],
      bgEdge: [4, 4, 6],
      orbit: [246, 202, 78],
      orbitFront: [255, 232, 142],
      bond: [252, 214, 98],
      beam: [132, 236, 255],
      wire: [255, 240, 178],
      glowA: [255, 210, 78],
      glowB: [116, 230, 255],
      goldFront: [255, 218, 98],
      goldSide: [192, 138, 28],
      gem: [255, 246, 186],
      particle: [255, 226, 128],
      orbTop: [255, 255, 255],
      orbMid: [255, 226, 120],
      orbDark: [182, 124, 12],
      accentCss: 'linear-gradient(125deg, #FFF3B0 0%, #F3B92A 55%, #FFE47A 100%)',
      accentShadow: '0 0 24px rgba(255, 208, 72, 0.78)',
      barCss: 'linear-gradient(90deg, #FFE47A, #FFAE19)',
      laserA: 'rgba(255, 210, 84, 0.17)',
      laserB: 'rgba(148, 238, 255, 0.24)',
      coreScale: 1.12,
      distOffset: 30,
      speedMult: 1.42,
      baseRings: 5
    }
  };

  function clonePal(p) {
    const out = {};
    for (const k in p) {
      out[k] = Array.isArray(p[k]) ? p[k].slice() : p[k];
    }
    return out;
  }
  function rgb(arr, a) {
    const r = Math.round(arr[0]), g = Math.round(arr[1]), b = Math.round(arr[2]);
    return a === undefined ? ('rgb(' + r + ',' + g + ',' + b + ')') : ('rgba(' + r + ',' + g + ',' + b + ',' + a.toFixed(3) + ')');
  }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function lerpArr(dst, src, t) {
    dst[0] = lerp(dst[0], src[0], t);
    dst[1] = lerp(dst[1], src[1], t);
    dst[2] = lerp(dst[2], src[2], t);
  }
  function easeOutCubic(u) { const x = Math.max(0, Math.min(1, u)); return 1 - Math.pow(1 - x, 3); }
  function easeOutBack(u) {
    const x = Math.max(0, Math.min(1, u));
    const c1 = 1.65, c3 = c1 + 1;
    return Math.max(0, 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2));
  }
  function fmtNum(n) { return Math.round(n).toLocaleString('en-US'); }

  let currentTier = DATA.initialTier in PALETTES ? DATA.initialTier : 'Standard';
  let curPal = clonePal(PALETTES[currentTier]);
  let targetPal = PALETTES[currentTier];

  // Smooth tweened stats
  const curStats = {
    msgMax: DATA.tiers[currentTier].msgLimit,
    imgMax: DATA.tiers[currentTier].imgLimit,
    ctx: DATA.tiers[currentTier].ctx,
    orbCount: DATA.tiers[currentTier].orbCount,
    infBlend: currentTier === 'Imperial' ? 1 : 0
  };
  let targetStats = { ...curStats };

  // Expanding 3D shockwaves triggered on tier change
  let waves = [];

  // Canvas Sizing
  let W = window.innerWidth, H = window.innerHeight, DPR = Math.min(window.devicePixelRatio || 1, 2);
  function resize() {
    W = Math.max(320, window.innerWidth);
    H = Math.max(380, window.innerHeight);
    [cvBack, cvCrown, cvFront].forEach(c => {
      c.width = Math.round(W * DPR);
      c.height = Math.round(H * DPR);
    });
    updateIndicator(false);
  }

  function updateIndicator(animate) {
    const activeTab = tierTabs.find(t => t.dataset.tier === currentTier);
    if (!activeTab) return;
    if (!animate) indicator.style.transition = 'none';
    indicator.style.width = activeTab.offsetWidth + 'px';
    indicator.style.transform = 'translateX(' + (activeTab.offsetLeft - 4) + 'px)';
    indicator.style.background = targetPal.accentCss;
    indicator.style.boxShadow = targetPal.accentShadow;
    if (!animate) {
      void indicator.offsetWidth;
      indicator.style.transition = '';
    }
  }

  // Camera & Drag Controls (never reset when switching tiers!)
  let camYaw = 0.34;
  let camPitch = -0.22;
  let velYaw = 0;
  let velPitch = 0;
  let userDist = 665;
  let camDist = userDist + curPal.distOffset;
  let isDragging = false;
  let lastX = 0, lastY = 0;
  let paused = false;
  let selectedId = null;

  root.addEventListener('pointerdown', (e) => {
    if (e.target.closest('.hud-btn') || e.target.closest('.tier-switcher') || e.target.closest('.hud-inspector') || e.target.closest('.stats-strip')) return;
    isDragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    velYaw = 0;
    velPitch = 0;
  });
  window.addEventListener('pointermove', (e) => {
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
  window.addEventListener('pointerup', () => { isDragging = false; });

  root.addEventListener('wheel', (e) => {
    e.preventDefault();
    userDist = Math.max(410, Math.min(960, userDist + e.deltaY * 0.42));
  }, { passive: false });

  btnPause.addEventListener('click', (e) => {
    e.stopPropagation();
    paused = !paused;
    btnPause.textContent = paused ? DATA.resumeLabel : DATA.pauseLabel;
  });
  btnReset.addEventListener('click', (e) => {
    e.stopPropagation();
    camYaw = 0.34;
    camPitch = -0.22;
    velYaw = 0;
    velPitch = 0;
    userDist = 665;
    selectedId = null;
    inspector.classList.remove('show');
    nodeStates.forEach(ns => ns.el.classList.remove('selected'));
  });

  // 3D Projection Math
  function rotateEuler(x, y, z, rx, ry, rz) {
    const y1 = y * Math.cos(rx) - z * Math.sin(rx);
    const z1 = y * Math.sin(rx) + z * Math.cos(rx);
    const x2 = x * Math.cos(ry) + z1 * Math.sin(ry);
    const z2 = -x * Math.sin(ry) + z1 * Math.cos(ry);
    const x3 = x2 * Math.cos(rz) - y1 * Math.sin(rz);
    const y3 = x2 * Math.sin(rz) + y1 * Math.cos(rz);
    return { x: x3, y: y3, z: z2 };
  }
  function toCamera(p) {
    const cy = Math.cos(camYaw), sy = Math.sin(camYaw);
    const x1 = p.x * cy + p.z * sy;
    const z1 = -p.x * sy + p.z * cy;
    const cx = Math.cos(camPitch), sx = Math.sin(camPitch);
    const y2 = p.y * cx - z1 * sx;
    const z2 = p.y * sx + z1 * cx;
    return { x: x1, y: y2, z: z2 };
  }
  function project(cp) {
    const fov = Math.min(W * 0.96, H * 1.02);
    const depth = camDist + cp.z;
    if (depth < 50) return null;
    const scale = fov / depth;
    return { x: W * 0.5 + cp.x * scale, y: H * 0.535 + cp.y * scale, z: cp.z, scale };
  }

  // ==========================================
  // TRUE 3D EXTRUDED CROWN LOGO (NO TEXT IN CENTER)
  // ==========================================
  const S = 1.38;
  function mapPt(x, y) { return [(x - 60) * S, (y - 54) * S]; }
  const CROWN_BODY_2D = [[22,72],[10,35],[33,53],[36,22],[53,49],[60,15],[67,49],[84,22],[87,53],[110,35],[98,72],[60,65]].map(p => mapPt(p[0], p[1]));
  const CROWN_BAND1_2D = [[23.5,75.5],[60,68.5],[96.5,75.5],[94.5,85.5],[60,78.5],[25.5,85.5]].map(p => mapPt(p[0], p[1]));
  const CROWN_BAND2_2D = [[26.5,88.5],[60,81.8],[93.5,88.5],[92.2,92.8],[60,86.2],[27.8,92.8]].map(p => mapPt(p[0], p[1]));
  const CROWN_GEMS_2D = [
    [[60,72.8],[68.5,76.8],[60,80.8],[51.5,76.8]],
    [[41.5,74.8],[48.5,78.2],[41.5,81.6],[34.5,78.2]],
    [[78.5,74.8],[85.5,78.2],[78.5,81.6],[71.5,78.2]]
  ].map(poly => poly.map(p => mapPt(p[0], p[1])));
  const CROWN_ORBS = [[9.5,33,5.5],[35.5,20,5.8],[60,12.5,6.3],[84.5,20,5.8],[110.5,33,5.5]].map(o => ({
    x: (o[0] - 60) * S, y: (o[1] - 54) * S, z: 0, r: o[2] * S
  }));

  function buildExtrudedFaces(poly2d, halfDepth, kind) {
    const faces = [];
    faces.push({ verts: poly2d.map(p => ({ x: p[0], y: p[1], z: -halfDepth })), kind });
    faces.push({ verts: poly2d.slice().reverse().map(p => ({ x: p[0], y: p[1], z: halfDepth })), kind });
    for (let i = 0; i < poly2d.length; i++) {
      const a = poly2d[i], b = poly2d[(i + 1) % poly2d.length];
      faces.push({
        verts: [
          { x: a[0], y: a[1], z: -halfDepth }, { x: b[0], y: b[1], z: -halfDepth },
          { x: b[0], y: b[1], z: halfDepth }, { x: a[0], y: a[1], z: halfDepth }
        ],
        kind: 'side'
      });
    }
    return faces;
  }
  const CROWN_FACES = [
    ...buildExtrudedFaces(CROWN_BODY_2D, 11.5, 'body'),
    ...buildExtrudedFaces(CROWN_BAND1_2D, 14, 'band'),
    ...buildExtrudedFaces(CROWN_BAND2_2D, 12.6, 'band')
  ];
  CROWN_GEMS_2D.forEach(poly => {
    CROWN_FACES.push({ verts: poly.map(p => ({ x: p[0], y: p[1], z: -15.8 })), kind: 'gem' });
    CROWN_FACES.push({ verts: poly.slice().reverse().map(p => ({ x: p[0], y: p[1], z: 15.8 })), kind: 'gem' });
  });

  // ==========================================
  // 5 MULTI-DIRECTIONAL ATOMIC ORBITS
  //   0..2: Standard+ | 3: Royal+ | 4: Imperial!
  // ==========================================
  const ORBITS = [
    { rx: 215, ry: 202, tiltX: 0.42, tiltY: 0.22, tiltZ: 0.16, speed: 0.28, minRank: 0 },
    { rx: 234, ry: 214, tiltX: -0.58, tiltY: 0.88, tiltZ: -0.34, speed: -0.25, minRank: 0 },
    { rx: 224, ry: 224, tiltX: 1.04, tiltY: -0.46, tiltZ: 0.56, speed: 0.26, minRank: 0 },
    { rx: 266, ry: 220, tiltX: -0.94, tiltY: -0.78, tiltZ: 0.28, speed: -0.22, minRank: 1 },
    { rx: 298, ry: 242, tiltX: 0.22, tiltY: -1.06, tiltZ: -0.48, speed: 0.19, minRank: 2 }
  ].map(o => ({
    ...o,
    presence: TIER_RANK[currentTier] >= o.minRank ? 1 : 0,
    targetPresence: TIER_RANK[currentTier] >= o.minRank ? 1 : 0,
    delay: 0
  }));

  function orbitPoint(orb, theta, radiusScale) {
    const lx = Math.cos(theta) * orb.rx * radiusScale;
    const ly = Math.sin(theta) * orb.ry * radiusScale;
    return rotateEuler(lx, ly, 0, orb.tiltX, orb.tiltY, orb.tiltZ);
  }

  // Build All 13 Feature Nodes (each stays mounted for smooth spiral enter/exit!)
  const nodeStates = DATA.nodes.map(n => {
    const initActive = TIER_RANK[currentTier] >= TIER_RANK[n.minTier];
    const el = document.createElement('div');
    const initCfg = n.perTier[currentTier] || n.perTier[n.minTier] || n.perTier.Standard;
    el.className = 'holo-node state-' + initCfg.state;
    const titleEl = document.createElement('span');
    titleEl.className = 'node-title';
    titleEl.textContent = n.title;
    const valEl = document.createElement('span');
    valEl.className = 'node-val';
    valEl.textContent = initCfg.value;
    const textWrap = document.createElement('div');
    textWrap.className = 'node-text';
    textWrap.appendChild(titleEl);
    textWrap.appendChild(valEl);
    const orbDot = document.createElement('span');
    orbDot.class
