import os, json, uuid, base64, tempfile, textwrap
from datetime import date
from functools import lru_cache
import requests
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageDraw

# ==========================================
# 1. CROWN ICON & AVATAR ASSETS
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
    '<defs>'
    '<radialGradient id="crownWhiteGoldGlow" cx="50%" cy="50%" r="50%">'
    '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="1"/>'
    '<stop offset="42%" stop-color="#FFFDF2" stop-opacity="0.96"/>'
    '<stop offset="76%" stop-color="#F6D975" stop-opacity="0.78"/>'
    '<stop offset="100%" stop-color="#D4A72C" stop-opacity="0"/>'
    '</radialGradient>'
    '</defs>'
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

    body = [(22, 72), (10, 35), (33, 53), (36, 22), (53, 49), (60, 15), (67, 49), (84, 22), (87, 53), (110, 35), (98, 72), (60, 65)]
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
    c_path = os.path.join(tmp_dir, "crown_assistant_avatar_v5.png")
    u_path = os.path.join(tmp_dir, "crown_user_avatar_v5.png")
    if not os.path.exists(c_path) or not os.path.exists(u_path):
        c_img, u_img = _build_avatar_images()
        c_img.save(c_path, format="PNG")
        u_img.save(u_path, format="PNG")
    return c_path, u_path

CROWN_ICON_PATH, USER_ICON_PATH = get_avatar_paths()

