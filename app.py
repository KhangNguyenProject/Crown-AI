import os, json, uuid, base64, textwrap
from functools import lru_cache
import requests
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageDraw

# ==========================================
# 1. CROWN ICON & ASSETS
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
CROWN_SVG_RAW = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 100" fill="none">'
    + CROWN_PATHS
    + '<polygon points="25.5,77.2 31.5,80.2 26.2,83.2" fill="#E6C35C"/>'
    + '<polygon points="94.5,77.2 88.5,80.2 93.8,83.2" fill="#E6C35C"/></svg>'
)
NEW_CHAT_ICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="34" height="22" viewBox="0 0 155 100" fill="none">'
    + CROWN_PATHS
    + '<g transform="translate(115,48) rotate(35)">'
    + '<rect x="0" y="0" width="9" height="28" rx="1.8" fill="#1F1F1F"/>'
    + '<rect x="0" y="5" width="9" height="3" fill="#D4A72C"/>'
    + '<polygon points="0,28 9,28 4.5,37" fill="#D4A72C"/></g></svg>'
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
    cleaned = "\n".join(line.lstrip() for line in textwrap.dedent(html_block).strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)

@lru_cache(maxsize=1)
def get_crown_pil_icon() -> Image.Image:
    for f in ["Crown.png", "crown.png", "crown_icon.png"]:
        if os.path.exists(f):
            try:
                return Image.open(f).convert("RGBA").resize((128, 128), Image.Resampling.LANCZOS)
            except Exception:
                pass
    s, y = 4, 10
    img = Image.new("RGBA", (120 * s, 120 * s), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    gold, l_gold = (212, 167, 44, 255), (232, 196, 88, 255)
    d.polygon([(x * s, (py + y) * s) for x, py in [(22,72),(10,35),(33,53),(36,22),(53,49),(60,15),(67,49),(84,22),(87,53),(110,35),(98,72),(60,66)]], fill=gold)
    for cx, cy, r in [(9.5,33,5.5),(35.5,20,5.8),(60,12.5,6.2),(84.5,20,5.8),(110.5,33,5.5)]:
        d.ellipse([(cx - r) * s, (cy + y - r) * s, (cx + r) * s, (cy + y + r) * s], fill=gold)
    d.polygon([(x * s, (py + y) * s) for x, py in [(23.5,75.5),(60,69.5),(96.5,75.5),(94.5,85.5),(60,79.5),(25.5,85.5)]], fill=gold)
    d.polygon([(x * s, (py + y) * s) for x, py in [(60,73.5),(68,77.5),(60,81.5),(52,77.5)]], fill=l_gold)
    d.polygon([(x * s, (py + y) * s) for x, py in [(26.5,88.5),(60,82.5),(93.5,88.5),(92.2,92.8),(60,86.8),(27.8,92.8)]], fill=gold)
    return img.resize((128, 128), Image.Resampling.LANCZOS)

@lru_cache(maxsize=1)
def get_user_pil_icon() -> Image.Image:
    s = 4
    img = Image.new("RGBA", (64 * s, 64 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([2 * s, 2 * s, 62 * s, 62 * s], fill=(247, 239, 214, 255), outline=(212, 167, 44, 255), width=2 * s)
    d.ellipse([23 * s, 16 * s, 41 * s, 34 * s], fill=(34, 34, 34, 255))
    d.pieslice([13 * s, 37 * s, 51 * s, 68 * s], 180, 360, fill=(34, 34, 34, 255))
    return img.resize((64, 64), Image.Resampling.LANCZOS)

CROWN_ICON, USER_ICON = get_crown_pil_icon(), get_user_pil_icon()

# ==========================================
# 2. BILINGUAL DICTIONARY
# ==========================================
UI_TEXT = {
    "Việt": {
        "welcome_sub": "Tôi có thể hỗ trợ gì cho bạn hôm nay?",
        "chat_placeholder": "Nhập tin nhắn gửi Crown...",
        "attach_badge": "Tệp đính kèm:", "remove_file": "Gỡ tệp",
        "del_help": "Xóa lịch sử này", "tools_help": "Công cụ Crown",
        "mode_panel_title": "Chọn gói Subscription & Chế độ phân tích",
        "close_panel": "Đóng", "standard_btn": "Sử dụng Standard (Miễn phí)",
        "glean_price": "149.000₫", "per_month": "/ tháng",
        "glean_sub": "Phân tích nhanh & đi đúng trọng tâm",
        "glean_bullets": "• Tóm tắt trực diện kết luận cốt lõi ngay lập tức<br>• Trình bày gọn gàng, loại bỏ thông tin dư thừa<br>• Tối ưu tốc độ phản hồi trên hạ tầng Cloudflare AI",
        "glean_btn": "Chọn Glean & Giao dịch", "glean_active_btn": "Đang dùng Glean (Mở giao dịch)",
        "bright_price": "299.000₫", "bright_sub": "Phân tích sâu & câu hỏi chi tiết",
        "bright_bullets": "• Phân tích đa chiều, bóc tách nguyên nhân & hệ quả<br>• Chủ động đặt bộ câu hỏi chi tiết định hướng vấn đề<br>• Ưu tiên Deep Research & xử lý tài liệu chuyên sâu",
        "bright_btn": "Chọn Bright & Giao dịch", "bright_active_btn": "Đang dùng Bright (Mở giao dịch)",
        "tx_title": "Giao diện giao dịch gói", "tx_name_label": "Tên hiển thị / Tài khoản",
        "tx_name_ph": "Ví dụ: Nguyễn Văn A", "tx_pay_label": "Phương thức thanh toán",
        "tx_pay_opts": ["Chuyển khoản QR Ngân hàng", "Thẻ Visa / Mastercard", "Ví điện tử (MoMo / ZaloPay)"],
        "tx_confirm": "Xác nhận thanh toán & Kích hoạt", "tx_cancel": "Hủy",
        "tx_success": "Giao dịch thành công ({code}) — Đã kích hoạt gói **Crown {plan}** qua {method}.",
        "status_img": "*Crown đang
