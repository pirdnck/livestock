"""
app.py — Streamlit entrypoint untuk Berkah Ternak.

Tanggung jawab file ini:
  • Inisialisasi session state
  • Routing event (chat input, tombol) ke FSM
  • Memanggil render functions dari ui_components

Tidak ada logika bisnis atau CSS di sini.
Jalankan: streamlit run app.py
"""
import streamlit as st

from berkah_ternak        import LivestockFSM
from berkah_ternak.ui_components import (
    inject_css,
    render_header,
    render_product_grid,
    render_cart,
)

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Berkah Ternak",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_css()

# ── Session init ──────────────────────────────────────────────────────────────
if "bot" not in st.session_state:
    bot = LivestockFSM()
    bot.step()  # generate welcome message
    st.session_state.bot     = bot
    st.session_state.history = [{"role": "assistant", "content": bot.get_response()}]


# ── Event helpers ─────────────────────────────────────────────────────────────
def _send(user_text: str) -> None:
    """Kirim pesan user ke FSM, simpan ke history, rerun."""
    st.session_state.history.append({"role": "user", "content": user_text})
    st.session_state.bot.step(user_text)
    st.session_state.history.append(
        {"role": "assistant", "content": st.session_state.bot.get_response()}
    )
    st.rerun()


def _on_minus(key: str) -> None:
    st.session_state.bot.cart_update_qty(key, -1)
    st.rerun()


def _on_plus(key: str) -> None:
    st.session_state.bot.cart_update_qty(key, +1)
    st.rerun()


def _on_delete(key: str) -> None:
    st.session_state.bot.cart_remove(key)
    st.rerun()


def _on_reset() -> None:
    """Fix: hapus hanya key milik app, bukan seluruh session."""
    st.session_state.pop("bot", None)
    st.session_state.pop("history", None)
    st.rerun()


# ── Layout ────────────────────────────────────────────────────────────────────
render_header()

col_products, col_chat = st.columns([5, 5], gap="large")

# ── Left: product grid ────────────────────────────────────────────────────────
with col_products:
    render_product_grid(
        menu_data=st.session_state.bot.nlp.menu_data,
        on_order=lambda key: _send(f"pesan 1 {key}"),
    )

# ── Right: chat + cart ────────────────────────────────────────────────────────
with col_chat:
    bot           = st.session_state.bot
    current_state = bot.state.name
    in_confirm    = current_state == "CONFIRMATION"

    # Chat history
    st.markdown("<span class='section-label'>Konsultasi & Pemesanan</span>", unsafe_allow_html=True)
    chat_box = st.container(height=290, border=False)
    with chat_box:
        for msg in st.session_state.history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if prompt := st.chat_input("Ketik: 'pesan 2 telur', 'kurangi 1 susu', 'menu'…"):
        _send(prompt)

    st.write("")

    # Cart panel
    st.markdown("<span class='section-label'>Ringkasan Belanja</span>", unsafe_allow_html=True)
    with st.container(border=True):
        render_cart(
            cart=bot.cart,
            total=bot.calculate_total(),
            in_confirmation=in_confirm,
            on_minus=_on_minus,
            on_plus=_on_plus,
            on_delete=_on_delete,
        )

    st.write("")

    # Contextual action buttons
    if bot.cart and current_state == "ORDERING":
        if st.button("🚀 Selesai & Checkout", key="btn_checkout"):
            _send("checkout")
    elif current_state == "CONFIRMATION":
        if st.button("💳 Konfirmasi & Bayar Sekarang", key="btn_pay"):
            _send("ya")

    # State badge + reset
    badge_col, reset_col = st.columns([3, 1])
    with badge_col:
        st.markdown(
            f"<span class='state-badge'>⚙ {current_state}</span>",
            unsafe_allow_html=True,
        )
    with reset_col:
        st.markdown("<div class='reset-btn'>", unsafe_allow_html=True)
        if st.button("↺ Reset", key="btn_reset"):
            _on_reset()
        st.markdown("</div>", unsafe_allow_html=True)