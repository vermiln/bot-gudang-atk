import os
import json
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

DATA_FILE = "inventory.json"
TOKEN = os.environ.get("TELEGRAM_TOKEN")

# Tahapan alur interaksi tombol
PILIH_PRODUK, PILIH_JUMLAH, INPUT_CARI = range(3)

# Menu tombol utama di bagian bawah layar Telegram
MENU_UTAMA = ReplyKeyboardMarkup(
    [
        ["📋 Cek Semua Stok", "🔍 Cari Produk"],
        ["📥 Barang Masuk", "📤 Barang Keluar"],
    ],
    resize_keyboard=True,
)


def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def buat_tombol_produk(prefix_aksi):
    """Membuat daftar tombol untuk 15 produk ATK."""
    data = load_data()
    keyboard = []
    for kode, item in data.items():
        teks_tombol = f"{kode} - {item['nama']} ({item['stok']} {item['satuan']})"
        keyboard.append(
            [InlineKeyboardButton(teks_tombol, callback_data=f"{prefix_aksi}:{kode}")]
        )
    keyboard.append([InlineKeyboardButton("❌ Batal", callback_data="batal")])
    return InlineKeyboardMarkup(keyboard)


def buat_tombol_jumlah():
    """Membuat tombol cepat pilihan jumlah stok."""
    keyboard = [
        [
            InlineKeyboardButton("1", callback_data="jml:1"),
            InlineKeyboardButton("5", callback_data="jml:5"),
            InlineKeyboardButton("10", callback_data="jml:10"),
            InlineKeyboardButton("20", callback_data="jml:20"),
        ],
        [
            InlineKeyboardButton("50", callback_data="jml:50"),
            InlineKeyboardButton("100", callback_data="jml:100"),
        ],
        [InlineKeyboardButton("❌ Batal", callback_data="batal")],
    ]
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📦 *Bot Gudang Inventaris ATK*\n\n"
        "Silakan pilih menu melalui tombol di bawah ini:",
        parse_mode="Markdown",
        reply_markup=MENU_UTAMA,
    )
    return ConversationHandler.END


