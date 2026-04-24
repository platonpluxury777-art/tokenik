import logging
import requests
from aiogram import Bot, Dispatcher, executor, types

API_TOKEN = "8747779948:AAGXTBuDOmhM_X7dPBMRGUFCiL5Qj2_1wv0"
CRYPTO_TOKEN = "569144:AAs82ABvMXw8uTlYYfIrZOMWZA5C7bYhfdr"
ADMIN_ID = 105635005
BOT_USERNAME = "token"

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN, parse_mode="HTML")
dp = Dispatcher(bot)

users = {}
products = {
    1: {"name": "Test товар", "price": 1.0}
}
items = {
    1: ["account1:pass", "account2:pass"]
}
payments = {}


def main_menu(user_id):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🛒 Товары", callback_data="shop"),
        types.InlineKeyboardButton("💰 Баланс", callback_data="balance")
    )
    kb.add(types.InlineKeyboardButton("👥 Рефералка", callback_data="ref"))

    if user_id == ADMIN_ID:
        kb.add(types.InlineKeyboardButton("👑 Админ", callback_data="admin"))

    return kb


@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    user_id = message.from_user.id

    args = message.get_args()
    ref_id = None

    if args.startswith("ref_"):
        ref_id = int(args.split("_")[1])
        if ref_id == user_id:
            ref_id = None

    if user_id not in users:
        users[user_id] = {"balance": 0, "ref": ref_id}

    link = f"https://t.me/{BOT_USERNAME}?start=ref_{user_id}"

    await message.answer(
        f"🔥 Добро пожаловать\n\n👥 Реф ссылка:\n{link}",
        reply_markup=main_menu(user_id)
    )


@dp.callback_query_handler(lambda c: c.data == "shop")
async def shop(callback: types.CallbackQuery):
    kb = types.InlineKeyboardMarkup()

    for pid, p in products.items():
        kb.add(types.InlineKeyboardButton(
            f"{p['name']} | {p['price']} USDT",
            callback_data=f"product_{pid}"
        ))

    kb.add(types.InlineKeyboardButton("⬅ Назад", callback_data="menu"))

    await callback.message.edit_text("🛒 Товары:", reply_markup=kb)


@dp.callback_query_handler(lambda c: c.data.startswith("product_"))
async def product(callback: types.CallbackQuery):
    pid = int(callback.data.split("_")[1])
    p = products.get(pid)

    if not p:
        await callback.answer("Товар не найден", show_alert=True)
        return

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("💳 Купить", callback_data=f"buy_{pid}"))
    kb.add(types.InlineKeyboardButton("⬅ Назад", callback_data="shop"))

    await callback.message.edit_text(
        f"📦 {p['name']}\n💰 {p['price']} USDT",
        reply_markup=kb
    )


@dp.callback_query_handler(lambda c: c.data.startswith("buy_"))
async def buy(callback: types.CallbackQuery):
    pid = int(callback.data.split("_")[1])
    p = products.get(pid)

    if not p:
        return

    try:
        r = requests.post(
            "https://pay.crypt.bot/api/createCheck",
            headers={"Crypto-Pay-API-Token": CRYPTO_TOKEN},
            json={"asset": "USDT", "amount": p["price"]}
        ).json()
    except:
        await callback.message.edit_text("❌ Ошибка подключения")
        return

    if not r.get("ok"):
        await callback.message.edit_text("❌ Ошибка оплаты")
        return

    check_id = r["result"]["check_id"]
    url = r["result"]["bot_check_url"]

    payments[check_id] = {
        "user_id": callback.from_user.id,
        "product_id": pid,
        "status": "pending"
    }

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("💳 Оплатить", url=url))
    kb.add(types.InlineKeyboardButton("✅ Проверить", callback_data=f"check_{check_id}"))

    await callback.message.edit_text("💳 Оплата", reply_markup=kb)


@dp.callback_query_handler(lambda c: c.data.startswith("check_"))
async def check(callback: types.CallbackQuery):
    check_id = callback.data.split("_")[1]  # ✅ исправлен отступ
    pay = payments.get(check_id)

    if not pay or pay["status"] == "paid":
        return

    try:
        r = requests.get(
            f"https://pay.crypt.bot/api/getChecks?check_ids={check_id}",
            headers={"Crypto-Pay-API-Token": CRYPTO_TOKEN}
        ).json()
    except:
        return

    if not r.get("ok"):
        return

    if r["result"]["items"][0]["status"] != "paid":
        await callback.answer("❌ Не оплачено", show_alert=True)
        return

    pid = pay["product_id"]

    if not items.get(pid):
        await callback.message.edit_text("❌ Нет товара")
        return

    item = items[pid].pop(0)
    pay["status"] = "paid"

    ref = users.get(pay["user_id"], {}).get("ref")
    if ref and ref in users:
        users[ref]["balance"] += 0.1

    await callback.message.edit_text(f"✅ Выдано:\n\n{item}")


@dp.callback_query_handler(lambda c: c.data == "balance")
async def balance(callback: types.CallbackQuery):
    bal = users.get(callback.from_user.id, {}).get("balance", 0)

    await callback.message.edit_text(
        f"💰 Баланс: {bal}",
        reply_markup=main_menu(callback.from_user.id)
    )


@dp.callback_query_handler(lambda c: c.data == "ref")
async def ref(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    link = f"https://t.me/{BOT_USERNAME}?start=ref_{user_id}"
    bal = users.get(user_id, {}).get("balance", 0)

    await callback.message.edit_text(
        f"👥 Рефералка\n{link}\n💰 {bal}",
        reply_markup=main_menu(user_id)
    )


@dp.callback_query_handler(lambda c: c.data == "menu")
async def menu(callback: types.CallbackQuery):
    await callback.message.edit_text("🏠 Меню", reply_markup=main_menu(callback.from_user.id))


if __name__ == "__main__":  # ✅ исправлено
    executor.start_polling(dp, skip_updates=True)