# ==========================================
# 2. PLAN QUOTAS & BILINGUAL DICTIONARY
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
        "attach_badge": "Tệp đính kèm:", "remove_file": "Gỡ tệp",
        "del_help": "Xóa lịch sử này", "tools_help": "Công cụ Crown",
        "status_btn": "✦ Status", "back_chat_top": "← Chat",
        "back_chat_btn": "← Quay lại khung Chat",
        "open_upgrade_btn": "Nâng cấp / Đổi gói Crown",
        "mode_panel_title": "Chọn gói Subscription & Cấp độ trí tuệ Crown",
        "close_panel": "Đóng", "standard_btn": "Quay về Standard (Miễn phí)",
        "per_month": "/ tháng",
        "royal_price": "199.000₫",
        "royal_sub": "Nâng cấp toàn diện & mở khóa đầy đủ công cụ",
        "royal_bullets": "• <strong>1.000 tin nhắn</strong> & <strong>100 hình ảnh AI</strong> / tháng<br>• Mở khóa <strong>Deep Research</strong> & phân tích đa chiều sắc bén<br>• Mở rộng bộ nhớ ngữ cảnh 24 lượt hội thoại liên tục<br>• Ưu tiên tốc độ phản hồi trên hạ tầng Cloudflare AI",
        "royal_btn": "Chọn Royal & Thanh toán", "royal_active_btn": "Đang dùng Royal (Gia hạn / Đổi)",
        "imperial_badge": "CAO CẤP NHẤT",
        "imperial_price": "399.000₫",
        "imperial_sub": "Trí tuệ cấp điều hành & không giới hạn tin nhắn",
        "imperial_bullets": "• <strong>Không giới hạn tin nhắn</strong> & <strong>300 hình ảnh AI</strong> / tháng<br>• Chế độ <strong>Imperial Executive</strong>: lập lộ trình, ma trận rủi ro & phản biện sâu<br>• Ưu tiên cao nhất <strong>Deep Research</strong> + nhớ mạch dài 32 lượt<br>• Quyền trải nghiệm sớm tính năng mới & hỗ trợ ưu tiên",
        "imperial_btn": "Nâng cấp Imperial", "imperial_active_btn": "Đang dùng Imperial (Gia hạn)",
        "tx_title": "Thanh toán kích hoạt gói", "tx_name_label": "Tên hiển thị / Tài khoản",
        "tx_name_ph": "Ví dụ: Nguyễn Văn A", "tx_pay_label": "Phương thức thanh toán",
        "tx_pay_opts": ["Chuyển khoản QR Ngân hàng", "Thẻ Visa / Mastercard", "Ví điện tử (MoMo / ZaloPay)"],
        "tx_confirm": "Xác nhận thanh toán & Kích hoạt", "tx_cancel": "Hủy",
        "tx_success": "Giao dịch thành công ({code}) — Đã kích hoạt gói **Crown {plan}** qua {method}.",
        "status_img": "*Crown đang tạo hình ảnh trên Cloudflare AI...*",
        "status_research": "*Crown đang nghiên cứu chuyên sâu (Deep Research)...*",
        "status_reply": "*Crown đang phản hồi...*", "img_done": "Đã tạo hình ảnh theo yêu cầu:",
        "length_notice": '\n\n*(Đã đạt giới hạn độ dài tối đa của lượt trả lời — gõ "tiếp tục" để xem phần còn lại)*',
        "quota_msg_reached": "Bạn đã dùng hết **15/15 tin nhắn miễn phí** hôm nay của gói **Standard**. Hãy nâng cấp lên **Crown Royal** hoặc **Crown Imperial** ở thanh phía trên để tiếp tục trò chuyện.",
        "quota_img_reached": "Bạn đã dùng hết hạn mức tạo hình ảnh của gói **{plan}** ({used}/{limit} ảnh). Nâng cấp gói cao hơn để tiếp tục tạo ảnh.",
        "research_locked": "Tính năng **Deep Research** dành riêng cho gói **Crown Royal** và **Crown Imperial**. Hãy tắt Deep Research trong menu `...` hoặc nâng cấp gói ở thanh phía trên.",
        "holo_eyebrow": "HOLOGRAM TRẠNG THÁI HỆ THỐNG",
        "holo_engine_ok": "CLOUDFLARE AI · TRỰC TUYẾN",
        "holo_engine_warn": "CHƯA GẮN API SECRETS",
        "holo_tier_desc": {
            "Standard": "Phiên bản tiêu chuẩn — Hologram ngọc trai vàng kim với đầy đủ lõi trò chuyện & tạo ảnh cơ bản.",
            "Royal": "Phiên bản nâng cấp toàn diện — Hologram cực quang hoàng gia mở khóa Deep Research & ngữ cảnh mở rộng.",
            "Imperial": "Phiên bản đỉnh cao không giới hạn — Hologram vàng ròng ngũ sắc cùng trí tuệ điều hành chiến lược.",
        },
        "holo_msg_label": "Hạn mức tin nhắn",
        "holo_img_label": "Hạn mức tạo ảnh AI",
        "holo_ctx_label": "Bộ nhớ ngữ cảnh",
        "holo_ctx_unit": "lượt liên tục",
        "holo_unlimited": "Không giới hạn",
        "holo_features_title": "Trạng thái mô-đun & tính năng Crown",
        "st_on": "ĐANG BẬT", "st_ready": "SẴN SÀNG", "st_locked": "CẦN ROYAL+",
        "holo_f_core": ("Lõi hội thoại Llama 3.3 70B", "Phản hồi streaming 4.096 tokens chống ngắt câu"),
        "holo_f_title": ("Tự tổng quan đặt tên chat", "Llama 3.1 8B tóm tắt chủ đề hội thoại tự động"),
        "holo_f_img": ("Tạo ảnh AI (Flux / SDXL)", "Tạo hình ảnh độ phân giải cao trực tiếp trong chat"),
        "holo_f_search": ("Tổng hợp tri thức & Google Search", "Định hướng lập luận cập nhật và có cấu trúc"),
        "holo_f_research": ("Deep Research chuyên sâu", "Phân tích đa tầng, báo cáo có tiêu đề & phản biện"),
        "holo_f_vision": ("Đọc tệp đính kèm & Thị giác AI", "Phân tích ảnh (Llama 3.2 Vision) cùng file mã/dữ liệu"),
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
        "attach_badge": "Attached file:", "remove_file": "Remove",
        "del_help": "Delete chat", "tools_help": "Crown Tools",
        "status_btn": "✦ Status", "back_chat_top": "← Chat",
        "back_chat_btn": "← Return to Chat",
        "open_upgrade_btn": "Upgrade / Change Crown Plan",
        "mode_panel_title": "Select Subscription Plan & Crown Intelligence Tier",
        "close_panel": "Close", "standard_btn": "Switch to Standard (Free)",
        "per_month": "/ month",
        "royal_price": "$8.99",
        "royal_sub": "Full-featured upgrade with all tools unlocked",
        "royal_bullets": "• <strong>1,000 messages</strong> & <strong>100 AI images</strong> / month<br>• Unlocks <strong>Deep Research</strong> & multi-angle synthesis<br>• Extended 24-turn conversation context window<br>• Priority response speed on Cloudflare AI",
        "royal_btn": "Select Royal & Checkout", "royal_active_btn": "Active: Royal (Renew / Manage)",
        "imperial_badge": "FLAGSHIP TIER",
        "imperial_price": "$17.99",
        "imperial_sub": "Executive-grade reasoning & unlimited messaging",
        "imperial_bullets": "• <strong>Unlimited messages</strong> & <strong>300 AI images</strong> / month<br>• <strong>Imperial Executive AI</strong>: strategic blueprints, risk matrices & deep critique<br>• Top-priority <strong>Deep Research</strong> + 32-turn deep memory<br>• Early access to new capabilities & priority support",
        "imperial_btn": "Upgrade to Imperial", "imperial_active_btn": "Active: Imperial (Renew)",
        "tx_title": "Subscription Checkout", "tx_name_label": "Display Name / Account",
        "tx_name_ph": "e.g. Alex Morgan", "tx_pay_label": "Payment Method",
        "tx_pay_opts": ["Bank QR Transfer", "Visa / Mastercard", "E-Wallet (MoMo / PayPal)"],
        "tx_confirm": "Confirm Payment & Activate", "tx_cancel": "Cancel",
        "tx_success": "Transaction successful ({code}) — Activated **Crown {plan}** via {method}.",
        "status_img": "*Crown is generating your image on Cloudflare AI...*",
        "status_research": "*Crown is conducting Deep Research...*",
        "status_reply": "*Crown is thinking...*", "img_done": "Generated image for:",
        "length_notice": '\n\n*(Reached maximum response length — type "continue" to see the rest)*',
        "quota_msg_reached": "You have reached today's **15/15 free messages** on **Crown Standard**. Upgrade to **Crown Royal** or **Crown Imperial** above to keep chatting.",
        "quota_img_reached": "You have reached your AI image limit on **Crown {plan}** ({used}/{limit} images). Upgrade your plan to generate more.",
        "research_locked": "**Deep Research** is exclusive to **Crown Royal** and **Crown Imperial**. Toggle off Deep Research in the `...` menu or upgrade your plan above.",
        "holo_eyebrow": "HOLOGRAPHIC STATUS CONSOLE",
        "holo_engine_ok": "CLOUDFLARE AI · ONLINE",
        "holo_engine_warn": "API SECRETS MISSING",
        "holo_tier_desc": {
            "Standard": "Standard Edition — Pearl-gold prismatic hologram with core chat and image synthesis.",
            "Royal": "Full-Featured Upgrade — Royal aurora hologram with Deep Research and expanded context.",
            "Imperial": "Flagship Unlimited Tier — Sovereign obsidian-gold hologram with executive strategic reasoning.",
        },
        "holo_msg_label": "Message Quota",
        "holo_img_label": "AI Image Quota",
        "holo_ctx_label": "Context Window",
        "holo_ctx_unit": "turns retained",
        "holo_unlimited": "Unlimited",
        "holo_features_title": "Crown Modules & Feature Telemetry",
        "st_on": "ACTIVE", "st_ready": "READY", "st_locked": "ROYAL+",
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
# 3. PAGE CONFIG & STATIC METALLIC GOLD + HOLOGRAM CSS
# ==========================================
st.set_page_config(page_title="Crown", page_icon=CROWN_ICON_PATH, layout="wide", initial_sidebar_state="expanded")

