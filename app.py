import base64
from io import BytesIO
import requests
import streamlit as st
from PIL import Image

# --- CẤU HÌNH TRANG ---
st.set_page_config(
    page_title="Crown",
    page_icon="👑",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# --- ICON CROWN (SVG) ---
CROWN_SVG_SPLASH = """
<svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg" class="crown-svg-splash">
  <defs>
    <linearGradient id="crownGoldSplash" x1="8" y1="12" x2="56" y2="52" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#F59E0B"/>
      <stop offset="50%" stop-color="#D97706"/>
      <stop offset="100%" stop-color="#B45309"/>
    </linearGradient>
  </defs>
  <path d="M8 46L4 19L19 30L32 13L45 30L60 19L56 46H8Z" fill="url(#crownGoldSplash)"/>
  <rect x="9" y="50" width="46" height="5" rx="2.5" fill="url(#crownGoldSplash)"/>
  <circle cx="32" cy="10" r="3" fill="#F59E0B"/>
  <circle cx="4" cy="16" r="2.5" fill="#F59E0B"/>
  <circle cx="60" cy="16" r="2.5" fill="#F59E0B"/>
</svg>
"""

CROWN_SVG_CENTER = """
<svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg" class="crown-svg-center">
  <defs>
    <linearGradient id="crownGoldMain" x1="8" y1="12" x2="56" y2="52" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#FBBF24"/>
      <stop offset="55%" stop-color="#F59E0B"/>
      <stop offset="100%" stop-color="#D97706"/>
    </linearGradient>
  </defs>
  <path d="M8 46L4 19L19 30L32 13L45 30L60 19L56 46H8Z" fill="url(#crownGoldMain)"/>
  <rect x="9" y="50" width="46" height="5" rx="2.5" fill="url(#crownGoldMain)"/>
  <circle cx="32" cy="10" r="3" fill="#FBBF24"/>
  <circle cx="4" cy="16" r="2.5" fill="#FBBF24"/>
  <circle cx="60" cy="16" r="2.5" fill="#FBBF24"/>
</svg>
"""

# --- CSS CHO GIAO DIỆN CHÍNH & ANIMATION MỞ ĐẦU ---
BASE_CSS = """
<style>
/* Làm gọn khoảng trống phía trên */
.block-container {
    padding-top: 2rem;
    padding-bottom: 5rem;
}

/* Khung chứa duy nhất Icon Crown ở chính giữa màn hình chat trống */
.crown-center-stage {
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 58vh;
    width: 100%;
    animation: fadeInMain 0.7s ease-out;
}

.crown-svg-center {
    width: 82px;
    height: 82px;
    filter: drop-shadow(0 8px 24px rgba(245, 158, 11, 0.28));
    transition: transform 0.3s ease;
}

.crown-svg-center:hover {
    transform: scale(1.06);
}

@keyframes fadeInMain {
    from { opacity: 0; transform: scale(0.95); }
    to { opacity: 1; transform: scale(1); }
}

/* Màn hình Splash Animation (nền trắng toàn màn hình) */
.crown-splash-overlay {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    background-color: #FFFFFF;
    z-index: 999999;
    display: flex;
    justify-content: center;
    align-items: center;
    pointer-events: none;
    animation: splashOverlayFade 3.6s cubic-bezier(0.4, 0, 0.2, 1) forwards;
}

.crown-splash-stage {
    display: flex;
    align-items: center;
    justify-content: center;
    animation: splashIconFade 3.6s cubic-bezier(0.4, 0, 0.2, 1) forwards;
}

/* Vùng bọc Icon có nền trắng che phần chữ lúc chữ nằm "bên trong" */
.crown-splash-icon-box {
    position: relative;
    z-index: 2;
    background-color: #FFFFFF;
    padding: 4px;
    display: flex;
    align-items: center;
    justify-content: center;
    animation: splashIconPop 3.6s cubic-bezier(0.4, 0, 0.2, 1) forwards;
}

.crown-svg-splash {
    width: 68px;
    height: 68px;
    display: block;
}

/* Hộp cắt (mask) tạo hiệu ứng chữ Crown trượt ra từ bên trong Icon rồi thu về */
.crown-splash-text-mask {
    position: relative;
    z-index: 1;
    overflow: hidden;
    display: flex;
    align-items: center;
    max-width: 0px;
    margin-left: 0px;
    animation: splashMaskReveal 3.6s cubic-bezier(0.65, 0, 0.35, 1) forwards;
}

.crown-splash-word {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 42px;
    font-weight: 700;
    letter-spacing: -0.5px;
    color: #111827;
    white-space: nowrap;
    padding-right: 6px;
    opacity: 0;
    transform: translateX(-100%);
    animation: splashWordSlide 3.6s cubic-bezier(0.65, 0, 0.35, 1) forwards;
}

/* 1. Icon hiện lên ở tâm */
@keyframes splashIconPop {
    0%   { opacity: 0; transform: scale(0.75); }
    12%  { opacity: 1; transform: scale(1); }
    82%  { opacity: 1; transform: scale(1); }
    100% { opacity: 0; transform: scale(0.92); }
}

/* 2. Mở rộng khung chữ (tự động đẩy Icon trượt nhẹ sang trái) rồi thu gọn trả Icon về tâm */
@keyframes splashMaskReveal {
    0%, 16%   { max-width: 0px; margin-left: 0px; }
    34%, 60%  { max-width: 170px; margin-left: 10px; }
    78%, 100% { max-width: 0px; margin-left: 0px; }
}

/* 3. Chữ Crown trượt từ trong Icon sang phải rồi trượt ngược lại biến mất */
@keyframes splashWordSlide {
    0%, 16%   { transform: translateX(-105%); opacity: 0; }
    34%, 60%  { transform: translateX(0%); opacity: 1; }
    76%       { transform: translateX(-105%); opacity: 0; }
    100%      { transform: translateX(-105%); opacity: 0; }
}

/* 4. Toàn bộ Icon và nền trắng mờ dần cùng lúc để lộ giao diện chính */
@keyframes splashIconFade {
    0%, 80% { opacity: 1; }
    100%    { opacity: 0; }
}

@keyframes splashOverlayFade {
    0%, 80% { opacity: 1; visibility: visible; }
    99%     { opacity: 0; visibility: visible; }
    100%    { opacity: 0; visibility: hidden; }
}
</style>
"""

st.markdown(BASE_CSS, unsafe_allow_html=True)

# --- KHỞI TẠO TRẠNG THÁI PHIÊN (SESSION STATE) ---
if "intro_played" not in st.session_state:
    st.session_state.intro_played = False

if "messages" not in st.session_state:
    st.session_state.messages = []

if "lang" not in st.session_state:
    st.session_state.lang = "Tiếng Việt"

if "mode" not in st.session_state:
    st.session_state.mode = "Mode: Standard"

if "create_image" not in st.session_state:
    st.session_state.create_image = False

# --- HIỂN THỊ SPLASH ANIMATION 1 LẦN DUY NHẤT KHI MỚI VÀO WEB ---
if not st.session_state.intro_played:
    splash_html = f"""
<div class="crown-splash-overlay">
<div class="crown-splash-stage">
<div class="crown-splash-icon-box">{CROWN_SVG_SPLASH}</div>
<div class="crown-splash-text-mask"><span class="crown-splash-word">Crown</span></div>
</div>
</div>
"""
    st.markdown(splash_html, unsafe_allow_html=True)
    st.session_state.intro_played = True

# --- TỪ ĐIỂN NGÔN NGỮ (VIỆT / ENGLISH) ---
TEXTS = {
    "Tiếng Việt": {
        "settings": "Cài đặt",
        "language": "Ngôn ngữ",
        "subscription": "Gói & Chế độ",
        "create_image": "Create Image (Flux-1 Schnell)",
        "new_chat": "Cuộc trò chuyện mới",
        "placeholder_chat": "Nhắn gì đó cho Crown...",
        "placeholder_img": "Mô tả hình ảnh bạn muốn tạo...",
        "thinking": "Crown đang suy nghĩ...",
        "generating_img": "Đang tạo hình ảnh...",
        "missing_secrets": "Thiếu CLOUDFLARE_API_TOKEN hoặc CLOUDFLARE_ACCOUNT_ID trong mục Secrets.",
        "img_mode_badge": "Đang bật chế độ Create Image — nhập mô tả ảnh để tạo.",
        "system_prompt": "Bạn là Crown, một trợ lý AI thông minh, thân thiện và trả lời rõ ràng bằng tiếng Việt trừ khi người dùng yêu cầu ngôn ngữ khác.",
    },
    "English": {
        "settings": "Settings",
        "language": "Language",
        "subscription": "Subscription & Mode",
        "create_image": "Create Image (Flux-1 Schnell)",
        "new_chat": "New Chat",
        "placeholder_chat": "Message Crown...",
        "placeholder_img": "Describe the image you want to create...",
        "thinking": "Crown is thinking...",
        "generating_img": "Generating image...",
        "missing_secrets": "Missing CLOUDFLARE_API_TOKEN or CLOUDFLARE_ACCOUNT_ID in Secrets.",
        "img_mode_badge": "Create Image mode is ON — describe an image to generate.",
        "system_prompt": "You are Crown, a helpful, concise, and intelligent AI assistant. Reply clearly in English unless asked otherwise.",
    },
}


# --- LẤY KHÓA BẢO MẬT AN TOÀN ---
def get_cloudflare_credentials():
    try:
        token = str(st.secrets.get("CLOUDFLARE_API_TOKEN", "")).strip()
        account_id = str(st.secrets.get("CLOUDFLARE_ACCOUNT_ID", "")).strip()
        return token, account_id
    except Exception:
        return "", ""


# --- GỌI CLOUDFLARE WORKERS AI (CHAT) ---
def call_cloudflare_chat(messages_history, system_prompt, mode):
    token, account_id = get_cloudflare_credentials()
    if not token or not account_id:
        return None, TEXTS[st.session_state.lang]["missing_secrets"]

    model = (
        "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
        if mode == "Mode: Pro"
        else "@cf/meta/llama-3.1-8b-instruct"
    )
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    api_messages = [{"role": "system", "content": str(system_prompt)}]
    for msg in messages_history[-10:]:
        if msg.get("type") == "text":
            api_messages.append(
                {
                    "role": str(msg.get("role", "user")),
                    "content": str(msg.get("content", "")),
                }
            )

    try:
        resp = requests.post(
            url,
            headers=headers,
            json={"messages": api_messages},
            timeout=60,
        )
        if resp.status_code != 200:
            return None, f"Cloudflare HTTP {resp.status_code}: {resp.text}"

        try:
            data = resp.json()
        except ValueError:
            return None, f"Phản hồi không phải JSON hợp lệ: {resp.text[:300]}"

        if not isinstance(data, dict):
            return str(data), None

        if not data.get("success", True):
            errors = data.get("errors", [])
            return None, f"Cloudflare API Error: {errors}"

        result_obj = data.get("result", {})
        if isinstance(result_obj, dict):
            reply = result_obj.get("response", "")
        else:
            reply = result_obj

        return str(reply), None

    except requests.exceptions.RequestException as exc:
        return None, f"Lỗi kết nối mạng: {exc}"
    except Exception as exc:
        return None, f"Lỗi hệ thống: {exc}"


# --- GỌI CLOUDFLARE WORKERS AI (TẠO ẢNH FLUX-1 SCHNELL) ---
def call_cloudflare_image(prompt_text):
    token, account_id = get_cloudflare_credentials()
    if not token or not account_id:
        return None, TEXTS[st.session_state.lang]["missing_secrets"]

    model = "@cf/black-forest-labs/flux-1-schnell"
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(
            url,
            headers=headers,
            json={"prompt": str(prompt_text), "steps": 4},
            timeout=90,
        )
        if resp.status_code != 200:
            return None, f"Cloudflare Image HTTP {resp.status_code}: {resp.text}"

        content_type = str(resp.headers.get("Content-Type", "")).lower()
        if "application/json" in content_type:
            data = resp.json()
            if not data.get("success", True):
                return None, f"Cloudflare Image Error: {data.get('errors', [])}"
            b64_img = data.get("result", {}).get("image", "")
            if not b64_img:
                return None, "Không nhận được dữ liệu ảnh từ Cloudflare."
            img_bytes = base64.b64decode(str(b64_img))
            Image.open(BytesIO(img_bytes)).verify()
            return img_bytes, None
        else:
            img_bytes = resp.content
            Image.open(BytesIO(img_bytes)).verify()
            return img_bytes, None

    except requests.exceptions.RequestException as exc:
        return None, f"Lỗi kết nối tạo ảnh: {exc}"
    except Exception as exc:
        return None, f"Lỗi xử lý hình ảnh: {exc}"


# --- SIDEBAR: NGÔN NGỮ, SUBSCRIPTION/MODE, CREATE IMAGE ---
t = TEXTS[st.session_state.lang]

with st.sidebar:
    st.markdown(f"### {t['settings']}")

    selected_lang = st.selectbox(
        t["language"],
        ["Tiếng Việt", "English"],
        index=0 if st.session_state.lang == "Tiếng Việt" else 1,
    )
    if selected_lang != st.session_state.lang:
        st.session_state.lang = selected_lang
        st.rerun()

    st.session_state.mode = st.selectbox(
        t["subscription"],
        ["Mode: Standard", "Mode: Pro"],
        index=0 if st.session_state.mode == "Mode: Standard" else 1,
    )

    st.session_state.create_image = st.toggle(
        t["create_image"],
        value=st.session_state.create_image,
    )

    st.divider()
    if st.button(t["new_chat"], use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# Cập nhật lại ngôn ngữ sau thao tác sidebar
t = TEXTS[st.session_state.lang]

# --- GIAO DIỆN CHÍNH ---
if st.session_state.create_image:
    st.caption(f"🎨 {t['img_mode_badge']}")

if len(st.session_state.messages) == 0:
    # Chỉ hiển thị duy nhất Icon Crown ở chính giữa khung chat (không có chữ Crown)
    st.markdown(
        f'<div class="crown-center-stage">{CROWN_SVG_CENTER}</div>',
        unsafe_allow_html=True,
    )
else:
    for msg in st.session_state.messages:
        role = msg.get("role", "assistant")
        avatar = "👑" if role == "assistant" else None
        with st.chat_message(role, avatar=avatar):
            if msg.get("type") == "image":
                st.image(msg["content"], use_container_width=True)
            else:
                st.markdown(str(msg.get("content", "")))

# --- Ô NHẬP TIN NHẮN ---
placeholder = t["placeholder_img"] if st.session_state.create_image else t["placeholder_chat"]
user_prompt = st.chat_input(placeholder)

if user_prompt:
    st.session_state.messages.append(
        {"role": "user", "type": "text", "content": str(user_prompt)}
    )
    st.rerun()

# --- XỬ LÝ PHẢN HỒI KHI TIN NHẮN CUỐI LÀ CỦA NGƯỜI DÙNG ---
if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
    last_prompt = str(st.session_state.messages[-1]["content"])

    with st.chat_message("assistant", avatar="👑"):
        if st.session_state.create_image:
            with st.spinner(t["generating_img"]):
                img_bytes, err = call_cloudflare_image(last_prompt)
            if err:
                st.error(str(err))
                st.session_state.messages.append(
                    {"role": "assistant", "type": "text", "content": f"⚠️ {err}"}
                )
            else:
                st.image(img_bytes, use_container_width=True)
                st.session_state.messages.append(
                    {"role": "assistant", "type": "image", "content": img_bytes}
                )
        else:
            with st.spinner(t["thinking"]):
                reply, err = call_cloudflare_chat(
                    st.session_state.messages,
                    t["system_prompt"],
                    st.session_state.mode,
                )
            if err:
                st.error(str(err))
                st.session_state.messages.append(
                    {"role": "assistant", "type": "text", "content": f"⚠️ {err}"}
                )
            else:
                st.markdown(str(reply))
                st.session_state.messages.append(
                    {"role": "assistant", "type": "text", "content": str(reply)}
                )
