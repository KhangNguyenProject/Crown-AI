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
        "status_online": "AI Status: Sẵn sàng",
        "status_offline": "AI Status: Chưa kết nối",
        "status_panel_title": "Trạng thái hệ thống",
        "status_conn": "Kết nối API",
        "status_conn_ok": "Đang hoạt động",
        "status_conn_err": "Thiếu API Key",
        "status_model": "Mô hình AI",
        "status_plan": "Gói hiện tại",
        "status_quota": "Lượt dùng hôm nay",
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
        "status_online": "AI Status: Ready",
        "status_offline": "AI Status: Offline",
        "status_panel_title": "System Status",
        "status_conn": "API Connection",
        "status_conn_ok": "Operational",
        "status_conn_err": "Missing API Key",
        "status_model": "AI Model",
        "status_plan": "Active Plan",
        "status_quota": "Usage Today",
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
        "suggestions": [
            ("Key AI Trends Summary", "Summarize the most impactful practical AI trends right now."),
            ("Project Roadmap Analysis", "Analyze pros, cons, and a launch roadmap for an AI web assistant."),
            ("Clean Python Data Script", "Write a clean Python script to parse and filter records from a CSV file."),
            ("Compare Royal & Imperial", "Compare the benefits of Crown Royal and Crown Imperial."),
        ],
    },
}

