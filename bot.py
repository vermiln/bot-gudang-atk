import os
import json
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

DATA_FILE = "inventory.json"
TOKEN = os.environ.get("TELEGRAM_TOKEN")

def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pesan = (
        "📦 *Bot Gudang Inventaris ATK*\n\n"
        "Perintah yang tersedia:\n"
        "• `/stok` — Lihat semua 15 daftar produk\n"
        "• `/cari <nama>` — Cari produk tertentu\n"
        "• `/masuk <KODE> <JUMLAH>` — Tambah stok masuk\n"
        "• `/keluar <KODE> <JUMLAH>` — Catat barang keluar\n\n"
        "Contoh: `/masuk ATK01 10` atau `/keluar ATK04 5`"
    )
    await update.message.reply_text(pesan, parse_mode="Markdown")

async def lihat_stok(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    teks = "📋 *DAFTAR STOK GUDANG ATK*\n\n"
    for kode, item in data.items():
        teks += f"`{kode}` | {item['nama']}: *{item['stok']} {item['satuan']}*\n"
    await update.message.reply_text(teks, parse_mode="Markdown")

async def cari_barang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Ketik kata kunci. Contoh: `/cari buku`", parse_mode="Markdown")
        return
    keyword = " ".join(context.args).lower()
    data = load_data()
    hasil = [
        f"`{kode}` | {item['nama']}: *{item['stok']} {item['satuan']}*"
        for kode, item in data.items()
        if keyword in item["nama"].lower() or keyword in kode.lower()
    ]
    if hasil:
        await update.message.reply_text("🔍 *Hasil Pencarian:*\n\n" + "\n".join(hasil), parse_mode="Markdown")
    else:
        await update.message.reply_text("Produk tidak ditemukan.")

async def barang_masuk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) != 2:
        await update.message.reply_text("Format salah. Contoh: `/masuk ATK01 10`", parse_mode="Markdown")
        return
    kode = context.args[0].upper()
    try:
        jumlah = int(context.args[1])
        if jumlah <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Jumlah harus angka lebih dari 0.")
        return
    data = load_data()
    if kode not in data:
        await update.message.reply_text(f"Kode `{kode}` tidak ada.", parse_mode="Markdown")
        return
    data[kode]["stok"] += jumlah
    save_data(data)
    await update.message.reply_text(
        f"✅ *Stok Masuk*\n{data[kode]['nama']} (`{kode}`)\n"
        f"Masuk: +{jumlah} {data[kode]['satuan']}\n"
        f"Total Stok: *{data[kode]['stok']} {data[kode]['satuan']}*",
        parse_mode="Markdown"
    )

async def barang_keluar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) != 2:
        await update.message.reply_text("Format salah. Contoh: `/keluar ATK04 5`", parse_mode="Markdown")
        return
    kode = context.args[0].upper()
    try:
        jumlah = int(context.args[1])
        if jumlah <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Jumlah harus angka lebih dari 0.")
        return
    data = load_data()
    if kode not in data:
        await update.message.reply_text(f"Kode `{kode}` tidak ada.", parse_mode="Markdown")
        return
    if data[kode]["stok"] < jumlah:
        await update.message.reply_text(
            f"⚠️ Stok kurang! Sisa {data[kode]['nama']}: *{data[kode]['stok']} {data[kode]['satuan']}*.",
            parse_mode="Markdown"
        )
        return
    data[kode]["stok"] -= jumlah
    save_data(data)
    await update.message.reply_text(
        f"📤 *Stok Keluar*\n{data[kode]['nama']} (`{kode}`)\n"
        f"Keluar: -{jumlah} {data[kode]['satuan']}\n"
        f"Sisa Stok: *{data[kode]['stok']} {data[kode]['satuan']}*",
        parse_mode="Markdown"
    )

def main():
    if not TOKEN:
        raise ValueError("TELEGRAM_TOKEN belum diisi!")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stok", lihat_stok))
    app.add_handler(CommandHandler("cari", cari_barang))
    app.add_handler(CommandHandler("masuk", barang_masuk))
    app.add_handler(CommandHandler("keluar", barang_keluar))
    print("Bot aktif...")
    app.run_polling()

if __name__ == "__main__":
    main()