just_played_splash = not st.session_state.get("splash_played", False)
if just_played_splash:
    st.session_state.splash_played = True

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&subset=vietnamese&display=swap');
:root { color-scheme: light !important; }
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background-color:#FFFFFF !important; color:#111111 !important; font-family:'Inter',system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif !important; }
[data-testid="stHeader"] { background-color:rgba(255,255,255,0.92) !important; border-bottom:1px solid #F1E9D2 !important; }
.stMainBlockContainer { max-width:860px !important; margin:0 auto !important; padding-top:1.4rem !important; padding-bottom:1rem !important; min-height:94vh; display:flex; flex-direction:column; }
[data-testid="stSidebar"] { background-color:#FCFBF7 !important; border-right:1px solid #EFE5C8 !important; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label, [data-testid="stSidebar"] button { color:#111111 !important; line-height:1.4 !important; }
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
[data-testid="stSidebar"] div.stButton:first-of-type > button::before { content:""; display:inline-block; width:30px; height:20px; background-image:url("__NEW_CHAT_ICON_URI__"); background-size:contain; background-repeat:no-repeat; background-position:center; flex-shrink:0; }
[data-testid="stSidebar"] div.stButton:first-of-type > button:hover {
  background:linear-gradient(135deg, #F4DC8B 0%, #DFB336 55%, #CC9D22 100%) !important;
  border-color:#8F680B !important;
}
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button { background-color:transparent !important; border:1px solid transparent !important; border-radius:10px !important; color:#1A1A1A !important; text-align:left !important; justify-content:flex-start !important; padding:0.45rem 0.75rem !important; font-size:0.88rem !important; font-weight:400 !important; }
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button:hover { background-color:#F5E5B2 !important; }
[data-testid="stSidebar"] div.stButton:not(:first-of-type) > button[kind="primary"] {
  background:linear-gradient(135deg, #EED278 0%, #D4A72C 100%) !important;
  border-color:#B58917 !important;
  color:#111111 !important;
  font-weight:600 !important;
}
.crown-topbar-divider { border-bottom:1px solid #F2EAD3; margin:0.45rem 0 0.75rem 0; }
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor) div.stButton > button {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C2941D 100%) !important;
  border:1px solid #A87D12 !important;
  border-radius:999px !important;
  color:#111111 !important;
  font-size:0.82rem !important;
  font-weight:700 !important;
  padding:0.25rem 0.85rem !important;
  min-height:34px !important;
  height:auto !important;
  line-height:1.35 !important;
  box-shadow:0 2px 6px rgba(212,167,44,0.24) !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor) div.stButton > button:hover {
  background:linear-gradient(135deg, #F5DD8E 0%, #E0B437 60%, #CE9F24 100%) !important;
  border-color:#8F680B !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-topbar-anchor) div[data-testid="column"]:last-of-type div.stButton > button {
  background:linear-gradient(125deg, #FFF5C8 0%, #E7C254 36%, #9EE9FF 72%, #E5C1FF 100%) !important;
  background-size:220% 220% !important;
  animation:holoBtnFlow 4.5s ease infinite !important;
  border:1px solid #B58917 !important;
  color:#111111 !important;
  box-shadow:0 2px 12px rgba(158,233,255,0.42), 0 0 8px rgba(212,167,44,0.32) !important;
}
@keyframes holoBtnFlow {
  0% { background-position:0% 50%; }
  50% { background-position:100% 50%; }
  100% { background-position:0% 50%; }
}
div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor) { background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:16px !important; padding:1.1rem 1.25rem 1.2rem 1.25rem !important; margin-bottom:1rem !important; box-shadow:0 10px 28px rgba(212,167,44,0.16) !important; }
div[data-testid="stVerticalBlock"]:has(span.crown-tx-anchor) { background-color:#FCF9F0 !important; border:1.5px solid #D4A72C !important; border-radius:14px !important; padding:1rem 1.15rem !important; margin-top:0.75rem !important; }
.crown-welcome { text-align:center; padding:2.8rem 1rem 1.6rem 1rem; }
.crown-welcome-slot { width:74px; height:74px; margin:0 auto 0.85rem auto; display:flex; justify-content:center; align-items:center; }
@keyframes crownSlotFallbackReveal { to { opacity: 1; } }
.crown-welcome-slot-delayed { opacity:0; animation:crownSlotFallbackReveal 0.12s linear 3.85s forwards; }
.crown-welcome-sub { font-size:1rem; color:#4A4A4A; margin-bottom:1.4rem; line-height:1.5; }
.crown-splash-bg { position:fixed; inset:0; background:#FFFFFF !important; color-scheme:light !important; z-index:9999998; pointer-events:none; will-change:opacity; }
.crown-splash-anchor { position:fixed; left:50vw; top:50vh; width:74px; height:74px; margin-left:-37px; margin-top:-37px; z-index:9999999; pointer-events:none; will-change:transform; }
.crown-splash-icon { position:relative; z-index:2; width:74px; height:74px; background:#FFFFFF; display:flex; align-items:center; justify-content:center; will-change:transform,opacity; }
.crown-splash-glint-mask {
  position:absolute; inset:0; pointer-events:none; overflow:hidden;
  -webkit-mask-image:url("__CROWN_ICON_URI__");
  mask-image:url("__CROWN_ICON_URI__");
  -webkit-mask-size:contain;
  mask-size:contain;
  -webkit-mask-repeat:no-repeat;
  mask-repeat:no-repeat;
  -webkit-mask-position:center;
  mask-position:center;
}
.crown-splash-glint-beam {
  position:absolute; top:-20%; left:-65%; width:58%; height:140%;
  background:linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.48) 28%, rgba(255,255,255,1) 50%, rgba(255,255,255,0.48) 72%, rgba(255,255,255,0) 100%);
  transform:translate3d(-70px,0,0) skewX(-24deg);
  will-change:transform,opacity;
}
.crown-splash-star {
  position:absolute; top:-9px; right:-9px; width:34px; height:34px; z-index:4; pointer-events:none;
  opacity:0; transform:scale(0) rotate(-18deg);
  filter:drop-shadow(0 0 6px rgba(255,255,255,0.95)) drop-shadow(0 0 11px rgba(212,167,44,0.85));
  will-change:transform,opacity;
}
.crown-splash-word-clip {
  position:absolute; left:50%; top:76px; transform:translateX(-50%);
  padding:2px 14px 6px 14px; display:flex; justify-content:center; align-items:flex-start;
  overflow:hidden; pointer-events:none; z-index:1;
}
.crown-splash-word {
  font-family:'Inter',system-ui,-apple-system,sans-serif;
  font-size:2.45rem; font-weight:700; letter-spacing:-0.6px;
  color:#111111 !important; white-space:nowrap;
  opacity:0; transform:translate3d(0,-115%,0);
  will-change:transform,opacity;
}
.stMainBlockContainer div.stButton > button {
  background:linear-gradient(135deg, #F4DF95 0%, #E4BE53 60%, #D4A72C 100%) !important;
  color:#111111 !important;
  border:1px solid #B88B18 !important;
  border-radius:12px !important;
  font-weight:600 !important;
  line-height:1.45 !important;
  box-shadow:0 2px 6px rgba(212,167,44,0.18) !important;
}
.stMainBlockContainer div.stButton > button:hover {
  background:linear-gradient(135deg, #F8E8AE 0%, #EBC864 60%, #DCB135 100%) !important;
  border-color:#9A720E !important;
  box-shadow:0 4px 12px rgba(212,167,44,0.32) !important;
}
.stMainBlockContainer div.stButton > button[kind="primary"] {
  background:linear-gradient(135deg, #E8C558 0%, #D4A72C 55%, #BE8F17 100%) !important;
  border:1px solid #9E740D !important;
  color:#111111 !important;
  font-weight:700 !important;
  box-shadow:0 3px 10px rgba(212,167,44,0.34) !important;
}
.stMainBlockContainer div.stButton > button[kind="primary"]:hover {
  background:linear-gradient(135deg, #F1D372 0%, #DFB336 55%, #CA9A20 100%) !important;
  border-color:#845F08 !important;
}
[data-testid="stChatMessage"] { background-color:#FFFFFF !important; color:#111111 !important; border:none !important; padding:0.85rem 0.25rem !important; line-height:1.6 !important; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li, [data-testid="stChatMessage"] span, [data-testid="stChatMessage"] h1, [data-testid="stChatMessage"] h2, [data-testid="stChatMessage"] h3 { color:#111111 !important; line-height:1.6 !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background-color:#FCF9F0 !important; border:1px solid #EFE4C4 !important; border-radius:16px !important; padding:0.85rem 1.15rem !important; margin:0.45rem 0 !important; }
[data-testid="stChatMessageAvatarAssistant"] img, [data-testid="stChatMessageAvatarUser"] img { object-fit:contain !important; border-radius:50% !important; }
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor) { position:sticky !important; bottom:0 !important; background-color:#FFFFFF !important; border-top:1px solid #F3ECD8 !important; padding:0.85rem 0 !important; margin-top:auto !important; z-index:99 !important; }
div[data-testid="stPopover"] > button {
  width:44px !important; height:44px !important; min-height:44px !important;
  border-radius:12px !important;
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C1921B 100%) !important;
  border:1px solid #A87D12 !important;
  color:#111111 !important;
  font-size:1.1rem !important; font-weight:700 !important; padding:0 !important;
  display:flex !important; align-items:center !important; justify-content:center !important;
  box-shadow:0 2px 6px rgba(212,167,44,0.24) !important;
}
div[data-testid="stPopover"] > button:hover {
  background:linear-gradient(135deg, #F5DD8E 0%, #E0B437 60%, #CE9F24 100%) !important;
  border-color:#8F680B !important;
}
div[data-testid="stPopover"] > button svg { display:none !important; }
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor) div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #C1921B 100%) !important;
  border:1px solid #A87D12 !important;
  border-radius:12px !important;
  min-height:46px !important; height:auto !important;
  padding-top:2px !important; padding-bottom:2px !important;
  color:#111111 !important; font-weight:700 !important; line-height:1.4 !important;
  box-shadow:0 2px 6px rgba(212,167,44,0.24) !important;
}
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor) div[data-testid="stSelectbox"] div[data-baseweb="select"] span,
div[data-testid="stVerticalBlock"]:has(span.crown-bottom-anchor) div[data-testid="stSelectbox"] svg { color:#111111 !important; fill:#111111 !important; line-height:1.4 !important; overflow:visible !important; }
[data-testid="stPopoverBody"] { background-color:#FFFFFF !important; border:1px solid #D4A72C !important; border-radius:14px !important; color:#111111 !important; box-shadow:0 8px 24px rgba(0,0,0,0.08) !important; }
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label, [data-testid="stPopoverBody"] span { color:#111111 !important; }
[data-testid="stChatInput"] { background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:14px !important; }
[data-testid="stChatInput"]:focus-within { border-color:#B58917 !important; box-shadow:0 0 0 2px rgba(212,167,44,0.22) !important; }
[data-testid="stChatInput"] textarea { color:#111111 !important; background-color:#FFFFFF !important; line-height:1.5 !important; }
[data-testid="stChatInputSubmitButton"] {
  background:linear-gradient(135deg, #EDD074 0%, #D4A72C 60%, #BE8F17 100%) !important;
  border:1px solid #A87D12 !important;
  color:#111111 !important;
  border-radius:10px !important;
}
[data-testid="stChatInputSubmitButton"] svg { fill:#111111 !important; color:#111111 !important; }
.sub-card { background-color:#FCF9F0; border:1.2px solid #E4CD88; border-radius:14px; padding:1rem 1.15rem; margin-bottom:0.65rem; min-height:225px; }
.sub-card-imperial { background:linear-gradient(155deg, #FFFDF6 0%, #F9E9B8 100%); border:2px solid #B58917; border-radius:14px; padding:1rem 1.15rem; margin-bottom:0.65rem; min-height:225px; box-shadow:0 6px 18px rgba(212,167,44,0.2); }
.imperial-tag { display:inline-block; font-size:0.68rem; font-weight:700; letter-spacing:0.6px; color:#111111; background:linear-gradient(135deg, #F3D574 0%, #D4A72C 100%); border:1px solid #9E740D; border-radius:999px; padding:2px 9px; margin-left:6px; vertical-align:middle; }
.sub-title { font-size:1.12rem; font-weight:700; color:#111111; margin-bottom:0.15rem; }
.sub-price { font-size:1.3rem; font-weight:700; color:#9A740E; margin-bottom:0.45rem; }
.sub-desc { font-size:0.87rem; color:#222222; line-height:1.55; }
.quota-strip { font-size:0.8rem; color:#4A4228; background:#FCF9F0; border:1px solid #EAD8A4; border-radius:10px; padding:6px 12px; margin-bottom:0.75rem; }
.attach-badge { display:inline-block; background:linear-gradient(135deg, #F5E2A1 0%, #E6C35A 100%); border:1px solid #C4961E; color:#111111; border-radius:8px; padding:4px 10px; font-size:0.82rem; font-weight:600; margin-bottom:6px; }
.holo-stage {
  position:relative; overflow:hidden; border-radius:22px; padding:1.6rem 1.5rem 1.5rem 1.5rem; margin:0.25rem 0 1.1rem 0;
  transition:transform 0.35s ease, box-shadow 0.35s ease;
}
.holo-stage:hover { transform:translateY(-2px); }
.holo-stage::before {
  content:""; position:absolute; inset:0; pointer-events:none; opacity:0.35;
  background-image:linear-gradient(rgba(212,167,44,0.16) 1px, transparent 1px), linear-gradient(90deg, rgba(212,167,44,0.16) 1px, transparent 1px);
  background-size:28px 28px;
}
.holo-stage::after {
  content:""; position:absolute; left:-20%; right:-20%; height:90px; top:-110px; pointer-events:none;
  background:linear-gradient(180deg, rgba(255,255,255,0) 0%, rgba(160,240,255,0.22) 45%, rgba(255,235,165,0.34) 52%, rgba(255,255,255,0) 100%);
  animation:holoScanSweep 4.6s linear infinite;
}
@keyframes holoScanSweep {
  0% { transform:translateY(0); opacity:0; }
  12% { opacity:1; }
  88% { opacity:1; }
  100% { transform:translateY(760px); opacity:0; }
}
.holo-tier-standard {
  background:linear-gradient(135deg, #FDFCF8 0%, #EEF7FF 45%, #FBF3DA 100%);
  border:1.8px solid #D4A72C;
  color:#141414;
  box-shadow:0 12px 34px rgba(130,198,255,0.22), 0 4px 18px rgba(212,167,44,0.16);
}
.holo-tier-royal {
  background:linear-gradient(135deg, #16182F 0%, #24214C 48%, #3B2C17 100%);
  border:1.8px solid #E4BE53;
  color:#F9F6EC;
  box-shadow:0 16px 40px rgba(45,40,110,0.34), 0 0 24px rgba(212,167,44,0.26);
}
.holo-tier-imperial {
  background:linear-gradient(140deg, #09090D 0%, #17141E 44%, #2B2108 100%);
  border:2px solid #F3D574;
  color:#FFFDF5;
  box-shadow:0 18px 46px rgba(10,10,16,0.48), 0 0 32px rgba(212,167,44,0.38);
}
.holo-top-row { position:relative; z-index:2; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:1.15rem; }
.holo-eyebrow { font-size:0.74rem; font-weight:700; letter-spacing:1.4px; text-transform:uppercase; opacity:0.86; }
.holo-engine-pill { font-size:0.72rem; font-weight:700; letter-spacing:0.7px; padding:4px 11px; border-radius:999px; border:1px solid rgba(212,167,44,0.65); background:rgba(212,167,44,0.16); }
.holo-hero { position:relative; z-index:2; text-align:center; padding:0.4rem 0 1.2rem 0; }
.holo-core-wrap { position:relative; width:136px; height:136px; margin:0 auto 0.9rem auto; display:flex; align-items:center; justify-content:center; }
.holo-ring-1 {
  position:absolute; inset:0; border-radius:50%;
  border:1.5px dashed rgba(212,167,44,0.75);
  box-shadow:0 0 18px rgba(120,230,255,0.32), inset 0 0 18px rgba(212,167,44,0.22);
  animation:holoSpinCW 14s linear infinite;
}
.holo-ring-2 {
  position:absolute; inset:13px; border-radius:50%;
  border:2px solid transparent;
  border-top-color:#7CE8FF; border-right-color:#F4D46E; border-bottom-color:#D79EFF;
  animation:holoSpinCCW 7.5s linear infinite;
}
@keyframes holoSpinCW { from { transform:rotate(0deg); } to { transform:rotate(360deg); } }
@keyframes holoSpinCCW { from { transform:rotate(360deg); } to { transform:rotate(0deg); } }
.holo-crown-float {
  position:relative; z-index:3;
  filter:drop-shadow(0 0 12px rgba(244,212,110,0.75)) drop-shadow(0 0 22px rgba(124,232,255,0.45));
  animation:holoFloat 3.4s ease-in-out infinite;
}
@keyframes holoFloat {
  0%, 100% { transform:translateY(0px) scale(1); }
  50% { transform:translateY(-6px) scale(1.04); }
}
.holo-tier-title {
  font-size:1.65rem; font-weight:700; letter-spacing:-0.4px; margin:0.15rem 0 0.35rem 0;
  background:linear-gradient(95deg, #D4A72C 0%, #6DD9FF 35%, #F6DC84 68%, #DF9DFF 100%);
  -webkit-background-clip:text; background-clip:text; color:transparent;
}
.holo-tier-standard .holo-tier-title {
  background:linear-gradient(95deg, #9C720A 0%, #0D7FA8 42%, #B8860B 76%, #7B3FC9 100%);
  -webkit-background-clip:text; background-clip:text; color:transparent;
}
.holo-tier-sub { font-size:0.9rem; max-width:600px; margin:0 auto; opacity:0.86; line-height:1.5; }
.holo-metrics-grid { position:relative; z-index:2; display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:12px; margin:1.1rem 0 1.25rem 0; }
.holo-metric-card { border-radius:14px; padding:0.9rem 1rem; backdrop-filter:blur(8px); }
.holo-tier-standard .holo-metric-card { background:rgba(255,255,255,0.78); border:1px solid rgba(212,167,44,0.42); }
.holo-tier-royal .holo-metric-card, .holo-tier-imperial .holo-metric-card { background:rgba(255,255,255,0.07); border:1px solid rgba(243,213,116,0.3); }
.holo-metric-label { font-size:0.75rem; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; opacity:0.78; margin-bottom:4px; }
.holo-metric-val { font-size:1.2rem; font-weight:700; margin-bottom:8px; }
.holo-bar-track { height:6px; border-radius:999px; background:rgba(150,150,150,0.24); overflow:hidden; }
.holo-bar-fill { height:100%; border-radius:999px; background:linear-gradient(90deg, #D4A72C 0%, #7AE8FF 55%, #F6DC84 100%); }
.holo-section-hd { position:relative; z-index:2; font-size:0.82rem; font-weight:700; text-transform:uppercase; letter-spacing:0.9px; opacity:0.84; margin:0.2rem 0 0.7rem 0; }
.holo-features-grid { position:relative; z-index:2; display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:10px; }
.holo-feat-item { border-radius:13px; padding:0.78rem 0.95rem; display:flex; justify-content:space-between; align-items:flex-start; gap:10px; }
.holo-tier-standard .holo-feat-item { background:rgba(255,255,255,0.72); border:1px solid rgba(212,167,44,0.34); }
.holo-tier-royal .holo-feat-item, .holo-tier-imperial .holo-feat-item { background:rgba(255,255,255,0.06); border:1px solid rgba(243,213,116,0.24); }
.holo-feat-name { font-size:0.88rem; font-weight:700; margin-bottom:2px; }
.holo-feat-desc { font-size:0.78rem; opacity:0.78; line-height:1.4; }
.holo-badge-on { flex-shrink:0; font-size:0.68rem; font-weight:700; padding:3px 9px; border-radius:999px; background:linear-gradient(135deg, #F3D574 0%, #D4A72C 100%); color:#111111; }
.holo-badge-ready { flex-shrink:0; font-size:0.68rem; font-weight:700; padding:3px 9px; border-radius:999px; background:rgba(124,232,255,0.22); border:1px solid rgba(124,232,255,0.6); }
.holo-badge-locked { flex-shrink:0; font-size:0.68rem; font-weight:700; padding:3px 9px; border-radius:999px; background:rgba(160,160,160,0.22); border:1px solid rgba(160,160,160,0.45); opacity:0.8; }
@media (max-width: 720px) {
  .holo-metrics-grid, .holo-features-grid { grid-template-columns:1fr; }
}
iframe[height="0"] { display:block; height:0 !important; width:0 !important; border:0 !important; }
</style>
""".replace("__NEW_CHAT_ICON_URI__", NEW_CHAT_ICON_URI).replace("__CROWN_ICON_URI__", CROWN_ICON_URI)

render_html(CUSTOM_CSS)

# ==========================================
# 4. CREDENTIALS & CLOUDFLARE AI HELPERS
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
        "with practical examples and 2–3 insightful follow-up questions to deepen the outcome. "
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
    return None, f"Cloudflare trả về mã lỗi {res2.status_code}: {res2.text[:250]}"

def stream_cloudflare_response(token, account_id, chat_messages, uploaded_file, active_plan, use_search, deep_research, ui_lang):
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
    api_messages, model_name = [{"role": "system", "content": str(sys_prompt)}], "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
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
    with requests.post(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, json=payload, stream=True, timeout=120) as resp:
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
                if not isinstance(obj, dict):
                    continue
                choices = obj.get("choices", [])
                if choices:
                    if choices[0].get("finish_reason"):
                        finish_reason = choices[0]["finish_reason"]
                    delta = (choices[0].get("delta") or {}).get("content")
                    if delta is not None and delta != "":
                        full_text += str(delta)
                        yield full_text