# ==========================================
# 3. PAGE CONFIG & STATIC METALLIC GOLD CSS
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
[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"]:has(span.crown-newchat-anchor),
[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"]:has(span.crown-status-anchor),
[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"]:has(span.crown-history-anchor) { height:0 !important; min-height:0 !important; margin:0 !important; padding:0 !important; line-height:0 !important; overflow:hidden !important; }
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-newchat-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-newchat-anchor)) { gap:0 !important; }
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-newchat-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-newchat-anchor)) div.stButton > button {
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
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-newchat-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-newchat-anchor)) div.stButton > button::before { content:""; display:inline-block; width:30px; height:20px; background-image:url("__NEW_CHAT_ICON_URI__"); background-size:contain; background-repeat:no-repeat; background-position:center; flex-shrink:0; }
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-newchat-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-newchat-anchor)) div.stButton > button:hover {
  background:linear-gradient(135deg, #F4DC8B 0%, #DFB336 55%, #CC9D22 100%) !important;
  border-color:#8F680B !important;
}
@keyframes crownHoloBaseShift {
  0% { background-position:0% 50%; }
  50% { background-position:100% 50%; }
  100% { background-position:0% 50%; }
}
@keyframes crownGoldBlurSweep {
  0% { transform:translate3d(-3%, 0, 0); }
  100% { transform:translate3d(96%, 0, 0); }
}
@keyframes crownDotPulse {
  0%, 100% { opacity:1; transform:scale(1); }
  50% { opacity:0.62; transform:scale(0.86); }
}
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-status-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-status-anchor)) { gap:0 !important; margin-top:-0.35rem !important; }
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-status-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-status-anchor)) div.stButton > button {
  position:relative !important;
  isolation:isolate !important;
  overflow:hidden !important;
  background:linear-gradient(120deg, #FFFDF5 0%, #F7E8B5 22%, #FFFDF8 45%, #ECCD6D 68%, #FBF2D4 86%, #FFFDF5 100%) !important;
  background-size:240% 240% !important;
  animation:crownHoloBaseShift 6.5s ease infinite !important;
  border:1.2px solid #D4A72C !important;
  border-radius:12px !important;
  color:#2F2508 !important;
  font-size:0.84rem !important;
  font-weight:700 !important;
  padding:0.54rem 0.9rem !important;
  display:flex !important;
  align-items:center !important;
  justify-content:flex-start !important;
  gap:9px !important;
  box-shadow:0 2px 12px rgba(212,167,44,0.24), inset 0 1px 0 rgba(255,255,255,0.92) !important;
}
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-status-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-status-anchor)) div.stButton > button:hover {
  border-color:#B58917 !important;
  box-shadow:0 4px 16px rgba(212,167,44,0.38), inset 0 1px 0 rgba(255,255,255,1) !important;
}
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-status-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-status-anchor)) div.stButton > button::before {
  content:"";
  display:inline-block;
  width:9px;
  height:9px;
  border-radius:50%;
  flex-shrink:0;
  position:relative;
  z-index:1;
  animation:crownDotPulse 2.1s ease-in-out infinite;
}
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-status-online):not(:has(div[data-testid="stVerticalBlock"] span.crown-status-online)) div.stButton > button::before {
  background:#16A34A !important;
  box-shadow:0 0 8px rgba(22,163,74,0.85) !important;
}
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-status-offline):not(:has(div[data-testid="stVerticalBlock"] span.crown-status-offline)) div.stButton > button::before {
  background:#D97706 !important;
  box-shadow:0 0 8px rgba(217,119,6,0.85) !important;
}
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-status-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-status-anchor)) div.stButton > button div[data-testid="stMarkdownContainer"] {
  position:relative !important;
  z-index:1 !important;
  margin:0 !important;
}
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-status-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-status-anchor)) div.stButton > button p {
  margin:0 !important;
  font-size:0.84rem !important;
  font-weight:700 !important;
  color:#2F2508 !important;
  white-space:nowrap !important;
}
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-status-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-status-anchor)) div.stButton > button::after {
  content:"";
  position:absolute;
  top:-2px;
  bottom:-2px;
  left:0;
  width:52%;
  z-index:3;
  pointer-events:none;
  background:linear-gradient(100deg, rgba(212,167,44,0.06) 0%, rgba(232,193,84,0.34) 36%, rgba(255,246,204,0.52) 52%, rgba(212,167,44,0.36) 72%, rgba(212,167,44,0.04) 100%);
  backdrop-filter:blur(3px) saturate(1.38);
  -webkit-backdrop-filter:blur(3px) saturate(1.38);
  border-left:1px solid rgba(255,250,224,0.72);
  border-right:1px solid rgba(212,167,44,0.58);
  box-shadow:0 0 14px rgba(212,167,44,0.28);
  animation:crownGoldBlurSweep 3.8s ease-in-out infinite alternate;
  will-change:transform;
}
.crown-status-panel {
  background:linear-gradient(155deg, #FFFDF7 0%, #FAF0D1 100%);
  border:1px solid #DFC163;
  border-radius:12px;
  padding:0.7rem 0.82rem;
  margin-top:2px;
  box-shadow:0 4px 12px rgba(212,167,44,0.14);
}
.crown-status-panel-title { font-size:0.74rem; font-weight:700; text-transform:uppercase; letter-spacing:0.45px; color:#6D5618 !important; margin-bottom:0.45rem; }
.crown-status-row { display:flex; justify-content:space-between; align-items:center; font-size:0.79rem; padding:3px 0; border-bottom:1px dashed #EAD8A4; color:#222222 !important; }
.crown-status-row:last-child { border-bottom:none; }
.crown-status-key { color:#5C5338 !important; }
.crown-status-val { font-weight:600; color:#111111 !important; text-align:right; }
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-history-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-history-anchor)) div.stButton > button { background-color:transparent !important; border:1px solid transparent !important; border-radius:10px !important; color:#1A1A1A !important; text-align:left !important; justify-content:flex-start !important; padding:0.45rem 0.75rem !important; font-size:0.88rem !important; font-weight:400 !important; }
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-history-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-history-anchor)) div.stButton > button:hover { background-color:#F5E5B2 !important; }
[data-testid="stSidebar"] div[data-testid="stVerticalBlock"]:has(span.crown-history-anchor):not(:has(div[data-testid="stVerticalBlock"] span.crown-history-anchor)) div.stButton > button[kind="primary"] {
  background:linear-gradient(135deg, #EED278 0%, #D4A72C 100%) !important;
  border-color:#B58917 !important;
  color:#111111 !important;
  font-weight:600 !important;
}
.crown-topbar-divider { border-bottom:1px solid #F2EAD3; margin:0.45rem 0 0.75rem 0; }
.crown-pill { display:inline-block; font-size:0.78rem; font-weight:600; color:#111111; background:linear-gradient(135deg, #F6E4A6 0%, #E7C45B 100%); border:1px solid #C69820; border-radius:999px; padding:4px 12px; line-height:1.4; }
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
div[data-testid="stVerticalBlock"]:has(span.crown-mode-dropdown-anchor) { background-color:#FFFFFF !important; border:1.5px solid #D4A72C !important; border-radius:16px !important; padding:1.1rem 1.25rem 1.2rem 1.25rem !important; margin-bottom:1rem !important; box-shadow:0 10px 28px rgba(212,167,44,0.16) !important; }
div[data-testid="stVerticalBlock"]:has(span.crown-tx-anchor) { background-color:#FCF9F0 !important; border:1.5px solid #D4A72C !important; border-radius:14px !important; padding:1rem 1.15rem !important; margin-top:0.75rem !important; }
.crown-welcome { text-align:center; padding:2.8rem 1rem 1.6rem 1rem; }
.crown-welcome-slot { width:74px; height:74px; margin:0 auto 0.85