async def lihat_stok(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    teks = "📋 *DAFTAR STOK GUDANG ATK*\n\n"
    for kode, item in data.items():
        teks += f"`{kode}` | {item['nama']}: *{item['stok']} {item['satuan']}*\n"
    await update.message.reply_text(
        teks, parse_mode="Markdown", reply_markup=MENU_UTAMA
    )
    return ConversationHandler.END


# --- ALUR BARANG MASUK & KELUAR ---
async def mulai_transaksi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    teks_menu = update.message.text
    if "Masuk" in teks_menu:
        context.user_data["aksi"] = "masuk"
        judul = "📥 *BARANG MASUK*\nPilih produk yang akan ditambah stoknya:"
    else:
        context.user_data["aksi"] = "keluar"
        judul = "📤 *BARANG KELUAR*\nPilih produk yang diambil dari gudang:"

    await update.message.reply_text(
        judul,
        parse_mode="Markdown",
        reply_markup=buat_tombol_produk("prod"),
    )
    return PILIH_PRODUK


async def pilih_produk_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "batal":
        await query.edit_message_text("❌ Transaksi dibatalkan.")
        return ConversationHandler.END

    _, kode = query.data.split(":")
    context.user_data["kode"] = kode
    data = load_data()
    produk = data[kode]

    aksi_label = "masuk" if context.user_data["aksi"] == "masuk" else "keluar"
    await query.edit_message_text(
        f"Produk: *{produk['nama']}* (`{kode}`)\n"
        f"Stok saat ini: *{produk['stok']} {produk['satuan']}*\n\n"
        f"Pilih jumlah barang *{aksi_label}* (atau ketik angka langsung):",
        parse_mode="Markdown",
        reply_markup=buat_tombol_jumlah(),
    )
    return PILIH_JUMLAH


async def proses_update_stok(pesan_objek, context: ContextTypes.DEFAULT_TYPE, jumlah: int, dari_tombol=True):
    kode = context.user_data.get("kode")
    aksi = context.user_data.get("aksi")
    data = load_data()
    produk = data[kode]

    if jumlah <= 0:
        teks_err = "⚠️ Jumlah harus lebih dari 0. Silakan pilih atau ketik angka lagi:"
        if dari_tombol:
            await pesan_objek.edit_message_text(teks_err, reply_markup=buat_tombol_jumlah())
        else:
            await pesan_objek.reply_text(teks_err, reply_markup=buat_tombol_jumlah())
        return PILIH_JUMLAH

    if aksi == "keluar" and produk["stok"] < jumlah:
        teks_kurang = (
            f"⚠️ Stok tidak cukup! Sisa *{produk['nama']}* hanya *{produk['stok']} {produk['satuan']}*.\n"
            f"Pilih jumlah yang lebih kecil:"
        )
        if dari_tombol:
            await pesan_objek.edit_message_text(
                teks_kurang, parse_mode="Markdown", reply_markup=buat_tombol_jumlah()
            )
        else:
            await pesan_objek.reply_text(
                teks_kurang, parse_mode="Markdown", reply_markup=buat_tombol_jumlah()
            )
        return PILIH_JUMLAH

    if aksi == "masuk":
        data[kode]["stok"] += jumlah
        status_judul = "✅ *Stok Masuk Berhasil*"
        tanda = "+"
    else:
        data[kode]["stok"] -= jumlah
        status_judul = "📤 *Stok Keluar Berhasil*"
        tanda = "-"

    save_data(data)
    hasil_teks = (
        f"{status_judul}\n"
        f"Produk: {produk['nama']} (`{kode}`)\n"
        f"Perubahan: {tanda}{jumlah} {produk['satuan']}\n"
        f"Total Stok Sekarang: *{data[kode]['stok']} {produk['satuan']}*"
    )

    if dari_tombol:
        await pesan_objek.edit_message_text(hasil_teks, parse_mode="Markdown")
    else:
        await pesan_objek.reply_text(hasil_teks, parse_mode="Markdown", reply_markup=MENU_UTAMA)

    return ConversationHandler.END


async def pilih_jumlah_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "batal":
        await query.edit_message_text("❌ Transaksi dibatalkan.")
        return ConversationHandler.END

    _, jml_str = query.data.split(":")
    return await proses_update_stok(query, context, int(jml_str), dari_tombol=True)


async def input_jumlah_manual(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        jumlah = int(update.message.text.strip())
    except ValueError:
        await update.message.reply_text(
            "Masukkan angka yang valid (contoh: `15`), atau klik tombol di atas:",
            parse_mode="Markdown",
        )
        return PILIH_JUMLAH

    return await proses_update_stok(update.message, context, jumlah, dari_tombol=False)


# --- ALUR CARI PRODUK ---
async def mulai_cari(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔍 Ketik nama atau kode barang yang dicari (contoh: `buku` atau `spidol`):",
        parse_mode="Markdown",
    )
    return INPUT_CARI


async def hasil_cari(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyword = update.message.text.strip().lower()
    data = load_data()
    hasil = [
        f"`{kode}` | {item['nama']}: *{item['stok']} {item['satuan']}*"
        for kode, item in data.items()
        if keyword in item["nama"].lower() or keyword in kode.lower()
    ]
    if hasil:
        await update.message.reply_text(
            "🔍 *Hasil Pencarian:*\n\n" + "\n".join(hasil),
            parse_mode="Markdown",
            reply_markup=MENU_UTAMA,
        )
    else:
        await update.message.reply_text(
            "Produk tidak ditemukan.", reply_markup=MENU_UTAMA
        )
    return ConversationHandler.END


def main():
    if not TOKEN:
        raise ValueError("TELEGRAM_TOKEN belum diisi!")

    app = Application.builder().token(TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^(📥 Barang Masuk|📤 Barang Keluar)$"), mulai_transaksi),
            MessageHandler(filters.Regex("^🔍 Cari Produk$"), mulai_cari),
        ],
        states={
            PILIH_PRODUK: [CallbackQueryHandler(pilih_produk_callback)],
            PILIH_JUMLAH: [
                CallbackQueryHandler(pilih_jumlah_callback),
                MessageHandler(filters.TEXT & ~filters.COMMAND, input_jumlah_manual),
            ],
            INPUT_CARI: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, hasil_cari)
            ],
        },
        fallbacks=[
            CommandHandler("start", start),
            MessageHandler(filters.Regex("^📋 Cek Semua Stok$"), lihat_stok),
        ],
        allow_reentry=True,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Regex("^📋 Cek Semua Stok$"), lihat_stok))
    app.add_handler(conv_handler)

    print("Bot menu aktif...")
    app.run_polling()


if __name__ == "__main__":
    main()
