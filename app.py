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
        f'style="display:block;width:{size}px;height:{size}px;object-fit:contain;flex-shrink:0;" />'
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


def safe_container(key=None):
    if key:
        try:
            return st.container(key=key)
        except TypeError:
            return st.container()
    return st.container()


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
    need_build = (
        not os.path.exists(c_path)
        or not os.path.exists(u_path)
        or os.path.getsize(c_path) == 0
        or os.path.getsize(u_path) == 0
    )
    if need_build:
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
    "English": {
        "welcome_sub": "How can I assist you today?",
        "chat_placeholder": "Send a message to Crown...",
        "attach_badge": "Attached file:",
        "remove_file": "Remove",
        "del_help": "Delete chat",
        "tools_help": "Crown Tools",
        "status_btn": "✦ Status",
        "back_chat_top": "← Chat",
        "secrets_warn": "Missing `CLOUDFLARE_API_TOKEN` or `CLOUDFLARE_ACCOUNT_ID` in Secrets.",
        "secrets_err": "Cannot send request: missing `CLOUDFLARE_API_TOKEN` or `CLOUDFLARE_ACCOUNT_ID` in Secrets.",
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
        "holo_preview_note": "Preview: {plan} (Active: {real})",
        "holo_engine_ok": "ONLINE",
        "holo_engine_warn": "NO API KEY",
        "holo_hint": "Drag 360° • Scroll/Pinch zoom • Tap node to inspect",
        "holo_hint_features": "Features Mode • Tap any orbiting node to toggle or launch",
        "holo_features_btn": "⚡ Features",
        "holo_status_btn": "✦ Status",
        "holo_mode_status": "STATUS",
        "holo_mode_features": "FEATURES",
        "holo_pause": "Pause",
        "holo_resume": "Play",
        "holo_reset": "Reset",
        "holo_full": "⛶",
        "holo_exit_full": "⤫",
        "holo_unlimited": "Unlimited",
        "holo_ctx_unit": "turns",
        "st_on": "ACTIVE",
        "st_off": "OFF",
        "st_ready": "READY",
        "st_locked": "ROYAL+",
        "st_open": "OPEN",
        "st_action": "LAUNCH",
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
        "holo_feature_nodes": {
            "feat_img": ("Create Image", "Toggle AI image generation (Flux / SDXL). Tap to switch ON/OFF."),
            "feat_research": ("Deep Research", "Multi-layered research mode (Royal+). Tap to toggle or upgrade."),
            "feat_search": ("Google Search", "Structured factual synthesis mode. Tap to switch ON/OFF."),
            "feat_upgrade": ("Upgrade Plan", "Open Crown Royal & Imperial subscription plans and checkout."),
            "feat_lang": ("Language", "Switch interface & default AI language between English and Vietnamese."),
            "feat_newchat": ("New Chat", "Create a fresh conversation and transition smoothly back to Chat."),
        },
        "feat_lang_switch": "EN ⇄ VI",
        "feat_upgrade_val": "Crown {plan}",
        "feat_newchat_val": "Start Fresh",
        "suggestions": [
            ("Key AI Trends Summary", "Summarize the most impactful practical AI trends right now."),
            ("Project Roadmap Analysis", "Analyze pros, cons, and a launch roadmap for an AI web assistant."),
            ("Clean Python Data Script", "Write a clean Python script to parse and filter records from a CSV file."),
            ("Compare Royal & Imperial", "Compare the benefits of Crown Royal and Crown Imperial."),
        ],
    },
    "Việt": {
        "welcome_sub": "Tôi có thể hỗ trợ gì cho bạn hôm nay?",
        "chat_placeholder": "Nhập tin nhắn gửi Crown...",
        "attach_badge": "Tệp đính kèm:",
        "remove_file": "Gỡ tệp",
        "del_help": "Xóa lịch sử này",
        "tools_help": "Công cụ Crown",
        "status_btn": "✦ Status",
        "back_chat_top": "← Chat",
        "secrets_warn": "Chưa phát hiện đủ `CLOUDFLARE_API_TOKEN` và `CLOUDFLARE_ACCOUNT_ID` trong Secrets.",
        "secrets_err": "Thiếu `CLOUDFLARE_API_TOKEN` hoặc `CLOUDFLARE_ACCOUNT_ID` trong Secrets.",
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
        "holo_preview_note": "Xem trước: {plan} (Đang dùng: {real})",
        "holo_engine_ok": "ONLINE",
        "holo_engine_warn": "THIẾU KEY",
        "holo_hint": "Vuốt xoay 360° • Cuộn/Chụm zoom • Chạm nút xem chi tiết",
        "holo_hint_features": "Tính năng • Chạm trực tiếp vào nút quỹ đạo để bật/tắt",
        "holo_features_btn": "⚡ Tính năng",
        "holo_status_btn": "✦ Status",
        "holo_mode_status": "STATUS",
        "holo_mode_features": "TÍNH NĂNG",
        "holo_pause": "Dừng",
        "holo_resume": "Chạy",
        "holo_reset": "Góc gốc",
        "holo_full": "⛶",
        "holo_exit_full": "⤫",
        "holo_unlimited": "Không giới hạn",
        "holo_ctx_unit": "lượt",
        "st_on": "ĐANG BẬT",
        "st_off": "ĐANG TẮT",
        "st_ready": "SẴN SÀNG",
        "st_locked": "ROYAL+",
        "st_open": "MỞ BẢNG",
        "st_action": "THỰC THI",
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
        "holo_feature_nodes": {
            "feat_img": ("Tạo ảnh AI", "Bật/tắt chế độ tạo ảnh AI (Flux / SDXL). Chạm trực tiếp để chuyển đổi."),
            "feat_research": ("Deep Research", "Nghiên cứu chuyên sâu đa tầng (Royal+). Chạm để bật/tắt hoặc nâng cấp."),
            "feat_search": ("Google Search", "Tổng hợp thông tin cập nhật & có cấu trúc. Chạm trực tiếp để bật/tắt."),
            "feat_upgrade": ("Nâng cấp gói", "Mở bảng chọn gói Crown Royal / Imperial & thanh toán."),
            "feat_lang": ("Ngôn ngữ", "Chuyển ngôn ngữ giao diện & AI giữa English và Tiếng Việt."),
            "feat_newchat": ("Đoạn chat mới", "Tạo cuộc trò chuyện mới và chuyển mượt về giao diện Chat."),
        },
        "feat_lang_switch": "VI ⇄ EN",
        "feat_upgrade_val": "Crown {plan}",
        "feat_newchat_val": "Tạo mới",
        "suggestions": [
            ("Tóm tắt kiến thức trọng tâm", "Tóm tắt ngắn gọn các xu hướng ứng dụng AI nổi bật hiện nay."),
            ("Phân tích ý tưởng dự án", "Phân tích ưu nhược điểm và lộ trình triển khai một ứng dụng web trợ lý AI."),
            ("Viết & tối ưu code Python", "Viết một đoạn code Python sạch để xử lý và lọc dữ liệu từ file CSV."),
            ("So sánh Royal & Imperial", "So sánh quyền lợi giữa hai gói nâng cấp Crown Royal và Crown Imperial."),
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
    initial_sidebar_state="auto",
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
    "ui_language": "English",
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

active_lang = st.session_state.get("ui_language", "English")
if active_lang not in UI_TEXT:
    active_lang = "English"
    st.session_state.ui_language = "English"
T = UI_TEXT[active_lang]

is_hologram_view = st.session_state.active_view == "hologram"

# ==========================================
# 4. CORE & MOBILE-SAFE RESPONSIVE CSS
# ==========================================
CUSTOM_CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&subset=vietnamese&display=swap');
:root { color-scheme: light !important; }
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background-color:#FFFFFF !important;
  color:#111111 !important;
  font-family:'Inter',system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif !important;
  overflow-x:hidden !important;
}
[data-testid="stHeader"] {
  background-color:rgba(255,255,255,0.92) !important;
  border-bottom:1px solid #F1E9D2 !important;
  z-index:90 !important;
}
.stMainBlockContainer, [data-testid="stAppViewBlockContainer"], .block-container {
  max-width:920px !important;
  margin:0 auto !important;
  padding-top:3.1rem !important;
  padding-bottom:1rem !important;
  min-height:94dvh;
  display:flex;
  flex-direction:column;
}

/* SIDEBAR */
[data-testid="stSidebar"] { background-color:#FCFBF7 !important; border-right:1px solid #EFE5C8 !important; z-index:200 !important; }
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
  padding:0.45rem 0.7rem !important; font-size:0.86rem !important; font-weight:400 !important;
}
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button:hover { background-color:#F5E5B2 !important; }
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button[kind="primary"] {
  background:linear-gradient(135deg, #EED278 0%, #D4A72C 100%) !important;
  border-color:#B58917 !important; color:#111111 !important; font-weight:600 !important;
}
/* Keep Sidebar Chat Title + Delete × on one row even on mobile */
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] {
  flex-direction:row !important;
  flex-wrap:nowrap !important;
  align-items:center !important;
  gap:4px !important;
}
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > [data-testid="column"]:first-child,
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {
  flex:1 1 auto !important;
  min-width:0 !important;
  width:auto !important;
}
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > [data-testid="column"]:last-child,
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
  flex:0 0 34px !important;
  width:34px !important;
  min-width:34px !important;
}

/* TOP BAR & HOLOGRAPHIC STATUS BUTTON */
.crown-topbar-divider { border-bottom:1px solid #F2EAD3; margin:0.4rem 0 0.7rem 0; }
.st-key-crown_chat_topbar [data-testid="stHorizontalBlock"],
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) [data-testid="stHorizontalBlock"] {
  flex-direction:row !important;
  flex-wrap:nowrap !important;
  align-items:center !important;
  gap:8px !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) div.stButton > button {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C2941D 100%) !important;
  border:1px solid #A87D12 !important;
  border-radius:999px !important;
  color:#111111 !important;
  font-size:0.8rem !important;
  font-weight:700 !important;
  padding:0.24rem 0.78rem !important;
  min-height:33px !important;
  line-height:1.25 !important;
  white-space:nowrap !important;
  box-shadow:0 2px 6px rgba(212,167,44,0.24) !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) div[data-testid="column"]:last-of-type div.stButton > button,
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) div[data-testid="stColumn"]:last-of-type div.stButton > button {
  background:linear-gradient(125deg, #FFF5C8 0%, #E7C254 32%, #8BE8FF 68%, #DFB6FF 100%) !important;
  background-size:230% 230% !important;
  animation:holoBtnFlow 4s ease infinite !important;
  border:1.3px solid #B58917 !important;
  color:#111111 !important;
  box-shadow:0 2px 12px rgba(139,232,255,0.45), 0 0 8px rgba(212,167,44,0.3) !important;
}
@keyframes holoBtnFlow {
  0% { background-position:0% 50%; }
  50% { background-position:100% 50%; }
  100% { background-position:0% 50%; }
}

/* SUBSCRIPTION DROPDOWN */
.st-key-crown_mode_panel_wrap,
div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-mode-dropdown-anchor)) {
  background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:16px !important;
  padding:1rem 1.15rem 1.1rem 1.15rem !important; margin-bottom:0.9rem !important;
  box-shadow:0 10px 28px rgba(212,167,44,0.16) !important;
  color:#111111 !important;
}
.st-key-crown_mode_panel_wrap p, .st-key-crown_mode_panel_wrap label, .st-key-crown_mode_panel_wrap h4,
div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-mode-dropdown-anchor)) p,
div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-mode-dropdown-anchor)) label,
div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-mode-dropdown-anchor)) h4 {
  color:#111111 !important;
}
.st-key-crown_panel_header_row [data-testid="stHorizontalBlock"] {
  flex-direction:row !important;
  flex-wrap:nowrap !important;
  align-items:center !important;
  gap:8px !important;
}
.st-key-crown_panel_header_row [data-testid="stHorizontalBlock"] > [data-testid="column"]:first-child,
.st-key-crown_panel_header_row [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {
  flex:1 1 auto !important; min-width:0 !important; width:auto !important;
}
.st-key-crown_panel_header_row [data-testid="stHorizontalBlock"] > [data-testid="column"]:last-child,
.st-key-crown_panel_header_row [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
  flex:0 0 auto !important; width:auto !important; min-width:74px !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-tx-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-tx-anchor)) {
  background-color:#FCF9F0 !important; border:1.5px solid #D4A72C !important; border-radius:14px !important;
  padding:0.9rem 1rem !important; margin-top:0.7rem !important;
}
.sub-card { background-color:#FCF9F0; border:1.2px solid #E4CD88; border-radius:14px; padding:0.95rem 1.05rem; margin-bottom:0.6rem; min-height:215px; }
.sub-card-imperial {
  background:linear-gradient(155deg, #FFFDF6 0%, #F9E9B8 100%);
  border:2px solid #B58917; border-radius:14px; padding:0.95rem 1.05rem; margin-bottom:0.6rem; min-height:215px;
  box-shadow:0 6px 18px rgba(212,167,44,0.2);
}
.imperial-tag {
  display:inline-block; font-size:0.66rem; font-weight:700; letter-spacing:0.6px; color:#111111;
  background:linear-gradient(135deg, #F3D574 0%, #D4A72C 100%); border:1px solid #9E740D;
  border-radius:999px; padding:2px 8px; margin-left:6px; vertical-align:middle;
}
.sub-title { font-size:1.06rem; font-weight:700; color:#111111; margin-bottom:0.15rem; }
.sub-price { font-size:1.22rem; font-weight:700; color:#9A740E; margin-bottom:0.4rem; }
.sub-desc { font-size:0.85rem; color:#222222; line-height:1.5; }
.quota-strip { font-size:0.78rem; color:#4A4228; background:#FCF9F0; border:1px solid #EAD8A4; border-radius:10px; padding:6px 10px; margin-bottom:0.7rem; }

/* MAIN BUTTONS & CHAT */
.stMainBlockContainer div.stButton > button {
  background:linear-gradient(135deg, #F4DF95 0%, #E4BE53 60%, #D4A72C 100%) !important;
  color:#111111 !important; border:1px solid #B88B18 !important; border-radius:12px !important;
  font-weight:600 !important; line-height:1.4 !important; box-shadow:0 2px 6px rgba(212,167,44,0.18) !important;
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
.crown-welcome { text-align:center; padding:2rem 0.75rem 1.2rem 0.75rem; }
.crown-welcome-slot { width:74px; height:74px; margin:0 auto 0.8rem auto; display:flex; justify-content:center; align-items:center; }
@keyframes crownSlotFallbackReveal { to { opacity: 1; } }
.crown-welcome-slot-delayed { opacity:0; animation:crownSlotFallbackReveal 0.12s linear 3.85s forwards; }
.crown-welcome-sub { font-size:0.98rem; color:#4A4A4A; margin-bottom:1.2rem; line-height:1.5; }
[data-testid="stChatMessage"] { background-color:#FFFFFF !important; color:#111111 !important; border:none !important; padding:0.75rem 0.25rem !important; line-height:1.6 !important; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li, [data-testid="stChatMessage"] span, [data-testid="stChatMessage"] h1, [data-testid="stChatMessage"] h2, [data-testid="stChatMessage"] h3 { color:#111111 !important; line-height:1.6 !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background-color:#FCF9F0 !important; border:1px solid #EFE4C4 !important; border-radius:16px !important; padding:0.8rem 1.05rem !important; margin:0.4rem 0 !important; }
[data-testid="stChatMessageAvatarAssistant"] img, [data-testid="stChatMessageAvatarUser"] img { object-fit:contain !important; border-radius:50% !important; }

/* BOTTOM COMPOSER (SINGLE HORIZONTAL ROW ON ALL SCREENS) */
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-bottom-anchor)) {
  position:sticky !important; bottom:0 !important; background-color:#FFFFFF !important;
  border-top:1px solid #F3ECD8 !important; padding:0.7rem 0 calc(0.65rem + env(safe-area-inset-bottom, 0px)) 0 !important;
  margin-top:auto !important; z-index:85 !important;
}
.st-key-crown_composer_row [data-testid="stHorizontalBlock"],
div[data-testid="stVerticalBlock"]:has(span.crown-composer-row-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-composer-row-anchor)) [data-testid="stHorizontalBlock"] {
  flex-direction:row !important;
  flex-wrap:nowrap !important;
  align-items:center !important;
  gap:6px !important;
}
.st-key-crown_composer_row [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(1),
.st-key-crown_composer_row [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1),
div[data-testid="stVerticalBlock"]:has(span.crown-composer-row-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-composer-row-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(1),
div[data-testid="stVerticalBlock"]:has(span.crown-composer-row-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-composer-row-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) {
  flex:0 0 42px !important;
  width:42px !important;
  min-width:42px !important;
}
.st-key-crown_composer_row [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(2),
.st-key-crown_composer_row [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2),
div[data-testid="stVerticalBlock"]:has(span.crown-composer-row-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-composer-row-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(2),
div[data-testid="stVerticalBlock"]:has(span.crown-composer-row-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-composer-row-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) {
  flex:1 1 auto !important;
  min-width:0 !important;
  width:auto !important;
}
.st-key-crown_composer_row [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(3),
.st-key-crown_composer_row [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3),
div[data-testid="stVerticalBlock"]:has(span.crown-composer-row-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-composer-row-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(3),
div[data-testid="stVerticalBlock"]:has(span.crown-composer-row-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-composer-row-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) {
  flex:0 0 92px !important;
  width:92px !important;
  min-width:84px !important;
}
div[data-testid="stPopover"] > button {
  width:42px !important; height:42px !important; min-height:42px !important; border-radius:12px !important;
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C1921B 100%) !important;
  border:1px solid #A87D12 !important; color:#111111 !important; font-size:1.05rem !important; font-weight:700 !important;
  padding:0 !important; display:flex !important; align-items:center !important; justify-content:center !important;
}
div[data-testid="stPopover"] > button svg { display:none !important; }
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-bottom-anchor)) div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C1921B 100%) !important;
  border:1px solid #A87D12 !important; border-radius:12px !important; min-height:42px !important;
  color:#111111 !important; font-weight:700 !important; font-size:0.82rem !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-bottom-anchor)) div[data-testid="stSelectbox"] span,
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-bottom-anchor)) div[data-testid="stSelectbox"] svg { color:#111111 !important; fill:#111111 !important; }
[data-testid="stPopoverBody"], div[data-baseweb="popover"] { z-index:99999 !important; max-width:92vw !important; }
[data-testid="stPopoverBody"] {
  background-color:#FFFFFF !important; border:1px solid #D4A72C !important; border-radius:14px !important;
  color:#111111 !important; max-height:70dvh !important; overflow-y:auto !important;
}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] span, [data-testid="stPopoverBody"] label { color:#111111 !important; }
[data-testid="stChatInput"] { background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:14px !important; }
[data-testid="stChatInput"] textarea { color:#111111 !important; background-color:#FFFFFF !important; font-size:0.94rem !important; }
[data-testid="stChatInputSubmitButton"] { background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #BE8F17 100%) !important; border:1px solid #A87D12 !important; border-radius:10px !important; }
[data-testid="stChatInputSubmitButton"] svg { fill:#111111 !important; color:#111111 !important; }
.attach-badge { display:inline-block; background:linear-gradient(135deg, #F5E2A1 0%, #E6C35A 100%); border:1px solid #C4961E; color:#111111; border-radius:8px; padding:4px 10px; font-size:0.8rem; font-weight:600; margin-bottom:6px; }

/* MOBILE CHAT ADAPTATIONS */
@media (max-width: 768px) {
  .stMainBlockContainer, [data-testid="stAppViewBlockContainer"], .block-container {
    padding-top:3.35rem !important;
    padding-left:0.65rem !important;
    padding-right:0.65rem !important;
    padding-bottom:0.65rem !important;
  }
  /* Hide empty spacer column in Top Bar so Logo + Mode + Status fit cleanly on 1 row */
  .st-key-crown_chat_topbar [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(3),
  .st-key-crown_chat_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3),
  div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(3),
  div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) {
    display:none !important;
  }
  .st-key-crown_chat_topbar [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(1),
  .st-key-crown_chat_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1),
  div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(1),
  div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) {
    flex:0 0 auto !important; width:auto !important; min-width:0 !important;
  }
  .st-key-crown_chat_topbar [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(2),
  .st-key-crown_chat_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2),
  div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(2),
  div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) {
    flex:1 1 auto !important; width:auto !important; min-width:0 !important;
  }
  .st-key-crown_chat_topbar [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(4),
  .st-key-crown_chat_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4),
  div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(4),
  div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4) {
    flex:0 0 auto !important; width:auto !important; min-width:82px !important;
  }
  div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-topbar-anchor)) div.stButton > button {
    font-size:0.72rem !important;
    padding:0.18rem 0.55rem !important;
    min-height:30px !important;
  }
  .st-key-crown_composer_row [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(3),
  .st-key-crown_composer_row [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3),
  div[data-testid="stVerticalBlock"]:has(span.crown-composer-row-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-composer-row-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(3),
  div[data-testid="stVerticalBlock"]:has(span.crown-composer-row-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-composer-row-anchor)) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) {
    flex:0 0 78px !important;
    width:78px !important;
    min-width:74px !important;
  }
  .crown-welcome { padding:1.2rem 0.35rem 0.85rem 0.35rem; }
  .sub-card, .sub-card-imperial { min-height:auto !important; }
}

/* SPLASH OVERLAY WITH MOBILE FAIL-SAFE */
@keyframes crownSplashHardHide { to { opacity:0; visibility:hidden; pointer-events:none; } }
.crown-splash-bg {
  position:fixed; inset:0; background:#FFFFFF !important; z-index:9999998; pointer-events:none; will-change:opacity;
  animation:crownSplashHardHide 0.25s ease 4.1s forwards;
}
.crown-splash-anchor {
  position:fixed; left:50vw; top:50vh; width:74px; height:74px; margin-left:-37px; margin-top:-37px;
  z-index:9999999; pointer-events:none; will-change:transform;
  animation:crownSplashHardHide 0.25s ease 4.1s forwards;
}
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
    html, body {
      background-color:#030812 !important;
      overflow:hidden !important;
      margin:0 !important;
      padding:0 !important;
      width:100vw !important;
      height:100vh !important;
      height:100dvh !important;
    }
    #root, .stApp,
    [data-testid="stApp"],
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    section.main {
      background-color:#030812 !important;
      margin:0 !important;
      padding:0 !important;
      left:0 !important;
      right:0 !important;
      width:100vw !important;
      max-width:100vw !important;
      min-width:100vw !important;
      height:100vh !important;
      height:100dvh !important;
      transform:none !important;
      filter:none !important;
      perspective:none !important;
      contain:none !important;
    }
    [data-testid="stSidebar"],
    section[data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"],
    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    footer {
      display:none !important;
      width:0 !important;
      min-width:0 !important;
      max-width:0 !important;
      flex:0 0 0 !important;
    }
    .stMainBlockContainer,
    [data-testid="stAppViewBlockContainer"],
    .block-container {
      max-width:100vw !important;
      min-width:100vw !important;
      width:100vw !important;
      min-height:100vh !important;
      min-height:100dvh !important;
      padding:0 !important;
      margin:0 !important;
      left:0 !important;
      transform:none !important;
      contain:none !important;
    }

    /* Full-Viewport 3D Hologram Iframe */
    [data-testid="stCustomComponentV1"] iframe:not([height="0"]),
    [data-testid="stIFrame"] iframe:not([height="0"]),
    iframe[title="st.iframe"]:not([height="0"]),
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
      height:100dvh !important;
      min-height:100dvh !important;
      max-height:100dvh !important;
      border:0 !important;
      margin:0 !important;
      padding:0 !important;
      transform:none !important;
      z-index:10 !important;
      display:block !important;
      opacity:1 !important;
      visibility:visible !important;
    }

    /* Surgically Hide ONLY the 6 Bridge Buttons (Never Parent Blocks) */
    .st-key-holo_act_img_btn,
    .st-key-holo_act_dr_btn,
    .st-key-holo_act_search_btn,
    .st-key-holo_act_upgrade_btn,
    .st-key-holo_act_lang_btn,
    .st-key-holo_act_newchat_btn {
      position:fixed !important;
      left:-9999px !important;
      top:-9999px !important;
      width:1px !important;
      height:1px !important;
      overflow:hidden !important;
      opacity:0 !important;
      pointer-events:none !important;
    }

    /* Compact Slim Glass Top Tier Bar — ALWAYS 1 Horizontal Row (Desktop & Mobile) */
    @keyframes holoHudDropIn {
      from { opacity:0; transform:translate3d(-50%, -18px, 0); }
      to { opacity:1; transform:translate3d(-50%, 0, 0); }
    }
    .st-key-crown_holo_hud_wrap,
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) {
      position:fixed !important;
      top:calc(8px + env(safe-area-inset-top, 0px)) !important;
      left:50% !important;
      right:auto !important;
      transform:translate3d(-50%, 0, 0) !important;
      margin:0 !important;
      z-index:500 !important;
      width:min(94vw, 390px) !important;
      background:rgba(8, 14, 28, 0.72) !important;
      backdrop-filter:blur(12px) !important;
      -webkit-backdrop-filter:blur(12px) !important;
      border:1px solid rgba(244, 212, 110, 0.42) !important;
      border-radius:999px !important;
      padding:3px 6px !important;
      gap:0 !important;
      box-shadow:0 4px 18px rgba(0, 0, 0, 0.42), 0 0 12px rgba(116, 224, 255, 0.14) !important;
      animation:holoHudDropIn 0.45s cubic-bezier(0.22, 1, 0.36, 1) both !important;
    }
    .st-key-crown_holo_hud_wrap [data-testid="stElementContainer"],
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) [data-testid="stElementContainer"] {
      margin:0 !important;
      padding:0 !important;
    }
    .st-key-crown_holo_hud_wrap [data-testid="stMarkdownContainer"],
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) [data-testid="stMarkdownContainer"] {
      height:0 !important;
      overflow:hidden !important;
      margin:0 !important;
      padding:0 !important;
    }
    .st-key-crown_holo_hud_wrap [data-testid="stHorizontalBlock"],
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) [data-testid="stHorizontalBlock"] {
      display:flex !important;
      flex-direction:row !important;
      flex-wrap:nowrap !important;
      align-items:center !important;
      gap:4px !important;
      width:100% !important;
    }
    .st-key-crown_holo_hud_wrap [data-testid="stHorizontalBlock"] > [data-testid="column"],
    .st-key-crown_holo_hud_wrap [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) [data-testid="stHorizontalBlock"] > [data-testid="column"],
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
      width:auto !important;
      min-width:0 !important;
      max-width:none !important;
      flex:1 1 0% !important;
    }
    .st-key-crown_holo_hud_wrap div.stButton > button,
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div.stButton > button {
      border-radius:999px !important;
      min-height:26px !important;
      height:26px !important;
      padding:0 6px !important;
      font-size:0.7rem !important;
      font-weight:700 !important;
      line-height:1 !important;
      white-space:nowrap !important;
      overflow:hidden !important;
      text-overflow:ellipsis !important;
    }
    .st-key-crown_holo_hud_wrap div.stButton > button p,
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div.stButton > button p {
      font-size:0.7rem !important;
      line-height:1 !important;
      margin:0 !important;
      white-space:nowrap !important;
    }
    .st-key-crown_holo_hud_wrap div.stButton > button[kind="secondary"],
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div.stButton > button[kind="secondary"] {
      background:rgba(16, 26, 48, 0.72) !important;
      color:#EAF6FF !important;
      border:1px solid rgba(132, 232, 255, 0.36) !important;
      box-shadow:none !important;
    }
    .st-key-crown_holo_hud_wrap div.stButton > button[kind="secondary"]:hover,
    div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div.stButton > button[kind="secondary"]:hover {
      background:rgba(212, 167, 44, 0.28) !important;
      border-color:#FFE082 !important;
      color:#FFFFFF !important;
    }

    @media (max-width: 480px) {
      .st-key-crown_holo_hud_wrap,
      div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) {
        width:min(96vw, 355px) !important;
        padding:3px 5px !important;
      }
      .st-key-crown_holo_hud_wrap div.stButton > button,
      .st-key-crown_holo_hud_wrap div.stButton > button p,
      div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div.stButton > button,
      div[data-testid="stVerticalBlock"]:has(span.crown-holo-hud-bar):not(:has(div[data-testid="stVerticalBlock"] span.crown-holo-hud-bar)) div.stButton > button p {
        font-size:0.64rem !important;
        min-height:24px !important;
        height:24px !important;
        padding:0 4px !important;
      }
    }

    /* Floating Upgrade Modal Over Fullscreen Hologram (Mobile Safe) */
    .st-key-crown_mode_panel_wrap,
    div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-mode-dropdown-anchor)) {
      position:fixed !important;
      top:calc(48px + env(safe-area-inset-top, 0px)) !important;
      left:50% !important;
      transform:translateX(-50%) !important;
      width:min(94vw, 800px) !important;
      max-height:calc(100dvh - 64px) !important;
      overflow-y:auto !important;
      -webkit-overflow-scrolling:touch !important;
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
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&subset=vietnamese&display=swap');
  * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-user-select: none; }
  html, body {
    width: 100%; height: 100%; overflow: hidden;
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    background: #030812;
  }
  @keyframes holoStageReveal {
    from { opacity: 0; transform: scale(0.95); }
    to { opacity: 1; transform: scale(1); }
  }
  #holo-root {
    position: fixed;
    inset: 0;
    width: 100%;
    height: 100%;
    overflow: hidden;
    cursor: grab;
    touch-action: none;
    opacity: 1;
    transform: scale(1);
    animation: holoStageReveal 0.55s cubic-bezier(0.22, 1, 0.36, 1) both;
  }
  #holo-root.holo-instant {
    animation: none !important;
    opacity: 1 !important;
    transform: scale(1) !important;
  }
  #holo-root.holo-exiting {
    animation: none !important;
    opacity: 0 !important;
    transform: scale(0.84) !important;
    filter: blur(5px) !important;
    transition: opacity 0.45s cubic-bezier(0.4, 0, 0.2, 1), transform 0.48s cubic-bezier(0.4, 0, 0.2, 1), filter 0.45s ease !important;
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
      rgba(255,255,255,0.022) 0px,
      rgba(255,255,255,0.022) 1px,
      transparent 2px,
      transparent 4px
    );
  }
  .holo-laser {
    position: absolute; left: 0; right: 0; height: 96px; top: -110px; z-index: 3; pointer-events: none;
    background: linear-gradient(180deg, transparent 0%, rgba(124,232,255,0.1) 48%, rgba(255,224,130,0.16) 52%, transparent 100%);
    animation: laserSweep 6s linear infinite;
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
    gap: 6px;
    padding: 5px 10px 5px 8px;
    border-radius: 999px;
    background: rgba(10, 18, 34, 0.72);
    border: 1.1px solid rgba(128, 232, 255, 0.54);
    backdrop-filter: blur(7px);
    -webkit-backdrop-filter: blur(7px);
    color: #F6FAFF;
    white-space: nowrap;
    box-shadow: 0 0 14px rgba(96, 220, 255, 0.22), inset 0 0 8px rgba(255, 255, 255, 0.05);
    transition: border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;
    will-change: transform, opacity;
  }
  .holo-node.feature-node {
    background: rgba(16, 24, 46, 0.8);
    border-width: 1.3px;
    padding: 6px 11px 6px 9px;
  }
  .holo-node:hover, .holo-node.selected {
    border-color: #FFE082;
    box-shadow: 0 0 22px rgba(255, 218, 102, 0.6), inset 0 0 10px rgba(255, 224, 130, 0.2);
  }
  .holo-node.state-on { border-color: rgba(246, 212, 104, 0.88); }
  .holo-node.state-ready { border-color: rgba(114, 230, 255, 0.76); }
  .holo-node.state-off { border-color: rgba(148, 163, 184, 0.52); background: rgba(14, 18, 30, 0.68); }
  .holo-node.state-locked { border-color: rgba(175, 184, 200, 0.45); background: rgba(16, 18, 26, 0.68); }

  .node-orb { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
  .state-on .node-orb { background: #FFD86B; box-shadow: 0 0 8px #FFD86B, 0 0 14px #FFAE00; }
  .state-ready .node-orb { background: #6EEBFF; box-shadow: 0 0 8px #6EEBFF; }
  .state-off .node-orb { background: #64748B; box-shadow: 0 0 5px rgba(148,163,184,0.45); }
  .state-locked .node-orb { background: #94A3B8; box-shadow: 0 0 5px #94A3B8; }

  .node-text { display: flex; flex-direction: column; line-height: 1.12; }
  .node-title { font-size: 11px; font-weight: 700; letter-spacing: 0.15px; color: #FFFFFF; }
  .node-val { font-size: 10px; font-weight: 600; color: #9DEFFF; margin-top: 1px; }
  .state-on .node-val { color: #FFE184; }
  .state-off .node-val { color: #94A3B8; }
  .state-locked .node-val { color: #CBD5E1; }

  /* Compact Non-Intrusive HUD */
  .hud-preview-banner {
    position: absolute; top: 46px; left: 50%; transform: translateX(-50%);
    z-index: 30; pointer-events: none;
    font-size: 10.5px; font-weight: 600; color: #FFE699;
    background: rgba(14, 20, 38, 0.68);
    border: 1px solid rgba(246, 212, 104, 0.45);
    padding: 3px 10px; border-radius: 999px; backdrop-filter: blur(6px);
    white-space: nowrap;
    display: none;
  }
  .hud-preview-banner.show { display: block; }

  .hud-top-left {
    position: absolute; top: 12px; left: 14px; z-index: 30; pointer-events: none;
    display: flex; align-items: center; gap: 6px;
  }
  .hud-pill {
    font-size: 10px; font-weight: 700; letter-spacing: 0.6px; text-transform: uppercase;
    padding: 4px 9px; border-radius: 999px;
    color: #FFF7DC; background: rgba(8, 12, 22, 0.62);
    border: 1px solid rgba(244, 212, 110, 0.42);
    backdrop-filter: blur(6px);
    display: inline-flex; align-items: center; gap: 5px;
    white-space: nowrap;
  }
  .hud-pill.mode-features {
    border-color: rgba(114, 234, 255, 0.82);
    color: #C7F8FF;
    box-shadow: 0 0 10px rgba(114, 234, 255, 0.25);
  }
  .live-dot {
    width: 6px; height: 6px; border-radius: 50%; background: #42F5A4;
    box-shadow: 0 0 8px #42F5A4; flex-shrink: 0;
  }
  .live-dot.warn { background: #FF8A65; box-shadow: 0 0 8px #FF8A65; }

  .hud-controls {
    position: absolute; top: 10px; right: 14px; z-index: 34;
    display: flex; gap: 5px; align-items: center; flex-wrap: nowrap;
  }
  .hud-btn {
    cursor: pointer; font-family: inherit; font-size: 10.5px; font-weight: 700;
    padding: 5px 10px; border-radius: 999px;
    color: #FFF8E1; background: rgba(12, 18, 32, 0.72);
    border: 1px solid rgba(132, 232, 255, 0.45);
    backdrop-filter: blur(8px);
    white-space: nowrap;
    transition: all 0.2s ease;
  }
  .hud-btn:hover { border-color: #FFE082; background: rgba(212, 167, 44, 0.28); }
  .hud-btn.btn-features-active {
    background: linear-gradient(125deg, rgba(246, 212, 104, 0.92) 0%, rgba(122, 234, 255, 0.88) 100%);
    border-color: #FFF3B0;
    color: #0B1120;
    box-shadow: 0 0 14px rgba(122, 234, 255, 0.45), 0 0 10px rgba(246, 212, 104, 0.35);
  }

  .hud-bottom-left {
    position: absolute; bottom: 12px; left: 14px; z-index: 30; pointer-events: none;
    font-size: 10.5px; color: rgba(226, 242, 255, 0.78);
    background: rgba(8, 12, 22, 0.56);
    border: 1px solid rgba(130, 225, 255, 0.28);
    padding: 4px 11px; border-radius: 999px; backdrop-filter: blur(6px);
  }

  .hud-inspector {
    position: absolute; bottom: 14px; right: 14px; z-index: 36;
    max-width: 285px; padding: 10px 13px; border-radius: 14px;
    background: rgba(8, 13, 25, 0.88);
    border: 1.2px solid rgba(244, 212, 110, 0.72);
    backdrop-filter: blur(12px);
    color: #FFFFFF;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
    display: none;
  }
  .hud-inspector.show { display: block; }
  .insp-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 3px; }
  .insp-title { font-size: 12.5px; font-weight: 800; color: #FFE184; }
  .insp-right { display: flex; align-items: center; gap: 6px; }
  .insp-badge {
    font-size: 9px; font-weight: 800; padding: 2px 7px; border-radius: 999px;
    background: rgba(124, 232, 255, 0.2); border: 1px solid rgba(124, 232, 255, 0.6); color: #C9F7FF;
  }
  .insp-close {
    cursor: pointer; background: transparent; border: none; color: #CBD5E1;
    font-size: 14px; line-height: 1; padding: 0 2px; font-weight: 700;
  }
  .insp-close:hover { color: #FFFFFF; }
  .insp-val { font-size: 11.5px; font-weight: 700; color: #FFFFFF; margin-bottom: 2px; }
  .insp-desc { font-size: 10.5px; color: rgba(232, 240, 255, 0.84); line-height: 1.4; }

  /* MOBILE & TABLET LAYOUT — ZERO OVERLAP, MAX HOLOGRAM VISIBILITY */
  @media (max-width: 820px) {
    .hud-top-left {
      top: 44px; left: 50%; transform: translateX(-50%);
      justify-content: center; gap: 5px;
    }
    .hud-pill { font-size: 9px; padding: 3px 8px; }
    .hud-preview-banner { top: 70px; font-size: 9.5px; padding: 2px 8px; }

    /* Move action controls to a sleek bottom dock for thumb reach & clear center */
    .hud-controls {
      top: auto; right: auto;
      bottom: calc(10px + env(safe-area-inset-bottom, 0px));
      left: 50%; transform: translateX(-50%);
      background: rgba(8, 14, 28, 0.72);
      border: 1px solid rgba(132, 232, 255, 0.34);
      padding: 4px 6px; border-radius: 999px;
      backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
      gap: 4px; max-width: 96vw;
    }
    .hud-btn { font-size: 10px; padding: 4px 8px; border-color: rgba(132, 232, 255, 0.35); }
    .hud-bottom-left { display: none; }

    .hud-inspector {
      bottom: calc(52px + env(safe-area-inset-bottom, 0px));
      right: auto; left: 50%; transform: translateX(-50%);
      width: min(92vw, 310px); max-width: 92vw;
      padding: 9px 12px;
    }

    .holo-node { padding: 4px 7px 4px 6px; gap: 5px; }
    .holo-node.feature-node { padding: 4px 8px 4px 6px; }
    .node-orb { width: 6.5px; height: 6.5px; }
    .node-title { font-size: 9.5px; }
    .node-val { font-size: 8.5px; }
  }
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
    <div class="hud-pill" id="hud-orbit-mode"></div>
  </div>
  <div class="hud-controls">
    <button type="button" class="hud-btn" id="btn-features"></button>
    <button type="button" class="hud-btn" id="btn-pause"></button>
    <button type="button" class="hud-btn" id="btn-reset"></button>
    <button type="button" class="hud-btn" id="btn-full"></button>
  </div>
  <div class="hud-bottom-left" id="hud-hint"></div>

  <div class="hud-inspector" id="hud-inspector">
    <div class="insp-head">
      <span class="insp-title" id="insp-title"></span>
      <div class="insp-right">
        <span class="insp-badge" id="insp-badge"></span>
        <button type="button" class="insp-close" id="insp-close" aria-label="Close">×</button>
      </div>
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

  let pWin = null;
  let pDoc = null;
  try {
    pWin = window.parent;
    pDoc = pWin && pWin.document ? pWin.document : null;
  } catch (e) {}

  let persisted = null;
  try {
    if (pWin && pWin.__crownHoloState && pWin.__crownHoloState.initialized) {
      persisted = pWin.__crownHoloState;
    }
  } catch (e) {}

  if (persisted) {
    root.classList.add('holo-instant');
  }

  let orbitMode = (persisted && persisted.orbitMode === 'features') ? 'features' : 'status';
  let camYaw = persisted ? persisted.camYaw : -0.32;
  let camPitch = persisted ? persisted.camPitch : -0.22;
  let velYaw = persisted ? 0 : 0.02;
  let velPitch = 0;
  let camDist = persisted ? persisted.targetDist : 740;
  let targetDist = persisted ? persisted.targetDist : 570;
  let paused = persisted ? !!persisted.paused : false;
  let selectedId = persisted ? persisted.selectedId : null;
  let introReveal = persisted ? 1 : 0;
  let exitingAnim = false;
  let exitScale = 1;

  function saveState() {
    try {
      if (!pWin || exitingAnim) return;
      pWin.__crownHoloState = {
        initialized: true,
        orbitMode: orbitMode,
        camYaw: camYaw,
        camPitch: camPitch,
        targetDist: targetDist,
        paused: paused,
        selectedId: selectedId
      };
    } catch (e) {}
  }
  saveState();

  function hideBridgeButtons() {
    try {
      if (!pDoc) return;
      const btns = pDoc.querySelectorAll('button');
      for (let i = 0; i < btns.length; i++) {
        const txt = (btns[i].innerText || btns[i].textContent || '').trim();
        if (txt.startsWith('__HOLO_ACT_')) {
          const wrap = btns[i].closest('[data-testid="stElementContainer"], .stButton') || btns[i];
          wrap.style.setProperty('position', 'fixed', 'important');
          wrap.style.setProperty('left', '-9999px', 'important');
          wrap.style.setProperty('top', '-9999px', 'important');
          wrap.style.setProperty('width', '1px', 'important');
          wrap.style.setProperty('height', '1px', 'important');
          wrap.style.setProperty('opacity', '0', 'important');
          wrap.style.setProperty('overflow', 'hidden', 'important');
          wrap.style.setProperty('pointer-events', 'none', 'important');
        }
      }
    } catch (e) {}
  }

  function getParentViewport() {
    let vw = window.innerWidth || 1200;
    let vh = window.innerHeight || 800;
    try {
      if (pWin) {
        if (pWin.visualViewport) {
          vw = pWin.visualViewport.width || pWin.innerWidth || vw;
          vh = pWin.visualViewport.height || pWin.innerHeight || vh;
        } else {
          vw = pWin.innerWidth || (pDoc && pDoc.documentElement ? pDoc.documentElement.clientWidth : vw);
          vh = pWin.innerHeight || (pDoc && pDoc.documentElement ? pDoc.documentElement.clientHeight : vh);
        }
      }
    } catch (e) {}
    return { vw: Math.max(300, Math.round(vw)), vh: Math.max(320, Math.round(vh)) };
  }

  function pinIframeToViewport() {
    try {
      const fe = window.frameElement;
      if (!fe || !pWin || !pDoc) return;
      const vp = getParentViewport();

      let p = fe.parentElement;
      while (p && p !== pDoc.body) {
        p.style.setProperty('transform', 'none', 'important');
        p.style.setProperty('filter', 'none', 'important');
        p.style.setProperty('perspective', 'none', 'important');
        p.style.setProperty('contain', 'none', 'important');
        p.style.setProperty('will-change', 'auto', 'important');
        p = p.parentElement;
      }

      fe.style.setProperty('position', 'fixed', 'important');
      fe.style.setProperty('top', '0px', 'important');
      fe.style.setProperty('left', '0px', 'important');
      fe.style.setProperty('right', '0px', 'important');
      fe.style.setProperty('bottom', '0px', 'important');
      fe.style.setProperty('width', vp.vw + 'px', 'important');
      fe.style.setProperty('min-width', vp.vw + 'px', 'important');
      fe.style.setProperty('max-width', vp.vw + 'px', 'important');
      fe.style.setProperty('height', vp.vh + 'px', 'important');
      fe.style.setProperty('min-height', vp.vh + 'px', 'important');
      fe.style.setProperty('max-height', vp.vh + 'px', 'important');
      fe.style.setProperty('margin', '0px', 'important');
      fe.style.setProperty('padding', '0px', 'important');
      fe.style.setProperty('border', '0px', 'important');
      fe.style.setProperty('transform', 'none', 'important');
      fe.style.setProperty('z-index', '10', 'important');
      fe.style.setProperty('display', 'block', 'important');
      fe.style.setProperty('opacity', '1', 'important');
      fe.style.setProperty('visibility', 'visible', 'important');
    } catch (e) {}
  }

  function completeEnterTransition() {
    try {
      if (pWin) {
        pWin.__crownTransitionRunning = false;
        pWin.__crownStatusBypass = false;
        if (pWin.__crownStatusClickHandler && pDoc) {
          pDoc.removeEventListener('click', pWin.__crownStatusClickHandler, true);
        }
      }
      if (pDoc && pDoc.body) {
        pDoc.body.classList.remove('crown-entering-holo');
        const curtain = pDoc.getElementById('crown-holo-transition-curtain');
        if (curtain) {
          curtain.classList.add('fade-out');
          setTimeout(function() {
            if (curtain.parentNode) curtain.parentNode.removeChild(curtain);
          }, 620);
        }
      }
    } catch (e) {}
  }

  function findParentButtonByText(marker) {
    if (!pDoc) return null;
    const allBtns = pDoc.querySelectorAll('button');
    for (let i = 0; i < allBtns.length; i++) {
      const txt = (allBtns[i].innerText || allBtns[i].textContent || '').trim();
      if (txt.includes(marker)) return allBtns[i];
    }
    return null;
  }

  function runExitTransition(triggerBtnOrMarker) {
    if (!pWin || !pDoc) return;
    if (pWin.__crownExitRunning) return;
    pWin.__crownExitRunning = true;
    exitingAnim = true;

    try {
      pWin.__crownHoloState = null;
      pWin.__crownJustExitedHolo = true;
      if (pDoc.fullscreenElement && pDoc.exitFullscreen) {
        pDoc.exitFullscreen().catch(function() {});
      }
    } catch (e) {}

    try {
      let exitStyle = pDoc.getElementById('crown-exit-transition-css');
      if (!exitStyle) {
        exitStyle = pDoc.createElement('style');
        exitStyle.id = 'crown-exit-transition-css';
        pDoc.head.appendChild(exitStyle);
      }
      exitStyle.textContent =
        '#crown-holo-exit-curtain {' +
          'position:fixed !important; inset:0 !important; top:0 !important; left:0 !important;' +
          'width:100vw !important; height:100dvh !important; z-index:9999992 !important;' +
          'pointer-events:all !important;' +
          'background:radial-gradient(circle at 50% 48%, #FFFDF6 0%, #FFFFFF 65%, #FAF5E4 100%) !important;' +
          'opacity:0; transition:opacity 0.42s cubic-bezier(0.22, 1, 0.36, 1) !important;' +
        '}' +
        '#crown-holo-exit-curtain.light-on { opacity:1 !important; }' +
        '#crown-holo-exit-curtain.fade-out { opacity:0 !important; pointer-events:none !important; transition:opacity 0.52s cubic-bezier(0.22, 1, 0.36, 1) !important; }';

      root.classList.add('holo-exiting');

      const hudBar =
        pDoc.querySelector('.st-key-crown_holo_hud_wrap') ||
        (pDoc.querySelector('span.crown-holo-hud-bar') ? pDoc.querySelector('span.crown-holo-hud-bar').closest('div[data-testid="stVerticalBlock"]') : null);
      if (hudBar && typeof hudBar.animate === 'function') {
        hudBar.animate(
          [
            { transform: 'translate3d(-50%, 0, 0)', opacity: 1 },
            { transform: 'translate3d(-50%, -70px, 0)', opacity: 0 }
          ],
          { duration: 380, easing: 'cubic-bezier(0.4, 0, 0.2, 1)', fill: 'forwards' }
        );
      }
      const modalBox =
        pDoc.querySelector('.st-key-crown_mode_panel_wrap') ||
        (pDoc.querySelector('span.crown-mode-dropdown-anchor') ? pDoc.querySelector('span.crown-mode-dropdown-anchor').closest('div[data-testid="stVerticalBlock"]') : null);
      if (modalBox && typeof modalBox.animate === 'function') {
        modalBox.animate(
          [
            { transform: 'translate3d(-50%, 0, 0)', opacity: 1 },
            { transform: 'translate3d(-50%, -40px, 0)', opacity: 0 }
          ],
          { duration: 320, easing: 'cubic-bezier(0.4, 0, 0.2, 1)', fill: 'forwards' }
        );
      }

      let curtain = pDoc.getElementById('crown-holo-exit-curtain');
      if (!curtain) {
        curtain = pDoc.createElement('div');
        curtain.id = 'crown-holo-exit-curtain';
        pDoc.body.appendChild(curtain);
      }
      setTimeout(function() { curtain.classList.add('light-on'); }, 120);

      setTimeout(function() {
        pWin.__crownExitBypass = true;
        let btn = null;
        if (typeof triggerBtnOrMarker === 'string') {
          btn = findParentButtonByText(triggerBtnOrMarker);
        } else if (triggerBtnOrMarker && triggerBtnOrMarker.isConnected) {
          btn = triggerBtnOrMarker;
        } else {
          btn = findParentButtonByText('← Chat');
        }
        if (btn) btn.click();
      }, 520);

      setTimeout(function() {
        if (pWin) pWin.__crownExitRunning = false;
        const c = pDoc ? pDoc.getElementById('crown-holo-exit-curtain') : null;
        if (c) {
          c.classList.add('fade-out');
          setTimeout(function() { if (c.parentNode) c.parentNode.removeChild(c); }, 550);
        }
      }, 4200);
    } catch (e) {
      if (pWin) pWin.__crownExitRunning = false;
    }
  }

  try {
    if (pWin && pDoc) {
      if (pWin.__crownExitClickHandler) {
        pDoc.removeEventListener('click', pWin.__crownExitClickHandler, true);
      }
      pWin.__crownExitClickHandler = function(e) {
        const btn = e.target && e.target.closest ? e.target.closest('button') : null;
        if (!btn) return;
        const label = (btn.innerText || btn.textContent || '').trim();
        if (!label.includes('← Chat')) return;

        if (pWin.__crownExitBypass) {
          pWin.__crownExitBypass = false;
          return;
        }
        e.preventDefault();
        e.stopPropagation();
        if (e.stopImmediatePropagation) e.stopImmediatePropagation();
        runExitTransition(btn);
      };
      pDoc.addEventListener('click', pWin.__crownExitClickHandler, true);
    }
  } catch (e) {}

  hideBridgeButtons();
  pinIframeToViewport();
  completeEnterTransition();

  const hudEngine = document.getElementById('hud-engine');
  const hudDot = document.getElementById('hud-dot');
  const hudOrbitMode = document.getElementById('hud-orbit-mode');
  const hudHint = document.getElementById('hud-hint');
  const hudPreview = document.getElementById('hud-preview');
  const btnFeatures = document.getElementById('btn-features');
  const btnPause = document.getElementById('btn-pause');
  const btnReset = document.getElementById('btn-reset');
  const btnFull = document.getElementById('btn-full');

  hudEngine.textContent = DATA.engineLabel + ' · ' + String(DATA.tier || 'STANDARD').toUpperCase();
  if (!DATA.engineOk) hudDot.classList.add('warn');
  btnPause.textContent = paused ? DATA.resumeLabel : DATA.pauseLabel;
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
  if (!ctxBack || !ctxCrown || !ctxFront) return;

  const nodesLayer = document.getElementById('nodes-layer');
  const inspector = document.getElementById('hud-inspector');
  const inspTitle = document.getElementById('insp-title');
  const inspBadge = document.getElementById('insp-badge');
  const inspVal = document.getElementById('insp-val');
  const inspDesc = document.getElementById('insp-desc');
  const inspClose = document.getElementById('insp-close');

  if (inspClose) {
    inspClose.addEventListener('click', function(e) {
      e.stopPropagation();
      selectedId = null;
      inspector.classList.remove('show');
      nodeEls.forEach(function(item) { item.classList.remove('selected'); });
      saveState();
    });
  }

  const PALETTES = {
    standard: {
      orbit: 'rgba(116, 228, 255, 0.34)',
      orbitFront: 'rgba(130, 236, 255, 0.62)',
      bond: 'rgba(124, 232, 255, 0.34)',
      beam: 'rgba(244, 212, 110, 0.26)',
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
      bond: 'rgba(176, 146, 255, 0.4)',
      beam: 'rgba(246, 212, 108, 0.3)',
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
      bond: 'rgba(248, 212, 102, 0.42)',
      beam: 'rgba(128, 234, 255, 0.3)',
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
    hideBridgeButtons();
    const r = root.getBoundingClientRect();
    W = Math.max(300, Math.round(r.width || window.innerWidth || 1200));
    H = Math.max(320, Math.round(r.height || window.innerHeight || 800));
    [cvBack, cvCrown, cvFront].forEach(function(c) {
      c.width = Math.round(W * DPR);
      c.height = Math.round(H * DPR);
      c.style.width = W + 'px';
      c.style.height = H + 'px';
    });
  }
  resize();
  requestAnimationFrame(resize);
  setTimeout(resize, 160);
  setTimeout(resize, 450);
  window.addEventListener('resize', resize);
  try {
    if (pWin) {
      pWin.addEventListener('resize', resize);
      if (pWin.visualViewport) pWin.visualViewport.addEventListener('resize', resize);
    }
  } catch (e) {}
  if (typeof ResizeObserver !== 'undefined') {
    new ResizeObserver(resize).observe(root);
  }

  // Pointer Drag + 2-Finger Pinch Zoom for Mobile
  const activePointers = new Map();
  let isDragging = false;
  let lastX = 0;
  let lastY = 0;
  let lastPinchDist = 0;

  root.addEventListener('pointerdown', function(e) {
    if (e.target.closest('.hud-btn') || e.target.closest('.hud-inspector') || e.target.closest('.holo-node')) return;
    activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (activePointers.size === 1) {
      isDragging = true;
      lastX = e.clientX;
      lastY = e.clientY;
      velYaw = 0;
      velPitch = 0;
    } else if (activePointers.size === 2) {
      isDragging = false;
      const pts = Array.from(activePointers.values());
      lastPinchDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
    }
  });
  window.addEventListener('pointermove', function(e) {
    if (!activePointers.has(e.pointerId)) return;
    activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

    if (activePointers.size === 2) {
      const pts = Array.from(activePointers.values());
      const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      if (lastPinchDist > 0) {
        targetDist = Math.max(360, Math.min(880, targetDist - (dist - lastPinchDist) * 1.4));
        saveState();
      }
      lastPinchDist = dist;
      return;
    }
    if (!isDragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    velYaw = dx * 0.008;
    velPitch = dy * 0.008;
    camYaw += velYaw;
    camPitch = Math.max(-1.42, Math.min(1.42, camPitch + velPitch));
    saveState();
  });
  function stopPointer(e) {
    if (e && e.pointerId !== undefined) activePointers.delete(e.pointerId);
    else activePointers.clear();
    if (activePointers.size < 2) lastPinchDist = 0;
    if (activePointers.size === 0) {
      if (isDragging) saveState();
      isDragging = false;
    }
  }
  window.addEventListener('pointerup', stopPointer);
  window.addEventListener('pointercancel', stopPointer);
  window.addEventListener('blur', function() { stopPointer(); });

  root.addEventListener('wheel', function(e) {
    e.preventDefault();
    targetDist = Math.max(360, Math.min(880, targetDist + e.deltaY * 0.35));
    saveState();
  }, { passive: false });

  btnPause.addEventListener('click', function(e) {
    e.stopPropagation();
    paused = !paused;
    btnPause.textContent = paused ? DATA.resumeLabel : DATA.pauseLabel;
    saveState();
  });

  btnReset.addEventListener('click', function(e) {
    e.stopPropagation();
    camYaw = 0.28;
    camPitch = -0.22;
    velYaw = 0;
    velPitch = 0;
    targetDist = 570;
    selectedId = null;
    inspector.classList.remove('show');
    nodeEls.forEach(function(el) { el.classList.remove('selected'); });
    saveState();
  });

  function syncFullscreenButton() {
    try {
      const targetDoc = pDoc || document;
      const isFull = !!(targetDoc.fullscreenElement || document.fullscreenElement);
      btnFull.textContent = isFull ? DATA.exitFullLabel : DATA.fullLabel;
    } catch (e) {
      btnFull.textContent = document.fullscreenElement ? DATA.exitFullLabel : DATA.fullLabel;
    }
    setTimeout(resize, 80);
  }
  document.addEventListener('fullscreenchange', syncFullscreenButton);
  try { if (pDoc) pDoc.addEventListener('fullscreenchange', syncFullscreenButton); } catch (e) {}

  btnFull.addEventListener('click', function(e) {
    e.stopPropagation();
    try {
      const targetDoc = pDoc || document;
      const targetEl = targetDoc.documentElement || document.documentElement;
      if (!targetDoc.fullscreenElement) {
        if (targetEl.requestFullscreen) {
          targetEl.requestFullscreen().then(syncFullscreenButton).catch(function() {});
        }
      } else if (targetDoc.exitFullscreen) {
        targetDoc.exitFullscreen().then(syncFullscreenButton).catch(function() {});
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
    const isNarrow = W < 680;
    const fov = isNarrow ? Math.min(W * 1.06, H * 0.92) : Math.min(W * 0.96, H * 1.08);
    const depth = camDist + cp.z;
    if (depth < 40) return null;
    const scale = fov / depth;
    return {
      x: W * 0.5 + cp.x * scale,
      y: H * (isNarrow ? 0.50 : 0.51) + cp.y * scale,
      z: cp.z,
      scale: scale
    };
  }

  // True 3D Volumetric Crown Logo at Origin (0, 0, 0)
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
    [[78.5, 74.8], [85.5, 78.2], [78.5, 81.6], [71.5, 78.2]]
  ].map(function(poly) { return poly.map(function(p) { return mapPt(p[0], p[1]); }); });

  const CROWN_ORBS = [
    [9.5, 33, 5.5], [35.5, 20, 5.8], [60, 12.5, 6.3], [84.5, 20, 5.8], [110.5, 33, 5.5]
  ].map(function(o) { return { x: (o[0] - 60) * S, y: (o[1] - 54) * S, z: 0, r: o[2] * S }; });

  function buildExtrudedFaces(poly2d, halfDepth, kind) {
    const faces = [];
    const front = poly2d.map(function(p) { return { x: p[0], y: p[1], z: -halfDepth }; });
    const back = poly2d.slice().reverse().map(function(p) { return { x: p[0], y: p[1], z: halfDepth }; });
    faces.push({ verts: front, kind: kind });
    faces.push({ verts: back, kind: kind });
    for (let i = 0; i < poly2d.length; i++) {
      const a = poly2d[i];
      const b = poly2d[(i + 1) % poly2d.length];
      faces.push({
        verts: [
          { x: a[0], y: a[1], z: -halfDepth },
          { x: b[0], y: b[1], z: -halfDepth },
          { x: b[0], y: b[1], z: halfDepth },
          { x: a[0], y: a[1], z: halfDepth }
        ],
        kind: 'side'
      });
    }
    return faces;
  }

  const CROWN_FACES = []
    .concat(buildExtrudedFaces(CROWN_BODY_2D, 11.5, 'body'))
    .concat(buildExtrudedFaces(CROWN_BAND1_2D, 14, 'band'))
    .concat(buildExtrudedFaces(CROWN_BAND2_2D, 12.6, 'band'));

  CROWN_GEMS_2D.forEach(function(poly) {
    CROWN_FACES.push({
      verts: poly.map(function(p) { return { x: p[0], y: p[1], z: -15.8 }; }),
      kind: 'gem'
    });
    CROWN_FACES.push({
      verts: poly.slice().reverse().map(function(p) { return { x: p[0], y: p[1], z: 15.8 }; }),
      kind: 'gem'
    });
  });

  // Multi-Directional Atomic Orbits & Status <-> Features Node Switcher
  const ORBITS = [
    { rx: 224, ry: 208, tiltX: 0.42, tiltY: 0.22, tiltZ: 0.18, speed: 0.0052 },
    { rx: 238, ry: 214, tiltX: -0.58, tiltY: 0.88, tiltZ: -0.35, speed: -0.0046 },
    { rx: 216, ry: 230, tiltX: 1.05, tiltY: -0.48, tiltZ: 0.55, speed: 0.0049 },
    { rx: 244, ry: 198, tiltX: -0.92, tiltY: -0.78, tiltZ: 0.28, speed: -0.0042 }
  ];

  let nodeEls = [];
  let nodeStates = [];
  let morphScale = 1;
  let morphPhase = 'idle';
  let pendingOrbitMode = null;

  function showInspector(n) {
    inspTitle.textContent = n.title;
    inspBadge.textContent = n.badge;
    inspVal.textContent = n.value;
    inspDesc.textContent = n.desc;
    inspector.classList.add('show');
  }

  function updateModeHud() {
    const isFeat = (orbitMode === 'features');
    btnFeatures.textContent = isFeat ? DATA.statusToggleLabel : DATA.featuresToggleLabel;
    btnFeatures.classList.toggle('btn-features-active', isFeat);
    hudOrbitMode.textContent = isFeat ? DATA.modeFeaturesLabel : DATA.modeStatusLabel;
    hudOrbitMode.classList.toggle('mode-features', isFeat);
    hudHint.textContent = isFeat ? DATA.hintFeatures : DATA.hint;
  }

  function mountOrbitNodes(mode) {
    nodesLayer.innerHTML = '';
    nodeEls = [];
    nodeStates = [];

    const list = (mode === 'features') ? (DATA.featureNodes || []) : (DATA.nodes || []);
    const orbitCounts = new Array(ORBITS.length).fill(0);
    const orbitSeen = new Array(ORBITS.length).fill(0);
    list.forEach(function(_, idx) { orbitCounts[idx % ORBITS.length]++; });

    let foundSelected = null;

    list.forEach(function(n, idx) {
      const orbitIdx = idx % ORBITS.length;
      const slot = orbitSeen[orbitIdx]++;
      const countOnOrbit = Math.max(1, orbitCounts[orbitIdx]);
      const phase = (slot / countOnOrbit) * Math.PI * 2 + (orbitIdx * 0.78);

      const el = document.createElement('div');
      el.className = 'holo-node state-' + n.state + (mode === 'features' ? ' feature-node' : '');
      if (selectedId && selectedId === n.id) {
        el.classList.add('selected');
        foundSelected = n;
      }

      const orb = document.createElement('span');
      orb.className = 'node-orb';

      const txt = document.createElement('div');
      txt.className = 'node-text';

      const titleEl = document.createElement('span');
      titleEl.className = 'node-title';
      titleEl.textContent = n.title;

      const valEl = document.createElement('span');
      valEl.className = 'node-val';
      valEl.textContent = n.value;

      txt.appendChild(titleEl);
      txt.appendChild(valEl);
      el.appendChild(orb);
      el.appendChild(txt);

      el.addEventListener('click', function(e) {
        e.stopPropagation();

        if (mode === 'features' && n.actionMarker) {
          selectedId = n.id;
          nodeEls.forEach(function(item) { item.classList.remove('selected'); });
          el.classList.add('selected');
          showInspector(n);
          saveState();

          if (n.actionMarker === '__HOLO_ACT_NEWCHAT__') {
            runExitTransition('__HOLO_ACT_NEWCHAT__');
          } else {
            const actBtn = findParentButtonByText(n.actionMarker);
            if (actBtn) actBtn.click();
          }
          return;
        }

        selectedId = (selectedId === n.id) ? null : n.id;
        nodeEls.forEach(function(item) { item.classList.remove('selected'); });
        if (selectedId) {
          el.classList.add('selected');
          showInspector(n);
        } else {
          inspector.classList.remove('show');
        }
        saveState();
      });

      nodesLayer.appendChild(el);
      nodeEls.push(el);
      nodeStates.push({
        data: n,
        orbitIdx: orbitIdx,
        angle: phase,
        el: el,
        world: { x: 0, y: 0, z: 0 },
        cam: { x: 0, y: 0, z: 0 },
        proj: null
      });
    });

    if (foundSelected) {
      showInspector(foundSelected);
    } else {
      inspector.classList.remove('show');
    }
    updateModeHud();
  }

  mountOrbitNodes(orbitMode);

  btnFeatures.addEventListener('click', function(e) {
    e.stopPropagation();
    const nextMode = (orbitMode === 'status') ? 'features' : 'status';
    pendingOrbitMode = nextMode;
    morphPhase = 'shrinking';
    selectedId = null;
    inspector.classList.remove('show');
    velYaw += (nextMode === 'features' ? 0.036 : -0.036);
  });

  const PARTICLES = [];
  for (let i = 0; i < 76; i++) {
    const u = Math.random();
    const v = Math.random();
    const theta = u * 2 * Math.PI;
    const phi = Math.acos(2 * v - 1);
    const rad = 110 + Math.random() * 220;
    PARTICLES.push({
      x: rad * Math.sin(phi) * Math.cos(theta),
      y: rad * Math.sin(phi) * Math.sin(theta),
      z: rad * Math.cos(phi),
      size: 1.0 + Math.random() * 1.8,
      phase: i * 0.4
    });
  }

  function orbitPoint(orb, theta) {
    const lx = Math.cos(theta) * orb.rx;
    const ly = Math.sin(theta) * orb.ry;
    return rotateEuler(lx, ly, 0, orb.tiltX, orb.tiltY, orb.tiltZ);
  }

  let tick = 0;

  function render() {
    try {
      tick += 0.016;
      introReveal = Math.min(1, introReveal + 0.028);
      const easeIntro = 1 - Math.pow(1 - introReveal, 3);

      if (morphPhase === 'shrinking') {
        morphScale = Math.max(0.02, morphScale - 0.095);
        if (morphScale <= 0.03) {
          orbitMode = pendingOrbitMode || 'status';
          pendingOrbitMode = null;
          mountOrbitNodes(orbitMode);
          saveState();
          morphPhase = 'expanding';
        }
      } else if (morphPhase === 'expanding') {
        morphScale = Math.min(1, morphScale + 0.085);
        if (morphScale >= 0.995) {
          morphScale = 1;
          morphPhase = 'idle';
        }
      }

      if (exitingAnim) {
        exitScale = Math.max(0.08, exitScale - 0.045);
      }

      const isMobile = W < 640;
      const fitScale = isMobile ? Math.max(0.68, Math.min(0.84, W / 490)) : 1.0;
      const totalSpread = Math.max(0.05, easeIntro * exitScale * fitScale);
      const nodeSpread = totalSpread * (0.2 + 0.8 * morphScale);
      const crownScale = isMobile ? 0.9 : 1.0;
      camDist += (targetDist - camDist) * 0.085;

      if (!isDragging && activePointers.size < 2) {
        camYaw += velYaw;
        camPitch = Math.max(-1.42, Math.min(1.42, camPitch + velPitch));
        velYaw *= 0.94;
        velPitch *= 0.93;
        if (!paused) camYaw += 0.0024;
      }

      if (!paused) {
        nodeStates.forEach(function(ns) {
          ns.angle += ORBITS[ns.orbitIdx].speed;
        });
      }

      [ctxBack, ctxCrown, ctxFront].forEach(function(ctx) {
        ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
        ctx.clearRect(0, 0, W, H);
      });

      const cx = W * 0.5;
      const cy = H * (isMobile ? 0.50 : 0.51);

      // 1. Background Core Aura & Holographic Floor Rings
      const auraR = Math.max(24, Math.min(W, H) * 0.46 * Math.min(1, totalSpread / fitScale));
      const aura = ctxBack.createRadialGradient(cx, cy, 8, cx, cy, auraR);
      aura.addColorStop(0, PAL.glowA);
      aura.addColorStop(0.45, PAL.glowB);
      aura.addColorStop(1, 'rgba(0,0,0,0)');
      ctxBack.fillStyle = aura;
      ctxBack.fillRect(0, 0, W, H);

      ctxBack.save();
      ctxBack.strokeStyle = PAL.orbit;
      ctxBack.lineWidth = 1;
      for (let r = 105; r <= 245; r += 70) {
        ctxBack.beginPath();
        let started = false;
        for (let a = 0; a <= 64; a++) {
          const ang = (a / 64) * Math.PI * 2;
          const pr = project(toCamera({ x: Math.cos(ang) * r * totalSpread, y: 132 * fitScale, z: Math.sin(ang) * r * totalSpread }));
          if (!pr) continue;
          if (!started) { ctxBack.moveTo(pr.x, pr.y); started = true; }
          else ctxBack.lineTo(pr.x, pr.y);
        }
        ctxBack.globalAlpha = 0.22 * easeIntro * exitScale;
        ctxBack.stroke();
      }
      ctxBack.restore();

      // 2. Compute Node Positions
      nodeStates.forEach(function(ns) {
        const wpt = orbitPoint(ORBITS[ns.orbitIdx], ns.angle);
        ns.world = { x: wpt.x * nodeSpread, y: wpt.y * nodeSpread, z: wpt.z * nodeSpread };
        ns.cam = toCamera(ns.world);
        ns.proj = project(ns.cam);
      });

      // 3. Draw Multi-Directional Atomic Orbits
      const SEGMENTS = 72;
      ORBITS.forEach(function(orb, oi) {
        for (let i = 0; i < SEGMENTS; i++) {
          const a0 = (i / SEGMENTS) * Math.PI * 2;
          const a1 = ((i + 1) / SEGMENTS) * Math.PI * 2;
          const wp0 = orbitPoint(orb, a0);
          const wp1 = orbitPoint(orb, a1);
          const c0 = toCamera({ x: wp0.x * totalSpread, y: wp0.y * totalSpread, z: wp0.z * totalSpread });
          const c1 = toCamera({ x: wp1.x * totalSpread, y: wp1.y * totalSpread, z: wp1.z * totalSpread });
          const p0 = project(c0);
          const p1 = project(c1);
          if (!p0 || !p1) continue;
          const midZ = (c0.z + c1.z) * 0.5;
          const tCtx = midZ > 0 ? ctxBack : ctxFront;
          tCtx.beginPath();
          tCtx.moveTo(p0.x, p0.y);
          tCtx.lineTo(p1.x, p1.y);
          tCtx.strokeStyle = midZ > 0 ? PAL.orbit : PAL.orbitFront;
          tCtx.lineWidth = midZ > 0 ? 1.1 : 1.65;
          tCtx.stroke();
        }

        const photonAng = tick * (orb.speed * 130) + oi * 1.7;
        const wp = orbitPoint(orb, photonAng);
        const pc = toCamera({ x: wp.x * totalSpread, y: wp.y * totalSpread, z: wp.z * totalSpread });
        const pp = project(pc);
        if (pp) {
          const tCtx = pc.z > 0 ? ctxBack : ctxFront;
          tCtx.beginPath();
          tCtx.arc(pp.x, pp.y, Math.max(1.8, 3.0 * pp.scale), 0, Math.PI * 2);
          tCtx.fillStyle = '#FFFFFF';
          tCtx.shadowColor = PAL.wire;
          tCtx.shadowBlur = 10;
          tCtx.fill();
          tCtx.shadowBlur = 0;
        }
      });

      // 4. Draw Inter-Node Atomic Links & Core Tethers
      const centerProj = project(toCamera({ x: 0, y: 0, z: 0 }));
      for (let i = 0; i < nodeStates.length; i++) {
        const a = nodeStates[i];
        if (!a.proj) continue;

        if (centerProj) {
          const midZ = a.cam.z * 0.5;
          const tCtx = midZ > 0 ? ctxBack : ctxFront;
          tCtx.save();
          tCtx.globalAlpha = morphScale * exitScale;
          tCtx.beginPath();
          tCtx.moveTo(centerProj.x, centerProj.y);
          tCtx.lineTo(a.proj.x, a.proj.y);
          tCtx.strokeStyle = PAL.beam;
          tCtx.lineWidth = (selectedId === a.data.id) ? 2.0 : 0.9;
          tCtx.setLineDash([4, 6]);
          tCtx.lineDashOffset = -tick * 24;
          tCtx.stroke();
          tCtx.restore();
        }

        const maxSteps = Math.min(2, Math.max(1, nodeStates.length - 1));
        for (let step = 1; step <= maxSteps; step++) {
          const b = nodeStates[(i + step) % nodeStates.length];
          if (!b.proj) continue;
          const midZ = (a.cam.z + b.cam.z) * 0.5;
          const tCtx = midZ > 0 ? ctxBack : ctxFront;
          tCtx.save();
          tCtx.globalAlpha = morphScale * exitScale;
          tCtx.beginPath();
          tCtx.moveTo(a.proj.x, a.proj.y);
          tCtx.lineTo(b.proj.x, b.proj.y);
          tCtx.strokeStyle = PAL.bond;
          tCtx.lineWidth = 1.0;
          tCtx.stroke();

          const u = (tick * 0.35 + i * 0.27 + step * 0.4) % 1;
          const sx = a.proj.x + (b.proj.x - a.proj.x) * u;
          const sy = a.proj.y + (b.proj.y - a.proj.y) * u;
          tCtx.beginPath();
          tCtx.arc(sx, sy, 1.8, 0, Math.PI * 2);
          tCtx.fillStyle = PAL.wire;
          tCtx.fill();
          tCtx.restore();
        }
      }

      // 5. Ambient 3D Particles
      PARTICLES.forEach(function(pt) {
        const cp = toCamera({ x: pt.x * fitScale, y: pt.y * fitScale, z: pt.z * fitScale });
        const pr = project(cp);
        if (!pr) return;
        const tCtx = cp.z > 0 ? ctxBack : ctxFront;
        const pulse = 0.45 + 0.55 * Math.sin(tick * 2.2 + pt.phase);
        tCtx.beginPath();
        tCtx.arc(pr.x, pr.y, Math.max(0.8, pt.size * pr.scale), 0, Math.PI * 2);
        tCtx.fillStyle = PAL.particle;
        tCtx.globalAlpha = pulse * (cp.z > 0 ? 0.5 : 0.85) * easeIntro * exitScale;
        tCtx.fill();
        tCtx.globalAlpha = 1;
      });

      // 6. Volumetric 3D Crown Logo at Center (0, 0, 0)
      const floatY = Math.sin(tick * 2.1) * 5.0;
      const crownItems = [];

      CROWN_FACES.forEach(function(face) {
        const camVerts = face.verts.map(function(v) {
          return toCamera({ x: v.x * crownScale, y: v.y * crownScale + floatY, z: v.z * crownScale });
        });
        const projVerts = camVerts.map(project);
        if (projVerts.some(function(v) { return !v; })) return;
        let zSum = 0;
        for (let k = 0; k < camVerts.length; k++) zSum += camVerts[k].z;
        const avgZ = zSum / camVerts.length;

        const v0 = camVerts[0];
        const v1 = camVerts[1];
        const v2 = camVerts[2];
        const ax = v1.x - v0.x, ay = v1.y - v0.y, az = v1.z - v0.z;
        const bx = v2.x - v0.x, by = v2.y - v0.y, bz = v2.z - v0.z;
        let nx = ay * bz - az * by;
        let ny = az * bx - ax * bz;
        let nz = ax * by - ay * bx;
        const nLen = Math.hypot(nx, ny, nz) || 1;
        nx /= nLen; ny /= nLen; nz /= nLen;

        const light = Math.abs(nx * -0.35 + ny * -0.45 + nz * -0.82);
        crownItems.push({ type: 'face', z: avgZ, projVerts: projVerts, kind: face.kind, light: light });
      });

      CROWN_ORBS.forEach(function(orb) {
        const cp = toCamera({ x: orb.x * crownScale, y: orb.y * crownScale + floatY, z: orb.z * crownScale });
        const pr = project(cp);
        if (pr) crownItems.push({ type: 'orb', z: cp.z, pr: pr, r: orb.r * crownScale * pr.scale });
      });

      crownItems.sort(function(a, b) { return b.z - a.z; });

      if (centerProj) {
        const haloR = Math.max(20, (92 + (1 - morphScale) * 38) * crownScale * centerProj.scale);
        const hy = centerProj.y + floatY * centerProj.scale;
        const gHalo = ctxCrown.createRadialGradient(centerProj.x, hy, 6, centerProj.x, hy, haloR);
        gHalo.addColorStop(0, PAL.glowA);
        gHalo.addColorStop(0.55, PAL.glowB);
        gHalo.addColorStop(1, 'rgba(0,0,0,0)');
        ctxCrown.fillStyle = gHalo;
        ctxCrown.beginPath();
        ctxCrown.arc(centerProj.x, hy, haloR, 0, Math.PI * 2);
        ctxCrown.fill();
      }

      crownItems.forEach(function(item) {
        if (item.type === 'face') {
          ctxCrown.beginPath();
          item.projVerts.forEach(function(p, idx) {
            if (idx === 0) ctxCrown.moveTo(p.x, p.y);
            else ctxCrown.lineTo(p.x, p.y);
          });
          ctxCrown.closePath();

          if (item.kind === 'gem') {
            ctxCrown.fillStyle = PAL.gem;
            ctxCrown.globalAlpha = 0.92;
            ctxCrown.fill();
            ctxCrown.strokeStyle = '#FFFFFF';
            ctxCrown.lineWidth = 1.0;
            ctxCrown.stroke();
          } else {
            const base = item.kind === 'side' ? PAL.goldSide : PAL.goldFront;
            const shade = 0.58 + item.light * 0.52;
            const r = Math.min(255, Math.round(base[0] * shade));
            const g = Math.min(255, Math.round(base[1] * shade));
            const b = Math.min(255, Math.round(base[2] * shade));
            ctxCrown.fillStyle = 'rgba(' + r + ',' + g + ',' + b + ',' + (item.kind === 'side' ? 0.74 : 0.86) + ')';
            ctxCrown.fill();
            ctxCrown.strokeStyle = PAL.wire;
            ctxCrown.lineWidth = item.kind === 'side' ? 0.75 : 1.25;
            ctxCrown.stroke();
          }
          ctxCrown.globalAlpha = 1;
        } else if (item.type === 'orb') {
          const x = item.pr.x;
          const y = item.pr.y;
          const rad = Math.max(2.6, item.r);
          const og = ctxCrown.createRadialGradient(x - rad * 0.32, y - rad * 0.32, rad * 0.1, x, y, rad);
          og.addColorStop(0, '#FFFFFF');
          og.addColorStop(0.45, '#FFE07D');
          og.addColorStop(1, '#B38212');
          ctxCrown.beginPath();
          ctxCrown.arc(x, y, rad, 0, Math.PI * 2);
          ctxCrown.fillStyle = og;
          ctxCrown.shadowColor = PAL.wire;
          ctxCrown.shadowBlur = 9;
          ctxCrown.fill();
          ctxCrown.shadowBlur = 0;
        }
      });

      // 7. Position Orbiting Nodes with Depth Occlusion & Mobile-Safe Sizing
      nodeStates.forEach(function(ns) {
        if (!ns.proj) {
          ns.el.style.opacity = '0';
          return;
        }
        const baseNodeScale = isMobile ? 0.82 : 0.88;
        const depthScale = Math.max(0.62, Math.min(1.08, ns.proj.scale * baseNodeScale)) * (0.35 + 0.65 * morphScale) * (0.72 + 0.28 * easeIntro * exitScale);
        const isBehind = ns.cam.z > 0;
        const alpha = (isBehind ? Math.max(0.38, 0.82 - (ns.cam.z / 420)) : 1.0) * morphScale * easeIntro * exitScale;

        ns.el.style.transform =
          'translate3d(' + ns.proj.x.toFixed(1) + 'px,' + ns.proj.y.toFixed(1) + 'px,0) translate(-50%,-50%) scale(' + depthScale.toFixed(3) + ')';
        ns.el.style.opacity = alpha.toFixed(2);
        ns.el.style.zIndex = isBehind
          ? String(Math.max(7, Math.min(11, Math.round(11 - ns.cam.z / 90))))
          : String(Math.max(18, Math.min(26, Math.round(22 - ns.cam.z / 70))));
      });
    } catch (err) {}

    requestAnimationFrame(render);
  }

  requestAnimationFrame(render);
})();
</script>
</body>
</html>
"""


def build_hologram_3d_html(view_plan: str, real_plan: str, T: dict, engine_ok: bool) -> str:
    safe_plan = view_plan if view_plan in PLAN_LIMITS else "Standard"
    limits = PLAN_LIMITS[safe_plan]
    real_limits = PLAN_LIMITS[real_plan]
    msg_used = int(st.session_state.get("msg_used", 0))
    img_used = int(st.session_state.get("img_used", 0))

    msg_val = (
        f"{msg_used} / ∞"
        if safe_plan == "Imperial"
        else f"{msg_used} / {limits['msg']}"
    )
    img_val = f"{img_used} / {limits['img']}"
    ctx_val = f"{limits['history_window']} {T['holo_ctx_unit']}"

    research_state = (
        "locked"
        if not limits["deep_research"]
        else ("on" if st.session_state.get("deep_research", False) else "ready")
    )
    img_state = "on" if st.session_state.get("create_image_mode", False) else "ready"
    search_state = "on" if st.session_state.get("use_search", True) else "ready"

    badge_map = {"on": T["st_on"], "off": T["st_off"], "ready": T["st_ready"], "locked": T["st_locked"]}
    n_meta = T["holo_nodes"]
    f_meta = T["holo_feature_nodes"]

    status_nodes = [
        {"id": "msg", "title": n_meta["msg"][0], "value": msg_val, "desc": n_meta["msg"][1], "state": "on", "badge": T["st_on"]},
        {"id": "img", "title": n_meta["img"][0], "value": img_val, "desc": n_meta["img"][1], "state": img_state, "badge": badge_map[img_state]},
        {"id": "ctx", "title": n_meta["ctx"][0], "value": ctx_val, "desc": n_meta["ctx"][1], "state": "on", "badge": T["st_on"]},
        {"id": "core", "title": n_meta["core"][0], "value": "4096 tok", "desc": n_meta["core"][1], "state": "on", "badge": T["st_on"]},
        {"id": "research", "title": n_meta["research"][0], "value": badge_map[research_state], "desc": n_meta["research"][1], "state": research_state, "badge": badge_map[research_state]},
        {"id": "search", "title": n_meta["search"][0], "value": badge_map[search_state], "desc": n_meta["search"][1], "state": search_state, "badge": badge_map[search_state]},
        {"id": "vision", "title": n_meta["vision"][0], "value": "Llama 3.2", "desc": n_meta["vision"][1], "state": "ready", "badge": T["st_ready"]},
        {"id": "title", "title": n_meta["title"][0], "value": "Llama 3.1", "desc": n_meta["title"][1], "state": "on", "badge": T["st_on"]},
    ]

    feat_img_state = "on" if st.session_state.get("create_image_mode", False) else "off"
    feat_dr_state = (
        "locked"
        if not real_limits["deep_research"]
        else ("on" if st.session_state.get("deep_research", False) else "off")
    )
    feat_search_state = "on" if st.session_state.get("use_search", True) else "off"
    feat_upgrade_state = "on" if st.session_state.get("show_mode_panel", False) else "ready"

    feature_nodes = [
        {
            "id": "feat_img",
            "title": f_meta["feat_img"][0],
            "value": badge_map[feat_img_state],
            "desc": f_meta["feat_img"][1],
            "state": feat_img_state,
            "badge": badge_map[feat_img_state],
            "actionMarker": "__HOLO_ACT_IMG__",
        },
        {
            "id": "feat_research",
            "title": f_meta["feat_research"][0],
            "value": badge_map[feat_dr_state],
            "desc": f_meta["feat_research"][1],
            "state": feat_dr_state,
            "badge": badge_map[feat_dr_state],
            "actionMarker": "__HOLO_ACT_DR__",
        },
        {
            "id": "feat_search",
            "title": f_meta["feat_search"][0],
            "value": badge_map[feat_search_state],
            "desc": f_meta["feat_search"][1],
            "state": feat_search_state,
            "badge": badge_map[feat_search_state],
            "actionMarker": "__HOLO_ACT_SEARCH__",
        },
        {
            "id": "feat_upgrade",
            "title": f_meta["feat_upgrade"][0],
            "value": T["feat_upgrade_val"].format(plan=real_plan),
            "desc": f_meta["feat_upgrade"][1],
            "state": feat_upgrade_state,
            "badge": T["st_open"],
            "actionMarker": "__HOLO_ACT_UPGRADE__",
        },
        {
            "id": "feat_lang",
            "title": f_meta["feat_lang"][0],
            "value": T["feat_lang_switch"],
            "desc": f_meta["feat_lang"][1],
            "state": "ready",
            "badge": st.session_state.get("ui_language", "English").upper(),
            "actionMarker": "__HOLO_ACT_LANG__",
        },
        {
            "id": "feat_newchat",
            "title": f_meta["feat_newchat"][0],
            "value": T["feat_newchat_val"],
            "desc": f_meta["feat_newchat"][1],
            "state": "ready",
            "badge": T["st_action"],
            "actionMarker": "__HOLO_ACT_NEWCHAT__",
        },
    ]

    preview_note = (
        T["holo_preview_note"].format(plan=safe_plan, real=real_plan)
        if safe_plan != real_plan
        else ""
    )

    payload = {
        "tier": safe_plan,
        "engineOk": bool(engine_ok),
        "engineLabel": T["holo_engine_ok"] if engine_ok else T["holo_engine_warn"],
        "hint": T["holo_hint"],
        "hintFeatures": T["holo_hint_features"],
        "featuresToggleLabel": T["holo_features_btn"],
        "statusToggleLabel": T["holo_status_btn"],
        "modeStatusLabel": T["holo_mode_status"],
        "modeFeaturesLabel": T["holo_mode_features"],
        "pauseLabel": T["holo_pause"],
        "resumeLabel": T["holo_resume"],
        "resetLabel": T["holo_reset"],
        "fullLabel": T["holo_full"],
        "exitFullLabel": T["holo_exit_full"],
        "previewNote": preview_note,
        "nodes": status_nodes,
        "featureNodes": feature_nodes,
    }
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return HOLOGRAM_3D_TEMPLATE.replace("__HOLO_DATA__", safe_json)


# ==========================================
# 6. CINEMATIC ENTER & EXIT TRANSITION CONTROLLER
# ==========================================
STATUS_TRANSITION_SCRIPT = r"""
<script>
(function() {
  let pWin, pDoc;
  try {
    pWin = window.parent;
    pDoc = pWin.document;
  } catch (e) { return; }
  if (!pDoc || !pDoc.body) return;

  if (pWin.__crownExitClickHandler) {
    pDoc.removeEventListener('click', pWin.__crownExitClickHandler, true);
    pWin.__crownExitClickHandler = null;
  }

  pDoc.body.classList.remove('crown-entering-holo');
  pWin.__crownTransitionRunning = false;
  pWin.__crownStatusBypass = false;
  pWin.__crownExitRunning = false;
  pWin.__crownExitBypass = false;
  pWin.__crownHoloState = null;

  const oldEnterCurtain = pDoc.getElementById('crown-holo-transition-curtain');
  if (oldEnterCurtain && oldEnterCurtain.parentNode) {
    oldEnterCurtain.parentNode.removeChild(oldEnterCurtain);
  }

  function findInnermostBlock(doc, anchorSelector) {
    const anchor = doc.querySelector(anchorSelector);
    if (!anchor) return null;
    return anchor.closest('div[data-testid="stVerticalBlock"]');
  }

  function animateIn(el, fx, fy, duration, delay) {
    if (!el || typeof el.animate !== 'function') return;
    try {
      el.animate(
        [
          { transform: 'translate3d(' + fx + ', ' + fy + ', 0)', opacity: 0 },
          { transform: 'translate3d(0, 0, 0)', opacity: 1 }
        ],
        { duration: duration, delay: delay || 0, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'both' }
      );
    } catch (err) {}
  }

  function animateOut(el, tx, ty, duration, delay) {
    if (!el || typeof el.animate !== 'function') return;
    try {
      el.animate(
        [
          { transform: 'translate3d(0, 0, 0)', opacity: 1 },
          { transform: 'translate3d(' + tx + ', ' + ty + ', 0)', opacity: 0 }
        ],
        { duration: duration, delay: delay || 0, easing: 'cubic-bezier(0.4, 0, 0.2, 1)', fill: 'forwards' }
      );
    } catch (err) {}
  }

  const exitCurtain = pDoc.getElementById('crown-holo-exit-curtain');
  if (pWin.__crownJustExitedHolo || exitCurtain) {
    pWin.__crownJustExitedHolo = false;
    const sidebar = pDoc.querySelector('[data-testid="stSidebar"]');
    const topBar = findInnermostBlock(pDoc, 'span.crown-topbar-anchor');
    const bottomBar = findInnermostBlock(pDoc, 'span.crown-bottom-anchor');
    const welcomeEl = pDoc.querySelector('.crown-welcome');
    const chatMsgs = pDoc.querySelectorAll('[data-testid="stChatMessage"]');

    animateIn(sidebar, '-42px', '0', 460, 40);
    animateIn(topBar, '0', '-28px', 420, 40);
    animateIn(bottomBar, '0', '34px', 460, 60);
    if (welcomeEl) animateIn(welcomeEl, '0', '18px', 480, 60);
    chatMsgs.forEach(function(el, idx) {
      animateIn(el, '0', '16px', 440, Math.min(60 + idx * 28, 200));
    });

    if (exitCurtain) {
      requestAnimationFrame(function() {
        exitCurtain.classList.add('fade-out');
        setTimeout(function() {
          if (exitCurtain.parentNode) exitCurtain.parentNode.removeChild(exitCurtain);
        }, 580);
      });
    }
  }

  let stEl = pDoc.getElementById('crown-status-transition-css');
  if (!stEl) {
    stEl = pDoc.createElement('style');
    stEl.id = 'crown-status-transition-css';
    pDoc.head.appendChild(stEl);
  }
  stEl.textContent =
    'body.crown-entering-holo { overflow: hidden !important; }' +
    '#crown-holo-transition-curtain {' +
      'position:fixed !important; inset:0 !important; top:0 !important; left:0 !important;' +
      'width:100vw !important; height:100dvh !important; z-index:9999990 !important;' +
      'pointer-events:all !important;' +
      'background:radial-gradient(circle at 50% 50%, #09172B 0%, #030812 68%, #010308 100%) !important;' +
      'opacity:0; transition:opacity 0.52s cubic-bezier(0.22, 1, 0.36, 1) !important;' +
    '}' +
    '#crown-holo-transition-curtain.dark-on { opacity:1 !important; }' +
    '#crown-holo-transition-curtain.fade-out { opacity:0 !important; pointer-events:none !important; transition:opacity 0.62s cubic-bezier(0.22, 1, 0.36, 1) !important; }';

  if (pWin.__crownStatusClickHandler) {
    pDoc.removeEventListener('click', pWin.__crownStatusClickHandler, true);
  }

  pWin.__crownStatusClickHandler = function(e) {
    const btn = e.target && e.target.closest ? e.target.closest('button') : null;
    if (!btn) return;
    const label = (btn.innerText || btn.textContent || '').trim();
    if (!label.includes('✦ Status')) return;

    if (pWin.__crownStatusBypass) {
      pWin.__crownStatusBypass = false;
      return;
    }

    e.preventDefault();
    e.stopPropagation();
    if (e.stopImmediatePropagation) e.stopImmediatePropagation();

    if (pWin.__crownTransitionRunning) return;
    pWin.__crownTransitionRunning = true;

    pDoc.body.classList.add('crown-entering-holo');

    const sidebar = pDoc.querySelector('[data-testid="stSidebar"]');
    const header = pDoc.querySelector('[data-testid="stHeader"]');
    const topBar = findInnermostBlock(pDoc, 'span.crown-topbar-anchor');
    const bottomBar = findInnermostBlock(pDoc, 'span.crown-bottom-anchor');
    const modePanel = findInnermostBlock(pDoc, 'span.crown-mode-dropdown-anchor');
    const divider = pDoc.querySelector('.crown-topbar-divider');

    animateOut(sidebar, '-115%', '0', 480, 0);
    animateOut(header, '0', '-120%', 420, 0);
    animateOut(topBar, '0', '-140%', 440, 0);
    animateOut(bottomBar, '0', '150%', 480, 0);
    animateOut(modePanel, '0', '-100vh', 440, 0);
    if (divider) animateOut(divider, '0', '-50px', 340, 0);

    const chatMsgs = pDoc.querySelectorAll('[data-testid="stChatMessage"]');
    chatMsgs.forEach(function(el, idx) {
      const isUser = !!el.querySelector('[data-testid="stChatMessageAvatarUser"]');
      const dir = isUser ? '115vw' : '-115vw';
      animateOut(el, dir, '0', 480, Math.min(idx * 35, 160));
    });

    const welcomeEl = pDoc.querySelector('.crown-welcome');
    if (welcomeEl) {
      animateOut(welcomeEl, '0', '-110px', 440, 0);
    }

    const btnNodes = pDoc.querySelectorAll('.stMainBlockContainer div.stButton, .stMainBlockContainer [data-testid="stButton"]');
    const seen = new Set();
    let sugIdx = 0;
    btnNodes.forEach(function(wrap) {
      if (seen.has(wrap)) return;
      seen.add(wrap);
      if (topBar && topBar.contains(wrap)) return;
      if (bottomBar && bottomBar.contains(wrap)) return;
      if (modePanel && modePanel.contains(wrap)) return;
      const dir = (sugIdx % 2 === 0) ? '-115vw' : '115vw';
      animateOut(wrap, dir, '0', 460, Math.min(sugIdx * 40, 160));
      sugIdx++;
    });

    let curtain = pDoc.getElementById('crown-holo-transition-curtain');
    if (!curtain) {
      curtain = pDoc.createElement('div');
      curtain.id = 'crown-holo-transition-curtain';
      pDoc.body.appendChild(curtain);
    }

    setTimeout(function() { curtain.classList.add('dark-on'); }, 200);

    setTimeout(function() {
      pWin.__crownStatusBypass = true;
      let targetBtn = (btn && btn.isConnected) ? btn : null;
      if (!targetBtn) {
        const allBtns = pDoc.querySelectorAll('button');
        for (let i = 0; i < allBtns.length; i++) {
          if (((allBtns[i].innerText || allBtns[i].textContent || '').trim()).includes('✦ Status')) {
            targetBtn = allBtns[i];
            break;
          }
        }
      }
      if (targetBtn) targetBtn.click();
    }, 760);

    setTimeout(function() {
      pWin.__crownTransitionRunning = false;
      pDoc.body.classList.remove('crown-entering-holo');
      const c = pDoc.getElementById('crown-holo-transition-curtain');
      if (c) {
        c.classList.add('fade-out');
        setTimeout(function() { if (c.parentNode) c.parentNode.removeChild(c); }, 650);
      }
    }, 4200);
  };

  pDoc.addEventListener('click', pWin.__crownStatusClickHandler, true);
})();
</script>
"""


# ==========================================
# 7. CLOUDFLARE AI ENGINE HELPERS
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
            data = res.json() if res.content else {}
            b64 = ((data.get("result") if isinstance(data, dict) else None) or {}).get("image")
            if b64:
                return base64.b64decode(str(b64)), None
    except Exception:
        pass

    sdxl_url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/stabilityai/stable-diffusion-xl-base-1.0"
    try:
        res2 = requests.post(sdxl_url, headers=headers, json={"prompt": str(prompt)}, timeout=60)
        res2.encoding = "utf-8"
        if res2.status_code == 200 and str(res2.headers.get("content-type", "")).lower().startswith("image/"):
            return res2.content, None
        return None, f"Cloudflare API ({res2.status_code}): {res2.text[:250]}"
    except Exception as exc:
        return None, f"Cloudflare Image Request Failed: {exc}"


def stream_cloudflare_response(
    token, account_id, chat_messages, uploaded_file, active_plan, use_search, deep_research, ui_lang
):
    pref_lang = "Vietnamese" if ui_lang == "Việt" else "English"
    sys_prompt = MODE_INSTRUCTIONS.get(active_plan, MODE_INSTRUCTIONS["Standard"]).format(pref_lang=pref_lang)
    if deep_research:
        if active_plan == "Imperial":
            sys_prompt += (
                "\n\n[IMPERIAL DEEP RESEARCH ENABLED]: Produce an exhaustive, multi-perspective "
                "strategic research dossier with clear sections, comparative analysis, and risk assessment."
            )
        else:
            sys_prompt += (
                "\n\n[DEEP RESEARCH MODE ENABLED]: Provide an exhaustive, multi-perspective "
                "research report with structured headings."
            )
    elif use_search:
        sys_prompt += "\n\n[FACTUAL SYNTHESIS]: Prioritize accurate, structured, up-to-date reasoning."

    window_size = PLAN_LIMITS.get(active_plan, PLAN_LIMITS["Standard"])["history_window"]
    model_name = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    api_messages = [{"role": "system", "content": str(sys_prompt)}]
    recent_messages = chat_messages[-window_size:]

    for idx, msg in enumerate(recent_messages):
        role = "user" if msg.get("role") == "user" else "assistant"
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
            choices = obj.get("choices") or []
            if choices and isinstance(choices[0], dict):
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
            notice = UI_TEXT.get(ui_lang, UI_TEXT["English"])["length_notice"]
            yield full_text + notice


def generate_chat_title(token: str, account_id: str, messages: list, ui_lang: str) -> str:
    snippet_lines = []
    for m in messages[-4:]:
        role_tag = "User" if m.get("role") == "user" else "Assistant"
        raw_content = str(m.get("content", ""))
        for marker in ("\n\n*Tệp đính kèm:", "\n\n*Attached file:"):
            raw_content = raw_content.split(marker)[0]
        snippet_lines.append(f"{role_tag}: {raw_content.strip()[:300]}")
    conversation_text = "\n".join(snippet_lines)

    lang_hint = "Vietnamese" if ui_lang == "Việt" else "English"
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
            data = resp.json() if resp.content else {}
            if not isinstance(data, dict):
                return ""
            choices = data.get("choices") or []
            first_choice = (choices[0] if choices else None) or {}
            msg_obj = first_choice.get("message") if isinstance(first_choice, dict) else None
            raw_title = (
                (msg_obj or {}).get("content")
                or (data.get("result") or {}).get("response")
                or ""
            )
            title = " ".join(str(raw_title).strip().strip('"').strip("'").rstrip(".").split())
            if title:
                return title[:36] + ("..." if len(title) > 36 else "")
    except Exception:
        pass
    return ""


# ==========================================
# 8. SUBSCRIPTION PANEL HELPER
# ==========================================
def render_subscription_panel():
    with safe_container(key="crown_mode_panel_wrap"):
        render_html('<span class="crown-mode-dropdown-anchor"></span>')
        with safe_container(key="crown_panel_header_row"):
            h1, h2 = safe_columns([8.5, 1.5], vertical_alignment="center")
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

        cr, ci = safe_columns(2, gap="medium")
        with cr:
            render_html(
                f'<div class="sub-card"><div class="sub-title">Crown Royal</div>'
                f'<div class="sub-price">{T["royal_price"]} '
                f'<span style="font-size:0.84rem;font-weight:400;color:#444;">{T["per_month"]}</span></div>'
                f'<div class="sub-desc"><strong>{T["royal_sub"]}</strong><br><br>{T["royal_bullets"]}</div></div>'
            )
            royal_label = T["royal_active_btn"] if st.session_state.active_plan == "Royal" else T["royal_btn"]
            royal_type = "primary" if st.session_state.active_plan == "Royal" else "secondary"
            if st.button(royal_label, key="select_royal_mode_btn", use_container_width=True, type=royal_type):
                st.session_state.selected_checkout_plan = "Royal"
                st.rerun()
        with ci:
            render_html(
                f'<div class="sub-card-imperial"><div class="sub-title">Crown Imperial '
                f'<span class="imperial-tag">{T["imperial_badge"]}</span></div>'
                f'<div class="sub-price">{T["imperial_price"]} '
                f'<span style="font-size:0.84rem;font-weight:400;color:#444;">{T["per_month"]}</span></div>'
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
                cn, cp = safe_columns(2)
                cn.text_input(T["tx_name_label"], placeholder=T["tx_name_ph"], key="inline_sub_name")
                pm = cp.selectbox(T["tx_pay_label"], T["tx_pay_opts"], key="inline_sub_pay_method")
                bc, bx = safe_columns([7, 3])
                if bc.button(
                    f"{T['tx_confirm']} ({tp})",
                    key="confirm_inline_tx_btn",
                    type="primary",
                    use_container_width=True,
                ):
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
                st.session_state.deep_research = False
                st.session_state.selected_checkout_plan = None
                st.rerun()


# ==========================================
# 9. READ API CONFIG & ROUTE VIEW
# ==========================================
cf_token = _read_config_value("CLOUDFLARE_API_TOKEN")
cf_account_id = _read_config_value("CLOUDFLARE_ACCOUNT_ID")
current_chat = st.session_state.chats[st.session_state.current_chat_id]

if is_hologram_view:
    real_plan = st.session_state.active_plan
    view_plan = st.session_state.holo_preview_tier or real_plan
    if view_plan not in PLAN_LIMITS:
        view_plan = real_plan

    # Compact Single-Row Floating Tier Bar
    with safe_container(key="crown_holo_hud_wrap"):
        render_html('<span class="crown-holo-hud-bar"></span>')
        hb_back, hb_s, hb_r, hb_i = safe_columns([1.05, 1.05, 0.95, 1.05], vertical_alignment="center")
        if hb_back.button(T["back_chat_top"], key="holo_exit_chat_btn", use_container_width=True, type="primary"):
            st.session_state.active_view = "chat"
            st.session_state.holo_preview_tier = None
            st.session_state.show_mode_panel = False
            st.rerun()

        for col, tier_name in zip((hb_s, hb_r, hb_i), ("Standard", "Royal", "Imperial")):
            badge = " ★" if tier_name == real_plan else ""
            b_type = "primary" if tier_name == view_plan else "secondary"
            if col.button(f"{tier_name}{badge}", key=f"holo_pick_{tier_name}", use_container_width=True, type=b_type):
                st.session_state.holo_preview_tier = tier_name
                st.rerun()

    if st.session_state.show_mode_panel:
        render_subscription_panel()

    # Centered Full-Viewport 3D Atomic Hologram Stage
    holo_html = build_hologram_3d_html(view_plan, real_plan, T, bool(cf_token and cf_account_id))
    components.html(holo_html, height=800, scrolling=False)

    # Hidden Action Bridge Buttons (Placed after Hologram & individually hidden)
    if st.button("__HOLO_ACT_IMG__", key="holo_act_img_btn"):
        st.session_state.create_image_mode = not st.session_state.create_image_mode
        st.rerun()
    if st.button("__HOLO_ACT_DR__", key="holo_act_dr_btn"):
        if PLAN_LIMITS[real_plan]["deep_research"]:
            st.session_state.deep_research = not st.session_state.deep_research
        else:
            st.session_state.deep_research = False
            st.session_state.show_mode_panel = True
        st.rerun()
    if st.button("__HOLO_ACT_SEARCH__", key="holo_act_search_btn"):
        st.session_state.use_search = not st.session_state.use_search
        st.rerun()
    if st.button("__HOLO_ACT_UPGRADE__", key="holo_act_upgrade_btn"):
        st.session_state.show_mode_panel = not st.session_state.show_mode_panel
        st.rerun()
    if st.button("__HOLO_ACT_LANG__", key="holo_act_lang_btn"):
        st.session_state.ui_language = "Việt" if st.session_state.ui_language == "English" else "English"
        st.rerun()
    if st.button("__HOLO_ACT_NEWCHAT__", key="holo_act_newchat_btn"):
        nid = str(uuid.uuid4())
        st.session_state.chats[nid] = {"title": "New Chat", "messages": []}
        st.session_state.current_chat_id = nid
        st.session_state.active_view = "chat"
        st.session_state.holo_preview_tier = None
        st.session_state.show_mode_panel = False
        st.rerun()
else:
    # ==========================================
    # 10. CHAT MODE (MOBILE-OPTIMIZED)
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
            c_col, d_col = safe_columns([5.3, 1], vertical_alignment="center")
            with c_col:
                btn_type = "primary" if cid == st.session_state.current_chat_id else "secondary"
                if st.button(
                    st.session_state.chats[cid]["title"],
                    key=f"hist_{cid}",
                    use_container_width=True,
                    type=btn_type,
                ):
                    st.session_state.current_chat_id = cid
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

    with safe_container(key="crown_chat_topbar"):
        render_html('<span class="crown-topbar-anchor"></span>')
        c1, c2, c_spacer, c4 = safe_columns([1.6, 2.7, 3.8, 1.9], vertical_alignment="center")
        with c1:
            render_html(
                f'<div style="display:flex;align-items:center;gap:7px;white-space:nowrap;">{crown_img_tag(22)}'
                f'<span style="font-weight:700;font-size:1.02rem;color:#111;">Crown</span></div>'
            )
        with c2:
            arrow = "▴" if st.session_state.show_mode_panel else "▾"
            if st.button(f"Mode: {st.session_state.active_plan} {arrow}", key="toggle_mode_panel_btn", use_container_width=True):
                st.session_state.show_mode_panel = not st.session_state.show_mode_panel
                if not st.session_state.show_mode_panel:
                    st.session_state.selected_checkout_plan = None
                st.rerun()
        with c4:
            if st.button(T["status_btn"], key="toggle_hologram_status_btn", use_container_width=True):
                st.session_state.active_view = "hologram"
                st.session_state.holo_preview_tier = st.session_state.active_plan
                st.session_state.show_mode_panel = False
                st.rerun()
    render_html('<div class="crown-topbar-divider"></div>')

    if st.session_state.show_mode_panel:
        render_subscription_panel()

    if not cf_token or not cf_account_id:
        st.warning(T["secrets_warn"])

    chat_container = st.container()
    with chat_container:
        if not current_chat["messages"]:
            slot_cls = "crown-welcome-slot crown-welcome-slot-delayed" if just_played_splash else "crown-welcome-slot"
            render_html(
                f'<div class="crown-welcome"><div class="{slot_cls}" id="crown-welcome-slot">{crown_img_tag(74)}</div>'
                f'<div class="crown-welcome-sub">{T["welcome_sub"]}</div></div>'
            )
            cols = safe_columns(2)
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
                        safe_st_image(msg["image_bytes"])

    with safe_container(key="crown_chat_bottom"):
        render_html('<span class="crown-bottom-anchor"></span>')
        qf = st.session_state.get(f"uploader_{st.session_state.uploader_key}")
        if qf is not None:
            cf1, cf2 = safe_columns([6, 1.5], vertical_alignment="center")
            cf1.markdown(
                f'<div class="attach-badge">{T["attach_badge"]} <strong>{qf.name}</strong></div>',
                unsafe_allow_html=True,
            )
            if cf2.button(T["remove_file"], key="remove_file_btn", use_container_width=True):
                st.session_state.uploader_key += 1
                st.rerun()

        with safe_container(key="crown_composer_row"):
            render_html('<span class="crown-composer-row-anchor"></span>')
            cd, cc, cl = safe_columns([0.85, 9.45, 1.7], vertical_alignment="center")
            with cd:
                tools_ctx = st.popover("...", help=T["tools_help"]) if hasattr(st, "popover") else st.expander("...")
                with tools_ctx:
                    st.markdown("**Upload Files**")
                    uf = st.file_uploader(
                        "Upload",
                        type=["png", "jpg", "jpeg", "webp", "txt", "py", "csv", "md", "json"],
                        key=f"uploader_{st.session_state.uploader_key}",
                        label_visibility="collapsed",
                    )
                    if uf is not None and uf.type and uf.type.startswith("image/"):
                        safe_st_image(uf)
                    st.divider()
                    st.toggle("Create Image", key="create_image_mode")
                    dr_label = "Deep Research (Royal+)" if st.session_state.active_plan == "Standard" else "Deep Research"
                    st.toggle(dr_label, key="deep_research")
                    st.toggle("Google Search", key="use_search")
            typed_prompt = cc.chat_input(T["chat_placeholder"])
            cl.selectbox("Language", options=["English", "Việt"], key="ui_language", label_visibility="collapsed")

    components.html(STATUS_TRANSITION_SCRIPT, height=0)

    # ==========================================
    # 11. MESSAGE EXECUTION & QUOTA ENFORCEMENT
    # ==========================================
    prompt = st.session_state.pending_prompt or typed_prompt
    st.session_state.pending_prompt = None
    if prompt:
        active_plan = st.session_state.active_plan
        limits = PLAN_LIMITS[active_plan]

        if not cf_token or not cf_account_id:
            chat_container.error(T["secrets_err"])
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
                                safe_st_image(img_out)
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
# 12. SPLASH INTRO CHOREOGRAPHY
# ==========================================
if just_played_splash and not is_hologram_view:
    splash_script = r"""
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
          if (attempts < 50) { attempts++; requestAnimationFrame(runSplash); }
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

        setTimeout(() => finishCleanup(doc, anchor, bg, slot), 3600);

        try {
          iconWrap.animate(
            [{ opacity: 0, transform: 'scale(0.76)' }, { opacity: 1, transform: 'scale(1)' }],
            { duration: 340, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' }
          );
          if (glint) {
            glint.animate(
              [
                { transform: 'translate3d(-70px, 0, 0) skewX(-24deg)', opacity: 0, offset: 0 },
                { opacity: 1, offset: 0.16 },
                { opacity: 1, offset: 0.84 },
                { transform: 'translate3d(210px, 0, 0) skewX(-24deg)', opacity: 0, offset: 1 }
              ],
              { delay: 480, duration: 560, easing: 'cubic-bezier(0.25, 0.9, 0.3, 1)', fill: 'forwards' }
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
              { delay: 940, duration: 720, fill: 'forwards' }
            );
          }
          const wordAnim = word.animate(
            [
              { transform: 'translate3d(0, -115%, 0)', opacity: 0, offset: 0 },
              { transform: 'translate3d(0, 0%, 0)', opacity: 1, offset: 0.28 },
              { transform: 'translate3d(0, 0%, 0)', opacity: 1, offset: 0.76 },
              { transform: 'translate3d(0, -115%, 0)', opacity: 0, offset: 1 }
            ],
            { delay: 260, duration: 1800, fill: 'forwards' }
          );
          wordAnim.onfinish = () => {
            iconWrap.style.background = 'transparent';
            const aRect = anchor.getBoundingClientRect();
            const sRect = slot.getBoundingClientRect();
            const dx = (sRect.left + sRect.width / 2) - (aRect.left + aRect.width / 2);
            const dy = (sRect.top + sRect.height / 2) - (aRect.top + aRect.height / 2);

            bg.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 480, fill: 'forwards' });
            const flyAnim = anchor.animate(
              [{ transform: 'translate3d(0px, 0px, 0px)' }, { transform: 'translate3d(' + dx + 'px, ' + dy + 'px, 0px)' }],
              { duration: 640, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' }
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
